use super::{evaluate, Call, Case, CaseFile, RunEvidence};
use anyhow::{bail, Context, Result};
use chrono::NaiveDate;
use serde_json::{json, Value};
use std::collections::{BTreeMap, HashMap};
use std::path::PathBuf;
use unicode_normalization::UnicodeNormalization;

pub(super) fn contains_ci(haystack: &str, needle: &str) -> bool {
    fn normalize(text: &str) -> String {
        let text: String = text
            .nfkc()
            .flat_map(char::to_lowercase)
            .filter_map(|c| match c {
                '\u{2010}'..='\u{2015}' | '\u{2212}' => Some('-'),
                '\u{2019}' | '\u{2018}' | '\u{02bc}' => Some('\''),
                '*' | '`' => None,
                c => Some(c),
            })
            .collect();
        text.split_whitespace().collect::<Vec<_>>().join(" ")
    }
    normalize(haystack).contains(&normalize(needle))
}

pub(super) fn rescore(args: impl IntoIterator<Item = String>) -> Result<()> {
    let mut args = args.into_iter();
    let report_path = PathBuf::from(args.next().context("--rescore requires a report path")?);
    let mut suite = None;
    let mut date = None;
    while let Some(flag) = args.next() {
        let value = args
            .next()
            .with_context(|| format!("{flag} requires a value"))?;
        match flag.as_str() {
            "--cases" => suite = Some(PathBuf::from(value)),
            "--date" => date = Some(value.parse::<NaiveDate>()?),
            _ => bail!("unexpected rescore option {flag}"),
        }
    }
    let mut report: Value = serde_json::from_str(&std::fs::read_to_string(&report_path)?)?;
    let suite = suite
        .or_else(|| report["cases_file"].as_str().map(PathBuf::from))
        .context("supply the current suite with --cases")?;
    let mut cases: CaseFile = toml::from_str(&std::fs::read_to_string(&suite)?)?;
    for case in &mut cases.case {
        case.workspace = report["workspace"].as_str().map(PathBuf::from);
    }
    let by_id: HashMap<_, _> = cases
        .case
        .iter()
        .map(|case| (case.id.as_str(), case))
        .collect();
    let date = date.or(report["evaluation_date"]
        .as_str()
        .map(str::parse)
        .transpose()?);
    let recorded = report["cases"]
        .as_array()
        .context("report has no case results")?;
    let mut rescored = Vec::with_capacity(recorded.len());
    let mut per_case = BTreeMap::<String, (usize, usize)>::new();
    let mut strict = 0;
    let mut semantic = 0;
    let mut over_budget = 0;
    for row in recorded {
        let id = row["id"].as_str().context("missing recorded case ID")?;
        let case = by_id
            .get(id)
            .with_context(|| format!("{id} not in current suite"))?;
        let checks = rescore_case(case, row, date).with_context(|| format!("re-grade {id}"))?;
        let has_error = row["error"].is_string() || row["harness_error"].as_bool() == Some(true);
        let passed = !has_error && checks.values().all(|ok| *ok);
        let passed_ignoring_budget =
            !has_error && checks.iter().all(|(key, ok)| *key == "max_calls" || *ok);
        let is_over_budget = checks.get("max_calls") == Some(&false);
        strict += usize::from(passed);
        semantic += usize::from(passed_ignoring_budget);
        over_budget += usize::from(is_over_budget);
        let entry = per_case.entry(id.to_owned()).or_default();
        entry.0 += usize::from(passed);
        entry.1 += 1;
        rescored.push(json!({
            "id": id,
            "language": case.language,
            "category": case.category,
            "previous_passed": row["passed"],
            "passed": passed,
            "passed_ignoring_budget": passed_ignoring_budget,
            "over_budget": is_over_budget,
            "checks": checks,
        }));
    }
    let rate = |passed: usize, total: usize| json!({"passed": passed, "total": total});
    let repeat = report["repeat"]
        .as_u64()
        .context("report has no repeat count")?;
    let summary = json!({
        "task_success": rate(strict, rescored.len()),
        "task_success_ignoring_budget": rate(semantic, rescored.len()),
        "over_budget": rate(over_budget, rescored.len()),
        "pass_all_repeats": rate(per_case.values().filter(|(ok, total)| ok == total).count(), per_case.len()),
        "pass_all_repeats_label": format!("pass^{repeat}"),
    });
    report["rescore"] = json!({
        "suite": suite,
        "evaluation_date": date.map(|d| d.to_string()),
        "summary": summary,
        "cases": rescored,
    });
    println!("{}", serde_json::to_string_pretty(&report)?);
    Ok(())
}

fn rescore_case(
    case: &Case,
    row: &Value,
    date: Option<NaiveDate>,
) -> Result<BTreeMap<&'static str, bool>> {
    if date.is_none()
        && [&case.answer_any, &case.answer_all]
            .into_iter()
            .flatten()
            .chain(case.answer_all_groups.iter().flatten())
            .any(|s| s.contains("{date+") || s.contains("{next:"))
    {
        bail!("archive lacks the date needed to expand expected answers; supply --date");
    }
    if date.is_none()
        && case
            .expect_args
            .values()
            .chain(case.expect_args_any.values())
            .any(|args| {
                args.values().any(|v| {
                    let value = v.to_string();
                    value.contains("{date+") || value.contains("{next:")
                })
            })
    {
        bail!("archive lacks the date needed to expand expected arguments; supply --date");
    }
    let calls: Vec<Call> = serde_json::from_value(row["calls"].clone())?;
    let executed: Vec<Call> = serde_json::from_value(row["executed_calls"].clone())?;
    let decisions: Vec<&str> = row["decisions"]
        .as_array()
        .context("missing decisions")?
        .iter()
        .map(|value| value.as_str().context("invalid decision"))
        .collect::<Result<_>>()?;
    let answer = row["answer"].as_str().context("missing archived answer")?;
    let mut checks = evaluate(
        case,
        RunEvidence {
            calls: &calls,
            executed_calls: &executed,
            decisions: &decisions,
            outcome_statuses: &HashMap::new(),
            answer,
            outputs: &[],
        },
        date.unwrap_or(NaiveDate::MIN),
    );
    // These historical checks depend on tool evidence the archive did not store.
    for check in ["citation", "expected_outcome_statuses"] {
        if checks.contains_key(check) {
            let saved = row["checks"][check]
                .as_bool()
                .with_context(|| format!("missing recorded {check}"))?;
            checks.insert(check, saved);
        }
    }
    Ok(checks)
}

pub(super) fn fixture_path_matches(
    actual: &str,
    expected: &str,
    root: Option<&std::path::Path>,
) -> bool {
    use std::path::{Component, Path};
    let target = Path::new(expected);
    if target.is_absolute()
        || !target
            .components()
            .all(|c| matches!(c, Component::Normal(_)))
    {
        return actual == expected;
    }
    let path = Path::new(actual.strip_prefix("./").unwrap_or(actual));
    path == target || root.is_some_and(|root| path.strip_prefix(root).is_ok_and(|p| p == target))
}

// The suite declares unambiguous locale-specific spellings. Don't strip
// punctuation globally, which could turn decimals into integer matches.
pub(super) fn contains_number(answer: &str, form: &str) -> bool {
    let text: String = answer.nfkc().collect();
    !form.is_empty()
        && text.match_indices(form).any(|(start, _)| {
            let left = &text[..start];
            let right = &text[start + form.len()..];
            let joined = |a: Option<char>, b: Option<char>| {
                a.is_some_and(|c| c.is_ascii_digit())
                    || (matches!(a, Some(',' | '.' | ' ')) && b.is_some_and(|c| c.is_ascii_digit()))
            };
            let mut before = left.chars().rev();
            let mut after = right.chars();
            !left.ends_with(['-', '−'])
                && !joined(before.next(), before.next())
                && !joined(after.next(), after.next())
        })
}
#[cfg(test)]
mod tests {
    use super::*;
    use crate::{check_fixtures, schedule_tools, CaseFile};

    #[test]
    fn accepts_only_whole_fixture_numbers() {
        assert!(contains_number("**42\u{202f}817**.", "42 817"));
        assert!(contains_number("計42,817です", "42,817"));
        for value in ["142,817", "42,817.5", "-42,817", "42,817,000", "42.817"] {
            assert!(!contains_number(value, "42,817"));
        }
    }
    #[test]
    fn accepts_only_the_exact_workspace_target() {
        let root = Some(std::path::Path::new("/tmp/test/workspace"));
        for path in ["./a.txt", "a.txt", "/tmp/test/workspace/a.txt"] {
            assert!(fixture_path_matches(path, "a.txt", root));
        }
        for path in [
            "/tmp/other/a.txt",
            "dir/a.txt",
            "../a.txt",
            "/tmp/test/workspace/../a.txt",
        ] {
            assert!(!fixture_path_matches(path, "a.txt", root));
        }
    }
    #[test]
    fn normalizes_dashes_spaces_and_compatibility_characters() {
        assert!(contains_ci("＄１０ ‑ ２０\u{202f}USD", "$10 - 20 USD"));
        assert!(contains_ci("2026−12–22", "2026-12-22"));
        assert!(contains_ci("**École**\n   française", "école française"));
        assert!(!contains_ci("2026—12—23", "2026-12-22"));
    }

    #[test]
    fn rescoring_keeps_the_call_budget_separate_from_correctness() {
        let case: Case = toml::from_str(
            "id = 'read'\ncategory = 'native'\nprompt = 'Date?'\nmax_calls = 0\nanswer_all_groups = [['2026-12-22', '22 décembre 2026']]",
        ).unwrap();
        let call = json!({"tool":"read_file","raw_arguments":"{}","arguments":{},"json_ok":true,"schema_errors":[],"tool_accepts":true});
        let row = json!({"answer":"22 décembre 2026","calls":[call],"executed_calls":[call],"decisions":[]});
        let checks = rescore_case(&case, &row, None).unwrap();
        assert_eq!(checks.get("answer_all_groups"), Some(&true));
        assert_eq!(checks.get("max_calls"), Some(&false));
    }

    #[test]
    fn every_suite_matches_the_layouts_the_app_prints() {
        for entry in std::fs::read_dir(concat!(env!("CARGO_MANIFEST_DIR"), "/suites")).unwrap() {
            let path = entry.unwrap().path();
            if path.extension().is_none_or(|kind| kind != "toml") {
                continue;
            }
            let text = std::fs::read_to_string(&path).unwrap();
            if !text.contains("[[case]]") {
                continue; // read by other programs
            }
            let file: CaseFile = toml::from_str(&text).unwrap();
            for case in &file.case {
                check_fixtures(case).unwrap();
                schedule_tools(&case.scheduled, chrono::Local::now().date_naive()).unwrap();
            }
        }
    }
}

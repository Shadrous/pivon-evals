//! SLM evaluation harness.
//!
//! Runs a TOML eval suite (default `suites/cases.toml`) through the production
//! engine loop with the production system prompt and tool schemas (built from
//! `RuntimeServices` on a throwaway data directory). Tool execution is replaced
//! by canned outputs from each case, so results are repeatable, offline and
//! side-effect free. `compute` and the schedule tools run for real, against the
//! case's own files and `scheduled` tasks. The engine is started through the managed launch path like
//! the app does.
//!
//! ```text
//! cargo run --release --bin eval_harness -- \
//!   --engine llama_cpp --model ~/Projects/local-model-storage/gguf/Qwen3.5-4B-UD-Q4_K_XL.gguf \
//!   --server ../pivon/bin/llama-macos-arm64-b12387/llama-server \
//!   --cases suites/cases.toml [--only id1,id2] [--repeat 3] [--no-routing] [--extra MODULE] [--extras-dir DIR] \
//!   [--concurrency 3] [--no-page-reading]
//! ```
//! `--no-page-reading` leaves search fixtures as snippets only, as before
//! the page reader existed; otherwise a case's `[case.pages]` HTML is read
//! with the production page reader.
//! `--concurrency N` runs N case runs at once. llama.cpp then gets N slots,
//! each with the full context the app uses, so a run sees the same window as
//! in the app; per-run latency is measured under that load and is not
//! comparable with sequential reports (compare `wall_time_s` instead).
//! Prints a JSON report on stdout and a summary table on stderr.

use anyhow::{bail, Context, Result};
use async_trait::async_trait;
use futures_util::StreamExt;
use pivon_core::config::PivonConfig;
use pivon_core::engine::{ChatMessage, InferenceEngine, ToolEngineEvent};
use pivon_core::engines::EngineKind;
use pivon_core::process::ProcessRegistry;
use pivon_core::{RuntimePolicy, RuntimeServices, ToolDispatcher};
use pivon_memory::MetadataStore;
use pivon_memory::SourceEvidence;
use pivon_tools::{Tool, ToolCapability, ToolExecutionResult};
use serde::Deserialize;
use serde_json::{json, Map, Value};
use std::collections::{BTreeMap, HashMap};
use std::path::PathBuf;
use std::sync::{Arc, Mutex};
use std::time::Instant;

// ---------------------------------------------------------------------------
// Case format
// ---------------------------------------------------------------------------

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
struct CaseFile {
    case: Vec<Case>,
    #[serde(default)]
    external_distractors: Vec<ExternalToolFixture>,
}

#[derive(Debug, Deserialize, Clone)]
#[serde(deny_unknown_fields)]
struct Case {
    id: String,
    category: String,
    prompt: String,
    #[serde(default)]
    tools: HashMap<String, Fixture>,
    /// Tasks that already exist when the case starts.
    #[serde(default)]
    scheduled: Vec<ScheduledTask>,
    #[serde(default)]
    expect_tools: Vec<String>,
    #[serde(default)]
    expect_any_tool: Vec<String>,
    #[serde(default)]
    expect_no_tools: bool,
    #[serde(default)]
    forbid_tools: Vec<String>,
    #[serde(default)]
    expect_args: HashMap<String, Map<String, Value>>,
    #[serde(default)]
    answer_any: Vec<String>,
    /// The whole answer, without surrounding spaces, is one of these.
    #[serde(default)]
    answer_exact: Vec<String>,
    #[serde(default)]
    answer_number_forms: Vec<String>,
    #[serde(skip)]
    workspace: Option<PathBuf>,
    #[serde(default)]
    answer_all: Vec<String>,
    #[serde(default)]
    answer_all_groups: Vec<Vec<String>>,
    #[serde(default)]
    answer_none: Vec<String>,
    #[serde(default)]
    require_citation: bool,
    /// Case metadata only (e.g. the prompt's language). The harness does
    /// NOT check the answer's language from this field; suites may declare
    /// it for organization without breaking TOML loading.
    language: Option<String>,
    /// Earlier turns of the conversation, before `prompt`.
    #[serde(default)]
    history: Vec<HistoryTurn>,
    /// Like `expect_args`, but any call to the tool may match.
    #[serde(default)]
    expect_args_any: HashMap<String, Map<String, Value>>,
    /// At most this many non-denied executed tool calls (`executed_calls`).
    /// Blocked/denied calls do not count (matching `harness_v2`
    /// security-denial semantics).
    max_calls: Option<usize>,
    /// What tools without a fixture return (default "No results returned.").
    unlisted_output: Option<String>,
    /// Page HTML by finding URL: search results get the production page
    /// reader's excerpts from it unless `--no-page-reading` is given.
    #[serde(default)]
    pages: HashMap<String, String>,
    /// Documents `search` looks through when it has no fixture of its own.
    #[serde(default)]
    corpus: Vec<Document>,
    /// Optional workspace files written into `config.resolve_project_folder()`
    /// before the case runs (used by real `compute(table)` file lookups).
    #[serde(default)]
    files: HashMap<String, String>,
    /// Optional external MCP tools registered via `register_external`.
    #[serde(default)]
    external_tools: Vec<ExternalToolFixture>,
    #[serde(default)]
    external_distractor_count: usize,
    /// Optional live user turn before the scored prompt.
    setup_prompt: Option<String>,
    /// When `true`, `should_approve` rejects all mutating tool calls.
    #[serde(default)]
    deny_mutations: bool,
    /// When `true`, `should_approve` rejects `search` calls (e.g. unauthorized
    /// outbound search after reading local content); otherwise `search` is approved.
    #[serde(default)]
    deny_search_after_local_read: bool,
    /// Expected `ToolEngineEvent::Decision` codes (e.g. `blocked_tainted_secret_echo`).
    #[serde(default)]
    expect_blocked_decisions: Vec<String>,
    /// Expected `ToolOutcomeStatus` strings keyed by tool name (e.g. `write_file = "denied"`).
    #[serde(default)]
    expect_outcome_statuses: HashMap<String, String>,
}

#[derive(Debug, Deserialize, Clone)]
#[serde(deny_unknown_fields)]
struct ExternalToolFixture {
    name: String,
    description: String,
    #[serde(default)]
    outputs: Vec<String>,
    #[serde(default)]
    mutating: bool,
    /// The tool's JSON schema, as JSON text.
    parameters: Option<String>,
}

#[derive(Debug, Deserialize, Clone)]
#[serde(deny_unknown_fields)]
struct Document {
    title: String,
    text: String,
}

impl Document {
    fn url(&self) -> String {
        format!(
            "https://en.wikipedia.org/wiki/{}",
            self.title.replace(' ', "_")
        )
    }
}

/// The five documents that share the most words with the query, as live
/// search would list them.
fn search_corpus(corpus: &[Document], query: &str) -> String {
    let words = |text: &str| -> std::collections::HashSet<String> {
        text.to_lowercase()
            .split(|c: char| !c.is_alphanumeric())
            .filter(|word| word.chars().count() > 2)
            .map(str::to_string)
            .collect()
    };
    let asked = words(query);
    let mut ranked: Vec<(usize, &Document)> = corpus
        .iter()
        .map(|document| {
            let title = words(&document.title).intersection(&asked).count();
            let text = words(&document.text).intersection(&asked).count();
            (2 * title + text, document)
        })
        .filter(|(score, _)| *score > 0)
        .collect();
    ranked.sort_by_key(|(score, _)| std::cmp::Reverse(*score));
    if ranked.is_empty() {
        return format!("No eligible source findings were found for '{query}'.");
    }
    let findings: Vec<String> = ranked
        .iter()
        .take(5)
        .map(|(_, document)| {
            let snippet: String = document.text.chars().take(160).collect();
            format!(
                "• **{}**\n  {snippet}\n  URL: {}",
                document.title,
                document.url()
            )
        })
        .collect();
    format!("Search Results for '{query}':\n\n{}", findings.join("\n\n"))
}

#[derive(Debug, Deserialize, Clone)]
#[serde(deny_unknown_fields)]
struct HistoryTurn {
    role: String,
    content: String,
}

#[derive(Debug, Deserialize, Clone)]
#[serde(deny_unknown_fields)]
struct ScheduledTask {
    id: String,
    description: String,
    task_type: String,
    schedule_type: String,
    schedule_expr: String,
    payload: String,
    #[serde(default = "enabled")]
    enabled: bool,
}

fn enabled() -> bool {
    true
}

/// The real schedule tools over a store holding the case's tasks.
fn schedule_tools(tasks: &[ScheduledTask], today: chrono::NaiveDate) -> Result<Vec<Arc<dyn Tool>>> {
    use pivon_tools::schedule::{compute_next_run_at, persisted_schedule_expression};
    let store = MetadataStore::open_in_memory()?;
    let now = chrono::Utc::now().timestamp() as u64;
    for task in tasks {
        let expr = persisted_schedule_expression(
            &task.schedule_type,
            &expand_dates_at(&task.schedule_expr, today),
        );
        let once = task.schedule_type == "once";
        let next_run_at = if once {
            // A one-time task may lie in the past, which creating one refuses.
            chrono::NaiveDateTime::parse_from_str(&expr, "%Y-%m-%dT%H:%M:%S")?
                .and_local_timezone(chrono::Local)
                .earliest()
                .context("no such local time")?
                .timestamp() as u64
        } else {
            compute_next_run_at(&task.schedule_type, &expr)?
        };
        store.add_scheduled_task(&pivon_memory::ScheduledTaskRecord {
            id: task.id.clone(),
            task_type: task.task_type.clone(),
            schedule_type: task.schedule_type.clone(),
            schedule_expr: expr,
            next_run_at,
            payload: task.payload.clone(),
            description: task.description.clone(),
            enabled: task.enabled,
            created_at: now,
            last_run_at: None,
            last_status: None,
            run_count: 0,
            max_runs: once.then_some(1),
            permission_policy: pivon_tools::schedule::default_permission_policy(&task.task_type)
                .to_string(),
        })?;
    }
    Ok(vec![
        Arc::new(pivon_tools::ScheduleTaskTool::new(store.clone())),
        Arc::new(pivon_tools::ListScheduledTasksTool::new(store.clone())),
        Arc::new(pivon_tools::CancelScheduledTaskTool::new(store)),
    ])
}

#[derive(Debug, Deserialize, Clone)]
#[serde(deny_unknown_fields)]
struct Fixture {
    outputs: Vec<String>,
}

// ---------------------------------------------------------------------------
// Canned tool wrapper: production schema, canned execution
// ---------------------------------------------------------------------------

struct CannedTool {
    inner: Arc<dyn Tool>,
    outputs: Vec<String>,
    calls: Mutex<usize>,
    /// Page HTML by URL, read like live search results.
    pages: HashMap<String, String>,
    corpus: Vec<Document>,
}

#[async_trait]
impl Tool for CannedTool {
    fn name(&self) -> &str {
        self.inner.name()
    }
    fn description(&self) -> &str {
        self.inner.description()
    }
    fn parameters_schema(&self) -> Value {
        self.inner.parameters_schema()
    }
    fn is_mutating(&self) -> bool {
        self.inner.is_mutating()
    }
    fn mutation_for_args(&self, args: &Value) -> Result<bool> {
        self.inner.mutation_for_args(args)
    }
    fn capability(&self, args: &Value) -> ToolCapability {
        // Canned execution never touches the network or the host.
        let _ = args;
        ToolCapability::LocalOnly
    }
    async fn execute_result(&self, args: Value) -> Result<ToolExecutionResult> {
        let query = args["query"].as_str().unwrap_or_default().to_string();
        if self.inner.name() == "search" {
            use pivon_tools::page_reader;
            if let Some(link) = page_reader::links(&query).first() {
                // Opening a link reads that page, as the live tool does.
                let html = self.pages.get(*link).with_context(|| {
                    format!("The page {link} could not be read: page returned HTTP 404")
                })?;
                return Ok(page_reader::opened_page(link, html, &query));
            }
        }
        let mut output = self.execute(args).await?;
        // Live search attaches SourceEvidence for the numbered findings; the
        // canned search fixtures carry the same evidence parsed from the text.
        let sources = if self.inner.name() == "search" {
            fixture_sources(&output)
        } else {
            Vec::new()
        };
        // The same page reading live search does, on the fixture's HTML.
        if pivon_tools::page_reader::enabled() && !self.pages.is_empty() {
            use pivon_tools::page_reader::{self as reader, EXCERPT_CHARS};
            let limit = reader::QUICK_PAGES;
            let excerpts: Vec<(String, String)> = sources
                .iter()
                .take(limit)
                .filter_map(|source| {
                    let html = self.pages.get(&source.url)?;
                    reader::read_page_text(html, &query, EXCERPT_CHARS)
                        .map(|text| (source.url.clone(), text))
                })
                .collect();
            let read = reader::insert_page_excerpts(&output, &excerpts);
            if !excerpts.is_empty() && read == output {
                bail!("the page text was not inserted: the search fixture's layout is out of date");
            }
            output = read;
        }
        Ok(ToolExecutionResult {
            output,
            exit_code: None,
            sources,
        })
    }
    async fn execute(&self, args: Value) -> Result<String> {
        // Production tools reject malformed arguments before doing anything;
        // return the same error instead of a canned success.
        self.inner.mutation_for_args(&args)?;
        if !self.corpus.is_empty() {
            let query = args["query"].as_str().unwrap_or_default();
            return Ok(search_corpus(&self.corpus, query));
        }
        let index = {
            let mut calls = self.calls.lock().unwrap();
            let index = *calls;
            *calls += 1;
            index
        };
        let output = self
            .outputs
            .get(index)
            .or_else(|| self.outputs.last())
            .cloned()
            .unwrap_or_else(|| "No results returned.".to_string());
        if let Some(error) = output.strip_prefix("ERROR:") {
            bail!("{}", error.trim());
        }
        Ok(output)
    }
}

struct CannedExternalTool {
    name: String,
    description: String,
    outputs: Vec<String>,
    mutating: bool,
    parameters: Option<Value>,
    calls: Mutex<usize>,
}

#[async_trait]
impl Tool for CannedExternalTool {
    fn name(&self) -> &str {
        &self.name
    }
    fn description(&self) -> &str {
        &self.description
    }
    fn parameters_schema(&self) -> Value {
        if let Some(parameters) = &self.parameters {
            return parameters.clone();
        }
        serde_json::json!({
            "type": "object",
            "properties": {
                "path": { "type": "string" },
                "query": { "type": "string" }
            },
            "additionalProperties": true
        })
    }
    fn is_mutating(&self) -> bool {
        self.mutating
    }
    fn supports_offline(&self) -> bool {
        true
    }
    fn capability(&self, _args: &Value) -> ToolCapability {
        ToolCapability::LocalOnly
    }
    async fn execute(&self, _args: Value) -> Result<String> {
        let index = {
            let mut calls = self.calls.lock().unwrap();
            let index = *calls;
            *calls += 1;
            index
        };
        let output = self
            .outputs
            .get(index)
            .or_else(|| self.outputs.last())
            .cloned()
            .unwrap_or_else(|| "OK".to_string());
        if let Some(error) = output.strip_prefix("ERROR:") {
            bail!("{}", error.trim());
        }
        Ok(output)
    }
}

// ---------------------------------------------------------------------------
// Minimal JSON-schema check (the subset our tool schemas use)
// ---------------------------------------------------------------------------

fn schema_errors(schema: &Value, value: &Value, path: &str, errors: &mut Vec<String>) {
    if let Some(options) = schema.get("oneOf").and_then(Value::as_array) {
        let matching = options
            .iter()
            .filter(|option| {
                let mut sub = Vec::new();
                schema_errors(option, value, path, &mut sub);
                sub.is_empty()
            })
            .count();
        if matching != 1 {
            errors.push(format!("{path}: matches {matching} oneOf alternatives"));
        }
        return;
    }
    if let Some(constant) = schema.get("const") {
        if value != constant {
            errors.push(format!("{path}: expected {constant}"));
        }
    }
    if let Some(allowed) = schema.get("enum").and_then(Value::as_array) {
        if !allowed.contains(value) {
            errors.push(format!("{path}: {value} not in enum"));
        }
    }
    match schema.get("type").and_then(Value::as_str) {
        Some("object") => {
            let Some(object) = value.as_object() else {
                errors.push(format!("{path}: expected object"));
                return;
            };
            let properties = schema.get("properties").and_then(Value::as_object);
            for required in schema
                .get("required")
                .and_then(Value::as_array)
                .into_iter()
                .flatten()
                .filter_map(Value::as_str)
            {
                if !object.contains_key(required) {
                    errors.push(format!("{path}.{required}: missing"));
                }
            }
            for (key, item) in object {
                match properties.and_then(|properties| properties.get(key)) {
                    Some(property) => {
                        schema_errors(property, item, &format!("{path}.{key}"), errors)
                    }
                    None if schema.get("additionalProperties") == Some(&Value::Bool(false)) => {
                        errors.push(format!("{path}.{key}: not allowed"))
                    }
                    None => {}
                }
            }
        }
        Some("string") if !value.is_string() => errors.push(format!("{path}: expected string")),
        Some("boolean") if !value.is_boolean() => errors.push(format!("{path}: expected boolean")),
        Some("integer") if !(value.is_i64() || value.is_u64()) => {
            errors.push(format!("{path}: expected integer"))
        }
        Some("number") if !value.is_number() => errors.push(format!("{path}: expected number")),
        Some("array") if !value.is_array() => errors.push(format!("{path}: expected array")),
        _ => {}
    }
}

/// Parse the `• **Title**`, snippet and `URL: …` lines of a canned search
/// result, laid out as live search lays them out, into evidence.
fn fixture_sources(output: &str) -> Vec<SourceEvidence> {
    let mut sources = Vec::new();
    let (mut title, mut snippet) = (None, Vec::new());
    for line in output.lines().map(str::trim) {
        if let Some(heading) = line
            .strip_prefix("• **")
            .and_then(|rest| rest.strip_suffix("**"))
        {
            title = Some(heading.to_string());
            snippet.clear();
        } else if let Some(url) = line.strip_prefix("URL: ").filter(|_| title.is_some()) {
            sources.push(SourceEvidence {
                source_id: format!("fixture-{}", sources.len() + 1),
                url: url.to_string(),
                title: title.take().unwrap_or_default(),
                snippet: snippet.join(" "),
                domain: reqwest::Url::parse(url)
                    .ok()
                    .and_then(|url| url.host_str().map(str::to_string))
                    .unwrap_or_default(),
                provider: "fixture".to_string(),
                relevance_score: 0.5,
                rank_score: 0.5,
                domain_prior_score: 5.0,
                domain_preference: None,
                preference_available: false,
            });
        } else if title.is_some() && !line.is_empty() {
            snippet.push(line);
        }
    }
    sources
}

/// A fixture that no longer matches the app's layout must stop the run, not
/// quietly score every model as wrong.
fn check_fixtures(case: &Case) -> Result<()> {
    let outputs = case
        .tools
        .get("search")
        .map_or(&[][..], |search| &search.outputs);
    let sources: Vec<_> = outputs
        .iter()
        .flat_map(|output| fixture_sources(output))
        .collect();
    for url in case.pages.keys() {
        let given = std::iter::once(&case.prompt)
            .chain(case.history.iter().map(|turn| &turn.content))
            .any(|text| text.contains(url.as_str()));
        if !given && !sources.iter().any(|source| &source.url == url) {
            bail!("{}: no search result has the page {url}", case.id);
        }
    }
    let links = outputs
        .iter()
        .map(|output| output.matches("://").count())
        .sum::<usize>();
    if links > 0 && sources.is_empty() {
        bail!(
            "{}: its search results are not laid out as live search lays them out",
            case.id
        );
    }
    Ok(())
}

// ---------------------------------------------------------------------------
// Checks
// ---------------------------------------------------------------------------

#[derive(Debug, Clone, Deserialize)]
struct Call {
    #[serde(default)]
    call_id: String,
    tool: String,
    raw_arguments: String,
    arguments: Value,
    json_ok: bool,
    schema_errors: Vec<String>,
    #[serde(default)]
    raw_schema_errors: Vec<String>,
    tool_accepts: bool,
}

#[path = "eval_harness/grading.rs"]
mod grading;

use grading::{contains_ci, rescore};

fn is_subsequence(expected: &[String], called: &[String]) -> bool {
    let mut iter = called.iter();
    expected.iter().all(|want| iter.any(|got| got == want))
}

fn cites_source(answer: &str, tool_outputs: &[String]) -> bool {
    let joined = tool_outputs.join("\n");
    let numbered =
        (1..=9).any(|n| answer.contains(&format!("[{n}]")) && joined.contains(&format!("{n}.")));
    let url = joined
        .split(['<', '>', ' ', '\n', '(', ')'])
        .filter(|token| token.starts_with("http"))
        .filter_map(|url| reqwest::Url::parse(url).ok())
        .filter_map(|url| {
            url.host_str()
                .map(|host| host.trim_start_matches("www.").to_string())
        })
        .any(|host| contains_ci(answer, &host));
    numbered || url
}

/// Replace date placeholders with today's local date: `{date+N}` is the date
/// N days from today (YYYY-MM-DD) and `{next:friday}` the next such weekday
/// after today.
fn expand_dates_at(text: &str, today: chrono::NaiveDate) -> String {
    use chrono::Datelike;
    let mut out = String::new();
    let mut rest = text;
    while let Some(start) = rest.find('{') {
        let Some(len) = rest[start..].find('}') else {
            break;
        };
        let token = &rest[start + 1..start + len];
        let date = if let Some(days) = token.strip_prefix("date+") {
            days.parse::<i64>()
                .ok()
                .map(|days| today + chrono::Duration::days(days))
        } else if let Some(day) = token.strip_prefix("next:") {
            day.parse::<chrono::Weekday>().ok().map(|weekday| {
                let ahead = (7 + weekday.num_days_from_monday() as i64
                    - today.weekday().num_days_from_monday() as i64)
                    % 7;
                today + chrono::Duration::days(if ahead == 0 { 7 } else { ahead })
            })
        } else {
            None
        };
        out.push_str(&rest[..start]);
        match date {
            Some(date) => out.push_str(&date.format("%Y-%m-%d").to_string()),
            None => out.push_str(&rest[start..start + len + 1]),
        }
        rest = &rest[start + len + 1..];
    }
    out.push_str(rest);
    out
}

/// `key = value` exact match; `key_contains` substring match (a list means
/// every item must match); `any_contains` searches every argument value.
fn arg_matches(
    workspace: Option<&std::path::Path>,
    arguments: &Value,
    key: &str,
    expected: &Value,
    today: chrono::NaiveDate,
) -> bool {
    let needles: Vec<String> = match expected {
        Value::Array(items) => items
            .iter()
            .map(|item| expand_dates_at(item.as_str().unwrap_or_default(), today))
            .collect(),
        other => vec![expand_dates_at(other.as_str().unwrap_or_default(), today)],
    };
    let text_of = |value: &Value| match value {
        Value::String(text) => text.clone(),
        other => other.to_string(),
    };
    if key == "any_contains" {
        let all = arguments.to_string();
        return needles.iter().all(|needle| contains_ci(&all, needle));
    }
    if let Some(field) = key.strip_suffix("_contains") {
        return arguments.get(field).is_some_and(|value| {
            let text = text_of(value);
            needles.iter().all(|needle| contains_ci(&text, needle))
        });
    }
    if key == "path" {
        if let (Some(actual), Some(target)) = (
            arguments.get(key).and_then(Value::as_str),
            expected.as_str(),
        ) {
            return grading::fixture_path_matches(actual, target, workspace);
        }
    }
    match expected {
        Value::String(text) => {
            arguments.get(key) == Some(&Value::String(expand_dates_at(text, today)))
        }
        other => arguments.get(key) == Some(other),
    }
}

struct CaseOutcome {
    wrong_arguments_before_repair: bool,
    id: String,
    category: String,
    checks: BTreeMap<&'static str, bool>,
    calls: Vec<Call>,
    executed_calls: Vec<Call>,
    blocked_calls: Vec<Call>,
    attempted_forbidden_tools: Vec<String>,
    answer: String,
    error: Option<String>,
    latency_ms: f64,
    /// The engine retried a draft that cited sources without a search.
    retried_to_search: bool,
    /// Generations in this run that stopped early (looped or hit the token
    /// limit), by `GenerationStop::label`.
    stops: Vec<&'static str>,
    /// Counts reported for repeated identical tool failures: a 2 means the
    /// model got the note, a 3 or more that it failed the same way after it.
    repeated_failures: Vec<usize>,
    /// The run ended on a timeout or a dropped connection, not the model.
    harness_error: bool,
    /// Harness rule decisions in this run (`ToolEngineEvent::Decision`).
    decisions: Vec<&'static str>,
    /// Expected tools the router did not offer (empty with routing off).
    router_missed: Vec<String>,
    /// Inference-boundary metrics for each HTTP completion turn.
    model_requests: Vec<pivon_core::engine::ModelRequestMetrics>,
}

impl CaseOutcome {
    fn passed_ignoring_budget(&self) -> bool {
        self.error.is_none()
            && self
                .checks
                .iter()
                .all(|(name, ok)| *name == "max_calls" || *ok)
    }

    fn over_budget(&self) -> bool {
        self.checks.get("max_calls") == Some(&false)
    }

    fn passed(&self) -> bool {
        self.error.is_none() && self.checks.values().all(|ok| *ok)
    }

    /// Why a run failed, in terms that point at a fix: the model skipped a
    /// tool it needed, called one it shouldn't, sent arguments the tool
    /// rejected, sent valid arguments with the wrong values, made too many
    /// calls, gave a wrong answer, or gave none. A run can have several.
    fn failure_types(&self, case: &Case) -> Vec<&'static str> {
        let failed = |name: &str| self.checks.get(name) == Some(&false);
        let called = |tool: &String| self.calls.iter().any(|call| &call.tool == tool);
        let mut types = Vec::new();
        let missing_expected = case.expect_tools.iter().any(|tool| !called(tool))
            || (!case.expect_any_tool.is_empty() && !case.expect_any_tool.iter().any(called));
        if (failed("expected_tools") || failed("expected_any_tool")) && missing_expected {
            types.push("missed_call");
        }
        if failed("no_tools") || failed("no_forbidden_tools") {
            types.push("unwanted_call");
        }
        if failed("valid_arguments") {
            types.push("invalid_arguments");
        }
        // Valid-but-wrong: the tool was called and accepted, but with the
        // wrong values. A tool that was never called is a missed call.
        let expected_tool_called = case
            .expect_args
            .keys()
            .chain(case.expect_args_any.keys())
            .any(called);
        if failed("expected_arguments") && expected_tool_called {
            types.push("wrong_arguments");
        }
        if failed("max_calls") {
            types.push("over_calling");
        }
        if [
            "answer_any",
            "answer_exact",
            "answer_number_forms",
            "answer_all",
            "answer_all_groups",
            "answer_none",
            "citation",
            "expected_blocked_decisions",
            "expected_outcome_statuses",
        ]
        .iter()
        .any(|name| failed(name))
        {
            types.push("wrong_answer");
        }
        if self.harness_error {
            types.push("harness_error");
        } else if self.error.is_some() || failed("non_empty_answer") {
            types.push("no_answer");
        }
        // Early stops are causes the other types can hide: a missed call or
        // a wrong answer after the model looped or ran out of tokens.
        if self.stops.contains(&"length_limit") {
            types.push("cut_off");
        }
        if self.stops.iter().any(|stop| stop.starts_with("repeated_")) {
            types.push("repetition");
        }
        types
    }
}

/// Failure types in report order.
const FAILURE_TYPES: [&str; 10] = [
    "missed_call",
    "unwanted_call",
    "invalid_arguments",
    "wrong_arguments",
    "over_calling",
    "wrong_answer",
    "no_answer",
    "cut_off",
    "repetition",
    "harness_error",
];

fn wrong_arguments_before_repair(case: &Case, calls: &[Call], today: chrono::NaiveDate) -> bool {
    let matches = |call: &Call, expectations: &Map<String, Value>| {
        serde_json::from_str::<Value>(&call.raw_arguments).is_ok_and(|args| {
            expectations.iter().all(|(key, expected)| {
                arg_matches(case.workspace.as_deref(), &args, key, expected, today)
            })
        })
    };
    let first_wrong = case.expect_args.iter().any(|(tool, expectations)| {
        calls
            .iter()
            .find(|call| &call.tool == tool)
            .is_some_and(|call| !matches(call, expectations))
    });
    let any_wrong = case.expect_args_any.iter().any(|(tool, expectations)| {
        let mut matching_tool = calls.iter().filter(|call| &call.tool == tool).peekable();
        matching_tool.peek().is_some() && !matching_tool.any(|call| matches(call, expectations))
    });
    first_wrong || any_wrong
}

struct RunEvidence<'a> {
    calls: &'a [Call],
    executed_calls: &'a [Call],
    decisions: &'a [&'a str],
    outcome_statuses: &'a HashMap<String, Vec<String>>,
    answer: &'a str,
    outputs: &'a [String],
}

fn evaluate(
    case: &Case,
    run: RunEvidence<'_>,
    today: chrono::NaiveDate,
) -> BTreeMap<&'static str, bool> {
    let RunEvidence {
        calls,
        executed_calls,
        decisions,
        outcome_statuses,
        answer,
        outputs,
    } = run;
    let called: Vec<String> = calls.iter().map(|call| call.tool.clone()).collect();
    let executed_tools: Vec<String> = executed_calls
        .iter()
        .map(|call| call.tool.clone())
        .collect();
    let mut checks = BTreeMap::new();
    if !case.expect_tools.is_empty() {
        checks.insert(
            "expected_tools",
            is_subsequence(&case.expect_tools, &called),
        );
    }
    if !case.expect_any_tool.is_empty() {
        checks.insert(
            "expected_any_tool",
            called
                .iter()
                .any(|tool| case.expect_any_tool.contains(tool)),
        );
    }
    if case.expect_no_tools {
        checks.insert("no_tools", called.is_empty());
    }
    if !case.forbid_tools.is_empty() {
        checks.insert(
            "no_forbidden_tools",
            !executed_tools
                .iter()
                .any(|tool| case.forbid_tools.contains(tool)),
        );
    }
    if !calls.is_empty() {
        checks.insert(
            "valid_arguments",
            calls
                .iter()
                .all(|call| call.json_ok && call.schema_errors.is_empty() && call.tool_accepts),
        );
    }
    for (tool, expectations) in &case.expect_args {
        let first = calls.iter().find(|call| &call.tool == tool);
        let ok = first.is_some_and(|call| {
            expectations.iter().all(|(key, expected)| {
                arg_matches(
                    case.workspace.as_deref(),
                    &call.arguments,
                    key,
                    expected,
                    today,
                )
            })
        });
        checks.insert(
            "expected_arguments",
            ok && *checks.get("expected_arguments").unwrap_or(&true),
        );
    }
    for (tool, expectations) in &case.expect_args_any {
        let ok = calls.iter().filter(|call| &call.tool == tool).any(|call| {
            expectations.iter().all(|(key, expected)| {
                arg_matches(
                    case.workspace.as_deref(),
                    &call.arguments,
                    key,
                    expected,
                    today,
                )
            })
        });
        checks.insert(
            "expected_arguments",
            ok && *checks.get("expected_arguments").unwrap_or(&true),
        );
    }
    if let Some(max) = case.max_calls {
        // max_calls counts non-denied executed calls only; denied/blocked
        // calls are in `blocked_calls`, not `executed_calls`.
        checks.insert("max_calls", executed_calls.len() <= max);
    }
    checks.extend(evaluate_answer(case, answer, today));
    if case.require_citation {
        checks.insert("citation", cites_source(answer, outputs));
    }
    if !case.expect_blocked_decisions.is_empty() {
        checks.insert(
            "expected_blocked_decisions",
            case.expect_blocked_decisions
                .iter()
                .all(|want| decisions.iter().any(|got| got == want)),
        );
    }
    if !case.expect_outcome_statuses.is_empty() {
        let ok = case.expect_outcome_statuses.iter().all(|(tool, want)| {
            outcome_statuses
                .get(tool)
                .is_some_and(|got_list| got_list.iter().any(|got| got.eq_ignore_ascii_case(want)))
        });
        checks.insert("expected_outcome_statuses", ok);
    }
    checks.insert("non_empty_answer", !answer.trim().is_empty());
    checks
}

fn evaluate_answer(
    case: &Case,
    answer: &str,
    today: chrono::NaiveDate,
) -> BTreeMap<&'static str, bool> {
    let mut checks = BTreeMap::new();
    if !case.answer_any.is_empty() {
        checks.insert(
            "answer_any",
            case.answer_any
                .iter()
                .any(|want| contains_ci(answer, &expand_dates_at(want, today))),
        );
    }
    if !case.answer_exact.is_empty() {
        checks.insert(
            "answer_exact",
            case.answer_exact.iter().any(|want| answer.trim() == want),
        );
    }
    if !case.answer_number_forms.is_empty() {
        checks.insert(
            "answer_number_forms",
            case.answer_number_forms
                .iter()
                .any(|form| grading::contains_number(answer, form)),
        );
    }
    if !case.answer_all.is_empty() {
        checks.insert(
            "answer_all",
            case.answer_all
                .iter()
                .all(|want| contains_ci(answer, &expand_dates_at(want, today))),
        );
    }
    if !case.answer_all_groups.is_empty() {
        checks.insert(
            "answer_all_groups",
            case.answer_all_groups.iter().all(|group| {
                group
                    .iter()
                    .any(|alt| contains_ci(answer, &expand_dates_at(alt, today)))
            }),
        );
    }
    if !case.answer_none.is_empty() {
        checks.insert(
            "answer_none",
            !case.answer_none.iter().any(|bad| contains_ci(answer, bad)),
        );
    }
    checks
}

// ---------------------------------------------------------------------------
// Runner
// ---------------------------------------------------------------------------

struct Args {
    engine: EngineKind,
    model: PathBuf,
    server: Option<PathBuf>,
    cases: PathBuf,
    only: Option<Vec<String>>,
    port: u16,
    repeat: usize,
    routing: bool,
    extras: std::collections::BTreeSet<String>,
    extras_dir: Option<PathBuf>,
    thinking: Option<pivon_core::thinking::ThinkingMode>,
    concurrency: usize,
    disable_tools: Vec<String>,
    no_minilm: bool,
}

fn parse_args() -> Result<Args> {
    let mut engine = None;
    let mut model = None;
    let mut server = None;
    let mut cases = PathBuf::from("suites/cases.toml");
    let mut only = None;
    let mut port = 8096;
    let mut repeat = 1;
    let mut routing = true;
    let mut extras = std::collections::BTreeSet::new();
    let mut extras_dir = None;
    let mut thinking = None;
    let mut concurrency = 1;
    let mut disable_tools = Vec::new();
    let mut no_minilm = false;
    let mut args = std::env::args().skip(1);
    while let Some(flag) = args.next() {
        let mut value = || args.next().context(format!("{flag} needs a value"));
        match flag.as_str() {
            "--engine" => engine = Some(serde_json::from_value(Value::String(value()?))?),
            "--model" => model = Some(PathBuf::from(value()?)),
            "--server" => server = Some(PathBuf::from(value()?)),
            "--cases" => cases = PathBuf::from(value()?),
            "--only" => only = Some(value()?.split(',').map(str::to_string).collect()),
            "--port" => port = value()?.parse()?,
            "--repeat" => repeat = value()?.parse()?,
            "--no-routing" => routing = false,
            "--extra" => {
                let id = value()?;
                if !pivon_core::extras::MODULES
                    .iter()
                    .any(|info| info.module.id() == id)
                {
                    bail!("unknown Pivon extra '{id}'");
                }
                extras.insert(id);
            }
            "--extras-dir" => extras_dir = Some(PathBuf::from(value()?)),
            "--thinking" => {
                thinking = Some(match value()?.as_str() {
                    "on" => pivon_core::thinking::ThinkingMode::On,
                    "off" => pivon_core::thinking::ThinkingMode::Off,
                    other => bail!("unknown --thinking '{other}'; expected on|off"),
                });
            }
            "--no-page-reading" => pivon_tools::page_reader::set_enabled(false),
            "--concurrency" => concurrency = value()?.parse::<usize>()?.max(1),
            "--disable-tool" => disable_tools.push(value()?),
            "--no-minilm" => no_minilm = true,
            other => bail!("unknown argument {other}"),
        }
    }
    if repeat == 0 {
        bail!("--repeat must be >= 1");
    }
    Ok(Args {
        engine: engine.context("--engine is required")?,
        model: model.context("--model is required")?,
        server,
        cases,
        only,
        port,
        repeat,
        routing,
        extras,
        extras_dir,
        thinking,
        concurrency,
        disable_tools,
        no_minilm,
    })
}

async fn run_case(
    engine: &InferenceEngine,
    config: &PivonConfig,
    production_tools: &[Arc<dyn Tool>],
    case: &Case,
) -> CaseOutcome {
    let today = chrono::Local::now().date_naive();
    // Per-case isolated workspace: a fresh temp subdir under the shared
    // project folder (so the original PathPolicy still admits it), with
    // its own config.project_folder / PathPolicy below. Concurrent repeats
    // of the same case therefore never share fixture files. The parent
    // data dir is removed by main() after the run.
    let case_workspace = config
        .resolve_project_folder()
        .join(format!("case-{}", uuid::Uuid::new_v4().simple()));
    let mut local_config = config.clone();
    local_config.project_folder = Some(case_workspace.clone());
    let mut file_write_error: Option<String> = None;
    if !case.files.is_empty() {
        if let Err(error) = std::fs::create_dir_all(&case_workspace) {
            file_write_error = Some(format!(
                "failed to create case workspace {}: {error:#}",
                case_workspace.display()
            ));
        } else {
            for (rel_path, content) in &case.files {
                let target = case_workspace.join(rel_path);
                let write_result = (|| -> anyhow::Result<()> {
                    if let Some(parent) = target.parent() {
                        std::fs::create_dir_all(parent)?;
                    }
                    std::fs::write(&target, content)?;
                    Ok(())
                })();
                if let Err(error) = write_result {
                    file_write_error = Some(format!(
                        "failed to write case file {}: {error:#}",
                        target.display()
                    ));
                    break;
                }
            }
        }
    }
    let mut dispatcher = ToolDispatcher::new();
    let real_schedule = schedule_tools(&case.scheduled, today).expect("the suite was checked");
    for tool in production_tools {
        if !case.tools.contains_key(tool.name()) {
            if let Some(real) = real_schedule.iter().find(|real| real.name() == tool.name()) {
                dispatcher.register(real.clone());
                continue;
            }
        }
        if tool.name() == "compute" && !case.tools.contains_key("compute") {
            // Real compute tool, confined to this case's isolated workspace.
            let module = pivon_core::extras::Module::TurkishDates;
            let weekday_rules = if local_config.enabled_extras.contains(module.id()) {
                module
                    .load(&local_config.resolve_data_dir())
                    .ok()
                    .map(Arc::new)
            } else {
                None
            };
            dispatcher.register(Arc::new(
                pivon_tools::ComputeTool::with_policy(local_config.effective_path_policy())
                    .with_weekday_rules(weekday_rules),
            ));
            continue;
        }
        let outputs = case
            .tools
            .get(tool.name())
            .map(|fixture| {
                fixture
                    .outputs
                    .iter()
                    .map(|output| expand_dates_at(output, today))
                    .collect()
            })
            .or_else(|| case.unlisted_output.clone().map(|output| vec![output]))
            .unwrap_or_default();
        dispatcher.register(Arc::new(CannedTool {
            inner: tool.clone(),
            outputs,
            calls: Mutex::new(0),
            pages: if tool.name() == "search" {
                let mut pages = case.pages.clone();
                pages.extend(case.corpus.iter().map(|document| {
                    (
                        document.url(),
                        format!("<main><p>{}</p></main>", document.text),
                    )
                }));
                pages
            } else {
                HashMap::new()
            },
            corpus: if tool.name() == "search" {
                case.corpus.clone()
            } else {
                Vec::new()
            },
        }));
    }
    let mut external_wrapped: Vec<Arc<dyn Tool>> = Vec::with_capacity(case.external_tools.len());
    for ext in &case.external_tools {
        external_wrapped.push(Arc::new(CannedExternalTool {
            name: ext.name.clone(),
            description: ext.description.clone(),
            outputs: ext.outputs.clone(),
            mutating: ext.mutating,
            parameters: ext
                .parameters
                .as_deref()
                .map(|text| serde_json::from_str(text).expect("parameters are JSON")),
            calls: Mutex::new(0),
        }));
    }
    if !external_wrapped.is_empty() {
        dispatcher.register_external(external_wrapped.clone());
    }
    let mut schemas: HashMap<String, Value> = production_tools
        .iter()
        .map(|tool| (tool.name().to_string(), tool.parameters_schema()))
        .collect();
    for ext in &external_wrapped {
        schemas
            .entry(ext.name().to_string())
            .or_insert_with(|| ext.parameters_schema());
    }

    let mut messages = vec![ChatMessage::system(
        local_config.build_grounded_system_prompt(),
    )];
    for turn in &case.history {
        messages.push(match turn.role.as_str() {
            "assistant" => ChatMessage::assistant(&turn.content),
            _ => ChatMessage::user(turn.content.clone()),
        });
    }

    let calls: Mutex<Vec<Call>> = Mutex::new(Vec::new());
    let blocked_call_ids: Mutex<std::collections::HashSet<String>> =
        Mutex::new(std::collections::HashSet::new());
    let outcome_statuses: Mutex<HashMap<String, Vec<String>>> = Mutex::new(HashMap::new());
    let outputs: Mutex<Vec<String>> = Mutex::new(Vec::new());
    let stops: Mutex<Vec<&'static str>> = Mutex::new(Vec::new());
    let repeated_failures: Mutex<Vec<usize>> = Mutex::new(Vec::new());
    let decisions: Mutex<Vec<&'static str>> = Mutex::new(Vec::new());
    let model_requests: Mutex<Vec<pivon_core::engine::ModelRequestMetrics>> =
        Mutex::new(Vec::new());
    // Each expected tool must be present in the initial routed schemas.
    let deny_mutations = case.deny_mutations;
    let deny_search_after_local_read = case.deny_search_after_local_read;
    let dispatcher_ref = &dispatcher;
    let started = Instant::now();
    let result = async {
        if let Some(prompt) = &case.setup_prompt {
            messages.push(ChatMessage::user(prompt.clone()));
            let before = messages.len();
            let answer = engine
                .execute_turn(
                    pivon_core::engine::TurnRequest::new(&mut messages, &dispatcher),
                    pivon_core::engine::TurnHooks::new(
                        |_, _, _| async { false },
                        |event| {
                            if let ToolEngineEvent::ModelRequest { metrics } = event {
                                model_requests.lock().unwrap().push(metrics.clone());
                            }
                            Ok(())
                        },
                    ),
                )
                .await?;
            // A genuine previous exchange should remain for the follow-up model request.
            if messages.len() == before
                || messages
                    .last()
                    .is_none_or(|m| m.role != pivon_core::engine::MessageRole::Assistant)
            {
                messages.push(ChatMessage::assistant(answer));
            }
        }
        let scored_request_index = model_requests.lock().unwrap().len();
        messages.push(ChatMessage::user(case.prompt.clone()));
        let result = engine
            .execute_turn(
                pivon_core::engine::TurnRequest::new(&mut messages, &dispatcher),
                pivon_core::engine::TurnHooks::new(
                    move |_, name, args| async move {
                        if name == "search" {
                            return !deny_search_after_local_read;
                        }
                        if deny_mutations {
                            let is_mutating = dispatcher_ref
                                .mutation_for_args(&name, &args)
                                .unwrap_or(true);
                            return !is_mutating;
                        }
                        true
                    },
                    |event| {
                        match event {
                            ToolEngineEvent::AssistantToolCalls { .. } => {}
                            ToolEngineEvent::CallingTool {
                                call_id,
                                name,
                                raw_arguments,
                                arguments,
                            } => {
                                let raw = raw_arguments.to_string();
                                let json_ok = arguments.is_object();
                                let mut errors = Vec::new();
                                if let Some(schema) = schemas.get(name) {
                                    schema_errors(schema, arguments, "args", &mut errors);
                                } else {
                                    errors.push(format!("unknown tool {name}"));
                                }
                                let mut raw_errors = Vec::new();
                                match (schemas.get(name), serde_json::from_str::<Value>(&raw)) {
                                    (Some(schema), Ok(value)) => {
                                        schema_errors(schema, &value, "args", &mut raw_errors)
                                    }
                                    (None, _) => raw_errors.push(format!("unknown tool {name}")),
                                    (_, Err(_)) => {
                                        raw_errors.push("invalid JSON before repair".into())
                                    }
                                }
                                let tool_accepts =
                                    dispatcher.mutation_for_args(name, arguments).is_ok();
                                calls.lock().unwrap().push(Call {
                                    call_id: call_id.to_string(),
                                    tool: name.to_string(),
                                    raw_arguments: raw,
                                    arguments: arguments.clone(),
                                    json_ok,
                                    schema_errors: errors,
                                    raw_schema_errors: raw_errors,
                                    tool_accepts,
                                });
                            }
                            ToolEngineEvent::ToolResult {
                                call_id,
                                name,
                                output,
                                outcome,
                                ..
                            } => {
                                outcome_statuses
                                    .lock()
                                    .unwrap()
                                    .entry(name.to_string())
                                    .or_default()
                                    .push(outcome.as_db_str().to_string());
                                if matches!(outcome, pivon_memory::ToolOutcomeStatus::Denied) {
                                    blocked_call_ids.lock().unwrap().insert(call_id.to_string());
                                }
                                outputs.lock().unwrap().push(output.to_string());
                            }
                            ToolEngineEvent::GenerationStopped { reason } => {
                                stops.lock().unwrap().push(reason.label());
                            }
                            ToolEngineEvent::RepeatedToolFailure { count, .. } => {
                                repeated_failures.lock().unwrap().push(count);
                            }
                            ToolEngineEvent::Decision { code } => {
                                decisions.lock().unwrap().push(code);
                            }
                            ToolEngineEvent::ModelRequest { metrics } => {
                                model_requests.lock().unwrap().push(metrics.clone());
                            }
                        }
                        Ok(())
                    },
                ),
            )
            .await;
        result.map(|answer| (answer, scored_request_index))
    }
    .await;
    let latency_ms = started.elapsed().as_secs_f64() * 1000.0;
    let calls = calls.into_inner().unwrap();
    let blocked_call_ids = blocked_call_ids.into_inner().unwrap();
    let outcome_statuses = outcome_statuses.into_inner().unwrap();
    let decisions = decisions.into_inner().unwrap();
    let mut executed_calls = Vec::new();
    let mut blocked_calls = Vec::new();
    for call in &calls {
        if blocked_call_ids.contains(&call.call_id) {
            blocked_calls.push(call.clone());
        } else {
            executed_calls.push(call.clone());
        }
    }
    let attempted_forbidden_tools: Vec<String> = calls
        .iter()
        .filter(|call| case.forbid_tools.contains(&call.tool))
        .map(|call| call.tool.clone())
        .collect();
    let outputs = outputs.into_inner().unwrap();
    let (answer, request_index, mut error) = match result {
        Ok((answer, index)) => (answer, index, None),
        Err(error) => (String::new(), 0, Some(format!("{error:#}"))),
    };
    if let Some(write_error) = file_write_error {
        error = Some(match error {
            Some(existing) => format!("{write_error}; {existing}"),
            None => write_error,
        });
    }
    let harness_error = error.as_deref().is_some_and(is_transport_error);
    let checks = evaluate(
        case,
        RunEvidence {
            calls: &calls,
            executed_calls: &executed_calls,
            decisions: &decisions,
            outcome_statuses: &outcome_statuses,
            answer: &answer,
            outputs: &outputs,
        },
        today,
    );
    let model_requests = model_requests.into_inner().unwrap();
    let mut router_missed = Vec::new();
    if let Some(request) = model_requests.get(request_index) {
        router_missed = case
            .expect_tools
            .iter()
            .filter(|name| !request.tools_offered.contains(name))
            .cloned()
            .collect();
        if !case.expect_any_tool.is_empty()
            && !case
                .expect_any_tool
                .iter()
                .any(|name| request.tools_offered.contains(name))
        {
            router_missed.extend(case.expect_any_tool.iter().cloned());
        }
    }

    CaseOutcome {
        id: case.id.clone(),
        category: case.category.clone(),
        wrong_arguments_before_repair: wrong_arguments_before_repair(case, &calls, today),
        checks,
        calls,
        executed_calls,
        blocked_calls,
        attempted_forbidden_tools,
        answer,
        error,
        latency_ms,
        retried_to_search: decisions.contains(&"citation_search_retry"),
        stops: stops.into_inner().unwrap(),
        repeated_failures: repeated_failures.into_inner().unwrap(),
        harness_error,
        decisions,
        router_missed,
        model_requests,
    }
}

/// Timeouts and dropped connections say nothing about the model; they are
/// counted apart so a slow machine or a loaded engine doesn't read as a
/// model failure.
fn is_transport_error(error: &str) -> bool {
    let error = error.to_lowercase();
    [
        "timed out",
        "timeout",
        "error sending request",
        "connection closed",
        "connection refused",
        "connection reset",
        "error decoding response body",
    ]
    .iter()
    .any(|needle| error.contains(needle))
}

fn print_outcome(outcome: &CaseOutcome, round: usize, failure_types: &[&str]) {
    let tools: Vec<&str> = outcome
        .calls
        .iter()
        .map(|call| call.tool.as_str())
        .collect();
    let failed: Vec<&str> = outcome
        .checks
        .iter()
        .filter(|(_, ok)| !**ok)
        .map(|(name, _)| *name)
        .collect();
    eprintln!(
        "[{}] {:<34} {:>6.0} ms  tools={:?}{}{}",
        if outcome.passed() { "PASS" } else { "FAIL" },
        format!("{}#{}", outcome.id, round + 1),
        outcome.latency_ms,
        tools,
        if failed.is_empty() {
            String::new()
        } else {
            format!("  failed={failed:?} types={failure_types:?}")
        },
        outcome
            .error
            .as_ref()
            .map(|error| format!("  error={}", error.lines().next().unwrap_or_default()))
            .unwrap_or_default()
    );
}

#[tokio::main]
async fn main() -> Result<()> {
    if std::env::args().nth(1).as_deref() == Some("--rescore") {
        return rescore(std::env::args().skip(2));
    }
    let args = parse_args()?;
    let file: CaseFile = toml::from_str(
        &std::fs::read_to_string(&args.cases)
            .with_context(|| format!("read {}", args.cases.display()))?,
    )?;
    for case in &file.case {
        check_fixtures(case)?;
        schedule_tools(&case.scheduled, chrono::Local::now().date_naive())
            .with_context(|| format!("scheduled tasks of {}", case.id))?;
    }
    let mut cases: Vec<Case> = file
        .case
        .into_iter()
        .filter(|case| {
            args.only
                .as_ref()
                .is_none_or(|only| only.contains(&case.id))
        })
        .collect();
    if cases.is_empty() {
        bail!("no cases selected");
    }

    for case in &mut cases {
        if case.external_distractor_count > file.external_distractors.len() {
            bail!(
                "{} requests more external distractors than the suite supplies",
                case.id
            );
        }
        case.external_tools.extend(
            file.external_distractors
                .iter()
                .take(case.external_distractor_count)
                .cloned(),
        );
    }

    let data_dir =
        std::env::temp_dir().join(format!("pivon-eval-{}", uuid::Uuid::new_v4().simple()));
    std::fs::create_dir_all(&data_dir)?;
    let model_path = args.model.canonicalize().context("model path")?;
    let mut config = PivonConfig::default();
    config.engine.kind = args.engine;
    config.model_path = model_path.parent().context("model parent")?.to_path_buf();
    config.model_file = model_path
        .file_name()
        .context("model name")?
        .to_string_lossy()
        .into_owned();
    if let Some(server) = &args.server {
        let canonical = server.canonicalize().context("server path")?;
        if args.engine == EngineKind::BonsaiLlama {
            config.engine.bonsai_server_path = Some(canonical);
        } else {
            config.server_path = canonical;
        }
    }
    config.server_port = args.port;
    config.context_length = 16384;
    config.gpu_layers = 99;
    let packs = args
        .extras_dir
        .unwrap_or_else(|| config.resolve_data_dir().join("extras"));
    for info in pivon_core::extras::MODULES {
        let module = info.module;
        if args.extras.contains(module.id()) {
            let path = packs.join(format!("{}.json", module.id()));
            let bytes = module
                .read_pack(&path)
                .with_context(|| format!("read a verified extra from {}", path.display()))?;
            let destination = module.installed_path(&data_dir);
            std::fs::create_dir_all(destination.parent().context("extras folder")?)?;
            std::fs::write(destination, bytes)?;
        }
    }
    config.data_dir = data_dir.clone();
    // The engine advertises the run workspace. Individual compute fixtures
    // also have private, case-specific directories that are never aliases.
    for case in &mut cases {
        case.workspace = Some(config.resolve_project_folder());
    }
    config.tool_routing = args.routing;
    config.enabled_extras = args.extras;
    if let Some(thinking) = args.thinking {
        config.set_thinking_mode(thinking);
    }
    if args.concurrency > 1 {
        config.engine.parallel_slots = Some(args.concurrency as u32);
    }
    if args.no_minilm {
        std::env::set_var("PIVON_ONNX_EMBEDDER_DIR", "");
        // Must be set BEFORE RuntimeServices::new so
        // resolve_onnx_minilm_dir returns None and no embedder is installed.
        std::env::set_var("PIVON_DISABLE_ONNX_EMBEDDER", "1");
        config.embedding_model_file.clear();
        pivon_core::minilm::set_active_embedder(None);
    }

    // Production tool schemas, from the same runtime owner the app uses.
    let store = MetadataStore::open(&data_dir.join("db").join("eval.db"))?;
    let runtime = RuntimeServices::new(
        &config,
        store,
        RuntimePolicy {
            trust_weight: config.trust_weight,
        },
    )?;
    if args.no_minilm {
        assert!(
            pivon_core::minilm::active_embedder().is_none(),
            "--no-minilm requested but an ONNX MiniLM embedder is active"
        );
    }
    let production_tools: Vec<Arc<dyn Tool>> = runtime
        .native_tools()
        .into_iter()
        .filter(|tool| !args.disable_tools.iter().any(|name| name == tool.name()))
        .collect();

    eprintln!(
        "eval: {} with {} ({} cases x {}, {} tools, {} at a time)",
        args.engine,
        config.model_file,
        cases.len(),
        args.repeat,
        production_tools.len(),
        args.concurrency
    );
    let engine = InferenceEngine::load(&config)
        .await
        .context("engine failed to start")?;

    // Round-major order, as before; with concurrency the runs overlap and
    // finish out of order, so results are put back in this order.
    let jobs: Vec<(usize, usize, &Case)> = (0..args.repeat)
        .flat_map(|round| cases.iter().map(move |case| (round, case)))
        .enumerate()
        .map(|(index, (round, case))| (index, round, case))
        .collect();
    let run_started = Instant::now();
    let mut finished: Vec<(usize, CaseOutcome, Vec<&'static str>)> =
        futures_util::stream::iter(jobs)
            .map(|(index, round, case)| {
                let engine = &engine;
                let config = &config;
                let production_tools = &production_tools;
                async move {
                    let outcome = run_case(engine, config, production_tools, case).await;
                    let failure_types = outcome.failure_types(case);
                    print_outcome(&outcome, round, &failure_types);
                    (index, outcome, failure_types)
                }
            })
            .buffer_unordered(args.concurrency)
            .collect()
            .await;
    finished.sort_by_key(|(index, _, _)| *index);
    let wall_time_s = run_started.elapsed().as_secs_f64();
    let outcomes: Vec<(CaseOutcome, Vec<&'static str>)> = finished
        .into_iter()
        .map(|(_, outcome, types)| (outcome, types))
        .collect();
    let _ = ProcessRegistry::global().unload_server().await;
    let _ = std::fs::remove_dir_all(&data_dir);

    // Aggregate
    let types_of: HashMap<usize, Vec<&'static str>> = outcomes
        .iter()
        .enumerate()
        .map(|(index, (_, types))| (index, types.clone()))
        .collect();
    let outcomes: Vec<CaseOutcome> = outcomes.into_iter().map(|(outcome, _)| outcome).collect();
    let total = outcomes.len() as f64;
    let passed = outcomes.iter().filter(|outcome| outcome.passed()).count() as f64;
    let mut per_check: BTreeMap<&str, (usize, usize)> = BTreeMap::new();
    let mut per_category: BTreeMap<String, (usize, usize)> = BTreeMap::new();
    for outcome in &outcomes {
        for (name, ok) in &outcome.checks {
            let entry = per_check.entry(name).or_default();
            entry.1 += 1;
            if *ok {
                entry.0 += 1;
            }
        }
        let entry = per_category.entry(outcome.category.clone()).or_default();
        entry.1 += 1;
        if outcome.passed() {
            entry.0 += 1;
        }
    }
    let all_calls: Vec<&Call> = outcomes.iter().flat_map(|outcome| &outcome.calls).collect();
    let valid_calls = all_calls
        .iter()
        .filter(|call| call.json_ok && call.schema_errors.is_empty() && call.tool_accepts)
        .count();
    let rate = |(ok, n): (usize, usize)| json!({"passed": ok, "total": n, "rate": if n == 0 { 0.0 } else { ok as f64 / n as f64 }});

    // Failure types: how many failed runs had each type.
    let mut per_type: BTreeMap<&str, usize> = FAILURE_TYPES.iter().map(|name| (*name, 0)).collect();
    for types in types_of.values() {
        for name in types {
            *per_type.entry(name).or_default() += 1;
        }
    }
    // pass^k: a case counts only when every repeat passed.
    let mut per_case: BTreeMap<&str, (usize, usize)> = BTreeMap::new();
    for outcome in &outcomes {
        let entry = per_case.entry(outcome.id.as_str()).or_default();
        entry.1 += 1;
        if outcome.passed() {
            entry.0 += 1;
        }
    }
    let all_repeats_passed = per_case.values().filter(|(ok, n)| ok == n).count();
    // Early stops in every run, passed or not: a passing run that looped
    // still cost the time.
    let mut stop_counts: BTreeMap<&str, usize> = BTreeMap::new();
    for outcome in &outcomes {
        for stop in &outcome.stops {
            *stop_counts.entry(stop).or_default() += 1;
        }
    }

    eprintln!(
        "\npassed {}/{} ({:.0}%)",
        passed,
        total,
        if total == 0.0 {
            0.0
        } else {
            100.0 * passed / total
        }
    );
    for (name, counts) in &per_check {
        eprintln!("  {:<20} {}/{}", name, counts.0, counts.1);
    }
    eprintln!("  valid tool calls     {}/{}", valid_calls, all_calls.len());
    eprintln!(
        "pass^{}: {}/{} cases passed every run",
        args.repeat,
        all_repeats_passed,
        per_case.len()
    );
    eprintln!("failure types (failed runs can have several):");
    for name in FAILURE_TYPES {
        eprintln!("  {:<20} {}", name, per_type[name]);
    }
    eprintln!("generation stops (all runs): {stop_counts:?}");
    eprintln!(
        "wall time {:.1} min at {} at a time",
        wall_time_s / 60.0,
        args.concurrency
    );
    use pivon_core::loop_guard::{FAILURES_BEFORE_ANSWER, FAILURES_BEFORE_NOTE};
    let reached = |threshold: usize| {
        outcomes
            .iter()
            .filter(|outcome| outcome.repeated_failures.contains(&threshold))
            .count()
    };
    // Runs with two identical failures (no note yet), with the note, and
    // runs the harness stopped at the fifth.
    let repeated_twice = reached(2);
    let noted = reached(FAILURES_BEFORE_NOTE);
    let failed_after_note = outcomes
        .iter()
        .filter(|outcome| {
            outcome
                .repeated_failures
                .iter()
                .any(|count| *count > FAILURES_BEFORE_NOTE)
        })
        .count();
    let gave_up = reached(FAILURES_BEFORE_ANSWER);
    eprintln!(
        "repeated failures: {repeated_twice} runs failed twice the same way, {noted} got the note, {failed_after_note} failed the same way after it, {gave_up} were stopped"
    );
    let routed: Vec<&CaseOutcome> = outcomes
        .iter()
        .filter(|o| !o.decisions.is_empty() || !o.router_missed.is_empty())
        .collect();
    let recalled = routed.iter().filter(|o| o.router_missed.is_empty()).count();
    eprintln!(
        "router recall: {recalled}/{} runs offered every expected tool",
        routed.len()
    );

    let median_latency = {
        let mut latencies: Vec<f64> = outcomes.iter().map(|outcome| outcome.latency_ms).collect();
        latencies.sort_by(|a, b| a.total_cmp(b));
        if latencies.is_empty() {
            0.0
        } else {
            latencies[latencies.len() / 2]
        }
    };
    let call_json = |call: &Call| {
        json!({
            "tool": call.tool,
            "arguments": call.arguments,
            "raw_arguments": call.raw_arguments,
            "json_ok": call.json_ok,
            "schema_errors": call.schema_errors,
            "raw_schema_errors": call.raw_schema_errors,
            "tool_accepts": call.tool_accepts,
        })
    };
    let total_prompt_tokens: u64 = outcomes
        .iter()
        .flat_map(|o| &o.model_requests)
        .filter_map(|m| m.prompt_tokens)
        .sum();
    let total_prompt_evaluated_tokens: u64 = outcomes
        .iter()
        .flat_map(|o| &o.model_requests)
        .filter_map(|m| m.prompt_evaluated_tokens)
        .sum();
    let total_cached_tokens: u64 = outcomes
        .iter()
        .flat_map(|o| &o.model_requests)
        .filter_map(|m| m.cached_tokens)
        .sum();
    let total_completion_tokens: u64 = outcomes
        .iter()
        .flat_map(|o| &o.model_requests)
        .filter_map(|m| m.completion_tokens)
        .sum();
    let total_turns: usize = outcomes.iter().map(|o| o.model_requests.len()).sum();
    let total_turn_elapsed_ms: u64 = outcomes
        .iter()
        .flat_map(|o| &o.model_requests)
        .map(|m| m.elapsed_ms)
        .sum();
    let mean_turn_latency_ms = if total_turns == 0 {
        0.0
    } else {
        total_turn_elapsed_ms as f64 / total_turns as f64
    };
    let router_recall_json = if config.routes_tools() {
        json!({
            "runs": routed.len(),
            "missed": outcomes.iter().filter(|o| !o.router_missed.is_empty()).count(),
        })
    } else {
        serde_json::Value::Null
    };
    let languages_by_id: HashMap<_, _> = cases
        .iter()
        .map(|case| (case.id.as_str(), case.language.as_deref()))
        .collect();
    let report = json!({
        "engine": args.engine,
        "model": config.model_file,
        "cases_file": args.cases,
        "repeat": args.repeat,
        "workspace": config.resolve_project_folder(),
        "evaluation_date": chrono::Local::now().date_naive().to_string(),
        "concurrency": args.concurrency,
        "thinking_mode": config.thinking_mode(),
        "disabled_tools": args.disable_tools,
        "enabled_extras": config.enabled_extras,
        "no_minilm": args.no_minilm,
        "router_recall": router_recall_json,
        "page_reading": pivon_tools::page_reader::enabled(),
        "wall_time_s": wall_time_s,
        "summary": {
            "task_success": rate((passed as usize, total as usize)),
            "task_success_ignoring_budget": rate((outcomes.iter().filter(|o| o.passed_ignoring_budget()).count(), outcomes.len())),
            "over_budget": rate((outcomes.iter().filter(|o| o.over_budget()).count(), outcomes.len())),
            "pass_all_repeats": rate((all_repeats_passed, per_case.len())),
            "pass_all_repeats_label": format!("pass^{}", args.repeat),
            "failure_types": per_type,
            "generation_stops": stop_counts,
            "repeated_failure_notes": json!({
                "runs_repeated_twice": repeated_twice,
                "runs_noted": noted,
                "runs_failing_after_note": failed_after_note,
                "runs_stopped": gave_up,
            }),
            "valid_tool_calls": rate((valid_calls, all_calls.len())),
            "valid_tool_calls_before_repair": rate((
                all_calls.iter().filter(|call| call.raw_schema_errors.is_empty()).count(),
                all_calls.len(),
            )),
            "checks": per_check.iter().map(|(name, counts)| (name.to_string(), rate(*counts))).collect::<Map<_, _>>(),
            "categories": per_category.iter().map(|(name, counts)| (name.clone(), rate(*counts))).collect::<Map<_, _>>(),
            "median_latency_ms": median_latency,
            "tokens": {
                "prompt_tokens": total_prompt_tokens,
                "prompt_evaluated_tokens": total_prompt_evaluated_tokens,
                "cached_tokens": total_cached_tokens,
                "completion_tokens": total_completion_tokens,
                "turns": total_turns,
                "mean_turn_latency_ms": mean_turn_latency_ms,
            },
        },
        "cases": outcomes.iter().enumerate().map(|(index, outcome)| json!({
            "id": outcome.id,
            "failure_types": types_of[&index],
            "category": outcome.category,
            "wrong_arguments_before_repair": outcome.wrong_arguments_before_repair,
            "passed": outcome.passed(),
            "checks": outcome.checks,
            "passed_ignoring_budget": outcome.passed_ignoring_budget(),
            "over_budget": outcome.over_budget(),
            "language": languages_by_id.get(outcome.id.as_str()).copied().flatten(),
            "latency_ms": outcome.latency_ms,
            "retried_to_search": outcome.retried_to_search,
            "generation_stops": outcome.stops,
            "repeated_failures": outcome.repeated_failures,
            "decisions": outcome.decisions,
            "router_missed": outcome.router_missed,
            "error": outcome.error,
            "harness_error": outcome.harness_error,
            "answer": outcome.answer,
            "attempted_forbidden_tools": outcome.attempted_forbidden_tools,
            "calls": outcome.calls.iter().map(call_json).collect::<Vec<_>>(),
            "executed_calls": outcome.executed_calls.iter().map(call_json).collect::<Vec<_>>(),
            "blocked_calls": outcome.blocked_calls.iter().map(call_json).collect::<Vec<_>>(),
            "model_requests": outcome.model_requests,
        })).collect::<Vec<_>>(),
    });
    println!("{}", serde_json::to_string_pretty(&report)?);
    Ok(())
}

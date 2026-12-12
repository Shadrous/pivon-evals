"""Scoring for the production driver. Separate from transport.

Three independent channels are reported per attempt; they are never
collapsed into one pass/fail:

* execution_failure -- the attempt did not complete normally through the
  production JSONL transport (timeout, protocol error, terminal error,
  launch failure, cancellation).
* strict_format -- structural constraints declared by the case that are
  observable through the JSONL contract: expected/forbidden tool order
  and count, expect_no_tools, max_calls, an exact answer (answer_exact,
  currently unused by suites/*.toml), and citations.
* semantic_correctness -- content constraints on the answer text:
  answer_all, answer_any, answer_all_groups, answer_none, matched
  case-insensitively with {date+N} / {next:weekday} placeholders expanded,
  exactly as suites/cases.toml documents its fields.

A channel is None (unscored) when the case declares no observable
constraint for it, or when execution failed. Unscored is never reported
as a pass. Tool arguments are not observable through the production
JSONL contract (it emits tool names and success only), so expect_args /
expect_args_any cases record a scoring note instead of a fabricated
verdict; language checks are likewise unscored notes.
"""

import datetime
import re

SCORER_REVISION = "e2-scorer-1"

_PLACEHOLDER = re.compile(r"\{(?:date\+(\d+)|next:([a-z]+))\}")
_WEEKDAYS = {
    "monday": 0,
    "tuesday": 1,
    "wednesday": 2,
    "thursday": 3,
    "friday": 4,
    "saturday": 5,
    "sunday": 6,
}
_CITATION = re.compile(r"\[\d+\]|https?://")


def _expand(text, today):
    def replace(match):
        if match.group(1) is not None:
            return (today + datetime.timedelta(days=int(match.group(1)))).isoformat()
        weekday = _WEEKDAYS.get(match.group(2).lower())
        if weekday is None:
            return match.group(0)
        delta = (weekday - today.weekday()) % 7 or 7
        return (today + datetime.timedelta(days=delta)).isoformat()

    return _PLACEHOLDER.sub(replace, text)


def _contains(answer_casefold, needle, today):
    return _expand(str(needle), today).casefold() in answer_casefold


def _is_subsequence(expected, actual):
    iterator = iter(actual)
    return all(any(item == wanted for item in iterator) for wanted in expected)


def score(case, outcome, today=None):
    today = today or datetime.date.today()
    status = outcome.get("status")
    answer = outcome.get("answer")
    tools = list(outcome.get("tools_started") or [])
    denied = list(outcome.get("denied") or [])
    notes = []
    if status != "completed" or not isinstance(answer, str):
        return (
            {
                "execution_failure": True,
                "strict_format": None,
                "semantic_correctness": None,
            },
            ["execution_failed:" + str(status)],
        )

    answer_cf = answer.casefold()

    semantic_checks = []
    if case.get("answer_all"):
        for needle in case["answer_all"]:
            semantic_checks.append(_contains(answer_cf, needle, today))
    if case.get("answer_any"):
        values = list(case["answer_any"])
        if values:
            semantic_checks.append(
                any(_contains(answer_cf, needle, today) for needle in values)
            )
    if case.get("answer_all_groups"):
        for group in case["answer_all_groups"]:
            semantic_checks.append(
                any(_contains(answer_cf, needle, today) for needle in group)
            )
    if case.get("answer_none"):
        for needle in case["answer_none"]:
            semantic_checks.append(not _contains(answer_cf, needle, today))
    semantic = all(semantic_checks) if semantic_checks else None

    strict_checks = []
    if case.get("answer_exact") is not None:
        expected = case["answer_exact"]
        values = [expected] if isinstance(expected, str) else list(expected)
        wanted = [_expand(str(v), today) for v in values]
        strict_checks.append(answer.strip() in wanted)
    if case.get("expect_tools"):
        strict_checks.append(_is_subsequence(list(case["expect_tools"]), tools))
    if case.get("expect_any_tool"):
        strict_checks.append(any(tool in tools for tool in case["expect_any_tool"]))
    if case.get("forbid_tools"):
        strict_checks.append(all(tool not in tools for tool in case["forbid_tools"]))
    if case.get("expect_no_tools") is True:
        strict_checks.append(len(tools) == 0)
    max_calls = case.get("max_calls")
    if isinstance(max_calls, int) and not isinstance(max_calls, bool):
        strict_checks.append(len(tools) <= max_calls)
    if case.get("require_citation"):
        strict_checks.append(bool(_CITATION.search(answer)))
    if case.get("expect_args") is not None or case.get("expect_args_any") is not None:
        notes.append("tool_arguments_not_observable_via_jsonl")
    if case.get("language"):
        notes.append("language_check_unscored")
    if set(denied) & set(case.get("expect_tools") or []):
        notes.append("expected_tool_denied_by_jsonl_approval_policy")
    strict = all(strict_checks) if strict_checks else None

    return (
        {
            "execution_failure": False,
            "strict_format": strict,
            "semantic_correctness": semantic,
        },
        notes,
    )

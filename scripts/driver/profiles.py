"""Isolated profile rendering for the production CLI driver.

A caller-supplied arm profile is a complete pivon-cli config (TOML). The
driver never rewrites semantics other than the two isolation keys:
'data_dir' and 'project_folder' are pointed at the per-attempt
directories. All other template text is preserved verbatim. Rewriting is
textual because the standard library has no TOML writer; a replacement
line must be a single-line scalar assignment, which holds for these two
keys in any sane pivon profile. After rendering, the result is re-parsed
and the isolation keys are checked, so a template shape the textual
rewrite cannot handle fails loudly before any process is launched
instead of silently sharing state.
"""

import datetime
import json
import re
import tomllib
from pathlib import Path

ISOLATION_KEYS = ("data_dir", "project_folder")
_KEY_LINE = re.compile(r"^(\s*)(data_dir|project_folder)\s*=")
_TABLE_LINE = re.compile(r"^\s*\[")


def load_profile(path):
    text = Path(path).read_text(encoding="utf-8")
    data = tomllib.loads(text)
    return text, data


def render_profile(template_text, *, data_dir, project_folder):
    """Return template text with isolation keys aimed at this attempt."""
    tomllib.loads(template_text)
    values = {
        "data_dir": str(Path(data_dir).resolve()),
        "project_folder": str(Path(project_folder).resolve()),
    }
    out = []
    replaced = set()
    for line in template_text.splitlines():
        match = _KEY_LINE.match(line)
        if match and match.group(2) not in replaced:
            key = match.group(2)
            replaced.add(key)
            out.append(key + " = " + json.dumps(values[key], ensure_ascii=False))
        else:
            out.append(line)
    missing = [key for key in ISOLATION_KEYS if key not in replaced]
    if missing:
        insert_at = next(
            (i for i, line in enumerate(out) if _TABLE_LINE.match(line)),
            len(out),
        )
        block = [
            key + " = " + json.dumps(values[key], ensure_ascii=False)
            for key in missing
        ]
        out[insert_at:insert_at] = block
    rendered = "\n".join(out).rstrip() + "\n"
    parsed = tomllib.loads(rendered)
    for key, value in values.items():
        if parsed.get(key) != value:
            raise ValueError(
                "could not isolate profile key %r by textual rewrite; "
                "supply it as a single-line top-level scalar" % key
            )
    return rendered


def _get(data, *keys):
    current = data
    for key in keys:
        if not isinstance(current, dict) or key not in current:
            return None
        current = current[key]
    return current


def _jsonable(value):
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    if isinstance(value, (datetime.datetime, datetime.date, datetime.time)):
        return value.isoformat()
    return value


def profile_summary(data):
    """Extract the record-relevant config facts; unknown stays None."""
    engine = _get(data, "engine", "kind")
    if engine is None and isinstance(data.get("engine"), str):
        engine = data.get("engine")
    if engine is None:
        engine = data.get("engine_kind")
    model_file = data.get("model_file") or _get(data, "engine", "model_file")
    model_path = data.get("model_path") or _get(data, "engine", "model_path")
    summary = {
        "engine": engine,
        "model_file": model_file,
        "model_path": model_path,
        "server_host": data.get("server_host"),
        "server_port": data.get("server_port"),
        "server_path": data.get("server_path") or _get(data, "engine", "server_path"),
        "disable_thinking": data.get("disable_thinking"),
        "thinking_budgets": _jsonable(data.get("thinking_budgets")),
        "sampling": _jsonable(data.get("sampling")),
        "context_length": data.get("context_length"),
        "max_tokens": data.get("max_tokens"),
        "confine_tools": data.get("confine_tools"),
        "internet_enabled": data.get("internet_enabled"),
    }
    return {key: _jsonable(value) for key, value in summary.items()}

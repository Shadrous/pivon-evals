#!/usr/bin/env python3
"""One production eval driver: built pivon-cli over --jsonl.

Usage (see README.md in this directory for the full contract):

    python3 scripts/driver/driver.py \
        --cli /path/to/built/pivon-cli \
        --suite suites/regression.toml \
        --arm A=/path/to/profile-a.toml \
        --arm B=/path/to/profile-b.toml \
        --out-dir runs/<unique-name>

Each (case, arm) pair gets exactly one attempt through the built
production binary with an isolated per-attempt profile, HOME, workspace
and data directory. There are no hidden retries: timeouts, terminal
errors and protocol errors are recorded as attempts and never re-run.
An operator-interrupted attempt is recorded as cancelled and is the
only outcome a later --resume will retry, because it never reached a
terminal outcome. Completed pairs are never re-run.

The run directory is unique per run; an existing --out-dir is rejected
unless --resume is given and the manifest key (suite SHA-256, per-arm
profile SHA-256, binary SHA-256) matches the supplied inputs.
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import uuid
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import profiles
import scoring
import suites
import transport

RECORD_VERSION = 1
CHANNELS = ("execution_failure", "strict_format", "semantic_correctness")
FINISHED_STATUSES = {
    "completed",
    "error_terminal",
    "timeout",
    "protocol_error",
    "launch_error",
    "internal_error",
}
_ARM_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")
_UNSAFE_PATH_CHARS = re.compile(r"[^A-Za-z0-9_.-]")


class _UserError(Exception):
    pass


def _now():
    return transport.utc_now_iso()


def _manifest_key(suite_sha256, cli_sha256, arm_profile_sha256, models):
    canonical = json.dumps(
        {
            "suite_sha256": suite_sha256,
            "cli_sha256": cli_sha256,
            "arms": dict(sorted(arm_profile_sha256.items())),
            "models": models,
        },
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _git_commit(explicit):
    if explicit:
        return explicit
    env_value = os.environ.get("PIVON_EVAL_COMMIT")
    if env_value:
        return env_value
    root = Path(__file__).resolve().parents[2]
    try:
        out = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            timeout=15,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if out.returncode == 0 and out.stdout.strip():
        return out.stdout.strip()
    return None


def _load_records(attempts_path, truncate_partial=True):
    if not Path(attempts_path).exists():
        return []
    raw_lines = Path(attempts_path).read_bytes().splitlines(keepends=True)
    records = []
    offset = 0
    for index, raw_line in enumerate(raw_lines):
        start = offset
        offset += len(raw_line)
        if not raw_line.strip():
            continue
        try:
            record = json.loads(raw_line.decode("utf-8"))
            if not isinstance(record, dict):
                raise ValueError("record is not an object")
        except (UnicodeDecodeError, ValueError):
            if index == len(raw_lines) - 1:
                if truncate_partial:
                    with open(attempts_path, "r+b") as handle:
                        handle.truncate(start)
                break
            raise _UserError(
                "corrupt attempts ledger at line %d in %s" % (index + 1, attempts_path)
            )
        records.append(record)
    return records


def _counted_map(records):
    counted = {}
    for record in records:
        case_id = record.get("case_id")
        arm = record.get("arm")
        if isinstance(case_id, str) and isinstance(arm, str):
            counted[(case_id, arm)] = record
    return counted


def _finished_pairs(records):
    finished = set()
    for record in records:
        if record.get("status") in FINISHED_STATUSES:
            case_id = record.get("case_id")
            arm = record.get("arm")
            if isinstance(case_id, str) and isinstance(arm, str):
                finished.add((case_id, arm))
    return finished


def _pair_counts(records):
    counts = {}
    for record in records:
        case_id = record.get("case_id")
        arm = record.get("arm")
        if isinstance(case_id, str) and isinstance(arm, str):
            key = (case_id, arm)
            counts[key] = counts.get(key, 0) + 1
    return counts


def build_summary(manifest, records):
    planned = list(manifest.get("planned_case_ids") or [])
    arms = list((manifest.get("arms") or {}).keys())
    counted = _counted_map(records)
    per_arm = {}
    for arm in arms:
        missing = []
        tally = {
            channel: {"true": 0, "false": 0, "unscored": 0} for channel in CHANNELS
        }
        for case_id in planned:
            record = counted.get((case_id, arm))
            if record is None:
                missing.append(case_id)
                continue
            scores = record.get("scores") or {}
            for channel in CHANNELS:
                value = scores.get(channel)
                if value is True:
                    tally[channel]["true"] += 1
                elif value is False:
                    tally[channel]["false"] += 1
                else:
                    tally[channel]["unscored"] += 1
        channels = {}
        for channel in CHANNELS:
            entry = dict(tally[channel])
            entry["scored"] = entry["true"] + entry["false"]
            entry["planned"] = len(planned)
            channels[channel] = entry
        per_arm[arm] = {
            "planned": len(planned),
            "recorded": len(planned) - len(missing),
            "missing_case_ids": missing,
            "channels": channels,
        }
    comparisons = []
    for index, arm_a in enumerate(arms):
        for arm_b in arms[index + 1:]:
            aligned = [
                case_id
                for case_id in planned
                if (case_id, arm_a) in counted and (case_id, arm_b) in counted
            ]
            channels = {}
            for channel in CHANNELS:
                counts = {
                    "both_true": 0,
                    "both_false": 0,
                    "first_only_true": 0,
                    "second_only_true": 0,
                    "either_unscored": 0,
                    "aligned": len(aligned),
                }
                for case_id in aligned:
                    value_a = (counted[(case_id, arm_a)].get("scores") or {}).get(channel)
                    value_b = (counted[(case_id, arm_b)].get("scores") or {}).get(channel)
                    if value_a is None or value_b is None:
                        counts["either_unscored"] += 1
                    elif value_a and value_b:
                        counts["both_true"] += 1
                    elif not value_a and not value_b:
                        counts["both_false"] += 1
                    elif value_a:
                        counts["first_only_true"] += 1
                    else:
                        counts["second_only_true"] += 1
                channels[channel] = counts
            comparisons.append(
                {
                    "arm_a": arm_a,
                    "arm_b": arm_b,
                    "aligned_cases": aligned,
                    "channels": channels,
                }
            )
    return {
        "manifest_key": manifest.get("manifest_key"),
        "suite_sha256": (manifest.get("suite") or {}).get("sha256"),
        "cli_sha256": (manifest.get("cli") or {}).get("sha256"),
        "planned_cases": len(planned),
        "generated_at": _now(),
        "arms": per_arm,
        "aligned_comparisons": comparisons,
    }


def _summary_markdown(summary):
    lines = [
        "# Eval run summary",
        "",
        "- Manifest key: " + str(summary.get("manifest_key")),
        "- Suite SHA-256: " + str(summary.get("suite_sha256")),
        "- Binary SHA-256: " + str(summary.get("cli_sha256")),
        "- Planned cases: " + str(summary.get("planned_cases")),
        "",
        "| Arm | Planned | Recorded | Execution failures | Strict pass/scored | Semantic pass/scored |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    missing_pairs = []
    for arm, data in (summary.get("arms") or {}).items():
        channels = data.get("channels") or {}
        execution = channels.get("execution_failure") or {}
        strict = channels.get("strict_format") or {}
        semantic = channels.get("semantic_correctness") or {}
        lines.append(
            "| %s | %s | %s | %s | %s/%s | %s/%s |"
            % (
                arm,
                data.get("planned"),
                data.get("recorded"),
                execution.get("true", 0),
                strict.get("true", 0),
                strict.get("scored", 0),
                semantic.get("true", 0),
                semantic.get("scored", 0),
            )
        )
        for case_id in data.get("missing_case_ids") or []:
            missing_pairs.append(arm + ":" + case_id)
    lines.append("")
    if missing_pairs:
        lines.append("Missing recorded pairs: " + ", ".join(missing_pairs))
        lines.append("")
    lines.append("Aligned comparisons count only cases recorded for both arms.")
    for comparison in summary.get("aligned_comparisons") or []:
        lines.append(
            "- %s vs %s: %d aligned case(s)"
            % (
                comparison.get("arm_a"),
                comparison.get("arm_b"),
                len(comparison.get("aligned_cases") or []),
            )
        )
    return "\n".join(lines) + "\n"


def _write_summary(run_dir, manifest, records):
    summary = build_summary(manifest, records)
    Path(run_dir, "summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    Path(run_dir, "SUMMARY.md").write_text(_summary_markdown(summary), encoding="utf-8")
    return summary


def _total_token(requests, key):
    if not requests:
        return None
    values = []
    for request in requests:
        value = request.get(key) if isinstance(request, dict) else None
        if value is None or isinstance(value, bool) or not isinstance(value, (int, float)):
            return None
        values.append(value)
    return sum(values)


def _aggregate_usage(requests):
    return {
        "requests": len(requests),
        "prompt_tokens": _total_token(requests, "prompt_tokens"),
        "cached_tokens": _total_token(requests, "cached_tokens"),
        "generated_tokens": _total_token(requests, "completion_tokens"),
        "prompt_evaluated_tokens": _total_token(requests, "prompt_evaluated_tokens"),
        "elapsed_ms": _total_token(requests, "elapsed_ms"),
    }


def _parse_arms(values):
    arms = {}
    seen_paths = {}
    for raw_value in values:
        if "=" not in raw_value:
            raise _UserError("--arm must be NAME=PROFILE, got %r" % raw_value)
        name, path_text = raw_value.split("=", 1)
        name = name.strip()
        path_text = path_text.strip()
        if not _ARM_NAME.match(name):
            raise _UserError("invalid arm name %r" % name)
        if name in arms:
            raise _UserError("duplicate arm name %r" % name)
        profile_path = Path(path_text)
        if not profile_path.is_file():
            raise _UserError("arm %s profile not found: %s" % (name, path_text))
        resolved = profile_path.resolve()
        if resolved in seen_paths:
            raise _UserError(
                "arms %s and %s must use distinct profile files"
                % (seen_paths[resolved], name)
            )
        seen_paths[resolved] = name
        arms[name] = profile_path
    if not arms:
        raise _UserError("at least one --arm is required")
    return arms


def _select_cases(suite, only):
    if not only:
        return list(suite["cases"])
    wanted = [item.strip() for item in only.split(",") if item.strip()]
    known = {case["id"]: case for case in suite["cases"]}
    unknown = [item for item in wanted if item not in known]
    if unknown:
        raise _UserError("unknown case id(s) in --only: " + ", ".join(unknown))
    wanted_set = set(wanted)
    return [case for case in suite["cases"] if case["id"] in wanted_set]


def _load_manifest(manifest_path):
    try:
        manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise _UserError("cannot read manifest %s: %s" % (manifest_path, exc))
    if not isinstance(manifest, dict):
        raise _UserError("manifest %s is not a JSON object" % manifest_path)
    return manifest


def _check_manifest_key(manifest, key):
    if manifest.get("manifest_key") != key:
        raise _UserError(
            "manifest mismatch: suite/arm/profile/binary/model identity differs; "
            "refusing to use this run directory with different inputs"
        )


def _validate_record_pairs(records, planned_case_ids, arm_names):
    planned = set(planned_case_ids)
    arms = set(arm_names)
    for record in records:
        pair = (record.get("case_id"), record.get("arm"))
        if pair[0] not in planned or pair[1] not in arms:
            raise _UserError("attempts ledger contains pair outside manifest: %r" % (pair,))


def _run(args):
    if args.timeout_s <= 0:
        raise _UserError("--timeout-s must be positive")
    try:
        suite = suites.load_suite(args.suite)
    except (OSError, ValueError) as exc:
        raise _UserError("cannot load suite: %s" % exc)
    planned_cases = _select_cases(suite, args.only)
    planned_ids = [case["id"] for case in planned_cases]

    cli_path = Path(args.cli).resolve()
    if not cli_path.is_file():
        raise _UserError("pivon-cli binary not found: %s" % args.cli)
    if not os.access(cli_path, os.X_OK):
        raise _UserError("pivon-cli binary is not executable: %s" % args.cli)
    try:
        cli_sha256 = suites.sha256_file(cli_path)
    except OSError as exc:
        raise _UserError("cannot hash pivon-cli binary: %s" % exc)

    arms = _parse_arms(args.arm)
    try:
        arm_sha256 = {
            name: suites.sha256_file(path) for name, path in arms.items()
        }
    except OSError as exc:
        raise _UserError("cannot hash arm profile: %s" % exc)
    commit = _git_commit(args.commit)
    raw_requested = Path(args.raw_dir).resolve() if args.raw_dir else None

    arm_templates = {}
    for name, path in arms.items():
        try:
            template_text, template_data = profiles.load_profile(path)
            profiles.render_profile(
                template_text, data_dir="data", project_folder="workspace"
            )
        except (OSError, ValueError) as exc:
            raise _UserError("arm %s profile unusable: %s" % (name, exc))
        arm_templates[name] = (template_text, profiles.profile_summary(template_data))

    models = {}
    supplied = args.model_sha256.lower() if args.model_sha256 else None
    if supplied and not re.fullmatch("[0-9a-f]{64}", supplied):
        raise _UserError("--model-sha256 must be a 64-digit hexadecimal digest")
    for arm, (_, cfg) in arm_templates.items():
        model = Path(cfg["model_path"] or "") / (cfg["model_file"] or "")
        digest = supplied
        if cfg["engine"] != "openai_compatible" and model.is_absolute() and model.is_file():
            actual = suites.sha256_file(model)
            if supplied and actual != supplied:
                raise _UserError("model digest mismatch for arm " + arm)
            digest = actual
        if args.resume and not digest:
            raise _UserError("resume needs a pinned model digest or absolute local model file")
        models[arm] = digest
    key = _manifest_key(suite["sha256"], cli_sha256, arm_sha256, models)
    out_dir = Path(args.out_dir).resolve()
    manifest_path = out_dir / "manifest.json"
    attempts_path = out_dir / "attempts.jsonl"

    if args.summary_only:
        manifest = _load_manifest(manifest_path)
        _check_manifest_key(manifest, key)
        if list(manifest.get("planned_case_ids") or []) != planned_ids:
            raise _UserError("selection does not match manifest planned cases")
        records = _load_records(attempts_path, truncate_partial=False)
        _validate_record_pairs(records, planned_ids, list(arms.keys()))
        _write_summary(out_dir, manifest, records)
        return 0

    if args.resume:
        manifest = _load_manifest(manifest_path)
        _check_manifest_key(manifest, key)
        if list(manifest.get("planned_case_ids") or []) != planned_ids:
            raise _UserError(
                "resume selection does not match manifest planned cases; "
                "repeat the original --only selection"
            )
        manifest_raw = manifest.get("raw_dir")
        if raw_requested is not None and manifest_raw:
            if raw_requested != Path(manifest_raw).resolve():
                raise _UserError(
                    "raw dir differs from manifest raw dir: %s" % manifest_raw
                )
        raw_root = Path(manifest_raw).resolve() if manifest_raw else (out_dir / "raw").resolve()
        records = _load_records(attempts_path, truncate_partial=True)
        _validate_record_pairs(records, planned_ids, list(arms.keys()))
    else:
        if out_dir.exists():
            raise _UserError(
                "output directory already exists (collision rejected): %s; "
                "use --resume to continue an existing run" % out_dir
            )
        out_dir.mkdir(parents=True)
        raw_root = raw_requested or (out_dir / "raw").resolve()
        manifest = {
            "manifest_version": 1,
            "run_id": uuid.uuid4().hex,
            "created_at": _now(),
            "driver": {
                "entry_point": "scripts/driver/driver.py",
                "scorer_revision": scoring.SCORER_REVISION,
                "record_version": RECORD_VERSION,
            },
            "suite": {
                "name": suite["name"],
                "path": args.suite,
                "sha256": suite["sha256"],
                "revision": suite["revision"],
            },
            "planned_case_ids": planned_ids,
            "arms": {
                name: {
                    "profile_path": str(path),
                    "profile_sha256": arm_sha256[name],
                }
                for name, path in arms.items()
            },
            "cli": {"path": args.cli, "sha256": cli_sha256},
            "commit": commit,
            "model_sha256": supplied,
            "model_digests": models,
            "timeout_s": args.timeout_s,
            "raw_dir": str(raw_root),
            "manifest_key": key,
        }
        tmp_path = out_dir / "manifest.json.tmp"
        tmp_path.write_text(
            json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
        )
        os.replace(tmp_path, manifest_path)
        records = []
        attempts_path.touch()

    raw_root.mkdir(parents=True, exist_ok=True)

    case_by_id = {case["id"]: case for case in suite["cases"]}
    ordered_cases = [case_by_id[case_id] for case_id in manifest["planned_case_ids"]]
    finished = _finished_pairs(records)
    pair_counts = _pair_counts(records)
    interrupted = False

    attempts_handle = open(attempts_path, "a", encoding="utf-8")
    try:
        for case in ordered_cases:
            if interrupted:
                break
            case_id = case["id"]
            safe_case = _UNSAFE_PATH_CHARS.sub("_", case_id)
            for arm in arms.keys():
                pair = (case_id, arm)
                if pair in finished:
                    continue
                pair_seq = pair_counts.get(pair, 0)
                attempt_dir = out_dir / "work" / arm / (safe_case + "." + str(pair_seq))
                if attempt_dir.exists():
                    shutil.rmtree(attempt_dir)
                workspace = attempt_dir / "workspace"
                data_dir = attempt_dir / "data"
                home_dir = attempt_dir / "home"
                workspace.mkdir(parents=True)
                data_dir.mkdir(parents=True)
                home_dir.mkdir(parents=True)
                for rel, content in (case.get("files") or {}).items():
                    destination = workspace / rel
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    destination.write_text(content, encoding="utf-8")

                template_text, cfg = arm_templates[arm]
                rendered = profiles.render_profile(
                    template_text, data_dir=data_dir, project_folder=workspace
                )
                profile_path = attempt_dir / "profile.toml"
                profile_path.write_text(rendered, encoding="utf-8")
                generated_sha256 = hashlib.sha256(
                    rendered.encode("utf-8")
                ).hexdigest()

                env = dict(os.environ)
                env["HOME"] = str(home_dir.resolve())
                env.setdefault("RUST_LOG", "warn")

                raw_file = raw_root / arm / (safe_case + "." + str(pair_seq) + ".jsonl")
                stderr_file = attempt_dir / "stderr.log"
                try:
                    outcome = transport.run_attempt(
                        cli_path=cli_path,
                        profile_path=profile_path,
                        prompt=case["prompt"],
                        timeout_s=args.timeout_s,
                        cwd=workspace,
                        env=env,
                        raw_path=raw_file,
                        stderr_path=stderr_file,
                    )
                except Exception as exc:
                    outcome = transport.AttemptOutcome(
                        status="internal_error",
                        error=type(exc).__name__ + ": " + str(exc),
                        started_at=_now(),
                        finished_at=_now(),
                    )
                scores, notes = scoring.score(
                    case,
                    {
                        "status": outcome.status,
                        "answer": outcome.answer,
                        "tools_started": outcome.tools_started,
                        "tools_finished": outcome.tools_finished,
                        "denied": outcome.denied,
                    },
                )
                answer = outcome.answer if isinstance(outcome.answer, str) else None
                finish_reason = None
                if outcome.requests and isinstance(outcome.requests[-1], dict):
                    candidate = outcome.requests[-1].get("outcome")
                    if isinstance(candidate, str):
                        finish_reason = candidate
                template_text_sha = arm_sha256[arm]
                record = {
                    "record_version": RECORD_VERSION,
                    "seq": len(records),
                    "attempt_id": arm + "/" + case_id + "/" + str(pair_seq),
                    "run_id": manifest.get("run_id"),
                    "case_id": case_id,
                    "category": case.get("category"),
                    "arm": arm,
                    "transport": "pivon-cli-jsonl",
                    "suite": {
                        "name": suite["name"],
                        "sha256": suite["sha256"],
                        "revision": suite["revision"],
                    },
                    "scorer_revision": scoring.SCORER_REVISION,
                    "commit": manifest.get("commit"),
                    "binary": {"path": args.cli, "sha256": cli_sha256},
                    "profile": {
                        "template_path": str(arms[arm]),
                        "template_sha256": template_text_sha,
                        "generated_sha256": generated_sha256,
                        "generated_ref": os.path.relpath(profile_path, out_dir),
                    },
                    "engine_model": {
                        "engine": cfg.get("engine"),
                        "model_file": cfg.get("model_file"),
                        "model_path": cfg.get("model_path"),
                        "model_sha256": models[arm],
                    },
                    "thinking": {
                        "disable_thinking": cfg.get("disable_thinking"),
                        "thinking_budgets": cfg.get("thinking_budgets"),
                    },
                    "sampling": cfg.get("sampling"),
                    "context_length": cfg.get("context_length"),
                    "max_tokens": cfg.get("max_tokens"),
                    "tool_limit_case": case.get("max_calls"),
                    "policy": {
                        "confine_tools": cfg.get("confine_tools"),
                        "internet_enabled": cfg.get("internet_enabled"),
                    },
                    "seed": None,
                    "server": {
                        "host": cfg.get("server_host"),
                        "port": cfg.get("server_port"),
                        "path": cfg.get("server_path"),
                    },
                    "started_at": outcome.started_at or _now(),
                    "finished_at": outcome.finished_at or _now(),
                    "latency_ms": outcome.latency_ms,
                    "timeout_s": args.timeout_s,
                    "prompt_sha256": suites.sha256_bytes(
                        case["prompt"].encode("utf-8")
                    ),
                    "prompt_chars": len(case["prompt"]),
                    "history_turns": len(case.get("history") or []),
                    "status": outcome.status,
                    "terminal": True,
                    "finish_reason": finish_reason,
                    "error": outcome.error,
                    "answer_sha256": (
                        suites.sha256_bytes(answer.encode("utf-8"))
                        if answer is not None
                        else None
                    ),
                    "answer_chars": len(answer) if answer is not None else None,
                    "usage": _aggregate_usage(outcome.requests),
                    "tools": {
                        "started": list(outcome.tools_started),
                        "finished": list(outcome.tools_finished),
                        "denied": list(outcome.denied),
                        "started_count": len(outcome.tools_started),
                    },
                    "recorded_event": bool(outcome.recorded),
                    "protocol_notes": list(outcome.protocol_notes),
                    "exit_code": outcome.exit_code,
                    "scores": scores,
                    "scoring_notes": notes,
                    "raw_ref": raw_file.name,
                    "raw_sha256": (
                        suites.sha256_file(raw_file) if raw_file.exists() else None
                    ),
                    "workspace_ref": os.path.relpath(attempt_dir, out_dir),
                }
                attempts_handle.write(json.dumps(record) + "\n")
                attempts_handle.flush()
                os.fsync(attempts_handle.fileno())
                records.append(record)
                pair_counts[pair] = pair_seq + 1
                if outcome.status in FINISHED_STATUSES:
                    finished.add(pair)
                if outcome.interrupted:
                    interrupted = True
                    break
    finally:
        attempts_handle.close()

    _write_summary(out_dir, manifest, records)
    return 130 if interrupted else 0


def _raise_keyboard_interrupt(signum, frame):
    raise KeyboardInterrupt


def _install_signal_handlers():
    previous = {}
    try:
        previous[signal.SIGINT] = signal.signal(
            signal.SIGINT, signal.default_int_handler
        )
        previous[signal.SIGTERM] = signal.signal(
            signal.SIGTERM, _raise_keyboard_interrupt
        )
    except (ValueError, OSError):
        return {}
    return previous


def _restore_signal_handlers(previous):
    for signum, handler in previous.items():
        try:
            signal.signal(signum, handler)
        except (ValueError, OSError):
            pass


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="driver.py",
        description="Run built pivon-cli over --jsonl against a suites/*.toml suite.",
    )
    parser.add_argument("--cli", required=True, help="built pivon-cli binary")
    parser.add_argument("--suite", required=True, help="suites/*.toml file")
    parser.add_argument(
        "--arm",
        action="append",
        required=True,
        metavar="NAME=PROFILE",
        help="arm name and its isolated profile TOML (repeatable)",
    )
    parser.add_argument("--out-dir", required=True, help="unique run directory")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--summary-only", action="store_true")
    parser.add_argument("--timeout-s", type=float, default=300.0)
    parser.add_argument("--only", default=None, help="comma-separated case ids")
    parser.add_argument("--commit", default=None)
    parser.add_argument("--model-sha256", default=None)
    parser.add_argument("--raw-dir", default=None)
    args = parser.parse_args(argv)
    # Own the SIGINT/SIGTERM disposition explicitly: an inherited SIG_IGN
    # persists across exec (and Python then never installs its handler),
    # while an inherited SIG_DFL kills the process by signal. Either way
    # interruption must mean the same thing: transport records a
    # cancelled attempt, the fsynced ledger is closed by _run, and main
    # returns 130. Caught handlers reset to SIG_DFL in CLI children.
    previous_handlers = _install_signal_handlers()
    try:
        return _run(args)
    except _UserError as exc:
        print("error: " + str(exc), file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("error: interrupted; run directory left resumable", file=sys.stderr)
        return 130
    finally:
        _restore_signal_handlers(previous_handlers)


if __name__ == "__main__":
    sys.exit(main())

"""JSONL transport for the production driver.

One process is launched per attempt:

    pivon-cli --config <isolated profile> --jsonl

The single request line is exactly {"prompt": <case prompt>} -- the same
user task production would receive, with no answer_only, no injected
hints, no alternate prompt and no retry. Stdin is then closed, so the
producer serves exactly this attempt. Every stdout line is mirrored to
the raw transcript file (private) as it arrives; stderr goes to its own
file in the attempt directory.

Terminal events follow rust/crates/cli/src/jsonl.rs in pivon: one
{"done": true, "answer": ...} or {"done": true, "error": ...} record
ends an attempt. Known producer limitation: a stdin read error in
jsonl::run aborts the stream via the ? operator without any terminal
record. The driver therefore records EOF-before-terminal (and a process
exit before terminal) as a protocol_error for that attempt, with
whatever request/tool telemetry arrived before it. That is a producer
limitation surfaced as data, not a driver retry trigger.

This module is the transport seam: run_attempt returns an
AttemptOutcome and knows nothing about cases or scoring, so a future
adapter (for example a native mini-swe-agent runner) can implement the
same outcome shape behind its own native interface.
"""

import json
import os
import selectors
import subprocess
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path


def utc_now_iso():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


@dataclass
class AttemptOutcome:
    status: str = "protocol_error"
    answer: object = None
    error: object = None
    exit_code: object = None
    requests: list = field(default_factory=list)
    tools_started: list = field(default_factory=list)
    tools_finished: list = field(default_factory=list)
    denied: list = field(default_factory=list)
    recorded: bool = False
    protocol_notes: list = field(default_factory=list)
    started_at: str = ""
    finished_at: str = ""
    latency_ms: int = 0
    interrupted: bool = False


def build_argv(cli_path, profile_path):
    return [str(cli_path), "--config", str(profile_path), "--jsonl"]


def _process_line(line, outcome, state):
    text = line.strip()
    if not text:
        return
    try:
        event = json.loads(text)
    except json.JSONDecodeError:
        outcome.protocol_notes.append("non_json_stdout_line")
        return
    if not isinstance(event, dict):
        outcome.protocol_notes.append("non_object_stdout_line")
        return
    request = event.get("request")
    if isinstance(request, dict):
        outcome.requests.append(request)
    if isinstance(event.get("tool"), str):
        outcome.tools_started.append(event["tool"])
    if "finished" in event:
        success = event.get("success")
        outcome.tools_finished.append(
            {
                "tool": event.get("finished"),
                "call_id": event.get("call_id"),
                "outcome": event.get("outcome"),
                "success": success if isinstance(success, bool) else None,
            }
        )
    if isinstance(event.get("denied"), str):
        outcome.denied.append(event["denied"])
    if event.get("recorded") is True:
        outcome.recorded = True
    if event.get("done") is True:
        state["terminal"] = event


def _reap(proc):
    if proc.poll() is not None:
        return proc.returncode
    try:
        proc.terminate()
    except OSError:
        pass
    try:
        return proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        pass
    try:
        proc.kill()
    except OSError:
        pass
    try:
        return proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        return proc.poll()


def _wait_grace(proc, outcome, grace_s=5):
    try:
        return proc.wait(timeout=grace_s)
    except subprocess.TimeoutExpired:
        outcome.protocol_notes.append("process_alive_after_terminal")
        return _reap(proc)


def _status_from_terminal(outcome, terminal):
    if isinstance(terminal.get("error"), str):
        outcome.status = "error_terminal"
        outcome.error = terminal["error"]
        outcome.answer = None
    elif isinstance(terminal.get("answer"), str):
        outcome.status = "completed"
        outcome.answer = terminal["answer"]
        outcome.error = None
    else:
        outcome.status = "protocol_error"
        outcome.answer = None
        outcome.error = None
        outcome.protocol_notes.append("malformed_terminal_record")


def run_attempt(*, cli_path, profile_path, prompt, timeout_s, cwd, env,
                raw_path, stderr_path):
    outcome = AttemptOutcome(started_at=utc_now_iso())
    started = time.monotonic()
    proc = None
    selector = None
    raw_handle = None
    stderr_handle = None
    try:
        Path(raw_path).parent.mkdir(parents=True, exist_ok=True)
        Path(stderr_path).parent.mkdir(parents=True, exist_ok=True)
        raw_handle = open(raw_path, "w", encoding="utf-8")
        stderr_handle = open(stderr_path, "wb")
        try:
            proc = subprocess.Popen(
                build_argv(cli_path, profile_path),
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=stderr_handle,
                cwd=str(cwd),
                env=env,
            )
        except OSError as exc:
            outcome.status = "launch_error"
            outcome.error = type(exc).__name__ + ": " + str(exc)

        if proc is not None:
            try:
                proc.stdin.write(
                    (json.dumps({"prompt": prompt}, ensure_ascii=False) + "\n").encode("utf-8")
                )
                proc.stdin.flush()
            except OSError as exc:
                outcome.protocol_notes.append(
                    "stdin_write_failed:" + type(exc).__name__
                )
            finally:
                try:
                    proc.stdin.close()
                except OSError:
                    pass

            state = {"terminal": None}

            def emit(line_bytes):
                line = line_bytes.decode("utf-8", errors="replace").rstrip("\r")
                raw_handle.write(line + "\n")
                raw_handle.flush()
                _process_line(line, outcome, state)

            selector = selectors.DefaultSelector()
            fd = proc.stdout.fileno()
            selector.register(fd, selectors.EVENT_READ)
            buffer = b""
            deadline = started + timeout_s
            while state["terminal"] is None:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    outcome.status = "timeout"
                    outcome.protocol_notes.append("deadline_exceeded")
                    break
                events = selector.select(timeout=min(remaining, 0.25))
                if not events:
                    continue
                try:
                    chunk = os.read(fd, 65536)
                except OSError:
                    chunk = b""
                if not chunk:
                    if buffer.strip():
                        emit(buffer)
                        buffer = b""
                    break
                buffer += chunk
                while b"\n" in buffer:
                    line_bytes, buffer = buffer.split(b"\n", 1)
                    emit(line_bytes)
                    if state["terminal"] is not None:
                        break

            terminal = state["terminal"]
            if outcome.status == "timeout":
                outcome.exit_code = _reap(proc)
            elif terminal is not None:
                outcome.exit_code = _wait_grace(proc, outcome)
                _status_from_terminal(outcome, terminal)
            else:
                outcome.protocol_notes.append("eof_without_terminal_record")
                outcome.exit_code = _wait_grace(proc, outcome)
                outcome.status = "protocol_error"
    except KeyboardInterrupt:
        outcome.interrupted = True
        outcome.status = "cancelled"
        outcome.protocol_notes.append("interrupted_by_operator")
        if proc is not None:
            outcome.exit_code = _reap(proc)
    finally:
        if selector is not None:
            try:
                selector.close()
            except OSError:
                pass
        if proc is not None and proc.poll() is None:
            _reap(proc)
        if raw_handle is not None:
            try:
                raw_handle.flush()
                raw_handle.close()
            except OSError:
                pass
        if stderr_handle is not None:
            try:
                stderr_handle.close()
            except OSError:
                pass
    outcome.finished_at = utc_now_iso()
    outcome.latency_ms = int(round((time.monotonic() - started) * 1000))
    return outcome

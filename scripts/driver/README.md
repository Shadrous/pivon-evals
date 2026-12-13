# Production eval driver (E2)

One shared, standard-library-only Python driver that runs the built
production pivon-cli against suites/*.toml case definitions. It replaces
the per-experiment worker scripts under scripts/ (kept read-only as
history; the driver imports none of them and works if they are absent).

## Run

    python3 scripts/driver/driver.py \
        --cli /path/to/built/pivon-cli \
        --suite suites/regression.toml \
        --arm A=/path/to/profile-a.toml \
        --arm B=/path/to/profile-b.toml \
        --out-dir runs/<unique-name>

Useful flags: --only id1,id2, --timeout-s SECONDS (per attempt),
--resume, --summary-only, --raw-dir DIR, --commit SHA,
--model-sha256 SHA. Python 3.11+ is required (tomllib). No third-party
packages.

## What it does

- Launches the built production binary per attempt as:
  pivon-cli --config <isolated profile> --jsonl
  and sends exactly one request line, {"prompt": "<case prompt>"}. No
  answer_only, no eval-only patch, no injected hints, no alternate
  prompt, no tool emulation, no answer cleanup, no private API use, and
  no hidden retries. Stdin is then closed; the producer exits after
  the attempt.
- Case loading (suites.py) parses suites/*.toml in place; case data is
  never copied into the driver. [case.files] fixtures are materialized
  into the attempt workspace. The JSONL transport is single-turn, so a
  case history array cannot be replayed as conversation history; the
  prompt is sent as production would receive it and history_turns is
  recorded on the attempt.
- Isolation per attempt: generated profile, data_dir, project_folder
  (workspace), HOME and cwd are all inside the attempt directory under
  the run directory. The caller supplies one complete profile per arm;
  the driver rewrites only data_dir and project_folder in that template
  (all other text is preserved and the result is re-parsed). Arm profile
  files must be distinct. The profile must itself point at the intended
  model/server for the host (for example a copy of pivon's
  rust/config/default.toml with model_file, model_path, server_path and
  server_port set for that machine, plus any arm toggles under test).
- Ordering is deterministic: suite order, arms in the order given.

## Run directory, manifest and resume

A fresh run requires a non-existent --out-dir; an existing directory is
rejected as a collision. manifest.json records the suite SHA-256, each
arm profile SHA-256, the binary SHA-256, the commit (explicit --commit,
else PIVON_EVAL_COMMIT, else git rev-parse in this repo, else null), the
planned case ids, timeout, scorer revision and the manifest key over
(suite, arms, binary, model digests). Absolute local model files are hashed on entry. For external endpoints and relative paths, supply the same verified --model-sha256 at creation and resume. An unidentified model cannot resume.

--resume refuses to continue unless the manifest key and the planned
selection match the supplied inputs. It re-runs only pairs that never
reached a terminal outcome; completed (and otherwise terminally
recorded) pairs are never re-run, so there are no duplicate completed
cases and no cherry-picking. attempts.jsonl is append-only; a trailing
partial line left by a hard kill is truncated on resume, any other
corruption refuses to proceed.

Attempt outcome statuses:

- completed: terminal {"done": true, "answer": ...}
- error_terminal: terminal {"done": true, "error": ...}
- timeout: per-attempt deadline exceeded; the process is killed
- protocol_error: EOF or exit before a terminal record, or a malformed
  terminal record. Note the known producer limitation in pivon's
  rust/crates/cli/src/jsonl.rs: a stdin read error aborts the stream
  without a terminal record, which surfaces here as protocol_error.
- launch_error / internal_error: the process could not be started, or
  transport itself failed before an outcome existed
- cancelled: the operator interrupted the attempt (SIGINT). This is the
  only status --resume retries, with the next attempt sequence number.

Every attempt, including failures, is recorded. Usage telemetry is
summed only when every request record carries the field; if any request
lacks it, the total stays null. Nothing is fabricated: unknown engine,
model digest, thinking, sampling, limits, policy or seed values are
recorded as null (seed is always null: the production JSONL contract
has no seed input and the driver does not invent one).

## Attempt records and privacy

attempts.jsonl (one JSON object per attempt) carries: record and
scorer revisions, sequence and attempt id, run id, case id and category,
arm, suite name/SHA-256/revision, commit, binary path and SHA-256,
template and generated profile SHA-256, engine/model/model SHA-256
(--model-sha256, else null), thinking settings, sampling, context
length, max_tokens, the case tool-call limit, policy flags, seed (null),
server host/port/path, start/finish timestamps, latency, timeout,
prompt SHA-256 and length, history turn count, status, terminal flag,
finish reason (last model-request outcome), error, answer SHA-256 and
length, usage (request count; prompt/cached/generated/evaluated tokens
and elapsed ms), tool outcomes (started, finished with success, denied
by the JSONL approval policy), recorded-event flag, protocol notes,
exit code, the three score channels plus scoring notes, and the raw
transcript basename with its SHA-256 and the workspace reference.

Answer text is not stored in attempts.jsonl. Raw stdout transcripts and
stderr logs are private: they live under <run-dir>/raw by default
(--raw-dir overrides) and in the attempt directory. summary.json and
SUMMARY.md are the shareable outputs and carry only counts, hashes and
ids.

## Scoring (separate from transport)

scoring.py keeps three independent channels per attempt:

- execution_failure: the attempt did not complete normally.
- strict_format: structural case constraints observable via JSONL:
  expect_tools order, expect_any_tool, forbid_tools, expect_no_tools,
  max_calls, answer_exact when declared, and citations.
- semantic_correctness: answer-content constraints: answer_all,
  answer_any, answer_all_groups, answer_none (case-insensitive, with
  {date+N} and {next:weekday} placeholders expanded as documented in
  suites/cases.toml).

A channel is null (unscored) when a case declares no observable
constraint for it or execution failed; unscored never counts as a pass,
and per-arm summary denominators always report planned cases. Tool
arguments are not exposed by the production JSONL contract, so
expect_args / expect_args_any expectations are recorded as a scoring
note, not a verdict; language checks are unscored notes. The JSONL
transport denies tool approvals by design, so expect_tools satisfied
only through a denied mutating tool scores as not started, with a
scoring note.

Summary comparisons are aligned pairs only: a case contributes to an
arm-vs-arm comparison only when both arms have a counted record for
that same case under the same manifest conditions. The counted record
for a pair is its last ledger entry (relevant only after a cancelled
attempt is retried on resume).

## Tests

Run with sibling pivon and pivon-evals checkouts on Colab.

    PIVON_TEST_CLI=../pivon/rust/target/debug/pivon-cli python3 -m unittest discover -s scripts/driver/tests -v

The transport unit tests use a fake CLI for timing and failure injection.
The production parity test uses the actual binary with a loopback SSE fixture.
It checks native file reading, verified completion, the next request's format
reminder, direct and driver responses, a terminal error and duplicate-free resume.
Without PIVON_TEST_CLI this integration test is skipped. A skipped run cannot establish parity.
No model accuracy claim follows from a synthetic endpoint.

## Future mini-swe-agent seam

No mini runner is included. The seam is transport.run_attempt: it
returns an AttemptOutcome (status, answer, requests/usage, tool
started/finished/denied, notes, timings) and knows nothing about
cases or scoring. A future mini-swe-agent arm should be a separate
adapter behind that same outcome shape, preserving its native agent
loop, prompt template and tool interface, with external conditions
(suite, case prompt, workspace fixtures, timeout, model endpoint)
aligned by the driver and any native-interface differences recorded
explicitly in the manifest/record (the record already carries a
transport field, currently "pivon-cli-jsonl", for exactly this label).

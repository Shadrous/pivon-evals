"""Driver tests. Written for Colab integration; not run locally by the author.

These tests use a synthetic controlled endpoint: a fake pivon-cli that
speaks exactly the production --jsonl contract (request / tool /
finished / denied / recorded / done records) and nothing else. No real
pivon-cli, no model endpoint and no benchmark is involved. Run with:

    python3 -m unittest discover -s scripts/driver/tests -v
"""

import hashlib
import json
import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

DRIVER_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(DRIVER_DIR))

import driver as driver_mod
import profiles

FAKE_CLI_SOURCE = """#!/usr/bin/env python3
import json
import os
import sys
import time


def emit(record):
    print(json.dumps(record), flush=True)


def metrics(notoken=False):
    if notoken:
        return {
            "turn": 0,
            "outcome": "completed",
            "prompt_tokens": None,
            "cached_tokens": None,
            "completion_tokens": None,
            "prompt_evaluated_tokens": None,
            "elapsed_ms": 7,
        }
    return {
        "turn": 0,
        "outcome": "completed",
        "prompt_tokens": 11,
        "cached_tokens": 3,
        "completion_tokens": 5,
        "prompt_evaluated_tokens": 8,
        "elapsed_ms": 7,
    }


def main():
    counter_path = os.environ.get("FAKE_HANG_COUNTER", "")
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        prompt = json.loads(line).get("prompt", "")
        low = prompt.lower()
        if "hangonce" in low and counter_path:
            count = 0
            try:
                count = int(open(counter_path).read() or 0)
            except Exception:
                count = 0
            if count == 0:
                with open(counter_path, "w") as handle:
                    handle.write("1")
                time.sleep(60)
        if "sleep" in low:
            time.sleep(60)
        if "boom" in low:
            emit({"request": metrics(), "request_start_ms": 0})
            emit({"done": True, "error": "synthetic terminal failure"})
            continue
        if "drop" in low:
            emit({"request": metrics(), "request_start_ms": 0})
            sys.exit(3)
        if "notoken" in low:
            emit({"request": metrics(notoken=True), "request_start_ms": 0})
            emit({"recorded": True})
            emit({"done": True, "answer": "ok-notoken"})
            continue
        emit({"request": metrics(), "request_start_ms": 0})
        emit({"tool": "search"})
        emit({"finished": "search", "success": True})
        emit({"recorded": True})
        if "weather" in low:
            answer = "Syntheticville is 21C and clear."
        else:
            answer = "hello synthetic"
        emit({"done": True, "answer": answer})


main()
"""

SUITE_SOURCE = """[[case]]
id = "synth_weather"
category = "synthetic"
prompt = "TOOL weather in Syntheticville?"
expect_tools = ["search"]
forbid_tools = ["shell_exec"]
max_calls = 3
answer_all = ["21C"]

[[case]]
id = "synth_forbidden_search"
category = "synthetic"
prompt = "TOOL weather in Syntheticville again?"
forbid_tools = ["search"]
answer_all = ["21C"]

[[case]]
id = "synth_notoken"
category = "synthetic"
prompt = "NOTOKEN hello"
expect_no_tools = true
answer_all = ["ok-notoken"]

[[case]]
id = "synth_boom"
category = "synthetic"
prompt = "BOOM please"
answer_all = ["never"]

[[case]]
id = "synth_drop"
category = "synthetic"
prompt = "DROP please"
answer_all = ["never"]

[[case]]
id = "synth_sleep"
category = "synthetic"
prompt = "SLEEP please"
answer_all = ["never"]

[[case]]
id = "hang_case"
category = "synthetic"
prompt = "HANGONCE weather in Syntheticville?"
expect_tools = ["search"]
answer_all = ["21C"]
"""

PROFILE_SOURCE = """model_file = "fake.gguf"
disable_thinking = false
context_length = 1024
max_tokens = 128
server_port = %d
data_dir = "data"
"""


class DriverTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="e2-driver-test-"))
        self.fake = self.tmp / "fake_pivon_cli.py"
        self.fake.write_text(FAKE_CLI_SOURCE, encoding="utf-8")
        os.chmod(self.fake, 0o755)
        self.suite = self.tmp / "synthetic.toml"
        self.suite.write_text(SUITE_SOURCE, encoding="utf-8")
        self.profiles = {}
        for arm, port in (("A", 21001), ("B", 21002)):
            profile = self.tmp / ("profile_" + arm + ".toml")
            profile.write_text(PROFILE_SOURCE % port, encoding="utf-8")
            self.profiles[arm] = profile

    def run_driver(self, out_name, extra=(), arms=("A",), env=None):
        out = self.tmp / out_name
        argv = [
            "--cli", str(self.fake),
            "--suite", str(self.suite),
            "--out-dir", str(out),
            "--commit", "testcommit",
            "--model-sha256", "a" * 64,
        ]
        for arm in arms:
            argv += ["--arm", arm + "=" + str(self.profiles[arm])]
        argv += list(extra)
        if env:
            with mock.patch.dict(os.environ, env):
                code = driver_mod.main(argv)
        else:
            code = driver_mod.main(argv)
        return code, out

    def read_records(self, out):
        text = (out / "attempts.jsonl").read_text(encoding="utf-8")
        return [json.loads(line) for line in text.splitlines() if line.strip()]

    def by_pair(self, records):
        grouped = {}
        for record in records:
            grouped.setdefault((record["case_id"], record["arm"]), []).append(record)
        return grouped

    def test_two_synthetic_tasks_separate_channels_and_null_usage(self):
        code, out = self.run_driver(
            "run1",
            extra=[
                "--only",
                "synth_weather,synth_forbidden_search,synth_notoken",
            ],
            arms=("A", "B"),
        )
        self.assertEqual(code, 0)
        records = self.read_records(out)
        self.assertEqual(len(records), 6)
        grouped = self.by_pair(records)

        weather = grouped[("synth_weather", "A")][0]
        self.assertEqual(weather["status"], "completed")
        self.assertEqual(
            weather["scores"],
            {
                "execution_failure": False,
                "strict_format": True,
                "semantic_correctness": True,
            },
        )
        self.assertEqual(
            weather["answer_sha256"],
            hashlib.sha256(b"Syntheticville is 21C and clear.").hexdigest(),
        )
        self.assertEqual(weather["usage"]["prompt_tokens"], 11)
        self.assertEqual(weather["usage"]["cached_tokens"], 3)
        self.assertEqual(weather["usage"]["generated_tokens"], 5)
        self.assertEqual(weather["tools"]["started"], ["search"])
        self.assertEqual(weather["commit"], "testcommit")
        self.assertIsNone(weather["seed"])

        forbidden = grouped[("synth_forbidden_search", "B")][0]
        self.assertFalse(forbidden["scores"]["strict_format"])
        self.assertTrue(forbidden["scores"]["semantic_correctness"])
        self.assertFalse(forbidden["scores"]["execution_failure"])

        notoken = grouped[("synth_notoken", "A")][0]
        self.assertEqual(notoken["usage"]["requests"], 1)
        self.assertIsNone(notoken["usage"]["prompt_tokens"])
        self.assertIsNone(notoken["usage"]["cached_tokens"])
        self.assertIsNone(notoken["usage"]["generated_tokens"])
        self.assertTrue(notoken["scores"]["strict_format"])
        self.assertTrue(notoken["scores"]["semantic_correctness"])

        attempts_text = (out / "attempts.jsonl").read_text(encoding="utf-8")
        self.assertNotIn("21C and clear", attempts_text)
        raw_text = ""
        for raw_file in sorted((out / "raw").rglob("*.jsonl")):
            raw_text += raw_file.read_text(encoding="utf-8")
        self.assertIn("21C and clear", raw_text)

        summary = json.loads((out / "summary.json").read_text(encoding="utf-8"))
        arm_a = summary["arms"]["A"]
        self.assertEqual(arm_a["planned"], 3)
        self.assertEqual(arm_a["recorded"], 3)
        self.assertEqual(arm_a["missing_case_ids"], [])
        self.assertEqual(arm_a["channels"]["strict_format"]["true"], 2)
        self.assertEqual(arm_a["channels"]["strict_format"]["false"], 1)
        self.assertEqual(arm_a["channels"]["semantic_correctness"]["true"], 3)
        self.assertEqual(summary["aligned_comparisons"][0]["aligned_cases"],
                         ["synth_weather", "synth_forbidden_search", "synth_notoken"])

    def test_terminal_failure_and_protocol_drop_recorded(self):
        code, out = self.run_driver(
            "run2", extra=["--only", "synth_boom,synth_drop"]
        )
        self.assertEqual(code, 0)
        grouped = self.by_pair(self.read_records(out))
        boom = grouped[("synth_boom", "A")][0]
        self.assertEqual(boom["status"], "error_terminal")
        self.assertEqual(boom["error"], "synthetic terminal failure")
        self.assertTrue(boom["scores"]["execution_failure"])
        self.assertIsNone(boom["scores"]["strict_format"])
        self.assertIsNone(boom["scores"]["semantic_correctness"])
        drop = grouped[("synth_drop", "A")][0]
        self.assertEqual(drop["status"], "protocol_error")
        self.assertEqual(drop["exit_code"], 3)
        self.assertTrue(drop["scores"]["execution_failure"])
        summary = json.loads((out / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["arms"]["A"]["planned"], 2)
        self.assertEqual(summary["arms"]["A"]["recorded"], 2)
        self.assertEqual(
            summary["arms"]["A"]["channels"]["execution_failure"]["true"], 2
        )

    def test_timeout_attempt_recorded(self):
        code, out = self.run_driver(
            "run3", extra=["--only", "synth_sleep", "--timeout-s", "1"]
        )
        self.assertEqual(code, 0)
        record = self.read_records(out)[0]
        self.assertEqual(record["status"], "timeout")
        self.assertIn("deadline_exceeded", record["protocol_notes"])
        self.assertLess(record["latency_ms"], 15000)
        self.assertTrue(record["scores"]["execution_failure"])

    def test_collision_and_manifest_mismatch_rejected(self):
        code, out = self.run_driver("run4", extra=["--only", "synth_weather"])
        self.assertEqual(code, 0)
        before = (out / "attempts.jsonl").read_text(encoding="utf-8")
        code_again, _ = self.run_driver("run4", extra=["--only", "synth_weather"])
        self.assertEqual(code_again, 2)
        code, _ = self.run_driver("run4", extra=[
            "--only", "synth_weather", "--resume", "--model-sha256", "b" * 64,
        ])
        self.assertEqual(code, 2)
        bad_profile = self.tmp / "profile_bad.toml"
        bad_profile.write_text(PROFILE_SOURCE % 21999, encoding="utf-8")
        argv = [
            "--cli", str(self.fake),
            "--suite", str(self.suite),
            "--out-dir", str(out),
            "--commit", "testcommit",
            "--model-sha256", "a" * 64,
            "--arm", "A=" + str(bad_profile),
            "--only", "synth_weather",
            "--resume",
        ]
        self.assertEqual(driver_mod.main(argv), 2)
        self.assertEqual(
            (out / "attempts.jsonl").read_text(encoding="utf-8"), before
        )

    def test_direct_capture_parity_ignoring_volatile_fields(self):
        prompt = "TOOL weather in Syntheticville?"
        direct = subprocess.run(
            [str(self.fake), "--config", str(self.profiles["A"]), "--jsonl"],
            input=json.dumps({"prompt": prompt}) + "\n",
            text=True,
            capture_output=True,
            timeout=30,
        )
        direct_events = []
        for line in direct.stdout.splitlines():
            if line.strip():
                direct_events.append(json.loads(line))
        direct_answer = [
            event["answer"] for event in direct_events if event.get("done")
        ][0]
        direct_tools = [event["tool"] for event in direct_events if "tool" in event]
        direct_prompt_tokens = sum(
            event["request"]["prompt_tokens"]
            for event in direct_events
            if isinstance(event.get("request"), dict)
        )

        code, out = self.run_driver(
            "run5", extra=["--only", "synth_weather"]
        )
        self.assertEqual(code, 0)
        record = self.read_records(out)[0]
        self.assertEqual(
            record["answer_sha256"],
            hashlib.sha256(direct_answer.encode("utf-8")).hexdigest(),
        )
        self.assertEqual(record["tools"]["started"], direct_tools)
        self.assertEqual(record["usage"]["prompt_tokens"], direct_prompt_tokens)

    @unittest.skipUnless(hasattr(signal, "SIGINT"), "needs SIGINT")
    def test_interrupted_resume_no_duplicate_completed(self):
        counter = self.tmp / "hang_counter.txt"
        out = self.tmp / "run6"
        argv = [
            sys.executable,
            str(DRIVER_DIR / "driver.py"),
            "--cli", str(self.fake),
            "--suite", str(self.suite),
            "--out-dir", str(out),
            "--commit", "testcommit",
            "--model-sha256", "a" * 64,
            "--arm", "A=" + str(self.profiles["A"]),
            "--only", "synth_weather,hang_case",
            "--timeout-s", "120",
        ]
        env = dict(os.environ)
        env["FAKE_HANG_COUNTER"] = str(counter)
        log_handle = open(self.tmp / "driver_first.log", "w", encoding="utf-8")
        proc = subprocess.Popen(
            argv, env=env, stdout=log_handle, stderr=subprocess.STDOUT
        )
        try:
            deadline = time.time() + 30
            seen = []
            while time.time() < deadline:
                attempts = out / "attempts.jsonl"
                if attempts.exists():
                    try:
                        seen = [
                            json.loads(line)
                            for line in attempts.read_text(
                                encoding="utf-8"
                            ).splitlines()
                            if line.strip()
                        ]
                    except ValueError:
                        seen = []
                    if any(r["case_id"] == "synth_weather" for r in seen):
                        break
                if proc.poll() is not None:
                    break
                time.sleep(0.05)
            self.assertTrue(
                any(r["case_id"] == "synth_weather" for r in seen),
                "first case was not recorded before interruption",
            )
            proc.send_signal(signal.SIGINT)
            returncode = proc.wait(timeout=20)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=10)
            log_handle.close()
        self.assertEqual(returncode, 130)

        grouped = self.by_pair(self.read_records(out))
        self.assertEqual(len(grouped[("synth_weather", "A")]), 1)
        self.assertEqual(grouped[("synth_weather", "A")][0]["status"], "completed")
        hang_first = grouped[("hang_case", "A")]
        self.assertEqual(len(hang_first), 1)
        self.assertEqual(hang_first[0]["status"], "cancelled")

        code, _ = self.run_driver(
            "run6",
            extra=["--only", "synth_weather,hang_case", "--resume"],
            env={"FAKE_HANG_COUNTER": str(counter)},
        )
        self.assertEqual(code, 0)
        grouped = self.by_pair(self.read_records(out))
        weather_records = grouped[("synth_weather", "A")]
        self.assertEqual(len(weather_records), 1)
        self.assertEqual(weather_records[0]["status"], "completed")
        hang_records = grouped[("hang_case", "A")]
        self.assertEqual(
            [r["status"] for r in hang_records], ["cancelled", "completed"]
        )
        summary = json.loads((out / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["arms"]["A"]["planned"], 2)
        self.assertEqual(summary["arms"]["A"]["recorded"], 2)
        self.assertEqual(summary["arms"]["A"]["missing_case_ids"], [])

    def test_aligned_pairs_only_count_both_arms(self):
        manifest = {
            "manifest_key": "key",
            "suite": {"sha256": "suite-sha"},
            "cli": {"sha256": "cli-sha"},
            "planned_case_ids": ["c1", "c2"],
            "arms": {"A": {}, "B": {}},
        }
        scores = {
            "execution_failure": False,
            "strict_format": True,
            "semantic_correctness": True,
        }
        records = [
            {"case_id": "c1", "arm": "A", "scores": dict(scores)},
            {"case_id": "c2", "arm": "A", "scores": dict(scores)},
            {"case_id": "c1", "arm": "B", "scores": dict(scores)},
        ]
        summary = driver_mod.build_summary(manifest, records)
        self.assertEqual(summary["arms"]["B"]["planned"], 2)
        self.assertEqual(summary["arms"]["B"]["recorded"], 1)
        self.assertEqual(summary["arms"]["B"]["missing_case_ids"], ["c2"])
        comparison = summary["aligned_comparisons"][0]
        self.assertEqual(comparison["aligned_cases"], ["c1"])
        self.assertEqual(
            comparison["channels"]["strict_format"]["both_true"], 1
        )

    def test_profile_render_isolates_keys_and_preserves_rest(self):
        rendered = profiles.render_profile(
            PROFILE_SOURCE % 21001,
            data_dir=self.tmp / "attempt" / "data",
            project_folder=self.tmp / "attempt" / "workspace",
        )
        self.assertIn('model_file = "fake.gguf"', rendered)
        second = profiles.render_profile(
            PROFILE_SOURCE % 21001,
            data_dir=self.tmp / "other" / "data",
            project_folder=self.tmp / "other" / "workspace",
        )
        self.assertNotEqual(rendered, second)


if __name__ == "__main__":
    unittest.main()

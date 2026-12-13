"""Run the real CLI against deterministic loopback SSE, without model weights."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DRIVER = Path(__file__).resolve().parents[1]
PROMPT = "Read code.txt and answer with the code alone."
FAIL = "Synthetic terminal failure"
CODE = "Q-107"


class Endpoint(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def respond(self, body, mime="application/json", status=200):
        data = body.encode()
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self.respond('{"data":[{"id":"fixture"}]}')

    def do_POST(self):
        request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        messages = request["messages"]
        last = messages[-1]
        self.server.calls.append((last["role"], last.get("content")))
        if last.get("content") == FAIL:
            self.respond('{"error":{"message":"fixture failure"}}', status=400)
            return
        if last["role"] == "tool":
            delta = {"content": CODE}
        else:
            delta = {"tool_calls": [{"id": "read1", "type": "function", "index": 0,
                     "function": {"name": "read_file", "arguments": '{"path":"code.txt"}'}}]}
        chunk = {"choices": [{"index": 0, "delta": delta}]}
        self.respond("data: " + json.dumps(chunk) + "\n\ndata: [DONE]\n\n", "text/event-stream")


@unittest.skipUnless(os.getenv("PIVON_TEST_CLI"), "set PIVON_TEST_CLI to the production binary")
class ProductionParity(unittest.TestCase):
    def test_read_and_failure(self):
        cli = Path(os.environ["PIVON_TEST_CLI"]).resolve(strict=True)
        server = ThreadingHTTPServer(("127.0.0.1", 0), Endpoint)
        server.calls = []
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env = dict(os.environ, HOME=tmp, RUST_LOG="warn")
            profile = root / "config.toml"
            defaults = (DRIVER.parents[2] / "pivon/rust/config/default.toml").read_text()
            profile.write_text(defaults.replace("server_port = 8080", f"server_port = {server.server_port}")
                .replace("internet_enabled = true", "internet_enabled = false")
                .replace('data_dir = "data"', f'data_dir = "{root}/data"\nproject_folder = "{root}"')
                + '\nconversation_memory_learning_enabled = false\n[engine]\nkind = "openai_compatible"\n')
            (root / "code.txt").write_text(CODE)
            direct = subprocess.run([cli, "--config", profile, "--jsonl"], text=True,
                input=json.dumps({"prompt": PROMPT}) + "\n", capture_output=True,
                cwd=root, env=env, timeout=45)
            self.assertEqual(direct.returncode, 0, direct.stderr)
            events = [json.loads(line) for line in direct.stdout.splitlines()]
            self.assertEqual(events[-1].get("answer"), CODE, (events, server.calls, direct.stderr))
            self.assertEqual(server.calls[0], ("user", PROMPT))
            self.assertEqual(server.calls[1][0], "tool")
            self.assertIn("Follow the user's requested format", server.calls[1][1])
            direct_calls = server.calls[:]
            server.calls.clear()
            suite = root / "cases.toml"
            suite.write_text(f'[[case]]\nid="read"\nprompt="{PROMPT}"\nfiles={{"code.txt"="{CODE}"}}\n'
                             f'[[case]]\nid="failure"\nprompt="{FAIL}"\n')
            out = root / "results"
            cmd = [sys.executable, DRIVER / "driver.py", "--cli", cli, "--suite", suite,
                   "--arm", f"p={profile}", "--out-dir", out, "--model-sha256",
                   hashlib.sha256(b"synthetic-endpoint-v1").hexdigest()]
            subprocess.run(cmd, cwd=root, env=env, check=True, timeout=90)
            log = out / "attempts.jsonl"
            rows = {r["case_id"]: r for r in map(json.loads, log.read_text().splitlines())}
            self.assertEqual(rows["failure"]["status"], "error_terminal", rows)
            read = rows["read"]
            self.assertEqual(read["status"], "completed", rows)
            self.assertEqual(read["tools"]["finished"][0]["outcome"], "verified_success")
            self.assertEqual(read["answer_sha256"], hashlib.sha256(CODE.encode()).hexdigest())
            self.assertEqual([c for c in server.calls if c[1] != FAIL], direct_calls)
            before = log.read_bytes()
            subprocess.run(cmd + ["--resume"], cwd=root, env=env, check=True, timeout=45)
            self.assertEqual(log.read_bytes(), before)

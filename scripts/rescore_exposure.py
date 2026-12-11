"""Rescore the frozen tool exposure reports with the current Rust grader.

Run after cargo build --bin eval_harness in pivon-evals. Redirect stdout to JSON.
"""
import collections
import json
from pathlib import Path
import re
import subprocess
import tempfile

REPO = Path(__file__).resolve().parents[1]
ARCHIVE = REPO / "reports/evals/archive/2026-12"
ARMS = ("d18", "d12", "d8", "t2_0", "t2_16", "t2_search_0", "t2_search_16")


def rescore(path, suite, scratch):
    data = json.loads(path.read_text())
    # These frozen Linux reports predate the workspace field. Accept only
    # a single consistent generated root per report, never a suffix match.
    roots = set(re.findall(r"/tmp/pivon-eval-[0-9a-f]{32}/workspace", json.dumps(data["cases"])))
    if len(roots) > 1:
        raise ValueError(f"ambiguous fixture workspace in {path}")
    if roots:
        data.setdefault("workspace", roots.pop())
    scratch.write_text(json.dumps(data))
    result = subprocess.check_output([
        REPO / "target/debug/eval_harness", "--rescore", scratch,
        "--cases", f"suites/{suite}.toml",
    ], cwd=REPO)
    rescored = json.loads(result)["rescore"]
    groups = collections.defaultdict(collections.Counter)
    for row in rescored["cases"]:
        key = f"{row['category']}/{row['language']}"
        groups[key]["total"] += 1
        groups[key]["strict"] += int(row["passed"])
        groups[key]["correct"] += int(row["passed_ignoring_budget"])
    return dict(source=path.name, summary=rescored["summary"], groups=groups)


def main():
    reports = {}
    with tempfile.TemporaryDirectory() as folder:
        scratch = Path(folder) / "input.json"
        for arm in ARMS:
            path = ARCHIVE / f"2026-12-11-exposure_{arm}_qwen.json"
            reports[arm] = rescore(path, "tool_exposure", scratch)
        for path in sorted(ARCHIVE.glob("2026-12-10-v2_route_*.json")):
            reports[path.stem] = rescore(path, "routing_compare", scratch)
    print(json.dumps(reports, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

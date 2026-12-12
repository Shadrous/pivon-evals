"""Suite loading for the production driver.

Case definitions are reused in place from suites/*.toml; nothing is copied
into the driver. Loading validates only what transport and scoring need:
unique case ids, a nonempty prompt, and safe case file fixtures.
Scoring semantics live in scoring.py, transport in transport.py.
"""

import hashlib
import tomllib
from pathlib import Path


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _check_files(case_id, files):
    if files is None:
        return
    if not isinstance(files, dict):
        raise ValueError("case %r: files must be a table" % case_id)
    for rel, content in files.items():
        parts = Path(rel).parts
        if not rel or Path(rel).is_absolute() or ".." in parts:
            raise ValueError("case %r: unsafe file path %r" % (case_id, rel))
        if not isinstance(content, str):
            raise ValueError(
                "case %r: file %r content must be a string" % (case_id, rel)
            )


def _check_history(case_id, history):
    if history is None:
        return []
    if not isinstance(history, list):
        raise ValueError("case %r: history must be a list" % case_id)
    for turn in history:
        if (
            not isinstance(turn, dict)
            or not isinstance(turn.get("role"), str)
            or not isinstance(turn.get("content"), str)
        ):
            raise ValueError("case %r: malformed history turn" % case_id)
    return history


def load_suite(path):
    suite_path = Path(path)
    raw = suite_path.read_bytes()
    data = tomllib.loads(raw.decode("utf-8"))
    cases = data.get("case")
    if not isinstance(cases, list) or not cases:
        raise ValueError("suite %s has no case entries" % suite_path)
    seen = set()
    for case in cases:
        if not isinstance(case, dict):
            raise ValueError("suite %s: every case must be a table" % suite_path)
        case_id = case.get("id")
        if not isinstance(case_id, str) or not case_id.strip():
            raise ValueError("suite %s: case without a nonempty id" % suite_path)
        if case_id in seen:
            raise ValueError("duplicate case id %r" % case_id)
        seen.add(case_id)
        prompt = case.get("prompt")
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("case %r: prompt must be a nonempty string" % case_id)
        _check_files(case_id, case.get("files"))
        _check_history(case_id, case.get("history"))
    revision = sha256_bytes(raw)
    return {
        "path": str(suite_path),
        "name": suite_path.name,
        "sha256": revision,
        "revision": revision,
        "cases": cases,
    }

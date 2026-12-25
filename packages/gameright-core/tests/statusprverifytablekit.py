import io
import json
import sys
import tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from types import SimpleNamespace
from gameright.core import definitions, statusprverify
from gameright.core.cli import Context
from gameright.core.contract import Reporter
from gameright.core.registry import Registry




T0 = "2026-12-15T10:00:00Z"


T1 = "2026-12-15T10:05:00Z"


def run(name, status="completed", conclusion="success", started=T0, **extra):
    fact = {
        "name": name,
        "status": status,
        "conclusion": conclusion,
        "started_at": started,
        "head_sha": "abc123",
    }
    fact.update(extra)
    return fact


def checks(*runs):
    return {"total_count": len(runs), "check_runs": list(runs)}


def pr(**overrides):
    fact = {
        "state": "open",
        "merged_at": None,
        "merge_commit_sha": None,
        "mergeable_state": "clean",
        "mergeable": True,
        "draft": False,
        "head": {"sha": "abc123", "ref": "work/x"},
    }
    fact.update(overrides)
    return fact


def printed(**files):
    paths = {}
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    for key, payload in files.items():
        path = root / f"{key}.json"
        path.write_text(json.dumps(payload), encoding="utf-8")
        paths[key] = str(path)
    args = SimpleNamespace(
        check_runs=paths.get("checks", ""),
        pr_read=paths.get("pr", ""),
        issue_read=paths.get("issue", ""),
    )
    registry = Registry()
    definitions.register(registry)
    out = Reporter(io.StringIO())
    ctx = Context(registry.get("status", "pr-verify"), args, out, registry)
    status, fields = statusprverify.pr_verify(ctx)
    tmp.cleanup()
    return status, fields, out.buffered

import io
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from types import SimpleNamespace
from gameright.core import definitions, watch, watchqueue, watchverdict
from gameright.core.contract import Reporter
from gameright.core.registry import Context, Registry




REPO = "example/repo"


def ctx_for(group: str, name: str, **args):
    registry = Registry()
    definitions.register(registry)
    command = registry.get(group, name)
    out = Reporter(io.StringIO())
    return Context(command, SimpleNamespace(**args), out, registry), out


def text(out) -> str:
    return "\n".join(out.buffered)


def read(*runs, sha="main1"):
    """One check-runs read: (name, status, conclusion)
    triples at one head sha."""
    return {
        "total_count": len(runs),
        "check_runs": [
            {"name": name, "status": status, "conclusion": conclusion,
             "head_sha": sha, "started_at": "2026-12-15T10:00:00Z"}
            for name, status, conclusion in runs
        ],
    }


def pr_read(sha, state="clean"):
    return {
        "number": 7,
        "mergeable": state != "dirty",
        "mergeable_state": state,
        "head": {"sha": sha, "ref": "feature"},
        "base": {"ref": "main"},
    }


GREEN = (("build", "completed", "success"), ("tests", "completed", "success"))


def entry(pr, destination="test-desk"):
    return {"repo": REPO, "pr": pr, "destination": destination, "branch": ""}

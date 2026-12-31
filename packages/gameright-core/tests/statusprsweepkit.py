import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import definitions, statusprsweep




NOW = datetime(2026, 12, 16, 12, 0, 0, tzinfo=timezone.utc)


def stamp(when: datetime) -> str:
    return when.strftime("%Y-%m-%dT%H:%M:%SZ")


def directive_message() -> str:
    """A head message carrying a suppression directive,
    assembled from fragments — never the literal."""
    return "land it " + "[" + "sk" + "ip " + "c" + "i" + "]"


class FakeGh:
    def __init__(self, prs, commits=None, runs=None, comments=None):
        self.prs = prs
        self.commits = commits or {}
        self.runs = runs or {}
        self.comments_by_number = comments or {}
        self.posted: list[tuple[int, str]] = []
        self.added: list[tuple[int, str]] = []
        self.removed: list[tuple[int, str]] = []

    def open_prs(self):
        return self.prs

    def comments(self, n):
        return self.comments_by_number.get(n, [])

    def comment(self, n, body):
        self.posted.append((n, body))

    def add_label(self, n, label):
        self.added.append((n, label))

    def remove_label(self, n, label):
        self.removed.append((n, label))

    def head_commit(self, sha):
        return self.commits[sha]

    def check_runs(self, sha):
        runs = self.runs.get(sha, [])
        return {"total_count": len(runs), "check_runs": runs}


def make_pr(number=7, head="abc1234", age_minutes=60, draft=False,
            mergeable_state="clean", labels=()):
    return {
        "number": number,
        "draft": draft,
        "head_sha": head,
        "mergeable_state": mergeable_state,
        "labels": list(labels),
        "updated_at": stamp(NOW - timedelta(minutes=age_minutes)),
        "author": "someone",
    }


def commit(message="a plain change", age_minutes=60):
    return {"message": message, "date": stamp(NOW - timedelta(minutes=age_minutes))}


def run(name, conclusion="success", status="completed", age_minutes=10,
        suite=None, run_id=None):
    """One check run in the canonical read's shape, as
    the API carries it: the suite as an object with an
    id, the run's own id beside it."""
    return {
        "name": name,
        "status": status,
        "conclusion": conclusion,
        "started_at": stamp(NOW - timedelta(minutes=age_minutes)),
        "head_sha": "abc1234",
        "id": run_id,
        "check_suite": {"id": suite} if suite is not None else None,
    }


def green_runs(n):
    return [run(f"job-{i + 1}", age_minutes=10 + i) for i in range(n)]


def sweep(gh, cfg=None):
    return statusprsweep.PrSweep(gh, cfg or dict(statusprsweep.DEFAULTS), now=NOW)

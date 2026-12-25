import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import statusclaimssweep as sweep_mod




NOW = datetime(2026, 12, 16, 12, 0, 0, tzinfo=timezone.utc)


BOT = {"login": "github-actions[bot]", "type": "Bot"}


HUMAN = {"login": "vira", "type": "User"}


def stamp(when: datetime) -> str:
    return when.strftime("%Y-%m-%dT%H:%M:%SZ")


def comment(body: str, when: datetime, user=HUMAN) -> dict:
    return {"user": user, "body": body, "createdAt": stamp(when)}


def claim_block(agent: str, when: datetime, row: str = "core — batch: b1") -> dict:
    body = f"/claim\nAgent: {agent}\nRow: {row}\nDate: {when.date().isoformat()}\n"
    return comment(body, when)


def release_block(agent: str, when: datetime) -> dict:
    body = f"/release\nAgent: {agent}\nDate: {when.date().isoformat()}\n"
    return comment(body, when)


def issue(number: int, comments=(), labels=(), state: str = "open") -> dict:
    return {
        "number": number,
        "state": state,
        "labels": list(labels),
        "comments": list(comments),
    }


class FakeGh:
    """A board the acts mutate: a posted comment lands
    on the issue as the bot's, a label act moves the
    issue's labels — so a second pass reads the board
    the first pass left."""

    def __init__(self, issues=(), prs=(), board=("claimed",)):
        self.issues = {rec["number"]: rec for rec in issues}
        self.prs = list(prs)
        self.board = list(board) if board is not None else None
        self.posted: list[tuple[int, str]] = []
        self.added: list[tuple[int, str]] = []
        self.removed: list[tuple[int, str]] = []
        self.created: list[str] = []

    def open_issues(self):
        return [rec for rec in self.issues.values() if rec["state"] == "open"]

    def labelled_issues(self, label):
        return [rec for rec in self.issues.values() if label in rec["labels"]]

    def issue(self, n):
        return self.issues.get(n)

    def open_prs(self):
        return self.prs

    def comment(self, n, body):
        self.posted.append((n, body))
        self.issues[n]["comments"].append(
            {"user": dict(BOT), "body": body, "createdAt": stamp(NOW)}
        )

    def add_label(self, n, label):
        self.added.append((n, label))
        if label not in self.issues[n]["labels"]:
            self.issues[n]["labels"].append(label)

    def remove_label(self, n, label):
        self.removed.append((n, label))
        if label in self.issues[n]["labels"]:
            self.issues[n]["labels"].remove(label)

    def board_labels(self):
        return self.board

    def create_label(self, label):
        self.created.append(label)
        if self.board is not None:
            self.board.append(label)
        return True


def sweep(gh, dry_run=False):
    return sweep_mod.ClaimsSweep(gh, dict(sweep_mod.DEFAULTS), NOW).sweep(
        dry_run=dry_run
    )

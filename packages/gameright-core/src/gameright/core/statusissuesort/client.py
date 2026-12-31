from __future__ import annotations
from ..found import GhLedger, GhLedgerError


# ---------------------------------------------------------------------------
# the issue sort's client: the sort's records composed
# over the ledger home (found.GhLedger, issue #2994).
# Transport, the token's keeping, pagination, and the
# raw record normalization stand in the home; what
# stands here is the sort's own thin shaping — the
# comment and issue shapes its marker read judges,
# `issue` standing as None where the board's answer
# is not an issue the sort can read, and the contents
# read's (text, state) pair, absence claimed only from
# the home error's status (404), never from a silence.
# No transport, token, or request code stands in this
# module.
# ---------------------------------------------------------------------------


class SortClient:
    """The board as the issue sort reads it: the
    home's answers composed into the sort's shapes."""

    def __init__(self, repo: str, home: GhLedger | None = None):
        self.home = home if home is not None else GhLedger(repo)
        self.repo = self.home.repo

    @staticmethod
    def _comment(c: dict) -> dict:
        return {"user": c.get("user"), "body": c.get("body") or ""}

    @staticmethod
    def _issue(d: dict, comments: list[dict]) -> dict:
        return {"number": d["number"], "state": d["state"],
                "title": d["title"],
                "labels": d["labels"],
                "body": d["body"],
                "comments": comments}

    def _comments(self, n: int) -> list[dict]:
        return [self._comment(c) for c in self.home.comments(n)]

    def open_issues(self) -> list[dict]:
        return [self._issue(d, self._comments(d["number"]))
                for d in self.home.issues(state="open")
                if not d["pull_request"]]

    def issue(self, n: int) -> dict | None:
        try:
            d = self.home.issue(n)
        except GhLedgerError:
            return None
        if d["pull_request"]:
            return None
        return self._issue(d, self._comments(n))

    def contents(self, rel: str) -> tuple[str | None, str]:
        """(text, state) for one committed file:
        `read` when its text stands, `absent` when
        the home's error carries the 404, `failed`
        when the read did not answer — absence is
        claimed only from an answer, never from a
        silence."""
        try:
            return self.home.contents(rel), "read"
        except GhLedgerError as exc:
            return None, ("absent" if exc.status == 404 else "failed")

    def comment(self, n: int, body: str) -> None:
        self.home.comment(n, body)

    def add_label(self, n: int, label: str) -> None:
        self.home.add_label(n, label)

    def remove_label(self, n: int, label: str) -> None:
        self.home.remove_label(n, label)

from __future__ import annotations
from .. import statusclaimboard
from ..found import GhLedger, GhLedgerError


# ---------------------------------------------------------------------------
# the claims sweep's client: the sweep's ledger records
# composed over the ledger home (found.GhLedger, issue
# #2994). Transport, the token's keeping, pagination,
# and the raw record normalization stand in the home;
# what stands here is the claims ledger's own shaping —
# the camelCase renames the ledger reads, the field
# selection, and the sweep's standing failure faces
# (a read that cannot answer stands as None, a label
# creation that fails as False, off the home's
# classified raise) — and the board's label specs,
# which are the claims board's own record
# (statusclaimboard). No transport, token, or request
# code stands in this module.
# ---------------------------------------------------------------------------


class ClaimsClient:
    """The board as the claims sweep reads it: the
    home's answers composed into the ledger's shapes."""

    def __init__(self, repo: str, home: GhLedger | None = None):
        self.home = home if home is not None else GhLedger(repo)
        self.repo = self.home.repo

    @staticmethod
    def _comment(c: dict) -> dict:
        return {"id": c["id"], "user": c["user"], "body": c.get("body") or "",
                "createdAt": c["created_at"]}

    @staticmethod
    def _issue(d: dict, comments: list[dict]) -> dict:
        return {"number": d["number"], "state": d["state"],
                "labels": d["labels"],
                "assignees": d["assignees"],
                "comments": comments}

    def _comments(self, n: int) -> list[dict]:
        return [self._comment(c) for c in self.home.comments(n)]

    def open_issues(self) -> list[dict]:
        return [self._issue(d, self._comments(d["number"]))
                for d in self.home.issues(state="open")
                if not d["pull_request"]]

    def labelled_issues(self, label: str) -> list[dict]:
        return [self._issue(d, []) for d in
                self.home.issues(state="all", labels=label)
                if not d["pull_request"]]

    def issue(self, n: int) -> dict | None:
        try:
            d = self.home.issue(n)
        except GhLedgerError:
            return None
        if d["pull_request"]:
            return None
        return self._issue(d, self._comments(n))

    def open_prs(self) -> list[dict]:
        return [{"number": p["number"], "title": p["title"],
                 "body": p["body"], "createdAt": p["created_at"],
                 "updatedAt": p["updated_at"]}
                for p in self.home.open_prs()]

    def assigned_issues(self) -> list[dict]:
        return [self._issue(d, []) for d in
                self.home.issues(state="all")
                if not d["pull_request"] and d["assignees"]]

    def account_login(self) -> str | None:
        try:
            return self.home.account_login()
        except GhLedgerError:
            return None

    def assign(self, n: int, login: str) -> None:
        self.home.assign(n, login)

    def unassign(self, n: int, login: str) -> None:
        self.home.unassign(n, login)

    def comment(self, n: int, body: str) -> None:
        self.home.comment(n, body)

    def add_label(self, n: int, label: str) -> None:
        self.home.add_label(n, label)

    def remove_label(self, n: int, label: str) -> None:
        self.home.remove_label(n, label)

    def board_labels(self) -> list[str] | None:
        try:
            return self.home.board_labels()
        except GhLedgerError:
            return None

    def create_label(self, label: str) -> bool:
        description, color = statusclaimboard.LABEL_SPECS.get(
            label,
            (
                statusclaimboard.LABEL_DESCRIPTION,
                statusclaimboard.LABEL_COLOR,
            ),
        )
        try:
            self.home.create_label(label, description, color)
        except GhLedgerError:
            return False
        return True

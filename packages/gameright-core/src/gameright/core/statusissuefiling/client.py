from __future__ import annotations
from ..found import issuefields
from ..found import GhLedger


# ---------------------------------------------------------------------------
# the filing form's client: the filing's records
# composed over the ledger home (found.GhLedger,
# issue #2994; the filing operations GR #3059).
# Transport, the token's keeping, pagination, and the
# raw record normalization stand in the home; what
# stands here is the filing's own thin shaping — the
# board facts the form validates against (its labels
# and its milestones, charters carried) and the acts
# in their standing order. No transport, token, or
# request code stands in this module.
# ---------------------------------------------------------------------------


class FilingClient:
    """The board as the filing form reads and writes
    it: the home's answers composed into the form's
    shapes."""

    def __init__(self, repo: str, home: GhLedger | None = None):
        self.home = home if home is not None else GhLedger(repo)
        self.repo = self.home.repo

    def board_labels(self) -> list[str]:
        return self.home.board_labels()

    def milestones(self) -> list[dict]:
        return self.home.milestones()

    def issue(self, n: int) -> dict:
        return self.home.issue(n)

    def file(self, title: str, body: str,
             labels: list[str]) -> dict:
        return self.home.create_issue(title, body, labels)

    def set_milestone(self, n: int, milestone: int) -> None:
        self.home.set_milestone(n, milestone)

    def set_field(self, n: int, field: str, value: str) -> str:
        """The filing's field act (GR #3188): the card's
        standing in the named issue field, set over the
        home's own GraphQL operation — the fields' logic
        stands in ``gameright.core.found.issuefields``, over
        either transport. Returns the standing after the
        act."""
        return issuefields.set_field(
            self.repo, n, field, value, graphql=self.home.graphql)

    def attach(self, parent: int, child: dict) -> None:
        self.home.add_sub_issue(parent, int(child["id"]))

    def block(self, n: int, blocker: dict) -> None:
        self.home.add_blocked_by(n, int(blocker["id"]))

    def close(self, n: int, reason: str) -> dict:
        return self.home.close_issue(n, reason)

from __future__ import annotations
from datetime import datetime, timezone
from .. import statusactive, statusclaimboard, statusclaimdomain
from .. import statusclaims, statuspacket
from .evaluate import ClaimsSweepEvaluate
from .texts import ClaimsSweepTexts
from .events import ClaimsSweepEvents


class ClaimsSweep(ClaimsSweepEvaluate, ClaimsSweepTexts, ClaimsSweepEvents):
    def __init__(
        self,
        gh,
        cfg: dict,
        now: datetime | None = None,
        *,
        form: str = "comment",
        domain_read=None,
        repo: str = "",
    ):
        self.gh, self.cfg = gh, cfg
        self.now = now or datetime.now(timezone.utc)
        self.label = cfg["label"]
        self.active_label = cfg["active_label"]
        self._board_labels: list[str] | None = None
        # The board's declared claims form (issue #1460):
        # on an assignment-form board the sweep reconciles
        # the assignment field against the domain layer's
        # standing claims (the claim derivation,
        # GR #1729), removes the retired label pair
        # wherever they stand, and posts no comments at
        # all — the ledger's lines are the record there.
        # The claims reader is the statusclaimdomain
        # seam (an object with standing_claims()); a sweep
        # on an assignment board without one never runs —
        # _prepare refuses it by name before any pass.
        self.form = form
        self.domain_read = domain_read
        self.repo = repo or getattr(gh, "repo", "")
        self._domain_claims: list[dict] | None = None
        self._account_login: str | None = None

    # -- the assignment form's reads

    def _claims(self) -> list[dict]:
        """The domain leg's standing claims, read once
        per pass and shared by every issue in it."""
        if self._domain_claims is None:
            if self.domain_read is None:
                raise statusclaimdomain.ReadProblem(
                    "the domain claims read is not configured "
                    "for this sweep, so an assignment-form board "
                    "cannot be reconciled — the sweep never "
                    "reconciles blind (issue #1460)"
                )
            claims, _span = self.domain_read.standing_claims()
            self._domain_claims = claims
        return self._domain_claims

    def _entry_for(self, record: dict, prs: list[dict]) -> dict | None:
        """The ledger's entry for one issue, in the
        board's declared form."""
        number = record["number"]
        comments = record.get("comments")
        if not isinstance(comments, list):
            comments = []
        if self.form == "assignment":
            own = [
                claim
                for claim in self._claims()
                if claim["repo"]
                in (self.repo, self.repo.rsplit("/", 1)[-1])
                and claim["issue"] == number
            ]
            return statusclaims.issue_ledger_assignment(
                number,
                comments,
                record.get("assignees"),
                own,
                prs,
                self.now,
            )
        return statusclaims.issue_ledger(number, comments, prs, self.now)

    def _login(self) -> str | None:
        if self._account_login is None:
            login = self.gh.account_login()
            self._account_login = login or ""
        return self._account_login or None

    # -- the labels' board half


    # -- the act texts


    # -- one issue's pass


    # -- the assignment form's acts (issue #1460)


    # -- the passes

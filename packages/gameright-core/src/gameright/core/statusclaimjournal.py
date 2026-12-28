"""The claims journal leg, read side (issue #1460,
re-homed GR #1729): the ledger's read of the journal's
claim derivation.

Under GR #1729 a claim is effected programmatically when
the journal event that triggers work on an issue lands —
the worker's start names the issue, and the journal's
own projection (the signal package's ``claiming``)
derives the standing claim from the log in the append's
transaction; the worker's finish, departure or death
releases it. There is no separate claims ledger and no
hand append: this leg once carried the claim act's
``POST /events`` append of ``claim.taken`` /
``claim.released`` events, and that append retired with
the claim gate — the act it served could never honestly
verify a claim it did not take, and under the derivation
the dispatch's start emission is the claim. What stands
here is the read: the serve's composed claims read
(``GET /claims``), one request, answered from the
derivation at the source.

The assignment field on an assignment-form board
carries THAT an issue is held (it names the acting
account, never the holder); the derivation is the
holder record, and ``statusclaims``' assignment reader
judges the field against it. The journal leg is
declared in the status config (``claims_journal:`` —
the door's base URL and the actor); the credential comes
from the surface configured on the machine
(``surfacecredential``, GR #2322), never from a file the
tree carries. A run with no journal declared has no
leg, and the readers name that as the unconfigured half
rather than faking a record.

**The read's shape, stated.** The answer is the
derivation's standing claims, whole — no scan, no
window, no fold of raw events at the consumer — with
its span: the seq the derivation stands through and how
many claims stand. The read is checked against its own
stated count: an answer whose claims fall short of its
span's count is refused whole at this seam, and a
truncated response is a journal problem in plain words,
never a partial read returned as the whole. (The
transfer history stands in GR #1691: the unpaged ask
drew one ~29.5 MB response body at the standing journal
and truncated mid-read; the paged cure failed twice
under live transport. The composed answer is small by
construction — the derivation's rows, not the log.)

MCP classification (see ``gameright.core.mcp.ACCESS``):
the read rides the ledger's reads.
"""
from __future__ import annotations

import http.client
import json
import urllib.error
import urllib.request
from datetime import datetime, timezone

from . import surfacecredential


class JournalProblem(Exception):
    """The journal leg cannot run as declared — named in
    plain words by the caller, never acted past."""


def configured(journal_cfg: dict | None) -> bool:
    """Whether a claims journal leg stands declared."""
    return bool(journal_cfg and journal_cfg.get("url"))


def _signed(actor: str) -> dict:
    """The actor's surface when this machine configures it,
    else the machine's own configured surface."""
    try:
        named = None
        try:
            if surfacecredential.config_path(actor).is_file():
                named = actor
        except surfacecredential.CredentialProblem:
            pass
        return surfacecredential.signed_headers(named)[1]
    except surfacecredential.CredentialProblem as exc:
        raise JournalProblem(f"the claims journal has no surface credential: {exc}") from exc


class Journal:
    """One declared journal leg: reads the serve's
    composed claims read — the journal's claim
    derivation, answered at the source. The ledger and
    the sweep stand on this seam; tests hand them a fake
    with the same method."""

    def __init__(self, url: str, actor: str, signed: dict):
        self.url = url.rstrip("/")
        self.actor = actor
        self._signed = signed

    def _request(
        self, method: str, path: str, body: dict | None = None,
        timeout: float = 30.0,
    ) -> dict:
        data = (
            json.dumps(body).encode("utf-8")
            if body is not None else None
        )
        request = urllib.request.Request(
            self.url + path,
            data=data,
            headers={
                **self._signed,
                "Content-Type": "application/json",
            },
            method=method,
        )
        try:
            with urllib.request.urlopen(
                request, timeout=timeout
            ) as response:
                return json.loads(response.read().decode("utf-8"))
        except (
            urllib.error.URLError, OSError, ValueError,
            http.client.HTTPException,
        ) as exc:
            # HTTPException carries the truncated read
            # (IncompleteRead, GR #1680's specimen): a body
            # that ends before its stated length is a
            # journal problem in plain words at this seam,
            # never a raw transport exception escaping it.
            raise JournalProblem(
                f"the claims journal at {self.url} did not "
                f"answer {method} {path}: {exc}"
            ) from exc

    def standing_claims(self) -> tuple[list[dict], dict]:
        """(standing claims, span): the journal's claim
        derivation as the serve composes it — every claim
        currently standing, oldest first, each normalized
        to the ledger's shape: repo (the journal's form),
        issue, agent (the claim's worker), door, the
        instant it was taken and the seq that effected
        it. The span states what the read covered: the
        seq the derivation stands through and how many
        claims stand. The read is one request and is
        checked against its own stated count — an answer
        short of its count names itself short and refuses
        the read whole, as does a composition that does
        not carry its span."""
        answer = self._request("GET", "/claims")
        if (
            not isinstance(answer, dict)
            or not isinstance(answer.get("claims"), list)
            or not isinstance(answer.get("span"), dict)
        ):
            raise JournalProblem(
                f"the claims journal at {self.url} answered "
                f"the composed claims read without the "
                f"composition's own shape (claims and span): "
                f"{answer!r}"
            )
        served = answer["claims"]
        span: dict = {}
        for key in ("derived_through", "standing_claims"):
            try:
                span[key] = int(answer["span"][key])
            except (KeyError, TypeError, ValueError):
                raise JournalProblem(
                    f"the composed claims answer from "
                    f"{self.url} carries no {key} in its "
                    f"span — the composition does not state "
                    f"what it covered"
                ) from None
        if len(served) != span["standing_claims"]:
            raise JournalProblem(
                f"the composed claims answer from {self.url} "
                f"carried {len(served)} standing claims "
                f"against its stated count "
                f"{span['standing_claims']} (derivation "
                f"through seq {span['derived_through']}) — "
                f"the read names itself short and is "
                f"refused whole"
            )
        claims: list[dict] = []
        for item in served:
            if not isinstance(item, dict):
                continue
            try:
                number = int(item.get("number") or 0)
            except (TypeError, ValueError):
                number = 0
            if not number:
                continue
            taken_at = item.get("taken_at") or 0
            claims.append(
                {
                    "repo": item.get("repo") or "",
                    "issue": number,
                    "agent": item.get("worker") or "",
                    "door": str(item.get("door") or ""),
                    "at": datetime.fromtimestamp(
                        float(taken_at), timezone.utc
                    ),
                    "seq": int(item.get("taken_seq") or 0),
                }
            )
        claims.sort(key=lambda e: e["seq"])
        return claims, span


def open_journal(journal_cfg: dict | None) -> Journal | None:
    """The run's journal leg: a :class:`Journal` when one
    is declared, None when none is — and a
    :class:`JournalProblem` when one is declared but
    cannot run (no surface credential), so the
    caller names the half it cannot perform."""
    if not configured(journal_cfg):
        return None
    return Journal(
        str(journal_cfg.get("url") or ""),
        str(journal_cfg.get("actor") or ""),
        _signed(str(journal_cfg.get("actor") or "")),
    )

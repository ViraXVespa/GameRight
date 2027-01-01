"""The domain claims read (issue #1460, re-homed
GR #1729, crossed to the domain form GR #1959): the
ledger's read of the domain layer's claim derivation.

Under GR #1729 a claim is effected programmatically
when the event that triggers work on an issue lands —
the worker's start names the issue, and the derivation
derives the standing claim from the record in the
append's transaction; the worker's finish, departure or
death releases it. There is no separate claims ledger
and no hand append: this leg once carried the claim
act's append of ``claim.taken`` / ``claim.released``
events, and that append retired with the claim gate —
the act it served could never honestly verify a claim
it did not take, and under the derivation the dispatch's
start emission is the claim. At the cutover (GR #1769)
the derivation crossed to the domain layer, and the
domain serve composes its read (``GET /claims``) from
the settled tables. What stands here is that read: one
request, answered from the derivation at the source.

This leg stood in the journal's form until GR #1959:
it read a composition whose span carried the journal
log's seq, under a ``claims_journal:`` config block.
The domain composition states its span in the domain
layer's own terms — how many claims stand — and this
read takes that form whole; the journal-form read
retired in the crossing, no two generations of the
read standing.

The assignment field on an assignment-form board
carries THAT an issue is held (it names the acting
account, never the holder); the derivation is the
holder record, and ``statusclaims``' assignment reader
judges the field against it. The leg is declared in
the status config (``claims_domain:`` — the domain
serve's base URL and the actor); the credential comes
from the surface configured on the machine
(``surfacecredential``, GR #2322), never from a file
the tree carries. A run with no leg declared has no
read, and the readers name that as the unconfigured
half rather than faking a record.

**The read's shape, stated.** The answer is the
derivation's standing claims, whole — no scan, no
window, no fold of raw events at the consumer — with
its span: how many claims stand. The read is checked
against its own stated count: an answer whose claims
fall short of its span's count is refused whole at
this seam, and a truncated response is a read problem
in plain words, never a partial read returned as the
whole. (The transfer history stands in GR #1691: the
unpaged ask drew one ~29.5 MB response body at the
standing journal and truncated mid-read; the paged
cure failed twice under live transport. The composed
answer is small by construction — the derivation's
rows, not the log.)

MCP classification (see ``gameright.core.mcp.ACCESS``):
the read rides the ledger's reads.
"""
from __future__ import annotations

import http.client
import json
import urllib.error
import urllib.request
from datetime import datetime, timezone

from . import serveroute, surfacecredential


class ReadProblem(Exception):
    """The domain claims read cannot run as declared —
    named in plain words by the caller, never acted
    past."""


def configured(domain_cfg: dict | None) -> bool:
    """Whether a domain claims leg stands declared."""
    return bool(domain_cfg and domain_cfg.get("url"))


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
        raise ReadProblem(f"the domain claims read has no surface credential: {exc}") from exc


class DomainRead:
    """One declared domain leg: reads the domain
    serve's composed claims read — the layer's claim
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
            with serveroute.opener_for(self.url)(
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
            # read problem in plain words at this seam,
            # never a raw transport exception escaping it.
            raise ReadProblem(
                f"the domain serve at {self.url} did not "
                f"answer {method} {path}: {exc}"
            ) from exc

    def standing_claims(self) -> tuple[list[dict], dict]:
        """(standing claims, span): the domain layer's
        claim derivation as the serve composes it — every
        claim currently standing, oldest first, each
        normalized to the ledger's shape: repo, issue,
        agent (the claim's worker), desk (the holder's
        desk), the instant it was taken. The span states
        what the read covered: how many claims stand.
        The read is one request and is checked against
        its own stated count — an answer short of its
        count names itself short and refuses the read
        whole, as does a composition that does not carry
        its span."""
        answer = self._request("GET", "/claims")
        if (
            not isinstance(answer, dict)
            or not isinstance(answer.get("claims"), list)
            or not isinstance(answer.get("span"), dict)
        ):
            raise ReadProblem(
                f"the domain serve at {self.url} answered "
                f"the composed claims read without the "
                f"composition's own shape (claims and span): "
                f"{answer!r}"
            )
        served = answer["claims"]
        span: dict = {}
        for key in ("standing_claims",):
            try:
                span[key] = int(answer["span"][key])
            except (KeyError, TypeError, ValueError):
                raise ReadProblem(
                    f"the composed claims answer from "
                    f"{self.url} carries no {key} in its "
                    f"span — the composition does not state "
                    f"what it covered"
                ) from None
        if len(served) != span["standing_claims"]:
            raise ReadProblem(
                f"the composed claims answer from {self.url} "
                f"carried {len(served)} standing claims "
                f"against its stated count "
                f"{span['standing_claims']} — "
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
                    "desk": str(item.get("desk") or ""),
                    "at": datetime.fromtimestamp(
                        float(taken_at), timezone.utc
                    ),
                }
            )
        claims.sort(key=lambda e: (e["at"], e["issue"]))
        return claims, span


def open_read(domain_cfg: dict | None) -> DomainRead | None:
    """The run's domain leg: a :class:`DomainRead` when
    one is declared, None when none is — and a
    :class:`ReadProblem` when one is declared but
    cannot run (no surface credential), so the
    caller names the half it cannot perform."""
    if not configured(domain_cfg):
        return None
    return DomainRead(
        str(domain_cfg.get("url") or ""),
        str(domain_cfg.get("actor") or ""),
        _signed(str(domain_cfg.get("actor") or "")),
    )

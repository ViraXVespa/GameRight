"""The claims journal leg (issue #1460): the claim act's
append to the signal journal, and the ledger's read of it.

Under the assignment form the Author directed
(2026-12-19), the issue's assignment field carries THAT
an issue is held and the journal's claim events carry
WHO — the journal is the time log, and its claim events
are the only holder record. The claim act is the one
component that knows the agent's name at claim time, so
the act appends its event in the act itself, through the
deployment's publish door (``POST /events``, the
reported-movement path the signal package's own publish
client speaks): a ``claim.taken`` / ``claim.released``
event, reported provenance, the agent named in the
event's ``worker`` field — the journal's standing way of
naming an actor — with the issue and the derived Row in
its refs. The door's token rides the run's environment
(:data:`TOKEN_ENV`), never the config: a credential
stands in the environment, not in a file the tree
carries. The journal leg is declared in the status
config (``claims_journal:`` — the door's base URL and
the actor the token authenticates); a run with no
journal declared has no leg, and the acts name that as
the unconfigured half rather than faking a record.

**The read's bound, stated.** The journal's standing
read surface answers from a sequence forward; there is
no claim-event query over the store (the projection
that would provide one is GR #1565's typed-store
terrain). The ledger therefore reads the claim events
through a bounded window — the newest :data:`SCAN`
events, filtered to the claim kinds — and the read's
span stands in every read's provenance. The safety rule
the bound carries stands in ``statusclaims``: a standing
assignment with fresh board activity but no journal hold
inside the window reads as scan-bounded, and no machinery
acts over it; a fossil clears only when the journal is
silent inside the window AND the board is silent inside
the lapse window.

**The read's transfer unit, stated (GR #1691).** The
read is ONE request: the serve composes the answer —
the window's claim events with their span — and returns
it in a single response (the publish endpoint's
``/claims`` route), so the derivation happens at the
source and no consumer re-folds raw events client-side.
The forms this replaces state why: the unpaged ask
(before GR #1680) drew one ~29.5 MB response body at the
standing journal, and the transfer truncated mid-read
(IncompleteRead at 1.1 MB and at 17.0 MB), so a release
could neither verify nor post; GR #1680's paged cure
walked the window in pages of 1,000 through the tail
surface, which completed on a synthetic journal and
then failed twice under live transport (an
IncompleteRead inside one page, a remote close five
pages in — GR #1691's specimen): fifty requests are
fifty chances for the transport to cut one. The
composed answer is small by construction — the serve
ships only the window's claim events — and it carries
its span and count, so a short read names itself: an
answer whose events fall short of its stated count is
refused whole at this seam, and a truncated response is
a journal problem in plain words, never a partial read
returned as the window. The ledger already judges an
unread journal unverified rather than zero.

MCP classification (see ``gameright.core.mcp.ACCESS``):
the append rides ``status claim``, a **write**; the
read rides the ledger's reads.
"""
from __future__ import annotations

import http.client
import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timezone

TOKEN_ENV = "GAMERIGHT_CLAIMS_JOURNAL_TOKEN"

#: The read's window span, in journal events: the
#: newest this many events are read for claim events.
#: The house journal's claim events are rare against its
#: traffic; the span is a stated bound, not a silent one
#: — every read names the span it actually covered.
SCAN = 50000

CLAIM_KINDS = ("claim.taken", "claim.released")


class JournalProblem(Exception):
    """The journal leg cannot run as declared — named in
    plain words by the caller, never acted past."""


def configured(journal_cfg: dict | None) -> bool:
    """Whether a claims journal leg stands declared."""
    return bool(journal_cfg and journal_cfg.get("url"))


def _token() -> str:
    token = os.environ.get(TOKEN_ENV) or ""
    if not token:
        raise JournalProblem(
            f"no journal token stands in the environment "
            f"({TOKEN_ENV}) — the publish door authenticates "
            "by its per-agent bearer token, and the token "
            "rides the environment, never the config"
        )
    return token


class Journal:
    """One declared journal leg: appends through the
    publish door, reads through the serve's composed
    claims read. The acts and the ledger stand on this
    seam; tests hand them a fake with the same two
    methods."""

    def __init__(self, url: str, actor: str, token: str):
        self.url = url.rstrip("/")
        self.actor = actor
        self._token = token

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
                "Authorization": f"Bearer {self._token}",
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
            # (IncompleteRead, GR #1680's specimen): a page
            # whose body ends before its stated length is
            # a journal problem in plain words at this
            # seam, never a raw transport exception
            # escaping it.
            raise JournalProblem(
                f"the claims journal at {self.url} did not "
                f"answer {method} {path}: {exc}"
            ) from exc

    def append_claim(
        self,
        *,
        kind: str,
        repo: str,
        issue: int,
        agent: str,
        row: str,
        batch: str,
        door: str,
        moment: datetime,
    ) -> dict:
        """Append one claim event naming the agent;
        returns the door's answer (``seq``, ``inserted``).
        The source key is the act's own: repo, issue, kind,
        agent and the act's instant — a re-delivery of the
        same append dedupes at the journal, and no other
        append shares the key."""
        epoch = moment.timestamp()
        refs: dict = {"issue": issue}
        if row:
            refs["row"] = row
        if batch:
            refs["batch"] = batch
        if door:
            refs["door"] = door
        verb = "taken" if kind == "claim.taken" else "released"
        event = {
            "type": kind,
            "occurred_at": epoch,
            "provenance": "reported",
            "source_key": (
                f"claims:{repo}:issue:{issue}:{verb}:"
                f"{agent}:{int(epoch)}"
            ),
            "source_hash": "",
            "repo": repo,
            "sub_contact": self.actor,
            "worker": agent,
            "refs": refs,
            "summary": f"{repo}#{issue}: claim {verb} by {agent}",
            "line": "",
        }
        answer = self._request("POST", "/events", event, timeout=10.0)
        if not isinstance(answer, dict) or "seq" not in answer:
            raise JournalProblem(
                f"the claims journal at {self.url} answered "
                f"the claim append without a sequence: {answer!r}"
            )
        return answer

    def claim_events(self, scan: int = SCAN) -> tuple[list[dict], dict]:
        """(claim events, span): the journal's claim
        events inside the newest ``scan`` events, oldest
        first, each normalized to the ledger's shape —
        repo, issue, agent (the event's worker), the Row
        fields its refs carry, its kind and its instant.
        The span states what the read covered: the seq
        floor, the journal's head, and how many events
        were read. The read is one request (GR #1691):
        the serve composes the window's claim events
        with their span, and the answer is checked
        against its own stated count — an answer short
        of its count names itself short and refuses the
        read whole, as does a composition that does not
        carry its span."""
        answer = self._request("GET", f"/claims?scan={scan}")
        if (
            not isinstance(answer, dict)
            or not isinstance(answer.get("events"), list)
            or not isinstance(answer.get("span"), dict)
        ):
            raise JournalProblem(
                f"the claims journal at {self.url} answered "
                f"the composed claims read without the "
                f"composition's own shape (events and span): "
                f"{answer!r}"
            )
        served = answer["events"]
        span: dict = {}
        for key in ("from_seq", "latest", "scanned", "claim_events"):
            try:
                span[key] = int(answer["span"][key])
            except (KeyError, TypeError, ValueError):
                raise JournalProblem(
                    f"the composed claims answer from "
                    f"{self.url} carries no {key} in its "
                    f"span — the composition does not state "
                    f"what it covered"
                ) from None
        if len(served) != span["claim_events"]:
            raise JournalProblem(
                f"the composed claims answer from {self.url} "
                f"carried {len(served)} claim events against "
                f"its stated count {span['claim_events']} "
                f"(span seq {span['from_seq']}–{span['latest']}) "
                f"— the read names itself short and is "
                f"refused whole"
            )
        events: list[dict] = []
        for item in served:
            if not isinstance(item, dict):
                continue
            event = item.get("event") or {}
            if event.get("type") not in CLAIM_KINDS:
                continue
            refs = event.get("refs") or {}
            try:
                number = int(refs.get("issue") or 0)
            except (TypeError, ValueError):
                number = 0
            if not number:
                continue
            occurred = event.get("occurred_at") or 0
            events.append(
                {
                    "repo": event.get("repo") or "",
                    "issue": number,
                    "agent": event.get("worker") or "",
                    "row": str(refs.get("row") or ""),
                    "batch": str(refs.get("batch") or ""),
                    "door": str(refs.get("door") or ""),
                    "kind": event.get("type"),
                    "at": datetime.fromtimestamp(
                        float(occurred), timezone.utc
                    ),
                    "seq": int(item.get("seq") or 0),
                }
            )
        events.sort(key=lambda e: e["seq"])
        return events, span


def open_journal(journal_cfg: dict | None) -> Journal | None:
    """The run's journal leg: a :class:`Journal` when one
    is declared, None when none is — and a
    :class:`JournalProblem` when one is declared but
    cannot run (no token in the environment), so the
    caller names the half it cannot perform."""
    if not configured(journal_cfg):
        return None
    return Journal(
        str(journal_cfg.get("url") or ""),
        str(journal_cfg.get("actor") or ""),
        _token(),
    )

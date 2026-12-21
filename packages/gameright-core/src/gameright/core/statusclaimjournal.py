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
through a windowed scan — the newest :data:`SCAN`
events, filtered to the claim kinds — and the scan's
span stands in every read's provenance. The safety rule
the bound carries stands in ``statusclaims``: a standing
assignment with fresh board activity but no journal hold
inside the scan reads as scan-bounded, and no machinery
acts over it; a fossil clears only when the journal is
silent inside the scan AND the board is silent inside
the lapse window.

MCP classification (see ``gameright.core.mcp.ACCESS``):
the append rides ``status claim``, a **write**; the
read rides the ledger's reads.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timezone

TOKEN_ENV = "GAMERIGHT_CLAIMS_JOURNAL_TOKEN"

#: The windowed scan's span, in journal events: the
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
    publish door, reads through the tail surface. The
    acts and the ledger stand on this seam; tests hand
    them a fake with the same two methods."""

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
        except (urllib.error.URLError, OSError, ValueError) as exc:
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
        The span states what the scan covered: the seq
        floor, the journal's head, and how many events
        were read."""
        health = self._request("GET", "/health")
        latest = int(health.get("events") or 0)
        floor = max(1, latest - scan + 1)
        answer = self._request("GET", f"/tail?from={floor}")
        served = answer.get("events") or []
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
        span = {
            "from_seq": floor,
            "latest": latest,
            "scanned": len(served),
            "claim_events": len(events),
        }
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

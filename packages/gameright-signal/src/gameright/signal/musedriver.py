"""The Muse driver set for the Surface Adapter (GR #1723):
the first surface's drivers, proving the interface's shape.

Muse's session records stand in the runtime's own store:
the runtime keeps every agent and its transcript items as
tables — ``agent.agents`` for the agents (their births,
their parentage, their state), ``agent.subagent_items``
for a subagent's transcript items, ``agent.context_items``
for a root agent's — and the store stands on the platform's
side by design: it answers through the runtime's own
interface, agent-mediated, with no wire endpoint, file,
CLI, or DSN on the deployment's machine (GR #1310's probe
census, standing as fact on the signal record; the
Author's correction, 2026-12-19). The Author's ruling
(GR #2144, 2026-12-27) settles the read form on it: the
driver reads the runtime's session tables directly,
through that interface; no folder export is built.

The table form replaced a folder form, and the record of
the replacement is part of this statement, per the house's
form that a design statement about the runtime's stores
cites the live read it was proved against. The founding
faces: GR #1723's landing record (PR #1744, merged
2026-12-21) — this driver's first form enumerated the
surface's /agents session folders (``agent-*/sessions/
*.jsonl``), kept a per-file byte cursor, and shaped each
record as a ``surface.record`` event, over the layout the
Author's Q4 answer named. GR #1724's proof record
(PR #1740, merged 2026-12-22) — the Monitor derived a
worker's started, its label, and its activity from live
transcripts over six real session files plus an appended
spawn. The desk's reader census of 2026-12-19 — 11,217
session files standing under ``~/agents``, appends landing
with the acts to the second. Against that ground, tonight's
live reads (2026-12-27, GR #2144's re-grounding, comment
8114619800): ``~/agents`` stands emptied, its entries last
changed 2026-12-22 05:46 UTC; no transcript file stands
under the home tree; the runtime's tables, sampled
read-only through its interface, carry every agent and
item the derivation keys on. The runtime's store changed
form in the window 2026-12-22–27; the folder reader is
struck, not carried beside its replacement — one
generation stands.

What the runtime writes to a folder today —
``~/workspace/agents``, one directory per agent id holding
its backgrounded processes' output (``exec-logs/``) and
saved tool results (``tool-output/``), written as the work
happens — is a live feed of process activity and the
Monitor cycle's wake; it carries no session lifecycle, and
no driver reads it for one. The cycle's wake form stands
on GR #1723's own weighing (its face, comment 7938867647):
filesystem events as the accelerator, the cursor as the
truth — the feed's writes wake the cycle, and the kept
frontier, never the event, states what has been read.

The ingestion driver therefore takes a row source: the
transport that carries the runtime interface's answers in
the deployment's form — in the live cycle, the rows an
agent stages through that interface; in tests, a fixture.
Through it the driver reads the agents born past its
watermark and each known agent's items past its per-agent
sequence frontier, and shapes each as the record the
Monitor's derivation (GR #1724) consumes: a session
header synthesized from the agent's birth, and one item
record per transcript item, field for field (source,
seq, row_created_at, the parsed item, its stamp). A
subagent's transcript keys on its agent id — its
``session_id`` stands NULL in the store, and the agent
id is the identity the spawn record's output names, so
the join the Monitor derives is the store's own key.
The record's identity keys the ingestible event, so the
same record read twice keys identically and the journal
takes it once. What a record *means* is not this
driver's: the lifecycle the Monitor derives from session
data is GR #1724's build on this shape.

The realization driver makes a journal event into the
notice form addressed to the Muse session the event's
refs name, where they name one: the predictable shape the
Realizer (GR #1725) turns into agentic responses.
"""

from __future__ import annotations

import datetime

from .envelope import make_event
from .surfaceadapter import (
    IngestionDriver, RealizationDriver, SurfaceAdapter, SurfaceNotice,
    register_driver,
)

SURFACE = "muse"


def _epoch_of(ts) -> float | None:
    if not ts:
        return None
    try:
        return datetime.datetime.fromisoformat(str(ts)).timestamp()
    except ValueError:
        return None


def _iso_of(epoch: float) -> str:
    return datetime.datetime.fromtimestamp(
        epoch, datetime.timezone.utc).isoformat()


class RowSource:
    """The transport the table driver reads through: the
    runtime interface's answers, in the deployment's form.
    ``agents_since`` returns the agent rows born after the
    watermark (each a dict carrying at least ``agent_id``
    and ``created_at`` as epoch seconds); ``items``
    returns one agent's transcript item rows past its
    sequence frontier, in sequence order (each a dict
    carrying ``seq``, ``source``, ``item`` — the parsed
    item — ``row_created_at`` as epoch seconds, and
    ``created_at`` as the row's stamp). A source answers
    only the ground asked for; the driver keeps the
    frontier."""

    def agents_since(self, watermark: float) -> list[dict]:
        raise NotImplementedError

    def items(self, agent_id: str, after_seq: int) -> list[dict]:
        raise NotImplementedError


class ClaudeTableIngestion(IngestionDriver):
    """The Muse surface's inbound driver: the runtime's
    session tables, read through a row source — the agents
    born past the kept watermark, and each known agent's
    items past its kept sequence frontier."""

    surface = SURFACE

    def __init__(self, source: RowSource):
        self.source = source

    def read(self, cursor):
        """New records across the store: a session header
        for each agent born past the watermark, then every
        known agent's items past its frontier. The cursor
        is ``{"watermark": epoch, "agents": {agent_id:
        birth epoch}, "seq": {agent_id: last seq}}`` — the
        frontier a process persists beside its deployment
        and hands back at start. Headers precede items in
        the batch, so a session's birth stands before its
        items are read against it."""
        cursor = dict(cursor or {})
        watermark = float(cursor.get("watermark") or 0.0)
        agents = dict(cursor.get("agents") or {})
        seqs = dict(cursor.get("seq") or {})
        headers = []
        for row in self.source.agents_since(watermark):
            agent_id = str(row["agent_id"])
            born = float(row["created_at"])
            if agent_id not in agents:
                agents[agent_id] = born
                headers.append({
                    "agent": agent_id, "session": agent_id, "at": 0,
                    "record": {
                        "type": "session_header",
                        "session_id": agent_id, "agent_id": agent_id,
                        "created_at": _iso_of(born),
                    },
                })
            watermark = max(watermark, born)
        raw_records = list(headers)
        for agent_id in sorted(agents):
            after = int(seqs.get(agent_id, -1))
            for row in self.source.items(agent_id, after):
                seq = int(row["seq"])
                raw_records.append({
                    "agent": agent_id, "session": agent_id, "at": seq,
                    "record": {
                        "type": "item",
                        "seq": seq,
                        "source": str(row.get("source") or ""),
                        "row_created_at": row.get("row_created_at"),
                        "created_at": row.get("created_at") or "",
                        "item": row.get("item") or {},
                    },
                })
                seqs[agent_id] = max(int(seqs.get(agent_id, -1)), seq)
        cursor = {"watermark": watermark, "agents": agents, "seq": seqs}
        return raw_records, cursor

    def make_ingestible(self, raw, now: float):
        record = raw["record"]
        item = record.get("item")
        item_type = item.get("type", "") if isinstance(item, dict) else ""
        record_type = str(record.get("type", ""))
        seq = record.get("seq")
        seq_key = str(seq) if seq is not None else f"@{raw['at']}"
        identity = {
            "agent": raw["agent"], "session": raw["session"],
            "seq": seq_key, "type": record_type, "item_type": item_type,
            "created_at": record.get("created_at", ""),
        }
        occurred = _epoch_of(record.get("created_at"))
        return make_event(
            "surface.record",
            occurred_at=occurred if occurred is not None else now,
            observed_at=now, provenance="observed",
            source_key=f"muse:{raw['agent']}:{raw['session']}:{seq_key}",
            source_record=identity, ingress=SURFACE,
            refs={"surface": SURFACE, "agent": raw["agent"],
                  "session": raw["session"], "record_type": record_type,
                  "item_type": item_type},
            summary=f"Muse session {raw['session'][:8]} record {record_type}"
                    + (f" ({item_type})" if item_type else ""),
        )


class StagedRowsSource(RowSource):
    """A row source over rows staged as one JSON document
    — the live cycle's form: the waking agent reads the
    runtime's tables through the runtime's interface and
    stages the delta (``{"agents": [...], "items":
    {agent_id: [...]}}``) where the deployment's runner
    reads it. The stage is a transport, never a store: it
    carries only the ground the cycle has not yet read,
    and the driver's cursor is the frontier of record."""

    def __init__(self, stage: dict):
        self._agents = list(stage.get("agents") or [])
        self._items = dict(stage.get("items") or {})

    def agents_since(self, watermark: float) -> list[dict]:
        return [row for row in self._agents
                if float(row["created_at"]) > watermark]

    def items(self, agent_id: str, after_seq: int) -> list[dict]:
        rows = [row for row in self._items.get(agent_id, [])
                if int(row["seq"]) > after_seq]
        return sorted(rows, key=lambda row: int(row["seq"]))


class ClaudeRealization(RealizationDriver):
    """The Muse surface's outbound driver: a journal event
    becomes a notice for the session its refs name, where
    they name one — the form the Realizer answers."""

    surface = SURFACE

    def make_surface(self, event):
        target = str(event.refs.get("session") or event.refs.get("agent") or "")
        return SurfaceNotice(
            surface=SURFACE, kind="notify", event_type=event.type,
            summary=event.summary, refs=dict(event.refs), target=target)


def factory(source=None, journal=None, deliver=None, cursor=None,
            **_ignored) -> SurfaceAdapter:
    """The Muse surface's Adapter: this driver set under the
    one app — the registration ``adapter_for`` builds from.
    The ingestion half reads the runtime's session tables
    through the given row source, and stands only where a
    source is named: a caller after the realization half
    alone (the Realizer) builds the adapter without one,
    the app's standing either-half shape. A deployment
    after the ingestion half names its source — through
    ``build_monitor``, where the source is not optional."""
    return SurfaceAdapter(
        SURFACE,
        ingestion=ClaudeTableIngestion(source) if source is not None else None,
        realization=ClaudeRealization(),
        journal=journal, deliver=deliver, cursor=cursor)


register_driver(SURFACE, factory)

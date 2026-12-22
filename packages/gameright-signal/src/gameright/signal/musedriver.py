"""The Muse driver set for the Surface Adapter (GR #1723):
the first surface's drivers, proving the interface's shape.

Muse's session data stands on disk as folders under one
root: ``agent-<agent_id>/sessions/<session_id>.jsonl`` — one
transcript per session, appended live. The layout is the one
the runtime source (``runtime_source``) reads for worker
records, and the one the Author's Q4 answer names: "on Muse
all of the info the monitor needs for ingestion are in your
/agents folder and are folders for individual sessions."

The ingestion driver reads new transcript lines past a
per-file byte cursor and makes each record ingestible as a
``surface.record`` envelope event. The record's own identity
— agent, session, and the record's seq where it carries one
(the line's byte offset where it does not) — keys the
event, so the same record read twice keys identically and
the journal takes it once. What a record *means* is not
this driver's: the lifecycle the Monitor derives from
session data is GR #1724's build on this shape. The driver
makes records ingestible, whole and keyed, and no more —
the Monitor's stated division from the source's, carried
onto the driver form.

The realization driver makes a journal event into the
notice form addressed to the Muse session the event's
refs name, where they name one: the predictable shape the
Realizer (GR #1725) turns into agentic responses.
"""

from __future__ import annotations

import datetime
import json
from pathlib import Path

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


class ClaudeIngestion(IngestionDriver):
    """The Muse surface's inbound driver: session folders
    under one root, read incrementally per file."""

    surface = SURFACE

    def __init__(self, root=None):
        self.root = Path(root) if root else Path.home() / "agents"

    def _session_files(self) -> list[Path]:
        if not self.root.is_dir():
            return []
        return sorted(self.root.glob("agent-*/sessions/*.jsonl"))

    def read(self, cursor):
        """New complete lines across every session file.
        The cursor is ``{relative path: byte offset}``; only
        ground past a line's terminating newline is consumed,
        so a torn final line is read whole when it completes.
        A file that shrank below its offset is re-read from
        its start — its records key identically, so the
        journal still takes each once."""
        cursor = dict(cursor or {})
        raw_records = []
        for path in self._session_files():
            rel = str(path.relative_to(self.root))
            offset = int(cursor.get(rel, 0))
            try:
                data = path.read_bytes()
            except OSError:
                continue
            if offset > len(data):
                offset = 0
            chunk = data[offset:]
            last_nl = chunk.rfind(b"\n")
            if last_nl < 0:
                cursor[rel] = offset
                continue
            complete = chunk[: last_nl + 1]
            line_at = offset
            for line in complete.splitlines():
                if line.strip():
                    try:
                        record = json.loads(line)
                    except ValueError:
                        record = None
                    if isinstance(record, dict):
                        raw_records.append({
                            "agent": path.parent.parent.name.removeprefix("agent-"),
                            "session": path.stem,
                            "at": line_at,
                            "record": record,
                        })
                line_at += len(line) + 1
            cursor[rel] = offset + len(complete)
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


def factory(root=None, journal=None, deliver=None, cursor=None) -> SurfaceAdapter:
    """The Muse surface's Adapter: this driver set under the
    one app — the registration ``adapter_for`` builds from."""
    return SurfaceAdapter(
        SURFACE, ingestion=ClaudeIngestion(root),
        realization=ClaudeRealization(),
        journal=journal, deliver=deliver, cursor=cursor)


register_driver(SURFACE, factory)

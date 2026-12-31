"""The Surface Monitor's runtime leg (GR #2785, the
design in design/signal-pieces-surface-monitor-stores.md
as restated by GR #2673): the runtime's own agent records,
read for lifecycle — existence, status, and the
termination moment each record carries at its terminal
transition — joined to the filesystem leg by agent id.

The records stand in the runtime's own store, whose
schema is internal, not a published surface, and can move
under a deployment. The leg carries that caution in its
form:

- **The schema check is deployment-triggered.** At the
  boot/update event the house already detects — the
  trigger this module reads as a stamp (the boot's own
  id, and a deployment stamp file where the deployment
  names one; the runtime's restart record is the second
  form, carried by the deployment's stamp where it
  stands) — the leg re-verifies the fields it joins on
  against the new deployment's store before its reads
  count again. Between checks it reads on the verified
  schema. No timer, no per-read defensive check, no
  polling: the check runs when the stamp changes, and
  again while the leg stands down, so a cure is taken up
  at the next cycle that reads it.
- **A failed check stands the leg in its named
  silence** — ``standing()`` states the leg is down, with
  the change that caused it and the ground — never as a
  wrong standing inferred from a partial read. While the
  leg stands down it states no records at all: the
  derivation closes nothing on its word.

A records source is any object carrying
``read_records()`` — the deployment names its own (a
file the deployment's export writes, in the record's own
shape). Each record carries the four joined fields:
``agent_id`` and ``status`` as text, ``created_at`` and
``updated_at`` as epoch seconds; the terminal statuses
are the runtime's own four — completed, shutdown,
errored, interrupted — and a record's termination moment
is its ``updated_at``, the stamp its terminal transition
wrote.

A record may carry a fifth joined field where the
export states it (GR #2825): ``parent_agent_id``, the
agent that dispatched it — the lineage the desk
resolution reads. The check verifies its kind where it
stands (text, or null for a root), and a record carrying
it in a wrong kind is refused as the other joined fields
are refused. A record stating no parent states no
lineage: the leg's root walk answers from the records
that stand, and an agent no record names has no lineage
here.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

__all__ = [
    "REQUIRED_FIELDS",
    "TERMINAL_STATUSES",
    "DbRuntimeSource",
    "DictRuntimeSource",
    "JsonRuntimeSource",
    "RuntimeLeg",
    "RuntimeRecord",
    "SchemaBreak",
    "boot_stamp",
    "deployment_stamp",
]

#: The fields the leg joins on: the schema check verifies
#: exactly these, present and of their kinds, before the
#: leg's reads count.
REQUIRED_FIELDS = ("agent_id", "status", "created_at", "updated_at")

#: The runtime's terminal statuses: a record carrying one
#: stands ended, its updated_at the ending's moment.
TERMINAL_STATUSES = frozenset(
    {"completed", "shutdown", "errored", "interrupted"})


class SchemaBreak(Exception):
    """The records a source states do not carry the
    schema the leg joins on — the leg's named silence is
    built from this one's statement."""


@dataclass(frozen=True)
class RuntimeRecord:
    agent_id: str
    status: str
    created_at: float
    updated_at: float
    #: The dispatching agent, where the record states
    #: one (GR #2825): the lineage's one step, read by
    #: the leg's root walk. None where the record states
    #: no parent — a root, or a record the export carries
    #: without the field.
    parent_agent_id: str | None = None

    @property
    def terminal(self) -> bool:
        return self.status in TERMINAL_STATUSES

    @property
    def terminated_at(self) -> float | None:
        return self.updated_at if self.terminal else None


def _record_of(raw, where: str) -> RuntimeRecord:
    if not isinstance(raw, dict):
        raise SchemaBreak(f"{where}: a record stands that is "
                          f"not a mapping")
    missing = [f for f in REQUIRED_FIELDS if f not in raw]
    if missing:
        raise SchemaBreak(
            f"{where}: record(s) stand without the joined "
            f"field(s): {', '.join(missing)}")
    agent_id, status = raw["agent_id"], raw["status"]
    if not isinstance(agent_id, str) or not agent_id:
        raise SchemaBreak(f"{where}: agent_id stands not as text")
    if not isinstance(status, str) or not status:
        raise SchemaBreak(f"{where}: status stands not as text")
    try:
        created = float(raw["created_at"])
        updated = float(raw["updated_at"])
    except (TypeError, ValueError):
        raise SchemaBreak(
            f"{where}: created_at/updated_at stand not as "
            f"epoch seconds") from None
    parent = raw.get("parent_agent_id")
    if parent is not None and not isinstance(parent, str):
        raise SchemaBreak(
            f"{where}: parent_agent_id stands not as text "
            f"or null")
    return RuntimeRecord(agent_id, status, created, updated,
                         parent)


def verify_schema(raw_records, where: str) -> dict[str, RuntimeRecord]:
    """The schema check itself: every record the source
    states carries the joined fields in their kinds, or
    the check fails whole — a partial read states no
    standing. An empty population verifies nothing and
    fails as such: the fields stand unverified, and the
    leg does not read on an unverified schema."""
    records = {}
    for raw in raw_records:
        record = _record_of(raw, where)
        records[record.agent_id] = record
    if not records:
        raise SchemaBreak(
            f"{where}: no records stand to verify the "
            f"schema against")
    return records


class DictRuntimeSource:
    """A source standing in memory — a specimen's form,
    and any deployment whose export hands records over
    in-process."""

    def __init__(self, records=()):
        self._records = list(records)

    def set_records(self, records) -> None:
        self._records = list(records)

    def read_records(self):
        return list(self._records)


class JsonRuntimeSource:
    """A source standing as a file the deployment names:
    a JSON list of records, or one record per line
    (JSONL). A file that does not stand, or does not
    parse, is a schema break — the leg states its
    silence rather than reading a store it cannot see."""

    def __init__(self, path):
        self.path = Path(path)

    def read_records(self):
        try:
            text = self.path.read_text()
        except OSError as exc:
            raise SchemaBreak(
                f"{self.path}: the records file does not "
                f"stand ({exc.strerror or exc})") from None
        text = text.strip()
        if not text:
            return []
        try:
            parsed = json.loads(text)
        except ValueError:
            parsed = None
        if isinstance(parsed, list):
            return parsed
        records = []
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except ValueError:
                raise SchemaBreak(
                    f"{self.path}: a records line stands "
                    f"that does not parse") from None
        return records


class DbRuntimeSource:
    """A source standing in the layer's own database
    (Step 5's crossing, Step 6e's cutover — GR #2983,
    GR #2993): the deployment's export still lands its
    records in a file the runtime writes, and that file
    stands as ingress alone; the record this leg reads
    is the table (``deployment.runtime_records``, in
    the same database the Monitor connects to). Each
    read first lands the export's current records into
    the table whole — one transaction, the population
    replaced, never appended — then reads the table's
    rows in their standing order. An export that does
    not stand, or a landing that fails, is a schema
    break in the leg's named-silence form: the leg
    states no standing from a population it could not
    land whole."""

    def __init__(self, connect, export_source):
        self._connect = connect
        self._export = export_source

    def read_records(self):
        try:
            exported = self._export.read_records()
        except SchemaBreak:
            raise
        except Exception as exc:
            raise SchemaBreak(
                f"the runtime export did not read: {exc}"
            ) from None
        try:
            import psycopg
            from psycopg.types.json import Json
        except ImportError:
            raise SchemaBreak(
                "psycopg is not installed — the cure is "
                "the postgres extra "
                "(gameright-signal[postgres])") from None
        try:
            db = self._connect()
        except Exception as exc:
            raise SchemaBreak(
                f"the runtime records' database did not "
                f"open: {exc}") from None
        try:
            with db.transaction():
                db.execute(
                    "DELETE FROM deployment.runtime_records")
                rows = [
                    (position,
                     raw.get("agent_id")
                     if isinstance(raw, dict) else None,
                     raw.get("status")
                     if isinstance(raw, dict) else None,
                     Json(raw))
                    for position, raw in enumerate(exported)
                ]
                with db.cursor() as cur:
                    cur.executemany(
                        "INSERT INTO deployment.runtime_records"
                        " (position, agent_id, status, record)"
                        " VALUES (%s, %s, %s, %s)", rows)
            landed = db.execute(
                "SELECT record FROM deployment.runtime_records"
                " ORDER BY position").fetchall()
        except Exception as exc:
            raise SchemaBreak(
                f"the runtime records did not land: {exc}"
            ) from None
        finally:
            db.close()
        return [row[0] for row in landed]


def boot_stamp() -> str:
    """This boot's own id, where the platform states one
    — the deployment-change trigger's first form: a VM
    replacement is a boot, and the boot is already a
    detected event (the boot-recovery acts run on it)."""
    try:
        return Path("/proc/sys/kernel/random/boot_id") \
            .read_text().strip()
    except OSError:
        return ""


def deployment_stamp(stamp_path=None, *, boot: str | None = None):
    """The trigger as a callable stamp: the boot id, and
    a deployment stamp file's own stamp where the
    deployment names one (its content, else its mtime) —
    the file a deployment update or a runtime restart
    rewrites, so either event moves the stamp and the
    leg re-verifies before its reads count again."""
    boot_id = boot_stamp() if boot is None else boot
    path = Path(stamp_path) if stamp_path else None

    def stamp() -> str:
        parts = [boot_id]
        if path is not None:
            try:
                parts.append(path.read_text().strip()[:128])
            except OSError:
                try:
                    parts.append(f"mtime:{path.stat().st_mtime}")
                except OSError:
                    parts.append("stamp-absent")
        return "|".join(parts)

    return stamp


class RuntimeLeg:
    """The leg itself: a records source read under a
    deployment-triggered schema check. ``refresh()`` runs
    the check where the trigger's stamp has moved (and
    while the leg stands down, so a cure is taken up);
    ``records()`` states the verified population, or
    nothing while the leg stands down; ``standing()``
    states the named silence, or None while the leg
    stands."""

    def __init__(self, source, *, trigger=None, where="runtime records"):
        self.source = source
        self.trigger = trigger or deployment_stamp()
        self.where = where
        self._verified_stamp: str | None = None
        self._records: dict[str, RuntimeRecord] = {}
        self._down: str | None = None

    def refresh(self) -> bool:
        """Run the schema check where it stands owed.
        Returns True where the leg stands verified."""
        stamp = self.trigger()
        if self._down is None and stamp == self._verified_stamp:
            return True
        try:
            records = verify_schema(
                self.source.read_records(), self.where)
        except SchemaBreak as exc:
            self._down = (
                f"runtime leg down: the schema check failed "
                f"at the deployment change ({stamp}): {exc} "
                f"— the leg states no standing until it is "
                f"cured")
            self._records = {}
            return False
        self._records = records
        self._verified_stamp = stamp
        self._down = None
        return True

    def standing(self) -> str | None:
        """The leg's named silence where it stands down,
        after the check it owes has run; None while the
        leg stands."""
        self.refresh()
        return self._down

    def records(self) -> dict[str, RuntimeRecord]:
        """The verified population by agent id — empty
        while the leg stands down, so a partial or
        unverified read closes nothing."""
        if not self.refresh():
            return {}
        # Between checks the leg reads on the verified
        # schema: the population re-reads each cycle, its
        # fields already verified at the check; a record
        # that has lost a joined field since is refused
        # singly, never read as a standing.
        try:
            fresh = self.source.read_records()
        except SchemaBreak:
            return dict(self._records)
        out = {}
        for raw in fresh:
            try:
                record = _record_of(raw, self.where)
            except SchemaBreak:
                continue
            out[record.agent_id] = record
        self._records = out
        return dict(out)

    def record(self, agent_id: str) -> RuntimeRecord | None:
        return self.records().get(agent_id)

    def root_of(self, agent_id: str,
                records: dict | None = None) -> str | None:
        """The lineage's root for one agent (GR #2825):
        the highest ancestor the verified population
        names, walked over the records' parent fields.
        The root may stand outside the population — a
        desk's root agent need not be an exported record
        for its seats' chains to name it — so the walk
        answers the last id the chain states, the parent
        a record names whose own record does not stand.
        A cycle in the stated parents answers the id the
        walk first revisits, never a loop. None where no
        record names the agent at all: no lineage stands
        for it here. While the leg stands down the
        population is empty and this answers None, as
        every read does. ``records`` hands the walk a
        population the caller already read — a cycle
        that walks many agents reads the source once,
        not once per walk."""
        if records is None:
            records = self.records()
        if agent_id not in records:
            return None
        seen = {agent_id}
        current = agent_id
        while True:
            record = records.get(current)
            if record is None or not record.parent_agent_id:
                return current
            parent = record.parent_agent_id
            if parent in seen:
                return current
            seen.add(parent)
            current = parent

"""The runtime intake (GR #1882): the bounded form's
own mechanism — a runtime seat's end lands its
terminal write without depending on the seat's own
emission.

The launcher (``domainlaunch``, GR #1822) covers the
processes the house calls: it holds the process, so
its observed exit is a write in the act. A runtime
seat is not a process the house calls — the runtime
spawns it, and the house cannot wrap the spawn. What
the runtime itself carries about a seat's end, in its
own writing, is the bounded form's signal:

- **The finish stands in the parent's record.** The
  runtime writes a completion handoff into the
  parent's transcript at the child's true finish; the
  runtime source (``runtime_source``) reads the
  header's fields and nothing else, and the runtime
  adapter (``runtimeadapter``) derives the seat's
  ``worker.finished`` from it, at the finish's own
  moment.
- **The death stands in the seat's own silence.** A
  seat's transcript gains an item as it works; its
  last own item is its heartbeat. A seat that ends
  with no handoff — its turn closed early, a stop it
  never resumed, a session gone — leaves the
  heartbeat standing still, and past the declared
  interval the adapter derives ``worker.heartbeat_missed``
  from the silence. That derivation is the runtime's
  one path for death, as the source states it.

This module is those derivations' landing on the
domain layer: the adapter run with no journal sink,
its events routed by this intake — the lifecycle
forms through the write side's event writer, as the
domain serve routes a publication; the heartbeat's
miss turned into the terminal write itself, in the
launcher's own form (``DomainWriter.worker_exit``):
the row stands ``died`` with its exit state, the
Job closed as died, the claims cleared, the wake
row landed — in the write's own transaction, as
every write in this layer lands. The exit state
names what the record states about the end: where
a flag stop stands open for the seat, the stop's
species — a seat stopped on a flag lands the same
write, its manner named from the stop's own row;
otherwise the silence itself, with the last sign of
life it stood at.

Two guards stand in the intake, both read off the
domain row before the write:

- **A terminal row takes no second write.** A seat
  whose row already stands finished or died — its
  own emission landed first, or an earlier poll's
  write — is landed nothing: the mechanism lands
  nothing twice, and an ordinary finish stands
  exactly as it stands today.
- **A parked seat is not a dead one.** A seat
  standing open with its relay flag set (GR #1821)
  is parked by its own act, hanging on the answer
  it asked for; its transcript's silence is the
  park, not an ending, and no death lands for it.
  Its ending, when it comes, arrives by the same
  paths as any seat's — its own finish, or the
  silence after its park clears.

The intake's cadence is the adapter's standing one —
the deployment drives the poll, as it drives the
adapter of record — and no new timed mechanism
stands here: the poll reads the runtime's own
records, and each derivation lands in the act it is
derived. The noticing (GR #1822) stands unchanged
behind the cure, the guard for whatever the
runtime's records themselves cannot state.
"""

from __future__ import annotations

from datetime import datetime, timezone

from .domainwrite import DomainWriter

#: The lifecycle forms the intake routes through the
#: write side's event writer — the domain serve's own
#: routing set for a worker publication.
_LIFECYCLE = (
    "worker.started",
    "worker.finished",
    "worker.departed",
    "worker.died",
    "worker.flag_stopped",
    "worker.flag_cleared",
)


class DomainRuntimeIntake:
    """The runtime adapter's derivations, landed on
    the domain layer over one connection. The adapter
    is the caller's — built over the runtime source
    and the deployment's emissions file, with no sink:
    this intake is where its events land. The writer
    is this module's pen, as the launcher's is."""

    def __init__(self, db, adapter):
        self.db = db
        self.adapter = adapter
        self.writer = DomainWriter(db)

    def poll(self, now: float) -> tuple[list[str], list[str]]:
        """One poll of the runtime's records, landed.
        Returns ``(writes, unlanded)`` in the domain
        serve's routing shape: the writes performed,
        and the derived types this intake holds no
        landing for, named — nothing derived is
        silently dropped."""
        writes: list[str] = []
        unlanded: list[str] = []
        for event in self.adapter.poll(now):
            etype = str(event.type)
            if etype == "worker.heartbeat_missed":
                writes.extend(self._land_death(event))
            elif etype in _LIFECYCLE:
                writes.extend(
                    self.writer.worker_event(event.to_dict()))
            else:
                unlanded.append(etype)
        return writes, unlanded

    def _land_death(self, event) -> list[str]:
        """A heartbeat's miss, landed as the seat's
        terminal write — or nothing, where the row
        already stands terminal or the seat stands
        parked on the relay. The read closes its own
        transaction before the write: the judgment and
        the write are two acts, and no transaction
        stands open between them."""
        name = str(event.worker or "")
        if not name:
            return []
        row = self.db.execute(
            "SELECT standing, direction_relay_id FROM workers"
            " WHERE name = %s ORDER BY id LIMIT 1",
            (name,),
        ).fetchone()
        self.db.rollback()
        if row is None:
            # No row stands under the name: the seat's
            # start never landed here, and a death write
            # for a worker the record never opened would
            # mint the worker in its death — the noticing
            # names such rows; this write does not.
            return []
        standing, relay_id = row[0], row[1]
        if standing != "open" or relay_id is not None:
            return []
        exit_state = self._exit_state(name, event)
        return self.writer.worker_exit(
            name, died=True, exit_state=exit_state,
            at=float(event.occurred_at or 0.0))

    def _exit_state(self, name: str, event) -> str:
        """The death's exit state, in the row's plain
        words: the standing open flag stop's species
        where one stands — the stop is the record's
        own statement of how the seat ended — and
        otherwise the silence, with the last sign of
        life the derivation stood at."""
        row = self.db.execute(
            "SELECT f.species FROM flag_stops f"
            " JOIN workers w ON w.id = f.worker_id"
            " WHERE w.name = %s AND f.cleared_at IS NULL"
            " ORDER BY f.stopped_at DESC LIMIT 1",
            (name,),
        ).fetchone()
        self.db.rollback()
        if row is not None:
            return f"flag stop: {row[0]}"
        refs = event.refs or {}
        last = refs.get("last_heartbeat")
        if last:
            moment = datetime.fromtimestamp(
                float(last), timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            return f"heartbeat missed — last sign of life {moment}"
        return "heartbeat missed"


__all__ = ["DomainRuntimeIntake"]

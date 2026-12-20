"""The departure derivation (GR #1584): a NOTIFY subscriber
of the signal store that disconnects without a graceful exit
stands journaled by the store itself — one ``worker.departed``
entry naming the departed client, addressed to its
desk/Orchestrator, its unexpectedness verified, never assumed.

The occasion is the unexpected-stale-worker class in its
store form. A consumer of the Postgres journal LISTENs
(``PostgresJournal.subscribe``); the store is the only
witness of that connection's life — Postgres forgets a
backend the moment it disconnects, and no other record
anywhere names the session. A subscriber whose process died
— killed, crashed, its host lost — left nothing behind: its
worker lifecycle stood open in every derivation, to be
closed later by inference from some other record's evidence
(the board's, the runtime's), or not closed at all (the
census classes GR #1419 named, and the seat-liveness errors
in both directions since). This module is the store keeping
its own witness: the departure is a primary record the
derivations read, not an absence they age.

The stated form:

- **The registry.** Subscribing through the store records
  the subscription in the store's own registry (the
  ``subscriptions`` table in the journal's database,
  journal_postgres.py): the listening backend's pid and
  start moment, the address and port the server holds for
  it, the moment it subscribed, and the identity the
  subscriber declared — its client name and its desk. The
  backend's start moment rides along because pids are
  reused: a pid standing under a different start is a
  different backend, and the original is gone.
- **The graceful mark.** A subscription that ends in order
  — its consumer finished, stood down, or closed the
  subscription — marks its own registry row stood-down as
  it closes. The mark is the port/address-side fact the
  issue names: a row carrying it is a client that exited
  gracefully, and it writes no entry.
- **The verification.** A row still standing whose backend
  no longer stands in the server's activity is a candidate,
  and a candidate is verified two ways before anything is
  written, in the issue's own alternatives: the registry
  row carries no stand-down mark (the port/address route),
  and the journal holds no finishing route for the client
  at or after its subscription — a ``worker.finished``
  naming it (the journal route). Either grace standing,
  no entry is written; the row closes as graceful, with
  the route that verified it the caller's to record.
- **The entry.** One per subscription, ever: its source
  key is the registry row's identity, so a noting that
  re-derives a departure the journal already holds appends
  a duplicate the journal itself refuses. The entry names
  the client (its ``worker``), is addressed to its desk
  (its ``sub_contact``), and carries the connection's
  facts and the verification in its record — the desk
  reads what departed, from where, and how the store
  knows it was not a stand-down.
- **The readers.** The pool-staffing derivation
  (staffing.py) ends a worker's open lifecycle on this
  entry as on a finish: the open set reads departures
  from these entries, not from absences. A departed
  worker's claim is not this entry's to release — the
  hold and its lapse stand as GR #1460's claims form
  states them; the entry is the addressed record the
  desk and the next seat read, at the exit's own moment
  rather than at the lapse's.

Emission is the store's act: ``PostgresJournal``'s noting
reads the registry and the server's activity, verifies,
appends through its own append path (chain, dedupe,
NOTIFY — a departure wakes the chain's listeners by the
chain's own mechanism), and closes the rows it resolved.
This module computes; it holds no connection. The noting
rides the reconciler family's cycle through the
``signal departures`` command, in the figure pass's form:
a report run appends nothing; under ``--apply`` the
noting lands.

The derivation reads no typed table (GR #1643's record:
the typed store stands partial — most open issues hold no
row in it — and a derivation standing on it would stand
silently wrong about what the store cannot see). Its
primaries are the store's own witness records, each
complete for the fact it states: the registry the store
writes at subscribe time, the server's activity (complete
for this database's backends by construction), and the
journal's movements record. The one boundary stands
stated: a subscription not taken through the store's
``subscribe`` — a raw LISTEN the registry never recorded
— is a departure the noting cannot journal, because it
never witnessed the session standing. The entry is
written only for subscriptions the registry holds.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .envelope import Event, make_event

#: The derivation's marks on the events it builds. The
#: provenance is the family's; the ingress names the
#: writer — the store itself, keeping its own witness.
PROVENANCE = "derived"
INGRESS = "store"

#: The departure entry's type, and the finishing route the
#: journal-side verification reads: a client whose journal
#: holds its finish at or after its subscription exited
#: by its own record, whatever its connection did.
DEPARTED = "worker.departed"
FINISHED = "worker.finished"


@dataclass
class DeparturePass:
    """One noting's reading: the departures verified (each
    a registry row and the entry it earns), and the rows
    the journal route verified graceful — no entry, closed
    as graceful by the caller."""

    departures: list = field(default_factory=list)  # [(row, Event)]
    graced: list = field(default_factory=list)      # [row]


def open_subscriptions(rows: list[dict]) -> list[dict]:
    """The noting's candidates in registry rows as the
    store reads them: every row not yet ended, in
    subscription order. An ended row — stood down,
    departed, or verified graceful — is closed business
    the noting does not re-open."""
    return [row for row in rows if not row.get("ended_at")]


def departure_event(row: dict, now: float) -> Event:
    """One ``worker.departed`` for a verified departure:
    the store's own entry for a subscriber that
    disconnected without a graceful exit."""
    client = row.get("client") or ""
    desk = row.get("desk") or ""
    return make_event(
        DEPARTED,
        occurred_at=now,
        observed_at=now,
        provenance=PROVENANCE,
        source_key=f"departure:{row.get('id')}",
        source_record={
            "client": client,
            "desk": desk,
            "backend_pid": row.get("backend_pid"),
            "client_addr": row.get("client_addr") or "",
            "client_port": row.get("client_port"),
            "subscribed_at": row.get("subscribed_at"),
            "verification": (
                "no graceful exit stands: the subscription's "
                "registry row carries no stand-down mark, and "
                "the journal holds no worker.finished for the "
                "client at or after its subscription "
                "(GR #1584)"),
            "form": "departure derivation — the store "
                    "journals a subscriber that disconnected "
                    "without a graceful exit (GR #1584)",
        },
        ingress=INGRESS,
        sub_contact=desk,
        worker=client,
        refs={
            "client": client,
            "desk": desk,
            "backend_pid": row.get("backend_pid"),
            "client_addr": row.get("client_addr") or "",
            "client_port": row.get("client_port"),
            "subscribed_at": row.get("subscribed_at"),
            "derivation": "departure",
        },
        summary=(f"Worker {client or '(unnamed subscriber)'} "
                 f"departed without a graceful exit: its "
                 f"subscription's backend no longer stands "
                 f"in the store and no stand-down stands "
                 f"for it."),
    )


def derive_departures(rows: list[dict], live_backends: set,
                      finished_at: dict, now: float) -> DeparturePass:
    """The noting's derivation over registry rows.
    ``live_backends`` is the server's standing activity as
    (backend pid, backend start moment) pairs — a row's
    backend stands only under both, a reused pid being a
    different backend. ``finished_at`` maps a client name
    to the latest ``worker.finished`` moment the journal
    holds for it in the read; a finish at or after the
    row's subscription is the journal route's grace.

    A candidate whose backend stands derives nothing and
    stays open. A candidate verified graceful by the
    journal route closes without an entry. The rest earn
    their departure entry."""
    result = DeparturePass()
    for row in open_subscriptions(rows):
        backend = (row.get("backend_pid"), row.get("backend_start"))
        if backend in live_backends:
            continue
        client = row.get("client") or ""
        finished = finished_at.get(client)
        if client and finished is not None \
                and finished >= float(row.get("subscribed_at") or 0.0):
            result.graced.append(row)
            continue
        result.departures.append((row, departure_event(row, now)))
    return result

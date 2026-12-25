from __future__ import annotations
import sys
import time
from pathlib import Path
from ..envelope import Event, make_event
from ..journal import SqliteJournal, journal_backend_for
from .process_wait import DEPARTED, GRACEFUL_EXIT, STARTED, _require, wait_for_client


def _rows(journal) -> list[tuple[int, Event]]:
    return list(journal.read().events)


def _graceful(rows: list[tuple[int, Event]], client: str) -> bool:
    """True when a graceful finish stands in the client's
    current lifecycle: at or after the client's latest
    ``worker.started`` row — the fold the staffing
    derivation reads lifecycles by. An earlier lifecycle's
    finish does not suppress this lifecycle's departure.
    Where the journal holds no started row for the client,
    no earlier boundary stands in the record and a finish
    suppresses as it always has."""
    start: int | None = None
    for seq, event in rows:
        if event.type == STARTED and event.worker == client:
            start = seq
    return any(
        event.type == GRACEFUL_EXIT and event.worker == client
        and (start is None or seq >= start)
        for seq, event in rows
    )


def _departed_pid(rows: list[tuple[int, Event]], client: str, pid: int) -> bool:
    return any(
        event.type == DEPARTED and event.worker == client
        and event.refs.get("pid") == pid
        for _, event in rows
    )


def departure_event(client: str, desk: str, pid: int, identity: str,
                    outcome: str, now: float) -> Event:
    """The one departure record: the client, addressed to its desk."""
    started = ""
    if outcome == "exited" and ":" in identity:
        started = identity.split(":", 1)[1]
    refs = {"pid": pid, "client": client, "desk": desk}
    if started:
        refs["started"] = started
    record = {
        "client": client, "desk": desk, "pid": pid,
        "identity": identity, "outcome": outcome,
        "form": "the watched client exited with no graceful-exit row",
    }
    return make_event(
        DEPARTED, occurred_at=now, observed_at=now, provenance="derived",
        source_key=f"departure:{client}:{identity}", source_record=record,
        ingress="supervisor", sub_contact=desk, worker=client, refs=refs,
        summary=(f"{client} departed without a graceful exit, "
                 f"addressed to {desk}."),
    )


def supervise(journal, *, pid: int, client: str, desk: str,
              now: float | None = None) -> Event | None:
    """Wait on ``pid``. Append one departure when the journal
    holds no graceful-exit row for ``client`` in its current
    lifecycle; append none when it does. A second watch of
    a pid already recorded as departed appends none.
    Returns the inserted event,
    or None when nothing was appended."""
    pid, client, desk = _require(pid, client, desk)
    outcome, identity = wait_for_client(pid)
    rows = _rows(journal)
    if _graceful(rows, client):
        return None
    if outcome == "gone" and _departed_pid(rows, client, pid):
        return None
    event = departure_event(
        client, desk, pid, identity, outcome,
        time.time() if now is None else now,
    )
    if not journal.append(event).inserted:
        return None
    return event


def open_and_supervise(path: str | Path, *, pid: int, client: str, desk: str,
                       now: float | None = None) -> Event | None:
    """Open the SQLite journal at ``path`` and supervise.
    A path that is not the SQLite journal is refused, and the
    refusal does not repeat the path (it may be a DSN)."""
    if journal_backend_for(path) != "sqlite":
        raise ValueError("the departure supervisor writes the SQLite journal")
    journal = SqliteJournal(path)
    try:
        return supervise(journal, pid=pid, client=client, desk=desk, now=now)
    finally:
        journal.close()


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    opts: dict[str, str] = {}
    index = 0
    usage = "usage: departure --journal PATH --pid PID --client NAME --desk DESK\n"
    while index < len(args):
        key = args[index]
        if key not in ("--journal", "--pid", "--client", "--desk") or index + 1 >= len(args):
            sys.stderr.write(usage)
            return 2
        opts[key[2:]] = args[index + 1]
        index += 2
    if set(opts) != {"journal", "pid", "client", "desk"}:
        sys.stderr.write(usage)
        return 2
    try:
        pid = int(opts["pid"])
    except ValueError:
        sys.stderr.write("pid is not an integer\n")
        return 2
    try:
        event = open_and_supervise(
            opts["journal"], pid=pid, client=opts["client"], desk=opts["desk"],
        )
    except (ValueError, OSError) as exc:
        sys.stderr.write(f"{exc}\n")
        return 2
    sys.stdout.write("departure appended\n" if event is not None else "no departure\n")
    return 0

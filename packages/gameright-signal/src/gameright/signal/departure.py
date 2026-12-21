"""The departure supervisor (GR #1609, GR #1584).

One client, one process. Append one ``worker.departed``
when it exits and the SQLite journal has no graceful-exit
row; append none when that row is there. ``worker`` names
the client. ``sub_contact`` is the desk the record is
addressed to. A graceful-exit row is ``worker.finished``
for that client in its current lifecycle — at or after
the client's latest ``worker.started`` row. An earlier
lifecycle's finish is not this lifecycle's grace.

Linux: ``os.pidfd_open``, then ``poll``. ``os.waitid`` with
``P_PIDFD`` waits only for the caller's own child, so a
client this process did not spawn is the poll. Windows:
``OpenProcess`` with ``SYNCHRONIZE`` (0x00100000) and
``PROCESS_QUERY_LIMITED_INFORMATION`` (0x1000), then
``WaitForSingleObject``. A recycled pid is a different
process. If the open fails because the process is already
gone, the journal is still read before any departure. No
Postgres listener, no second store, no Windows Service.
"""

from __future__ import annotations

import errno
import os
import select
import sys
import time
from pathlib import Path

from .envelope import Event, make_event
from .journal import SqliteJournal, journal_backend_for

GRACEFUL_EXIT = "worker.finished"
STARTED = "worker.started"
DEPARTED = "worker.departed"

_SYNCHRONIZE = 0x00100000
_QUERY_LIMITED = 0x1000
_WIN_GONE = 87  # ERROR_INVALID_PARAMETER: no such process
# poll() is absent on Windows; POLLIN is 1 wherever poll exists.
_POLLIN = getattr(select, "POLLIN", 1)


def _require(pid: int, client: str, desk: str) -> tuple[int, str, str]:
    if isinstance(pid, bool) or not isinstance(pid, int) or not 0 < pid <= 0xFFFFFFFF:
        raise ValueError("a watched client is named by its process id")
    client = str(client or "").strip()
    desk = str(desk or "").strip()
    if not client or not desk or "\n" in client or "\n" in desk:
        raise ValueError(
            "a departure names the client and the desk it is addressed to"
        )
    return pid, client, desk


def _linux_start(pid: int) -> str | None:
    """Start tick from ``/proc`` (stat field 22), or None."""
    try:
        text = Path(f"/proc/{pid}/stat").read_text(encoding="utf-8")
    except OSError:
        return None
    end = text.rfind(")")
    fields = text[end + 2:].split() if end >= 0 else []
    # stat field 22 is index 19 of the fields that follow comm.
    return fields[19] if len(fields) > 19 else None


def _wait_linux(pid: int) -> tuple[str, str]:
    before = _linux_start(pid)
    try:
        fd = os.pidfd_open(pid)
    except OSError as exc:
        if exc.errno == errno.ESRCH:
            return "gone", f"{pid}:gone"
        raise
    try:
        after = _linux_start(pid)
        if before is not None and after != before:
            # Recycled between the two reads: a different process.
            return "gone", f"{pid}:gone"
        started = after or before
        ident = f"{pid}:{started}" if started else str(pid)
        poller = select.poll()
        poller.register(fd, _POLLIN)
        while True:
            try:
                ready = poller.poll()
            except InterruptedError:
                continue
            if ready:
                return "exited", ident
    finally:
        os.close(fd)


def _creation_ticks(kernel32, handle) -> int | None:
    import ctypes
    from ctypes import wintypes

    class _FILETIME(ctypes.Structure):
        _fields_ = (
            ("dwLowDateTime", wintypes.DWORD),
            ("dwHighDateTime", wintypes.DWORD),
        )

    kernel32.GetProcessTimes.argtypes = (
        wintypes.HANDLE, ctypes.POINTER(_FILETIME), ctypes.POINTER(_FILETIME),
        ctypes.POINTER(_FILETIME), ctypes.POINTER(_FILETIME),
    )
    kernel32.GetProcessTimes.restype = wintypes.BOOL
    created, exited, kernel, user = (
        _FILETIME(), _FILETIME(), _FILETIME(), _FILETIME(),
    )
    if not kernel32.GetProcessTimes(
        handle, ctypes.byref(created), ctypes.byref(exited),
        ctypes.byref(kernel), ctypes.byref(user),
    ):
        return None
    return (int(created.dwHighDateTime) << 32) | int(created.dwLowDateTime)


def _wait_windows(pid: int) -> tuple[str, str]:
    import ctypes
    from ctypes import wintypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)
    kernel32.WaitForSingleObject.restype = wintypes.DWORD
    kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)
    kernel32.CloseHandle.restype = wintypes.BOOL
    handle = kernel32.OpenProcess(_SYNCHRONIZE | _QUERY_LIMITED, False, pid)
    if not handle:
        err = ctypes.get_last_error()
        if err == _WIN_GONE:
            return "gone", f"{pid}:gone"
        raise OSError(err, "OpenProcess failed")
    try:
        started = _creation_ticks(kernel32, handle)
        waited = kernel32.WaitForSingleObject(handle, 0xFFFFFFFF)
        if waited != 0:
            raise OSError(ctypes.get_last_error(), "WaitForSingleObject failed")
        ident = f"{pid}:{started}" if started is not None else str(pid)
        return "exited", ident
    finally:
        kernel32.CloseHandle(handle)


def wait_for_client(pid: int) -> tuple[str, str]:
    """``("exited", identity)`` or ``("gone", "{pid}:gone")``.
    An open failure other than the process already being gone
    is raised: a process we could not see is not a departure."""
    if sys.platform == "linux":
        return _wait_linux(pid)
    if sys.platform == "win32":
        return _wait_windows(pid)
    raise OSError(f"no process wait for this platform: {sys.platform}")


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


if __name__ == "__main__":
    raise SystemExit(main())

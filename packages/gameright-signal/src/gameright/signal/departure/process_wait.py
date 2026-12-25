from __future__ import annotations
import errno
import os
import select
import sys
from pathlib import Path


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

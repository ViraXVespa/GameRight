from . import home
import os
import sys


def _stamp_supported():
    return sys.platform.startswith("linux") or sys.platform == "darwin" or os.name == "nt"


def _proc_stamp(pid):
    """The creation stamp for pid, or None when the process is
    not there (on a platform with a stamp read)."""
    if sys.platform.startswith("linux"):
        try:
            with open(f"/proc/{pid}/stat") as f:
                return int(f.read().rsplit(")", 1)[1].split()[19])
        except (OSError, IndexError, ValueError):
            return None
    if os.name == "nt":
        return _win_creation_stamp(pid)
    if sys.platform == "darwin":
        info = _mac_info(pid)
        return None if info is None else info[1]
    return None


def _mac_info(pid):  # pragma: no cover - macOS only
    """(status, start in microseconds) from libproc's
    proc_bsdinfo, or None when the process is not there."""
    import ctypes
    import struct

    try:
        lib = ctypes.CDLL("/usr/lib/libSystem.B.dylib", use_errno=True)
    except OSError:
        return None
    buf = ctypes.create_string_buffer(136)
    # The argument 1 asks libproc to answer for zombies too.
    if lib.proc_pidinfo(pid, 3, ctypes.c_uint64(1), buf, 136) != 136:
        return None
    status = struct.unpack_from("=I", buf, 4)[0]
    sec, usec = struct.unpack_from("=QQ", buf, 120)
    return status, sec * 1_000_000 + usec


def _proc_state(pid):
    """The process state letter from /proc (Linux), or None
    when the process is not there or this platform offers
    no state read."""
    if not sys.platform.startswith("linux"):
        return None
    try:
        with open(f"/proc/{pid}/stat") as f:
            return f.read().rsplit(")", 1)[1].split()[0]
    except (OSError, IndexError, ValueError):
        return None


def _win_creation_stamp(pid):  # pragma: no cover - Windows only
    try:
        import ctypes
        from ctypes import wintypes

        kernel32 = ctypes.windll.kernel32
        handle = kernel32.OpenProcess(0x1000, False, pid)
        if not handle:
            return None
        try:
            created = wintypes.FILETIME()
            exited = wintypes.FILETIME()
            kern = wintypes.FILETIME()
            user = wintypes.FILETIME()
            ok = kernel32.GetProcessTimes(
                handle,
                ctypes.byref(created),
                ctypes.byref(exited),
                ctypes.byref(kern),
                ctypes.byref(user),
            )
            if not ok:
                return None
            return (created.dwHighDateTime << 32) | created.dwLowDateTime
        finally:
            kernel32.CloseHandle(handle)
    except Exception:
        return None


def _win_exited(pid):  # pragma: no cover - Windows only
    """True when the process has exited. Windows holds no
    zombie state: an exited process's creation stamp still
    reads back while a handle to it stands open, so the
    exit code is the state read there — STILL_ACTIVE (259)
    is the only answer that means alive. An unreadable
    process answers False: absence is the stamp read's
    call, never this one's."""
    try:
        import ctypes
        from ctypes import wintypes

        kernel32 = ctypes.windll.kernel32
        handle = kernel32.OpenProcess(0x1000, False, pid)
        if not handle:
            return False
        try:
            code = wintypes.DWORD()
            if not kernel32.GetExitCodeProcess(
                    handle, ctypes.byref(code)):
                return False
            return code.value != 259
        finally:
            kernel32.CloseHandle(handle)
    except Exception:
        return False


def _stands_dead(pid):
    """A positive read that the process is dead though its
    identity still reads back: state Z (or X) on Linux —
    the zombie, whose /proc entry outlives it — or an
    exited process on Windows. Anything else answers
    False; only a positive dead read condemns."""
    if sys.platform.startswith("linux"):
        return _proc_state(pid) in ("Z", "X")
    if os.name == "nt":
        return _win_exited(pid)
    if sys.platform == "darwin":
        info = _mac_info(pid)
        return info is not None and info[0] == 5
    return False


def pid_alive(pid, stamp=None):
    if pid is None:
        return False
    if _stamp_supported():
        current = _proc_stamp(pid)
        if current is None:
            return False
        if stamp is not None and current != stamp:
            return False
        # The stamp proves this pid is the same process;
        # it does not prove the process lives (issue #1410).
        return not _stands_dead(pid)
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def runner_alive():
    try:
        lines = home.RUNNER_PID.read_text().split()
        pid = int(lines[0])
        stamp = int(lines[1]) if len(lines) > 1 else None
    except (OSError, ValueError, IndexError):
        return False
    return pid_alive(pid, stamp)

"""The process table on macOS and Windows (issue #2367).

Each reader returns (pid, parent pid, cwd, command line) rows,
or None when the table cannot be read. A process whose details
cannot be read keeps empty fields, as an unreadable ``/proc``
entry does on Linux.
"""
from __future__ import annotations

import ctypes
import struct


def macos_rows() -> list[tuple[int, int, str, str]] | None:
    try:
        lib = ctypes.CDLL("/usr/lib/libSystem.B.dylib", use_errno=True)
    except OSError:
        return None
    count = lib.proc_listallpids(None, 0)
    if count <= 0:
        return None
    pids = (ctypes.c_int * (count + 64))()
    count = lib.proc_listallpids(pids, ctypes.sizeof(pids))
    if count <= 0:
        return None
    rows = []
    for pid in pids[:count]:
        if pid <= 0:
            continue
        info = ctypes.create_string_buffer(136)
        if lib.proc_pidinfo(pid, 3, ctypes.c_uint64(0), info, 136) != 136:
            rows.append((pid, 0, "", ""))
            continue
        parent = struct.unpack_from("=I", info, 16)[0]
        cwd = ""
        vnode = ctypes.create_string_buffer(2352)
        if lib.proc_pidinfo(pid, 9, ctypes.c_uint64(0), vnode, 2352) == 2352:
            cwd = vnode.raw[152:1176].split(b"\0", 1)[0].decode("utf-8", "replace")
        rows.append((pid, parent, cwd, _macos_cmdline(lib, pid)))
    return rows


def _macos_cmdline(lib, pid: int) -> str:
    mib = (ctypes.c_int * 3)(1, 49, pid)
    size = ctypes.c_size_t(0)
    if lib.sysctl(mib, 3, None, ctypes.byref(size), None, ctypes.c_size_t(0)) != 0 or not size.value:
        return ""
    buf = ctypes.create_string_buffer(size.value)
    if lib.sysctl(mib, 3, buf, ctypes.byref(size), None, ctypes.c_size_t(0)) != 0 or size.value < 4:
        return ""
    raw = buf.raw[:size.value]
    argc = struct.unpack_from("=i", raw)[0]
    rest = raw[4:]
    end = rest.find(b"\0")
    if end < 0:
        return ""
    args = rest[end:].lstrip(b"\0").split(b"\0")[:argc]
    return " ".join(a.decode("utf-8", "replace") for a in args)


def windows_rows() -> list[tuple[int, int, str, str]] | None:
    from ctypes import wintypes

    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    ntdll = ctypes.WinDLL("ntdll")

    class Entry(ctypes.Structure):
        _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD),
                    ("th32ProcessID", wintypes.DWORD), ("th32DefaultHeapID", ctypes.c_size_t),
                    ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD),
                    ("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", wintypes.LONG),
                    ("dwFlags", wintypes.DWORD), ("szExeFile", wintypes.WCHAR * 260)]

    k32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    k32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    k32.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(Entry)]
    k32.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(Entry)]
    k32.OpenProcess.restype = wintypes.HANDLE
    k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    k32.CloseHandle.argtypes = [wintypes.HANDLE]
    k32.ReadProcessMemory.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p,
                                      ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
    ntdll.NtQueryInformationProcess.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p,
                                                wintypes.ULONG, ctypes.POINTER(wintypes.ULONG)]

    snap = k32.CreateToolhelp32Snapshot(0x2, 0)
    if not snap or snap == wintypes.HANDLE(-1).value:
        return None
    rows = []
    entry = Entry()
    entry.dwSize = ctypes.sizeof(Entry)
    try:
        more = k32.Process32FirstW(snap, ctypes.byref(entry))
        while more:
            pid = entry.th32ProcessID
            if pid:
                cwd, cmd = _windows_details(k32, ntdll, pid)
                rows.append((pid, entry.th32ParentProcessID, cwd, cmd or entry.szExeFile))
            more = k32.Process32NextW(snap, ctypes.byref(entry))
    finally:
        k32.CloseHandle(snap)
    return rows or None


def _windows_details(k32, ntdll, pid: int) -> tuple[str, str]:
    handle = k32.OpenProcess(0x0400 | 0x0010, False, pid)
    if not handle:
        return "", ""

    def read(addr: int, n: int) -> bytes | None:
        buf = ctypes.create_string_buffer(n)
        got = ctypes.c_size_t(0)
        if not k32.ReadProcessMemory(handle, addr, buf, n, ctypes.byref(got)) or got.value != n:
            return None
        return buf.raw

    try:
        wow = ctypes.c_size_t(0)
        ntdll.NtQueryInformationProcess(handle, 26, ctypes.byref(wow), ctypes.sizeof(wow), None)
        if wow.value:
            peb, width = wow.value, 4
        else:
            basic = (ctypes.c_void_p * 6)()
            if ntdll.NtQueryInformationProcess(handle, 0, basic, ctypes.sizeof(basic), None) != 0:
                return "", ""
            peb, width = basic[1] or 0, ctypes.sizeof(ctypes.c_void_p)
        fmt = "<Q" if width == 8 else "<I"
        params_at, cwd_at, cmd_at = (0x20, 0x38, 0x70) if width == 8 else (0x10, 0x24, 0x40)
        raw = read(peb + params_at, width)
        if raw is None:
            return "", ""
        params = struct.unpack(fmt, raw)[0]

        def text(offset: int) -> str:
            head = read(params + offset, width * 2)
            if head is None:
                return ""
            length = struct.unpack_from("<H", head)[0]
            addr = struct.unpack_from(fmt, head, width)[0]
            body = read(addr, length) if length and addr else None
            return body.decode("utf-16-le", "replace") if body else ""

        cwd = text(cwd_at)
        if len(cwd) > 3:
            cwd = cwd.rstrip("\\")
        return cwd, text(cmd_at)
    finally:
        k32.CloseHandle(handle)

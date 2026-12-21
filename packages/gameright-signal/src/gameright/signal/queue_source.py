"""The GPU queue adapter's sources (signaling plan \u00a73.2) \u2014
where snapshots of the queue's state come from: the QueueSource
contract, DictQueueSource (the fixture source of the scripted
movement suite, \u00a79), snapshot_from_state (the plain-dict
builder both sources share), and LiveQueueSource (one SSH read
of the real queue on the GPU host).

Split from queue_adapter.py at its own joints; the read
model stands in queue_model.py and the differ in
queue_adapter.py, whose docstring carries the adapter's
stated forms whole.
"""

from __future__ import annotations

import json
import subprocess
import time

from .queue_model import (
    JobRecord, QueueConfig, QueueReadError, ResultRecord, SECTIONS,
    QueueSnapshot, StagedEntry, epoch_of)


# ------------------------------------------------------------------
# Sources
# ------------------------------------------------------------------

class QueueSource:
    """A snapshot provider. snapshot() raises QueueReadError on a
    failed read; it never returns a partial snapshot as if whole."""

    def snapshot(self) -> QueueSnapshot:
        raise NotImplementedError


class DictQueueSource(QueueSource):
    """A source over plain dicts — the fixture queue of the scripted
    movement suite (§9), and this package's tests. Feed it successive
    states with set_state(); each snapshot() reads the current one.
    State shape: {"pending": [job...], "running": [job...],
    "done": [{"job": job, "result": result}...], "staged": [entry...]}.
    A state of None reads as a failure.
    """

    def __init__(self, state: dict | None = None, clock=None):
        self._state = state
        self._sections_ok = None
        self._clock = clock or time.time

    def set_state(self, state: dict | None, sections_ok: dict = None):
        self._state = state
        self._sections_ok = sections_ok

    def snapshot(self) -> QueueSnapshot:
        if self._state is None:
            raise QueueReadError("fixture source set to a failed read")
        state = self._state
        if self._sections_ok is not None:
            state = dict(state)
            state["sections"] = self._sections_ok
        return snapshot_from_state(state, self._clock())


def snapshot_from_state(state: dict, now) -> QueueSnapshot:
    """Build a snapshot from the plain-dict state shape (the shape
    DictQueueSource takes and LiveQueueSource's blob is normalised
    into, so the live reader's parsing is testable without SSH)."""
    snap = QueueSnapshot(taken_at=epoch_of(now, time.time()))
    for data in state.get("pending", []):
        job = JobRecord.from_dict(data)
        snap.pending[job.id] = job
        snap.jobs[job.id] = job
    for data in state.get("running", []):
        job = JobRecord.from_dict(data)
        snap.running[job.id] = job
        snap.jobs[job.id] = job
    for pair in state.get("done", []):
        result = ResultRecord.from_dict(pair.get("result") or {})
        snap.done[result.job_id] = result
        job_data = pair.get("job")
        if job_data:
            job = JobRecord.from_dict(job_data)
            snap.jobs.setdefault(job.id, job)
    for data in state.get("staged", []):
        entry = StagedEntry.from_dict(data)
        snap.staged[entry.id] = entry
    for data in state.get("pending_cpu", []):
        job = JobRecord.from_dict(data)
        snap.pending_cpu[job.id] = job
        snap.jobs.setdefault(job.id, job)
    for data in state.get("running_cpu", []):
        job = JobRecord.from_dict(data)
        snap.running_cpu[job.id] = job
        snap.jobs.setdefault(job.id, job)
    for route, decl in (state.get("chain_routes") or {}).items():
        if isinstance(decl, dict):
            snap.chain_routes[str(route)] = dict(decl)
    watch = state.get("watch")
    if isinstance(watch, dict):
        snap.watch = dict(watch)
    raw_sections = state.get("sections") or {}
    snap.sections_ok = {name: bool(raw_sections.get(name, True))
                        for name in SECTIONS}
    return snap


# The live read: one SSH call to the queue host, mirroring the queue
# client's own routes — the queue folders' JSON records and the
# staged registry — emitted as one JSON document. Read-only; the
# adapter never writes to the host. The queue directory is the
# deployment's declared fact (QueueConfig.queue_dir), rendered
# into the script at read time; no deployment's path ships here.
#
# The wire's encoding is pinned at both ends, because the host's
# defaults mangle it twice (GR #1706, live specimen 2026-12-21):
# the queue's files stand on the host as UTF-8, but Windows
# PowerShell 5.1's Get-Content decodes with the system ANSI page
# unless told otherwise, and powershell's own output rides the
# console's OEM page unless told otherwise — a title's em dash
# (E2 80 94 in its file) arrived as byte 0x83, an invalid UTF-8
# start byte, and the strict decode on this side killed every
# poll for a day. So each script reads its files as UTF-8 and
# pins its output to UTF-8, and the reader below
# (decode_host_output) decodes tolerantly: a stream from a
# script that predates the pin fails in the read error's
# named form instead of dying raw past the adapter, and a
# stream that is merely mis-decoded — its structure intact —
# still parses.
#
# The script's size is a hard budget, not a style point: the host
# hands the command to its command shell, whose line limit is
# 8191 chars — the powershell prefix plus the base64 of the
# UTF-16LE script must fit inside it (measured live 2026-12-19,
# GR #1251: the standing script encodes to 6,568 and reads; at
# 8,496 the host refuses the read, "The command line is too
# long"). The watcher's record therefore rides its OWN small
# read (watch_ps below), never a block in this script.
_LIVE_PS_TEMPLATE = r"""
$ProgressPreference = 'SilentlyContinue'
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$OutputEncoding = [Text.Encoding]::UTF8
$q = '__QUEUE_DIR__'
$sections = @{ pending = $true; running = $true; done = $true; staged = $true; pending_cpu = $true; running_cpu = $true; chain_routes = $true }
function Read-Json($path) {
  try { Get-Content -Raw -Encoding UTF8 -LiteralPath $path | ConvertFrom-Json }
  catch { $null }
}
function Job-Files($folder, $pattern) {
  $out = @()
  $dir = Join-Path $q $folder
  if (Test-Path $dir) {
    foreach ($f in Get-ChildItem -LiteralPath $dir -Filter $pattern) {
      $j = Read-Json $f.FullName
      if ($j) { $out += ,@{ job = $j; file_created = $f.CreationTime.ToString('o') } }
    }
  }
  $out
}
$pending = @()
try { $pending = @(Job-Files 'pending' '*.json') }
catch { $sections.pending = $false }
$running = @()
try { $running = @(Job-Files 'running' '*.json') }
catch { $sections.running = $false }
$done = @()
try {
  $doneDir = Join-Path $q 'done'
  if (Test-Path $doneDir) {
    foreach ($f in Get-ChildItem -LiteralPath $doneDir -Filter '*.result.json') {
      $r = Read-Json $f.FullName
      if ($r) {
        $jobFile = Join-Path $doneDir ($r.id + '.job.json')
        $j = $null
        if (Test-Path $jobFile) { $j = Read-Json $jobFile }
        $done += ,@{ job = $j; result = $r }
      }
    }
  }
} catch { $sections.done = $false }
$staged = @()
try {
  $reg = Join-Path $q 'feeder\staged.json'
  if (Test-Path $reg) {
    $regData = Read-Json $reg
    if ($null -eq $regData) { throw 'feeder registry unreadable' }
    if ($regData.entries) { $staged = @($regData.entries) }
  }
} catch { $sections.staged = $false }
$pendingCpu = @()
try { $pendingCpu = @(Job-Files 'pending-cpu' '*.json') }
catch { $sections.pending_cpu = $false }
$runningCpu = @()
try { $runningCpu = @(Job-Files 'running-cpu' '*.json') }
catch { $sections.running_cpu = $false }
$chainRoutes = @{}
try {
  $cr = Join-Path $q 'feeder\chain-routes.json'
  if (Test-Path $cr) {
    $crData = Read-Json $cr
    if ($null -eq $crData) { throw 'chain-routes record unreadable' }
    if ($crData.routes) {
      foreach ($p in $crData.routes.PSObject.Properties) {
        $chainRoutes[$p.Name] = $p.Value
      }
    }
  }
} catch { $sections.chain_routes = $false }
@{
  pending = $pending
  running = $running
  done = $done
  staged = $staged
  pending_cpu = $pendingCpu
  running_cpu = $runningCpu
  chain_routes = $chainRoutes
  sections = $sections
} | ConvertTo-Json -Depth 8 -Compress
"""


def live_ps(queue_dir: str) -> str:
    """The live read script, with the deployment's queue
    directory rendered in (single quotes doubled \u2014 PowerShell's
    escape inside a single-quoted string)."""
    return _LIVE_PS_TEMPLATE.replace(
        "__QUEUE_DIR__", queue_dir.replace("'", "''"))


# The watch read: its own small script, for the size budget
# stated above. It judges the lock record's holder live
# host-side \u2014 pid present and its process start matching the
# record's \u2014 the same judgement the watcher's own status
# read makes; a record whose holder is gone reads live =
# false, never a tenancy. A missing file reads as a standing
# not-live record; an unreadable one fails the read, and the
# source degrades the watch section rather than guess.
_WATCH_PS_TEMPLATE = r"""
$ProgressPreference = 'SilentlyContinue'
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$OutputEncoding = [Text.Encoding]::UTF8
$wl = '__WATCH_LOCK__'
function Read-Json($path) {
  try { Get-Content -Raw -Encoding UTF8 -LiteralPath $path | ConvertFrom-Json }
  catch { $null }
}
$watch = $null
if (Test-Path $wl) {
  $doc = Read-Json $wl
  if ($null -eq $doc) { throw 'watch lock record unreadable' }
  $live = $false
  try {
    $proc = Get-Process -Id $doc.pid -ErrorAction Stop
    if ($doc.proc_start) {
      $live = ($proc.StartTime.ToUniversalTime().ToFileTimeUtc() -eq [int64]$doc.proc_start)
    } else { $live = $true }
  } catch { $live = $false }
  $watch = @{ live = $live; pid = $doc.pid; started = $doc.started; activity = $doc.activity }
} else {
  $watch = @{ live = $false; pid = $null; started = $null; activity = $null }
}
$watch | ConvertTo-Json -Depth 6 -Compress
"""


def watch_ps(watch_lock_path: str) -> str:
    """The watch read script, with the deployment's watcher
    lock path rendered in (single quotes doubled, as live_ps)."""
    return _WATCH_PS_TEMPLATE.replace(
        "__WATCH_LOCK__", watch_lock_path.replace("'", "''"))


def decode_host_output(raw) -> str:
    """The host read's output as text — the tolerant half of
    the wire's encoding form (GR #1706). The scripts pin their
    output to UTF-8, and a pinned stream decodes strict. A
    stream that still arrives in a legacy host page (a script
    predating the pin, a console that overrode it) is decoded
    in the ANSI page the host's own tools read and write —
    cp1252, with any byte no page carries replaced — rather
    than raising. A merely mis-decoded stream (a title's é
    carried as one ANSI byte) parses whole under the ladder,
    its prose recovered. The pre-cure stream's deeper damage
    is not recoverable and is not claimed to be: the OEM
    page's best-fit folded a closing quote onto the structural
    quote byte inside string values, so that document's JSON
    itself is broken — it fails as JSON, downstream, in
    QueueReadError's named form. Text already decoded
    (a test's runner, a text-mode caller) passes through.
    Nothing out of this helper raises a decode error."""
    if raw is None:
        return ""
    if isinstance(raw, str):
        return raw
    data = bytes(raw)
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("cp1252", errors="replace")


class LiveQueueSource(QueueSource):
    """Reads the real queue on the deployment's queue host over
    SSH (the same route and config the queue client itself uses).
    The host, the queue directory, and the ssh client config are
    the deployment's declared facts (QueueConfig); undeclared,
    the source cannot read and says so \u2014 a failed read, never a
    silent empty queue."""

    def __init__(self, config: QueueConfig | None = None,
                 clock=None, runner=None):
        self._config = config or QueueConfig()
        self._clock = clock or time.time
        self._runner = runner or subprocess.run

    def _run_ps(self, script: str) -> dict:
        """One EncodedCommand read over the deployment's ssh
        route — one command string, as the queue client's own
        route passes it, the script riding as an EncodedCommand
        so no quoting between here and PowerShell can mangle it.
        Returns the parsed JSON document; a failed or unparseable
        read raises QueueReadError."""
        config = self._config
        import base64
        encoded = base64.b64encode(
            script.encode("utf-16le")).decode("ascii")
        cmd = ["ssh"]
        if config.ssh_config:
            cmd += ["-F", config.ssh_config]
        cmd += [config.host,
                f"powershell -NoProfile -EncodedCommand {encoded}"]
        try:
            proc = self._runner(cmd, capture_output=True, timeout=120)
        except (OSError, subprocess.SubprocessError,
                UnicodeDecodeError) as exc:
            # A decode error is a failed read in the read error's
            # named form, never a raw exception past the adapter
            # (GR #1706: the strict text-mode decode's
            # UnicodeDecodeError escaped both wraps and killed
            # the poll loop's derivation for a day).
            raise QueueReadError(f"ssh to {config.host} failed: {exc}")
        if proc.returncode != 0:
            raise QueueReadError(
                f"queue read on {config.host} exited {proc.returncode}: "
                f"{decode_host_output(proc.stderr).strip()[:200]}")
        text = decode_host_output(proc.stdout).lstrip("﻿")
        start = text.find("{")
        if start < 0:
            raise QueueReadError("queue read carried no JSON document")
        try:
            return json.loads(text[start:])
        except json.JSONDecodeError as exc:
            raise QueueReadError(f"queue read was not JSON: {exc}")

    def _read_watch(self):
        """(record, ok): the watcher's lock record from its own
        read. A failed read is (None, False) — the watch section
        degrades and the adapter freezes its last good record;
        a failed watch read never fails the queue read and never
        fabricates a tenancy."""
        try:
            record = self._run_ps(watch_ps(self._config.watch_lock_path))
        except QueueReadError:
            return None, False
        if not isinstance(record, dict) or "live" not in record:
            return None, False
        return record, True

    def snapshot(self) -> QueueSnapshot:
        config = self._config
        if not config.host or not config.queue_dir:
            raise QueueReadError(
                "the live queue source has no deployment "
                "configuration: QueueConfig.host and "
                "QueueConfig.queue_dir must be declared")
        blob = self._run_ps(live_ps(config.queue_dir))
        state = {"pending": [], "running": [], "done": [],
                 "staged": blob.get("staged") or [],
                 "pending_cpu": [], "running_cpu": [],
                 "chain_routes": blob.get("chain_routes") or {},
                 "sections": blob.get("sections") or {}}
        if config.watch_lock_path:
            watch, watch_ok = self._read_watch()
            state["watch"] = watch
            sections = dict(state["sections"])
            sections["watch"] = watch_ok
            state["sections"] = sections
        for item in blob.get("pending") or []:
            state["pending"].append(item["job"])
        for item in blob.get("running") or []:
            job = dict(item["job"])
            # The running job file's creation time on the host is
            # the start evidence (see queue_adapter's docstring).
            job.setdefault("started_at", item.get("file_created"))
            state["running"].append(job)
        for item in blob.get("pending_cpu") or []:
            state["pending_cpu"].append(item["job"])
        for item in blob.get("running_cpu") or []:
            job = dict(item["job"])
            job.setdefault("started_at", item.get("file_created"))
            state["running_cpu"].append(job)
        for pair in blob.get("done") or []:
            state["done"].append({"job": pair.get("job"),
                                  "result": pair.get("result") or {}})
        return snapshot_from_state(state, self._clock())


from __future__ import annotations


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

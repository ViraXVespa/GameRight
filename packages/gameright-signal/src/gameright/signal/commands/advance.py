from __future__ import annotations
import os
import re
import subprocess
import sys
from datetime import datetime
from gameright.core.found import Found
from .common import _emit


# The standing deployment's shape (the laptop deployment
# GR #3000 seated): the serve's checkout, its deployment
# directory, its scheduled task, its port. Each stands
# as an argument's default, so another deployment
# re-points them without a code change.
_REPO_DEFAULT = r"C:\Users\Vira\GameRight\signal\repo"
_DEPLOYMENT_DEFAULT = r"C:\Users\Vira\GameRight\signal\deployment"
_TASK_DEFAULT = "GameRight Signal Serve"
_PORT_DEFAULT = 8790

# The laptop queue client's standing paths on the
# operator's machine, in the order they are tried: the
# implementation, then the role name, then the plain
# name (the house's own map of the queue's homes).
_QUEUE_CLIENTS = (
    "~/workspace/tools/laptop-queue.py",
    "~/workspace/gpu-queue.py",
    "~/workspace/laptop-queue.py",
)

_REF_FORM = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]*$")
_LISTENER_FORM = re.compile(
    r"^ADVANCE-LISTENER pid=(\d+) started=(\S+)$")
_STATE_FORM = re.compile(
    r"^ADVANCE-STATE (\d{3}) (\d+) ([0-9.]+)$")
_JOB_FORM = re.compile(r"^(\d{8}-\d{6}-\S+)$")


def _ps_quote(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def _advance_script(ref: str, repo: str, deployment: str,
                    task: str, port: int) -> str:
    """The laptop side of the advance, as one queue
    job's command: the adoption course's order (fetch
    and pull, the schema adoption from the pulled tree,
    the restart) with the process proof read last, each
    step standing behind the step before it and a
    failure exiting on its own ADVANCE-FAIL line naming
    the step. The markers are the act's evidence; the
    command renders its verdict from them and from
    nothing else."""
    q_ref = _ps_quote(ref)
    q_repo = _ps_quote(repo)
    q_deployment = _ps_quote(deployment)
    q_task = _ps_quote(task)
    pythonpath = ";".join(
        repo + r"\packages" + "\\" + name + r"\src"
        for name in ("gameright-core", "gameright-doc",
                     "gameright-prove", "gameright-signal"))
    steps = [
        "Write-Output ('ADVANCE-BEGIN ' + "
        "(Get-Date).ToString('o'))",
        f"Set-Location {q_repo}",
        "git fetch origin --quiet; "
        "if ($LASTEXITCODE -ne 0) { Write-Output "
        "'ADVANCE-FAIL pull -- the fetch from origin did "
        "not stand'; exit 1 }",
        "$target = $null; "
        f"if ({q_ref} -match '^[0-9a-fA-F]{{7,40}}$') "
        f"{{ $target = (git rev-parse --verify "
        f"({q_ref} + '^{{commit}}') 2>$null) }}; "
        f"if (-not $target) {{ $target = (git rev-parse "
        f"--verify ('origin/' + {q_ref} + '^{{commit}}') "
        "2>$null) }; "
        f"if (-not $target) {{ $target = (git rev-parse "
        f"--verify ({q_ref} + '^{{commit}}') 2>$null) }}; "
        "if (-not $target) { Write-Output "
        "'ADVANCE-FAIL pull -- the named ref does not "
        "resolve in the checkout'; exit 1 }; "
        "Write-Output ('ADVANCE-TARGET ' + $target)",
        "$before = (git rev-parse HEAD); "
        "Write-Output ('ADVANCE-BEFORE ' + $before); "
        "if (git status --porcelain) { Write-Output "
        "'ADVANCE-FAIL pull -- the deployment checkout "
        "stands dirty; the act never cleans it'; exit 1 }",
        "if ($before -ne $target) { "
        "git merge-base --is-ancestor $before $target; "
        "if ($LASTEXITCODE -ne 0) { Write-Output "
        "'ADVANCE-FAIL pull -- the target does not "
        "fast-forward the standing head'; exit 1 }; "
        "git merge --ff-only $target | Out-Null; "
        "if ($LASTEXITCODE -ne 0) { Write-Output "
        "'ADVANCE-FAIL pull -- the fast-forward did not "
        "stand'; exit 1 } }; "
        "$after = (git rev-parse HEAD); "
        "Write-Output ('ADVANCE-PULL ' + $before + '..' "
        "+ $after)",
        "$sigHome = Split-Path " + q_repo + " -Parent; "
        "$env:PYTHONPATH = " + _ps_quote(pythonpath) + "; "
        "$adopt = & (Join-Path $sigHome "
        r"'venv\Scripts\python.exe') -m gameright signal "
        f"adopt-schema --deployment {q_deployment} 2>&1; "
        "$arc = $LASTEXITCODE; "
        "$adopt | ForEach-Object { Write-Output $_ }; "
        "if ($arc -ne 0) { Write-Output "
        "'ADVANCE-FAIL apply -- the schema adoption did "
        "not stand; the serve was not restarted'; "
        "exit 1 }; Write-Output 'ADVANCE-ADOPT ok'",
        f"Stop-ScheduledTask -TaskName {q_task} "
        "-ErrorAction SilentlyContinue; "
        "Start-Sleep -Seconds 3; "
        "$standing = Get-NetTCPConnection "
        f"-LocalPort {port} -State Listen -ErrorAction "
        "SilentlyContinue; "
        "if ($standing) { $standing.OwningProcess | "
        "Select-Object -Unique | ForEach-Object { "
        "Stop-Process -Id $_ -Force -ErrorAction "
        "SilentlyContinue }; Start-Sleep -Seconds 2 }; "
        f"Start-ScheduledTask -TaskName {q_task}; "
        "Start-Sleep -Seconds 6",
        "$l = Get-NetTCPConnection "
        f"-LocalPort {port} -State Listen -ErrorAction "
        "SilentlyContinue | Select-Object -First 1; "
        "if (-not $l) { Write-Output "
        "'ADVANCE-FAIL proof -- no listener stands on "
        "the port after the restart'; exit 1 }; "
        "$proc = Get-Process -Id $l.OwningProcess; "
        "Write-Output ('ADVANCE-LISTENER pid=' + "
        "$proc.Id + ' started=' + "
        "$proc.StartTime.ToString('o')); "
        "$state = (curl.exe -s -o NUL -w '%{http_code} "
        "%{size_download} %{time_total}' --max-time 60 "
        f"'http://127.0.0.1:{port}/state'); "
        "Write-Output ('ADVANCE-STATE ' + $state); "
        "Write-Output ('ADVANCE-HEAD ' + "
        "(git rev-parse HEAD)); "
        "Write-Output 'ADVANCE-DONE'",
    ]
    return "; ".join(steps)


def _queue_client(named: str) -> str | None:
    if named:
        return named if os.path.isfile(named) else None
    for candidate in _QUEUE_CLIENTS:
        path = os.path.expanduser(candidate)
        if os.path.isfile(path):
            return path
    return None


def _run_queue_job(client: str, by: str, title: str,
                   command: str, timeout_min: int,
                   wait_timeout: int) -> tuple[int, str]:
    """The queue seam's submit half: submit one
    --command job through the standing client and wait
    on it, in the client's own contract. The wait
    carries no log tail (--tail 0): the client's tail
    read decodes strictly, and a job log carrying a
    byte outside its page kills the wait after the
    verdict line (GR #1706's specimen, met live by
    this act's first run — the job succeeded whole and
    the wait still answered 1). The verdict line and
    the exit code are the client's own; the act's
    evidence is read from the job's log separately,
    in the byte-safe form. The specimens stand in
    this function's place."""
    proc = subprocess.run(
        [sys.executable, client, "submit",
         "--by", by, "--title", title,
         "--command", command, "--class", "cpu",
         "--timeout-min", str(timeout_min),
         "--wait", "--wait-timeout", str(wait_timeout),
         "--tail", "0"],
        capture_output=True, text=True,
        timeout=wait_timeout + 180)
    return proc.returncode, (proc.stdout or "") + \
        (proc.stderr or "")


def _read_job_log(host: str, ssh_config: str,
                  queue_dir: str, job_id: str) -> str | None:
    """The queue seam's evidence half: the finished
    job's own log, read from the queue host in
    queue_source's byte-safe form (GR #1706) — the
    script pins its output to UTF-8 and reads the
    file as UTF-8, the reply is decoded tolerantly,
    and the script rides as an EncodedCommand so no
    quoting between here and PowerShell can mangle
    it. None where the read does not stand."""
    import base64
    from ..queue_source.powershell import (
        decode_host_output)
    script = (
        "$ProgressPreference = 'SilentlyContinue'\n"
        "[Console]::OutputEncoding = "
        "[Text.Encoding]::UTF8\n"
        "$OutputEncoding = [Text.Encoding]::UTF8\n"
        "Get-Content -Raw -Encoding UTF8 "
        f"-LiteralPath '{queue_dir}\\done\\{job_id}.log'")
    encoded = base64.b64encode(
        script.encode("utf-16le")).decode("ascii")
    cmd = ["ssh"]
    if ssh_config:
        cmd += ["-F", ssh_config]
    cmd += [host, "powershell -NoProfile "
            f"-EncodedCommand {encoded}"]
    try:
        proc = subprocess.run(
            cmd, capture_output=True, timeout=120)
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    return decode_host_output(proc.stdout).lstrip("﻿")


def _stamp(text: str) -> datetime | None:
    """One .NET 'o'-form stamp, read leniently (its
    seventh fractional digit dropped) or not at all."""
    trimmed = re.sub(r"(\.\d{6})\d+", r"\1", text)
    try:
        return datetime.fromisoformat(trimmed)
    except ValueError:
        return None


def _markers(output: str) -> dict:
    found: dict = {}
    for raw in output.splitlines():
        line = raw.strip()
        if _JOB_FORM.match(line) and "job" not in found:
            found["job"] = line
        elif line.startswith("ADVANCE-BEGIN "):
            found["begin"] = line[len("ADVANCE-BEGIN "):]
        elif line.startswith("ADVANCE-TARGET "):
            found["target"] = line[len("ADVANCE-TARGET "):]
        elif line.startswith("ADVANCE-BEFORE "):
            found["before"] = line[len("ADVANCE-BEFORE "):]
        elif line.startswith("ADVANCE-PULL "):
            found["pull"] = line[len("ADVANCE-PULL "):]
        elif line == "ADVANCE-ADOPT ok":
            found["adopt"] = True
        elif "the schema stands adopted:" in line:
            found["adopt_line"] = line
        elif _LISTENER_FORM.match(line):
            match = _LISTENER_FORM.match(line)
            assert match is not None
            found["listener_pid"] = int(match.group(1))
            found["listener_started"] = match.group(2)
        elif _STATE_FORM.match(line):
            match = _STATE_FORM.match(line)
            assert match is not None
            found["state_code"] = int(match.group(1))
            found["state_bytes"] = int(match.group(2))
            found["state_seconds"] = float(match.group(3))
        elif line.startswith("ADVANCE-HEAD "):
            found["head"] = line[len("ADVANCE-HEAD "):]
        elif line.startswith("ADVANCE-FAIL "):
            found["fail"] = line[len("ADVANCE-FAIL "):]
        elif line == "ADVANCE-DONE":
            found["done"] = True
    return found


def _fail(ctx, lines: list[str], **fields):
    return _emit(ctx, Found(
        lines=lines, status="FAIL",
        fields={"ok": False, **fields}))


def advance_cmd(ctx) -> tuple[str, dict]:
    """The deployment advance as one act (issue
    #3036): pull the deployment's checkout to the
    named ref, re-apply the schema and read layer,
    restart the serve, and prove the advance by the
    running processes. The hand form it replaces
    stands priced on the card: a hand-written queue
    job per landing, the task stopped and started by
    hand, the proof read by eye — and its one hard
    lesson (GR #3013: a checkout advanced while its
    serve predated it, the reported restart never
    taking effect) carried as operator knowledge. The
    act carries it as a judgement instead: the
    listener's pid and start time are read from the
    machine and judged against the act's own start,
    the head is read equal to the target, and /state
    is read live on the serve's own host. A step that
    does not stand is named in plain words, and no
    later step is claimed for it."""
    args = ctx.args
    ref = str(getattr(args, "ref", "") or "")
    if not _REF_FORM.match(ref) or ".." in ref:
        return _fail(ctx, [
            f"refused: the ref {ref!r} does not stand "
            "in the form a ref stands in (letters, "
            "digits, '.', '_', '-', '/'; never '..') — "
            "nothing was submitted"])
    repo = str(getattr(args, "remote_repo", "")
               or _REPO_DEFAULT)
    deployment = str(getattr(args, "remote_deployment", "")
                     or _DEPLOYMENT_DEFAULT)
    task = str(getattr(args, "task", "") or _TASK_DEFAULT)
    port = int(getattr(args, "port", None)
               or _PORT_DEFAULT)
    for label, value in (("remote-repo", repo),
                         ("remote-deployment", deployment),
                         ("task", task)):
        if any(mark in value for mark in ("'", '"', "`", "$")):
            return _fail(ctx, [
                f"refused: --{label} carries a mark the "
                "job's command cannot carry quoted — "
                "nothing was submitted"])
    client = _queue_client(
        str(getattr(args, "queue_client", "") or ""))
    if client is None:
        return _fail(ctx, [
            "refused: no laptop queue client stands at "
            "the standing paths ("
            + ", ".join(_QUEUE_CLIENTS)
            + ") — name one with --queue-client; nothing "
            "was submitted"])
    by = str(getattr(args, "by", "")
             or "gameright-signal-advance")
    wait_timeout = int(getattr(args, "wait_timeout", None)
                       or 780)
    script = _advance_script(ref, repo, deployment,
                             task, port)
    try:
        code, output = _run_queue_job(
            client, by,
            f"Advance the signal deployment to {ref} "
            "(signal advance)",
            script, timeout_min=30,
            wait_timeout=wait_timeout)
    except subprocess.TimeoutExpired:
        return _fail(ctx, [
            "the advance's queue wait did not answer "
            f"inside its bound ({wait_timeout}s named, "
            "the wait itself unwitnessed past it) — the "
            "job's standing is read from the queue, "
            "never assumed"])
    job = ""
    for raw in output.splitlines():
        if _JOB_FORM.match(raw.strip()):
            job = raw.strip()
            break
    if not job:
        return _fail(ctx, [
            "the advance's job did not run: the queue "
            f"client answered {code} and no job id "
            "stands in its output"])
    job_line = f"queue job {job}"
    log = _read_job_log(
        str(getattr(args, "queue_host", "")
            or "vira-laptop"),
        str(getattr(args, "ssh_config", "")
            or "/home/hatch/.ssh/config"),
        str(getattr(args, "queue_dir", "")
            or r"C:\Users\Vira\Muse\queue"),
        job)
    if log is None:
        return _fail(ctx, [
            "the advance's evidence does not stand: "
            f"job {job} was submitted and the client's "
            f"wait answered {code}, but the job's own "
            "log could not be read from the queue host "
            "— the act judges from that log and from "
            "nothing else, so the advance is not "
            "judged", job_line], job=job)
    marks = _markers(log)
    if "fail" in marks:
        step, _, words = marks["fail"].partition(" -- ")
        lines = [
            f"the advance stopped at the {step} step: "
            f"{words or 'the step did not stand'}"]
        if "target" in marks:
            lines.append(
                f"the target stood resolved: "
                f"{marks['target'][:12]}")
        lines.append(job_line)
        return _fail(ctx, lines, failed_step=step,
                     job=job)
    if "begin" not in marks:
        return _fail(ctx, [
            "the advance's job did not reach the act: "
            "its log carries no opening marker — the "
            f"job failed outside the act's steps (the "
            f"client's wait answered {code}); the "
            "advance is not judged from a job that "
            "never began", job_line], job=job)
    for step, key in (("pull", "pull"),
                      ("apply", "adopt"),
                      ("proof", "listener_pid")):
        if key not in marks:
            return _fail(ctx, [
                f"the advance's {step} step left no "
                "evidence standing in the job's record — "
                "the act does not claim it", job_line],
                failed_step=step, job=job)
    begin = _stamp(marks["begin"])
    started = _stamp(marks["listener_started"])
    if begin is None or started is None:
        return _fail(ctx, [
            "the proof's stamps do not parse — the "
            "listener's start cannot be judged against "
            "the act's, so the advance is not proved",
            job_line], failed_step="proof", job=job)
    if started <= begin:
        return _fail(ctx, [
            "the proof refuses the standing listener: "
            f"pid {marks['listener_pid']} started "
            f"{marks['listener_started']}, before this "
            f"act began ({marks['begin']}) — the restart "
            "did not take, whatever the checkout reads "
            "(GR #3013's defect, judged here instead of "
            "carried)", job_line],
            failed_step="proof", job=job)
    if marks.get("head") != marks.get("target"):
        return _fail(ctx, [
            "the proof refuses the head: the checkout "
            f"reads {str(marks.get('head'))[:12]}, the "
            f"target stands {str(marks.get('target'))[:12]}",
            job_line], failed_step="proof", job=job)
    if marks.get("state_code") != 200:
        return _fail(ctx, [
            "the proof refuses the /state read: the "
            "serve answered "
            f"{marks.get('state_code')} from its own "
            "host, not 200", job_line],
            failed_step="proof", job=job)
    before, _, after = marks["pull"].partition("..")
    if before == after:
        pulled = (f"the checkout already stood at "
                  f"{after[:12]}; the advance re-applied "
                  "and re-proved it")
    else:
        pulled = (f"the checkout pulled "
                  f"{before[:12]}..{after[:12]}")
    lines = [
        f"the deployment stands advanced to "
        f"{marks['target'][:12]}: {pulled}"]
    if "adopt_line" in marks:
        lines.append(marks["adopt_line"])
    lines.append(
        "the serve's listener stands as this act's own "
        f"process: pid {marks['listener_pid']}, started "
        f"{marks['listener_started']} (the act began "
        f"{marks['begin']})")
    lines.append(
        "/state answers from the serve's own host: "
        f"HTTP {marks['state_code']}, "
        f"{marks['state_bytes']} bytes in "
        f"{marks['state_seconds']}s")
    lines.append(job_line)
    return _emit(ctx, Found(
        lines=lines, status="PASS",
        fields={"ok": True, "ref": ref,
                "target": marks["target"],
                "before": before, "after": after,
                "listener_pid": marks["listener_pid"],
                "listener_started":
                    marks["listener_started"],
                "state_code": marks["state_code"],
                "state_bytes": marks["state_bytes"],
                "state_seconds": marks["state_seconds"],
                "job": job}))

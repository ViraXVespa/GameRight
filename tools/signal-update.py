#!/usr/bin/env python3
"""The signal deployment-update script (issue #1040):
stop, pull, reinstall, restart, verify — as one act.

Updating the signal endpoint on the gpu-host is a
denominated procedure a seat executes by hand each
time: verify the journal, stop the endpoint before
reinstalling into its venv (the standing lesson —
Windows holds the running build's files), pull the
tree, reinstall, restart under its supervision, and
verify the journal again. The steps are fixed; only
their failures vary. So the act stands here as a
script (the Author's standing rule: everything
deterministic should be deterministic), carrying the
ordered steps, the journal verification in the
endpoint's own terms at both ends, and a
stop-with-the-evidence signal at any check that
disagrees. The judgment residue — diagnosis when a
check disagrees mid-procedure — stays with the agent
the signal wakes.

The steps, each driven over SSH as one PowerShell
act (multi-line PowerShell rides -EncodedCommand,
the house form) and printed as it stands:

  verify-before  the journal read in the endpoint's
                 own terms — `gameright signal tail`
                 over the deployment: the chain must
                 verify before anything is touched.
                 A journal that does not verify is
                 not updated over; the run stops here.
  stop           the serve task stopped, stragglers
                 cleared, and the health port read
                 back silent — the endpoint is down
                 before the reinstall, by proof, not
                 by assumption.
  pull           the deployment checkout fetched and
                 reset to origin/main (a deployment
                 copy, not a working checkout — the
                 reset is its denominated form), its
                 new head read back.
  reinstall      core+signal reinstalled into the
                 deployment venv with the endpoint
                 down, and the installed signal
                 version read back.
  restart        the serve task started and the
                 health endpoint read back answering
                 under its supervision.
  verify-after   the journal read again: the chain
                 verifies and the count stands at or
                 above the before count — an update
                 that loses events is not an update,
                 whatever else it did.

Any step that fails prints `SIGNAL: step <name> —
<evidence>` and the run exits non-zero having moved
nothing past that step — no improvised rollback: a
deployment left stopped at a named step, with the
evidence printed, is the honest state the desk's
judgment resumes from.
"""
from __future__ import annotations

import argparse
import base64
import re
import subprocess
import sys

_CHAIN_RE = re.compile(
    r"chain verifies: (True|False) over (\d+) events; total (\d+)")


def _encode(ps: str) -> str:
    """PowerShell -EncodedCommand form: UTF-16LE, base64."""
    return base64.b64encode(ps.encode("utf-16-le")).decode("ascii")


class Signal(Exception):
    def __init__(self, step: str, evidence: str):
        super().__init__(step)
        self.step = step
        self.evidence = evidence


class Remote:
    """The gpu-host, one PowerShell act per call."""

    def __init__(self, ssh: str, config: str, target: str):
        self.ssh = ssh
        self.config = config
        self.target = target

    def ps(self, step: str, script: str, timeout: int = 600,
           tolerate: bool = False) -> str:
        argv = [self.ssh]
        if self.config:
            argv += ["-F", self.config]
        argv += [self.target, "powershell", "-NoProfile",
                 "-EncodedCommand", _encode(script)]
        try:
            done = subprocess.run(argv, capture_output=True,
                                  text=True, timeout=timeout)
        except (OSError, subprocess.SubprocessError) as exc:
            raise Signal(step, f"ssh could not run ({exc})")
        out = (done.stdout or "") + (done.stderr or "")
        if done.returncode != 0 and not tolerate:
            raise Signal(step, out.strip()
                         or f"the remote act exited {done.returncode}")
        return out


def _tail(remote: Remote, base: str, step: str) -> tuple[bool, int, int]:
    """The journal in the endpoint's own terms:
    (chain_ok, checked, total)."""
    dep = base + r"\deployment"
    gameright = base + r"\venv\Scripts\gameright.exe"
    # tolerate: a broken chain makes the tail itself exit
    # non-zero — its chain line is the evidence either way,
    # and it is parsed here, not lost to the exit.
    out = remote.ps(step, (
        f"& '{gameright}' signal tail --deployment '{dep}' --limit 1\n"
    ), tolerate=True)
    match = _CHAIN_RE.search(out)
    if not match:
        raise Signal(step, f"the tail printed no chain line:\n{out.strip()}")
    return match.group(1) == "True", int(match.group(2)), int(match.group(3))


def update(remote: Remote, base: str, task: str, port: int) -> dict:
    repo = base + r"\repo"
    venv_py = base + r"\venv\Scripts\python.exe"

    ok, checked, total_before = _tail(remote, base, "verify-before")
    if not ok:
        raise Signal("verify-before",
                     f"the journal's chain does not verify "
                     f"({checked} events checked, total {total_before}); "
                     f"nothing was touched")
    print(f"verify-before: chain verifies over {checked} events; "
          f"total {total_before}")

    out = remote.ps("stop", (
        f"Stop-ScheduledTask -TaskName '{task}' -ErrorAction SilentlyContinue\n"
        "Start-Sleep -Seconds 2\n"
        "Get-CimInstance Win32_Process | Where-Object { "
        "$_.CommandLine -like '*signal serve*' -or "
        "$_.CommandLine -like '*serve.cmd*' } | ForEach-Object { "
        "Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }\n"
        "Start-Sleep -Seconds 2\n"
        "$down = $false\n"
        f"try {{ Invoke-RestMethod -Uri 'http://127.0.0.1:{port}/health' "
        "-TimeoutSec 4 | Out-Null } catch { $down = $true }\n"
        "if (-not $down) { throw 'the endpoint still answers after the stop' }\n"
        "Write-Output 'DOWN'\n"
    ))
    if "DOWN" not in out:
        raise Signal("stop", f"the stop did not read back DOWN:\n{out.strip()}")
    print("stop: the endpoint is down, read back silent")

    out = remote.ps("pull", (
        f"git -C '{repo}' fetch origin\n"
        f"git -C '{repo}' reset --hard origin/main\n"
        f"Write-Output ('HEAD ' + (git -C '{repo}' rev-parse HEAD))\n"
    ))
    head_match = re.search(r"^HEAD ([0-9a-f]{40})$", out, re.MULTILINE)
    if not head_match:
        raise Signal("pull", f"the pull read back no head:\n{out.strip()}")
    head = head_match.group(1)
    print(f"pull: the deployment tree stands at {head}")

    out = remote.ps("reinstall", (
        f"uv pip install --python '{venv_py}' --reinstall "
        f"'{repo}\\packages\\gameright-core' "
        f"'{repo}\\packages\\gameright-signal'\n"
        f"& '{venv_py}' -c \"from importlib.metadata import version; "
        "print('VERSION ' + version('gameright-signal'))\"\n"
    ))
    version_match = re.search(r"^VERSION (\S+)$", out, re.MULTILINE)
    if not version_match:
        raise Signal("reinstall",
                     f"the reinstall read back no version:\n{out.strip()}")
    print(f"reinstall: gameright-signal {version_match.group(1)} "
          f"stands in the deployment venv")

    out = remote.ps("restart", (
        f"Start-ScheduledTask -TaskName '{task}'\n"
        "$ok = $false\n"
        "for ($i = 0; $i -lt 20; $i++) {\n"
        "  Start-Sleep -Seconds 3\n"
        f"  try {{ Invoke-RestMethod -Uri 'http://127.0.0.1:{port}/health' "
        "-TimeoutSec 4 | Out-Null; $ok = $true; break } catch {}\n"
        "}\n"
        "if (-not $ok) { throw 'the endpoint did not answer within the wait' }\n"
        "Write-Output 'HEALTH OK'\n"
    ))
    if "HEALTH OK" not in out:
        raise Signal("restart",
                     f"the restart read back no health:\n{out.strip()}")
    print("restart: the endpoint answers under its supervision")

    ok, checked, total_after = _tail(remote, base, "verify-after")
    if not ok:
        raise Signal("verify-after",
                     f"the journal's chain does not verify after the "
                     f"update ({checked} events checked, total {total_after})")
    if total_after < total_before:
        raise Signal("verify-after",
                     f"the journal shrank across the update: "
                     f"{total_before} before, {total_after} after")
    print(f"verify-after: chain verifies over {checked} events; "
          f"total {total_after} (before {total_before})")
    return {"head": head, "version": version_match.group(1),
            "total_before": total_before, "total_after": total_after}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="signal-update",
        description="Update the signal endpoint on the gpu-host as "
                    "one act: verify, stop, pull, reinstall, restart, "
                    "verify — signalling at the first failed check.")
    parser.add_argument("--ssh", default="ssh")
    parser.add_argument("--ssh-config", default="~/.ssh/config",
                        help="The ssh config to read (empty string: none).")
    parser.add_argument("--target", default="gpu-host",
                        help="The ssh target the deployment lives on.")
    parser.add_argument("--base", default=r"C:\Users\Vira\Muse\signal",
                        help="The deployment's base directory on the host.")
    parser.add_argument("--task-name", default="GameRight Signal Serve",
                        help="The scheduled task that supervises the endpoint.")
    parser.add_argument("--port", type=int, default=8790)
    args = parser.parse_args(argv)

    import os
    config = os.path.expanduser(args.ssh_config) if args.ssh_config else ""
    remote = Remote(args.ssh, config, args.target)
    try:
        result = update(remote, args.base, args.task_name, args.port)
    except Signal as sig:
        print(f"SIGNAL: step {sig.step} — {sig.evidence}")
        print("Nothing past this step was moved. The judgment "
              "residue is the desk's, woken by this signal.")
        return 1
    print(f"RESULT PASS head={result['head']} "
          f"signal={result['version']} "
          f"journal={result['total_before']}->{result['total_after']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

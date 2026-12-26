from __future__ import annotations
import re
from .remote import Remote, Signal, _tail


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

from __future__ import annotations
import base64
import re
import subprocess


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

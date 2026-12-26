"""gameright slice py: run a staged one-off script and clean up its ephemeral copy.

Generalized from the demo's `session module py`, carried as part of the
pc-offload interface (#1391). A script staged under `_logs/agent-py/`
is deleted after the run unless `--keep-script` is set; a script
elsewhere is never deleted, and `--cleanup` outside that folder is
refused. The run's output is kept short on stdout and written whole
to `_logs/agent-py/`.
"""
from __future__ import annotations

import subprocess
import sys
from datetime import datetime
from pathlib import Path

from .found import Found, _fail, _root

STAGE = Path("_logs") / "agent-py"
CAP = 4000


def _rel(root: Path, path: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def run_staged(root: Path, script: str, keep: bool, cleanup: bool, script_args: list[str]) -> tuple[Found, int]:
    if not script:
        return _fail(["slice py: pass --script PATH (a staged script under _logs/agent-py/)."], error="no-script"), 2
    path = Path(script)
    path = (path if path.is_absolute() else root / path).resolve()
    if not path.is_file():
        return _fail([f"slice py: script not found: {script}"], error="script-missing"), 2
    stage = (root / STAGE).resolve()
    under = stage in path.parents
    if cleanup and not under:
        return _fail(
            [f"slice py: refusing --cleanup for a script outside _logs/agent-py/: {_rel(root, path)}"],
            error="cleanup-outside-stage",
        ), 2
    do_clean = under and not keep
    proc = subprocess.run(
        [sys.executable, str(path), *script_args],
        cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    text = (proc.stdout + proc.stderr).rstrip()
    cleaned = False
    if do_clean:
        try:
            path.unlink()
            cleaned = True
        except OSError as exc:
            text += f"\ncleanup_error={exc}"
    status = "PASS" if proc.returncode == 0 else "FAIL"
    stage.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    log = stage / f"{stamp}-agent-py.txt"
    log.write_text(
        f"script={_rel(root, path)}\nunder_agent_py={under} cleanup={do_clean} keep={keep}\n"
        f"exit={proc.returncode}\n\n----- stdout/stderr -----\n{text}\n----- end -----\n"
        f"RESULT {status} exit={proc.returncode}\n",
        encoding="utf-8",
    )
    shown = text if len(text) <= CAP else text[:CAP] + "\n...[truncated; whole output in the summary]"
    lines = [shown] if shown else []
    lines.append(
        f"slice py: {_rel(root, path)} exit={proc.returncode} cleaned={str(cleaned).lower()} "
        f"summary={_rel(root, log)}"
    )
    return Found(lines=lines, status=status, fields={
        "exit": proc.returncode, "cleaned": str(cleaned).lower(), "summary": _rel(root, log),
    }), proc.returncode


def slice_py(ctx) -> tuple[str, dict]:
    """Handler for gameright slice py."""
    args = ctx.args
    found, rc = run_staged(
        _root(ctx),
        str(getattr(args, "script", "") or ""),
        bool(getattr(args, "keep_script", False)),
        bool(getattr(args, "cleanup", False)),
        [str(a) for a in (getattr(args, "script_arg", None) or [])],
    )
    ctx.out.extend(found.lines)
    fields = dict(found.fields)
    if rc != 0 and found.status == "FAIL":
        fields.setdefault("script_exit", rc)
    return found.status, fields

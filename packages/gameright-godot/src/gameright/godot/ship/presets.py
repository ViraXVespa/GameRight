from __future__ import annotations
import re
import subprocess
from pathlib import Path
from gameright.core.found import (
    Found,
    _clip,
    _missing_root,
    _rel,
    _root,
    ship_config,
)
from gameright.godot.shipengine import (
    engine_face,
    find_ship_godot,
    templates_problem as _templates_problem,
    templates_version,
)
from .itch import parse_preset_details


_MCP_AUTOLOAD = re.compile(r"(?m)^_mcp_game_helper=.*\n")


def parse_presets(text: str) -> list[str]:
    """Preset names from export_presets.cfg, in file order.

    The names-only view of parse_preset_details (issue #317): the
    preset file has one reader, and this derives its subset from
    it. The scanner this replaced also read a name= line out of a
    preset's options section; on every file Godot writes the two
    agreed exactly.
    """
    return [preset["name"] for preset in parse_preset_details(text)]


def _find_godot(explicit: str | None, root: Path | None = None) -> Path | None:
    """Resolve the Godot binary through the shared finder.

    Explicit, ``$GODOT_BIN``, PATH, then the pinned install. The pin
    step is ordered by the tree's declared engine, not by lexical
    sort — see ``find_ship_godot``.
    """
    return find_ship_godot(explicit, root)


def _run_step(argv: list[str], timeout: int) -> tuple[int, str]:
    """Run one export step; returns (exit code, last output line)."""
    try:
        proc = subprocess.run(
            argv,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return 124, f"timed out after {timeout}s"
    except OSError as exc:
        return 126, str(exc)
    tail = (proc.stdout + proc.stderr).strip().splitlines()
    return proc.returncode, (tail[-1] if tail else "")


def _not_a_project(root: Path, closing: str, fields: dict | None = None) -> Found:
    """The not-a-Godot-project refusal: no project.godot or no
    export presets. The export surfaces share the first line;
    the closing line is each surface's own next step."""
    return Found(
        lines=[
            f"{root} is not a Godot project with export presets "
            "(project.godot / export_presets.cfg missing).",
            closing,
        ],
        fields={"found": 0} if fields is None else fields,
    )


def _no_godot(preset: str) -> Found:
    """The no-Godot-executable refusal both exports return."""
    return Found(
        lines=[
            "No Godot executable found (looked at --godot, $GODOT_BIN, "
            "`godot` on PATH, and the pinned install).",
            "Install Godot or pass --godot with the binary's path; "
            "nothing was exported.",
        ],
        fields={"found": 0, "preset": preset},
    )


def _prepare_output(lines: list[str], out_dir: Path) -> bool:
    """Create the output folder, appending the failed-step line
    when it cannot be created. False on failure — each export
    then stops in its own shape (a failed step in the pipeline,
    a FAIL Found for the itch target)."""
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        lines.append(
            f"step prepare-output failed: cannot create {out_dir} "
            f"({exc.strerror or exc})"
        )
        return False
    return True

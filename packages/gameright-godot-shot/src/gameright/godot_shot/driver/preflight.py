from __future__ import annotations
import re
import shutil
import subprocess
from pathlib import Path
from gameright.core import contract, enginefact
from gameright.core.found import Found, _missing_root, _rel, _root
from ..protocol import (
    FLOW_DIR,
    RunOutcome,
    ShotConfig,
    _display_wrap,
    assess_run,
    capture_argv,
    godot_binary,
)


def _preflight(root: Path, godot_arg: str) -> tuple[str, Found | None]:
    """(binary, None) when a run can start, else ("", the INFO result)."""
    if not root.is_dir():
        return "", _missing_root(root, "a shot run")
    if not (root / "project.godot").is_file():
        # The tree's engine fact (issue #949): when the tree
        # declares an engine, the refusal names it — the
        # declared engine is the reason this Godot surface
        # stands down, stated instead of left to inference.
        # No fact stands: the standing words, unchanged.
        engine, declared, problem = enginefact.tree_engine(root)
        if problem is not None:
            return "", Found(
                lines=[problem],
                fields={"root": str(root), "found": 0},
            )
        if declared and engine == enginefact.GODOT:
            lines = [
                f"No project.godot under {root}.",
                "The tree declares engine: godot in SETUP_NOTES.md, "
                "but no project.godot stands at its root — the "
                "declaration and the tree disagree, and a shot run "
                "launches the project.godot, not the declaration.",
            ]
        elif declared:
            lines = [
                f"No project.godot under {root}.",
                f"The tree declares engine: {engine} in "
                "SETUP_NOTES.md; shot runs launch a Godot project, "
                "and this tree declares it serves another engine. "
                "Pass --root with a Godot game repo tree.",
            ]
        else:
            lines = [
                f"No project.godot under {root}.",
                "Shot runs launch a Godot project; pass --root with a game repo tree.",
            ]
        return "", Found(
            lines=lines,
            fields={"root": str(root), "found": 0},
        )
    binary = godot_binary(godot_arg)
    # A resolved binary is judged by what it is: a path —
    # carrying either platform's separator — must stand as
    # a file; a bare name must stand on PATH. The separator
    # test once read only "/", so on Windows a resolved
    # C:\... path fell through to the name judgement and
    # every standing binary was refused (issue #946).
    is_path = "/" in binary or "\\" in binary
    if not binary or (is_path and not Path(binary).is_file()) or (
        not is_path and shutil.which(binary) is None
    ):
        return "", Found(
            lines=[
                "No Godot binary found (looked at --godot, $GODOT_BIN, PATH, and the pinned install).",
                "Install Godot 4 or pass --godot with the binary's path.",
            ],
            fields={"root": str(root), "found": 0},
        )
    return binary, None


def _needs_import(root: Path) -> bool:
    """True when the tree has never been imported (no .godot/imported)."""
    return not (root / ".godot" / "imported").is_dir()


def _ensure_imported(root: Path, binary: str, timeout: int) -> str:
    """Run a Godot import pass on a fresh tree; returns a note line.

    A shot run on an unimported tree dies mid-boot (the engine imports
    and restarts under the shot driver), so capture and flow import
    first — the same order the demo's gate applies. Returns "" when
    the tree was already imported or the pass ran clean, else a
    plain-words line about what happened.
    """
    if not _needs_import(root):
        return ""
    try:
        proc = subprocess.run(
            [binary, "--headless", "--path", str(root), "--import"],
            capture_output=True, text=True, errors="replace", timeout=max(30, timeout),
        )
    except (subprocess.TimeoutExpired, OSError) as exc:
        return f"import pass did not complete ({exc}); the shot run may fail."
    if proc.returncode != 0:
        return f"import pass exited {proc.returncode}; the shot run may fail."
    return "first boot on this tree: ran a Godot import pass first."


_AUTOLOAD_ENTRY = re.compile(r'^([A-Za-z_]\w*)\s*=\s*"\*?(res://[^"]+)"')


_PLUGIN_ENABLED = re.compile(r"enabled\s*=\s*PackedStringArray\((.*?)\)", re.S)


_PLUGIN_PATH = re.compile(r'"(res://[^"]+)"')


def _project_section(text: str, section: str) -> str:
    """One [section]'s body text from project.godot ("" when absent)."""
    body: list[str] = []
    current = ""
    for raw in text.splitlines():
        stripped = raw.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            current = stripped[1:-1].strip()
            continue
        if current == section:
            body.append(raw)
    return "\n".join(body)


def _absent_ref_notes(root: Path) -> list[str]:
    """Preflight notes for project.godot entries pointing outside the tree.

    An autoload whose file is not in the tree makes every run print
    an engine ERROR, and the verdict counts errors — so a fresh
    clone whose project registers an addon the tree does not carry
    (the godot_ai helper, fetched by the project's own setup rather
    than committed) fails every shot with no hint at the cause. An
    enabled editor plugin in the same state breaks the import pass,
    which runs the editor. Name each missing path before the run so
    the ERROR lines are expected, not opaque. The run still
    proceeds: providing the file, or dropping the declaration, is
    the tree's call.
    """
    project = root / "project.godot"
    if not project.is_file():
        return []
    text = project.read_text(encoding="utf-8", errors="replace")
    notes: list[str] = []
    for raw in _project_section(text, "autoload").splitlines():
        entry = _AUTOLOAD_ENTRY.match(raw.strip())
        if entry is None:
            continue
        name, res_path = entry.groups()
        if not (root / res_path[len("res://"):]).exists():
            notes.append(
                f"preflight: project.godot declares autoload {name} at {res_path}, "
                "which is not in this tree. Every run will print an autoload ERROR "
                "for it, and the shot verdict counts errors, so expect this run to "
                "fail on that line unless the tree provides the file (an addon "
                "fetched by the project's own setup, not committed, is the usual "
                "cause on a fresh clone)."
            )
    enabled = _PLUGIN_ENABLED.search(_project_section(text, "editor_plugins"))
    if enabled is not None:
        for res_path in _PLUGIN_PATH.findall(enabled.group(1)):
            if not (root / res_path[len("res://"):]).exists():
                notes.append(
                    f"preflight: project.godot enables the editor plugin at {res_path}, "
                    "which is not in this tree. The import pass runs the editor, so "
                    "expect ERROR lines for the missing plugin there unless the tree "
                    "provides the file."
                )
    return notes


def _run_godot(
    root: Path,
    binary: str,
    out_png: Path,
    cfg: ShotConfig,
    timeout: int,
) -> RunOutcome:
    argv = _display_wrap(capture_argv(binary, root, out_png, cfg), cfg.no_pixels)
    try:
        proc = subprocess.run(
            argv, capture_output=True, text=True, errors="replace",
            timeout=max(10, timeout),
        )
        output = (proc.stdout or "") + (proc.stderr or "")
        return assess_run(root=root, out_png=out_png, returncode=proc.returncode, output=output)
    except subprocess.TimeoutExpired as exc:
        output = ""
        if exc.output:
            output += exc.output.decode("utf-8", "replace") if isinstance(exc.output, bytes) else exc.output
        if exc.stderr:
            output += exc.stderr.decode("utf-8", "replace") if isinstance(exc.stderr, bytes) else exc.stderr
        return assess_run(root=root, out_png=out_png, returncode=None, output=output, timed_out=True)
    except OSError as exc:
        return RunOutcome(
            lines=[f"Godot could not be started: {exc}"],
            status="INFO",
            fields={"found": 0},
        )

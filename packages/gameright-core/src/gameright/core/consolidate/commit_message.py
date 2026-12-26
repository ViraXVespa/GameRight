from __future__ import annotations
import subprocess
from pathlib import Path
from gameright.core import changelog, commitrender, mergeregen
from gameright.core.found import Found, _root, git_stand_down


COMMIT_MESSAGE = "Consolidate generated files (gameright setup consolidate)"


def _git(root: Path, *args: str, env: dict | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(root), *args],
        capture_output=True, text=True, env=env,
    )


def _git_out(root: Path, *args: str) -> str:
    proc = _git(root, *args)
    return proc.stdout.strip() if proc.returncode == 0 else ""


def _refuse(lines: list[str], fields: dict, error: str) -> Found:
    return Found(
        lines=lines,
        status="FAIL",
        fields={**fields, "error": error},
    )


def _render_surfaces(root, surfaces, declared, board_snapshot, board_dir, claims_ref, outputs, lines, fields):
    try:
        for key in surfaces:
            surface = declared[key]
            digests: list[dict[str, str]] = []
            for board_pass in (1, 2):
                code, output = commitrender._render_surface(
                    root,
                    key,
                    board_snapshot=board_snapshot,
                    board_pass=board_pass,
                    claims_ref=claims_ref,
                )
                if code != 0:
                    tail = [
                        line for line in output.splitlines() if line.strip()
                    ]
                    lines.append(
                        f"The {key} render did not succeed, so "
                        "the act does not stand. Its output ended:"
                    )
                    lines += [f"  {line}" for line in tail[-5:]]
                    lines.append(
                        "The working tree holds whatever the "
                        "renders wrote before the failure; "
                        "nothing was committed."
                    )
                    return ("return", _refuse(lines, fields, "render-failed"))
                digests.append(mergeregen._surface_digests(root, surface))
            if digests[0] != digests[1]:
                unsettled = sorted(
                    path
                    for path in set(digests[0]) | set(digests[1])
                    if digests[0].get(path) != digests[1].get(path)
                )
                lines.append(
                    "The consolidation did not settle: a second "
                    f"render pass changed the {key} surface's "
                    "files again:"
                )
                lines += [f"  unsettled: {path}" for path in unsettled]
                lines.append(
                    "A render that moves its own output is a "
                    "defect in the render or its source — fix "
                    "it, then run the act again."
                )
                return ("return", _refuse(lines, fields, "render-not-idempotent"))
            outputs.update(surface.paths)
            if key == "showcase":
                outputs.update(mergeregen._showcase_paths(root))
            if key == "roadmap":
                outputs.add(commitrender.README_REL)
            lines.append(f"surface: {key} rendered and settled")
    finally:
        board_dir.cleanup()
    return ("ok", None)

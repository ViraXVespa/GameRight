from __future__ import annotations
import shutil
import tempfile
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
from .presets import _MCP_AUTOLOAD, _find_godot, _no_godot, _not_a_project, _prepare_output, _run_step, parse_presets
from .mips import _mip_dirs, apply_mips
from .stamp import stamp_export


def run_export(
    root: Path,
    out_dir: Path,
    *,
    godot: str | None = None,
    preset: str = "Web",
    debug: bool = False,
    timeout: int = 900,
) -> Found:
    """The export pipeline: mips -> import -> export -> postexport.

    The pipeline's steps write to the project: the mips flip
    rewrites .import sidecars, and the export needs the godot_ai
    autoload line stripped from project.godot (a headless export
    with no addons/ would bake a missing autoload into the pack —
    the demo's reason for stripping). Those writes land in a
    scratch copy of the tree, never in the tree itself, so the
    export is failure-atomic: a failed, interrupted or hard-killed
    export leaves the user's tree byte-unchanged, by construction
    rather than by a restore a kill can outrun (issue #302). The
    postexport stamp reads the real tree (its music declaration,
    its version label) and writes only to the export folder.
    """
    if not root.is_dir():
        return _missing_root(root, "the export")
    mip_dirs, _declared, config_problem = _mip_dirs(root)
    if config_problem:
        return Found(
            lines=[
                config_problem,
                "The export did not run: fix the ship section in "
                "design/routes.yaml first.",
            ],
            status="FAIL",
            fields={"found": 0, "error": "ship-config"},
        )
    presets_file = root / "export_presets.cfg"
    if not (root / "project.godot").is_file() or not presets_file.is_file():
        return _not_a_project(
            root, "There is nothing to export here; point --root at a game repo."
        )
    presets = parse_presets(presets_file.read_text(encoding="utf-8", errors="replace"))
    wanted = "Web Debug" if debug else preset
    if wanted not in presets:
        return Found(
            lines=[
                f"No preset named {wanted!r} in export_presets.cfg.",
                "Presets present: " + (", ".join(presets) if presets else "(none)"),
            ],
            fields={"found": 0, "preset": wanted},
        )
    exe = _find_godot(godot, root)
    if exe is None:
        return _no_godot(wanted)
    mismatch, _engine_note, _face = engine_face(root, exe, None)
    if mismatch:
        return Found(
            lines=[mismatch, "Nothing was exported."],
            status="FAIL",
            fields={"found": 1, "preset": wanted, "failed_step": "engine"},
        )

    lines: list[str] = [f"export {wanted!r} from {root} using {exe}"]
    failed_step = ""
    try:
        scratch = tempfile.TemporaryDirectory(prefix="gameright-export-")
    except OSError as exc:
        return Found(
            lines=[
                lines[0],
                "The export did not run: no scratch folder could be "
                f"created ({exc.strerror or exc}); the tree was not touched.",
            ],
            status="FAIL",
            fields={"found": 1, "preset": wanted, "failed_step": "prepare-scratch"},
        )
    with scratch:
        work = Path(scratch.name) / "tree"
        try:
            shutil.copytree(root, work, symlinks=True)
        except OSError as exc:
            return Found(
                lines=[
                    lines[0],
                    "The export did not run: the tree could not be "
                    f"copied to the scratch folder ({exc.strerror or exc}); "
                    "the tree was not touched.",
                ],
                status="FAIL",
                fields={
                    "found": 1,
                    "preset": wanted,
                    "failed_step": "prepare-scratch",
                },
            )
        project_path = work / "project.godot"
        project_original = project_path.read_text(encoding="utf-8")
        counts, changed = apply_mips(work, write=True, dirs=mip_dirs)
        lines.append(
            f"step texture_mips flipped={counts['on']} inserted={counts['insert']}"
        )
        code, tail = _run_step(
            [str(exe), "--headless", "--path", str(work), "--import"], timeout
        )
        lines.append(f"step godot-import exit={code}" + (f" ({_clip(tail)})" if tail else ""))
        if code != 0:
            failed_step = "godot-import"
        else:
            stripped, n = _MCP_AUTOLOAD.subn("", project_original)
            if n:
                project_path.write_text(stripped, encoding="utf-8")
            if not _prepare_output(lines, out_dir):
                failed_step = "prepare-output"
            if not failed_step:
                mode = "--export-debug" if debug else "--export-release"
                code, tail = _run_step(
                    [
                        str(exe),
                        "--headless",
                        "--path",
                        str(work),
                        mode,
                        wanted,
                        str(out_dir / "index.html"),
                    ],
                    timeout,
                )
                lines.append(
                    f"step godot-export exit={code}" + (f" ({_clip(tail)})" if tail else "")
                )
                if code != 0:
                    failed_step = "godot-export"
    lines.append("tree untouched: the pipeline ran in a scratch copy of the tree")
    if failed_step:
        return Found(
            lines=lines,
            status="FAIL",
            fields={"found": 1, "preset": wanted, "failed_step": failed_step},
        )
    stamp = stamp_export(out_dir, root)
    lines.extend(f"postexport: {line}" for line in stamp.lines)
    if stamp.status != "PASS":
        return Found(
            lines=lines,
            status="FAIL",
            fields={"found": 1, "preset": wanted, "failed_step": "postexport"},
        )
    (out_dir / ".nojekyll").touch()
    files = sorted(
        f"{p.name} {p.stat().st_size}" for p in out_dir.iterdir() if p.is_file()
    )
    lines.append("files: " + ", ".join(files))
    return Found(
        lines=lines,
        status="PASS",
        fields={
            "found": 1,
            "preset": wanted,
            "out": str(out_dir),
            "build_id": stamp.fields.get("build_id", ""),
        },
    )

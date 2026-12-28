from __future__ import annotations
import json
import zipfile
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
from .presets import _find_godot, _no_godot, _not_a_project, _prepare_output, _run_step
from .itch import _project_name, _ship_version, parse_preset_details


def _size(path: Path) -> int:
    """Bytes in an export artifact; a macOS .app bundle is a folder."""
    if path.is_dir():
        return sum(f.stat().st_size for f in path.rglob("*") if f.is_file())
    return path.stat().st_size if path.is_file() else 0


def run_export_itch(
    root: Path,
    *,
    godot: str | None = None,
    preset: str,
    channel: str,
    zip_it: bool = False,
    timeout: int = 900,
) -> Found:
    """The itch export: import -> export -> verify -> stamp (-> zip).

    Preflight refuses in plain words before anything runs: the
    preset must exist and promise an export path, the Godot binary
    must be findable, the export templates for its version must be
    installed, and the version must have a source. Nothing in the
    tree is patched — the import's own cache is the only side
    effect, exactly as in the game pipeline.
    """
    if not root.is_dir():
        return _missing_root(root, "the export")
    presets_file = root / "export_presets.cfg"
    if not (root / "project.godot").is_file() or not presets_file.is_file():
        return _not_a_project(
            root, "There is nothing to export here; point --root at a game repo."
        )
    text = presets_file.read_text(encoding="utf-8", errors="replace")
    details = {d["name"]: d for d in parse_preset_details(text)}
    if preset not in details:
        return Found(
            lines=[
                f"No preset named {preset!r} in export_presets.cfg.",
                "Presets present: "
                + (", ".join(details) if details else "(none)"),
            ],
            fields={"found": 0, "preset": preset},
        )
    detail = details[preset]
    if not detail["export_path"]:
        return Found(
            lines=[
                f"Preset {preset!r} declares no export_path in "
                "export_presets.cfg.",
                "The itch target exports where the preset promises "
                "to write; give the preset an export path (the editor "
                "writes one when the preset is created) and try again.",
            ],
            status="FAIL",
            fields={"found": 1, "preset": preset, "failed_step": "preset-export-path"},
        )
    exe = _find_godot(godot, root)
    if exe is None:
        return _no_godot(preset)
    _version, templates_problem = _templates_problem(exe)
    if templates_problem:
        return Found(
            lines=[templates_problem, "Nothing was exported."],
            status="FAIL",
            fields={"found": 1, "preset": preset, "failed_step": "export-templates"},
        )
    mismatch, _engine_note, _face = engine_face(root, exe, _version)
    if mismatch:
        return Found(
            lines=[mismatch, "Nothing was exported."],
            status="FAIL",
            fields={"found": 1, "preset": preset, "failed_step": "engine"},
        )
    label, version_source, version_problem = _ship_version(root)
    if version_problem:
        return Found(
            lines=[
                version_problem,
                "Nothing was exported: an itch build ships stamped "
                "with its version, and this tree's version has no "
                "readable source.",
            ],
            status="FAIL",
            fields={"found": 1, "preset": preset, "failed_step": "version"},
        )
    export_path = Path(detail["export_path"])
    if not export_path.is_absolute():
        export_path = root / export_path
    out_dir = export_path.parent
    lines: list[str] = [
        f"export {preset!r} (itch target, channel {channel}) from {root} using {exe}",
        f"version: {label} ({version_source})",
    ]
    if not _prepare_output(lines, out_dir):
        return Found(
            lines=lines,
            status="FAIL",
            fields={"found": 1, "preset": preset, "failed_step": "prepare-output"},
        )
    code, tail = _run_step(
        [str(exe), "--headless", "--path", str(root), "--import"], timeout
    )
    lines.append(f"step godot-import exit={code}" + (f" ({_clip(tail)})" if tail else ""))
    if code != 0:
        return Found(
            lines=lines,
            status="FAIL",
            fields={"found": 1, "preset": preset, "failed_step": "godot-import"},
        )
    code, tail = _run_step(
        [
            str(exe),
            "--headless",
            "--path",
            str(root),
            "--export-release",
            preset,
            str(export_path),
        ],
        timeout,
    )
    lines.append(f"step godot-export exit={code}" + (f" ({_clip(tail)})" if tail else ""))
    if code != 0:
        return Found(
            lines=lines,
            status="FAIL",
            fields={"found": 1, "preset": preset, "failed_step": "godot-export"},
        )
    artifacts: list[Path] = []
    problems: list[str] = []
    bundle = export_path.suffix == ".app" and export_path.is_dir()
    if _size(export_path) > 0 and (bundle or export_path.is_file()):
        artifacts.append(export_path)
    else:
        problems.append(
            f"the export reported success but {export_path} is not "
            "there (or is empty) — the preset did not deliver what "
            "it promised"
        )
    pck = export_path.with_suffix(".pck")
    if detail["embed_pck"] is False:
        if pck.is_file() and pck.stat().st_size > 0:
            artifacts.append(pck)
        else:
            problems.append(
                f"the preset does not embed its .pck, but {pck} is "
                "not beside the export (or is empty) — the build "
                "would ship without its data"
            )
    elif pck.is_file() and pck.stat().st_size > 0:
        artifacts.append(pck)
    if problems:
        lines.extend(problems)
        return Found(
            lines=lines,
            status="FAIL",
            fields={"found": 1, "preset": preset, "failed_step": "verify-artifacts"},
        )
    for artifact in artifacts:
        lines.append(
            f"artifact: {_rel(root, artifact)} {_size(artifact)} bytes"
        )
    stamp = {
        "version": label,
        "channel": channel,
        "preset": preset,
        "platform": detail["platform"],
    }
    (out_dir / "version.json").write_text(
        json.dumps(stamp, indent=2) + "\n", encoding="utf-8"
    )
    lines.append(f"stamped {out_dir} with version {label} (version.json)")
    zip_path: Path | None = None
    if zip_it:
        project = _project_name(root).replace(" ", "")
        zip_path = out_dir.parent / f"{project}-{label}-{channel}.zip"
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for artifact in sorted(out_dir.rglob("*")):
                if artifact.is_file():
                    zf.write(artifact, artifact.relative_to(out_dir))
        lines.append(
            f"upload unit: {zip_path} {zip_path.stat().st_size} bytes "
            "(the export folder's contents, zipped)"
        )
    unit = zip_path if zip_path is not None else out_dir
    platform = detail["platform"] or channel
    lines.append(
        f"release time: upload {unit.name} in the browser (itch.io "
        "project dashboard -> Uploads -> Upload new file), tick the "
        f"{platform} platform box, and save. No tooling holds the "
        "itch account — the browser upload is the route, deliberately."
    )
    return Found(
        lines=lines,
        status="PASS",
        fields={
            "found": 1,
            "target": "itch",
            "preset": preset,
            "channel": channel,
            "version": label,
            "out": str(out_dir),
            "zip": str(zip_path) if zip_path is not None else "",
        },
    )

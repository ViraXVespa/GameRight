from __future__ import annotations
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
from .content import _content_files, _content_problem
from .presets import _find_godot, _not_a_project
from .itch import _not_ready, _ship_version, parse_preset_details
from .stamp import _version_label


def _build_ship_check_content(
    root: Path, config: dict, config_problem: str
) -> Found:
    """Prove a declared content site is ready to export.

    The content counterpart of the Godot readiness gate: what the
    export stands on is the declaration itself — the config must
    read clean, and the named source must be there, hold files, and
    carry an index page. No Godot input is consulted: a content
    site has no binary, no templates, no version stamp.
    """
    source = config["source"]
    source_dir = root / source
    problems: list[str] = []
    notes: list[str] = []
    if config_problem:
        problems.append(config_problem)
    problem = _content_problem(source_dir, source)
    if problem:
        problems.append(problem)
    else:
        files = _content_files(source_dir)
        total = sum(p.stat().st_size for p in files)
        notes.append(
            f"source: {source}/ ({len(files)} file(s), {total} bytes, "
            "index.html at its top)"
        )
    header = f"ship target: pages (content site, source {source}/)"
    fields = {"found": 1, "target": "pages", "source": source}
    if problems:
        return _not_ready(header, problems, notes, fields)
    lines = [
        header,
        *notes,
        "ready: `gameright ship export` assembles this site into "
        "the publish folder (_out/web by default)",
    ]
    return Found(lines=lines, status="PASS", fields=fields)


def build_ship_check(root: Path, godot: str | None = None) -> Found:
    """Prove a tree's declared ship target is ready to export.

    The adoption gate: every input an export stands on is checked
    and every problem is listed in plain words — the ship config
    itself, the named preset (and, for itch, its export path), the
    Godot binary, the export templates for its version, and the
    version source. A declared content site stands on its
    declaration instead (see _build_ship_check_content). PASS
    means the tree is genuinely ready; FAIL lists what is missing,
    all of it, not just the first.
    """
    if not root.is_dir():
        return _missing_root(root, "the ship configuration")
    config, config_problem = ship_config(root)
    target = config["target"]
    preset = config["preset"]
    if target == "pages" and config["source"]:
        return _build_ship_check_content(root, config, config_problem)
    presets_file = root / "export_presets.cfg"
    if not (root / "project.godot").is_file() or not presets_file.is_file():
        return _not_a_project(
            root,
            "There is no ship target to check here; point --root "
            "at a game repo.",
            fields={"found": 0, "target": target},
        )
    problems: list[str] = []
    notes: list[str] = []
    if config_problem:
        problems.append(config_problem)
    text = presets_file.read_text(encoding="utf-8", errors="replace")
    details = {d["name"]: d for d in parse_preset_details(text)}
    detail = details.get(preset)
    if detail is None:
        problems.append(
            f"no preset named {preset!r} in export_presets.cfg "
            "(presets present: "
            + (", ".join(details) if details else "(none)")
            + ")"
        )
    elif target == "itch" and not detail["export_path"]:
        problems.append(
            f"preset {preset!r} declares no export_path — the itch "
            "target exports where the preset promises to write"
        )
    exe = _find_godot(godot, root)
    face: dict = {}
    if exe is None:
        problems.append(
            "no Godot executable found (looked at --godot, $GODOT_BIN, "
            "`godot` on PATH, and the pinned install)"
        )
    else:
        version, templates_problem = _templates_problem(exe)
        if templates_problem:
            problems.append(templates_problem)
        else:
            notes.append(f"godot: {exe} (export templates for {version} installed)")
        mismatch, engine_note, face = engine_face(root, exe, version)
        if mismatch:
            problems.append(mismatch)
        elif engine_note:
            notes.append(engine_note)
    label, version_source, version_problem = _ship_version(root)
    if version_problem:
        if target == "pages" and _version_label(root) != "dev":
            label = _version_label(root)
            notes.append(f"version: {label} (scripts/data/version.json)")
        else:
            problems.append(f"version source: {version_problem}")
    else:
        notes.append(f"version: {label} ({version_source})")
    if target == "pages" and config["music"]:
        missing_music = [
            rel for rel in config["music"] if not (root / rel).is_file()
        ]
        if missing_music:
            problems.append(
                "streamed music declared in the ship section is "
                "missing from the tree: " + ", ".join(missing_music)
            )
        else:
            notes.append(
                "music: "
                + ", ".join(config["music"])
                + " (declared in the ship section)"
            )
    header = f"ship target: {target} (preset {preset!r}"
    if target == "itch":
        header += f", channel {config['channel'] or '(undeclared)'}"
    header += ")"
    fields = {
        "found": 1,
        "target": target,
        "preset": preset,
        "channel": config["channel"],
        **face,
    }
    if problems:
        return _not_ready(header, problems, notes, fields)
    lines = [
        header,
        *notes,
        "ready: `gameright ship export` builds this tree's target",
    ]
    return Found(lines=lines, status="PASS", fields={**fields, "version": label})


def check_command(ctx) -> tuple[str, dict]:
    found = build_ship_check(_root(ctx), godot=getattr(ctx.args, "godot", None))
    ctx.out.extend(found.lines)
    return found.status, found.fields

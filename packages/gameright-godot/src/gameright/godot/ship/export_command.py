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
from .export import run_export
from .content import run_export_content
from .itch_export import run_export_itch


def export_command(ctx) -> tuple[str, dict]:
    root = _root(ctx)
    config, problem = ship_config(root)
    if problem:
        ctx.out.line(problem)
        ctx.out.line(
            "ship export did not run: fix the ship section in "
            "design/routes.yaml first."
        )
        return "FAIL", {"found": 0, "error": "ship-config"}
    debug = bool(getattr(ctx.args, "debug", False))
    zip_it = bool(getattr(ctx.args, "zip", False))
    out_arg = getattr(ctx.args, "out", None)
    timeout = int(getattr(ctx.args, "timeout", 900) or 900)
    if config["target"] == "itch":
        if debug:
            ctx.out.line(
                "--debug exports the Web Debug preset, a pages-target "
                "mode; this tree's ship target is itch. Nothing was "
                "exported."
            )
            return "INFO", {"found": 0, "target": "itch"}
        if out_arg:
            ctx.out.line(
                "The itch target exports where the configured preset's "
                "export_path points; --out applies to the pages target "
                "only. Nothing was exported."
            )
            return "INFO", {"found": 0, "target": "itch"}
        found = run_export_itch(
            root,
            godot=getattr(ctx.args, "godot", None),
            preset=str(getattr(ctx.args, "preset", None) or config["preset"]),
            channel=config["channel"],
            zip_it=zip_it,
            timeout=timeout,
        )
        ctx.out.extend(found.lines)
        return found.status, found.fields
    if zip_it:
        ctx.out.line(
            "--zip packs an itch upload unit; this tree's ship target "
            "is pages, whose export publishes a folder, not a zip. "
            "Nothing was exported."
        )
        return "INFO", {"found": 0, "target": "pages"}
    if config["source"]:
        if debug:
            ctx.out.line(
                "--debug exports the Web Debug preset, a Godot-build "
                "mode; this tree's pages target is a declared "
                f"content site (source {config['source']}/), which "
                "has no presets. Nothing was exported."
            )
            return "INFO", {
                "found": 0,
                "target": "pages",
                "source": config["source"],
            }
        if getattr(ctx.args, "preset", None):
            ctx.out.line(
                "--preset names a Godot export preset; this tree's "
                "pages target is a declared content site (source "
                f"{config['source']}/), which has no presets — its "
                "export assembles the source as it stands. Nothing "
                "was exported."
            )
            return "INFO", {
                "found": 0,
                "target": "pages",
                "source": config["source"],
            }
        if out_arg:
            out_dir = Path(str(out_arg)).expanduser()
            if not out_dir.is_absolute():
                out_dir = root / out_dir
        else:
            out_dir = root / "_out" / "web"
        found = run_export_content(root, out_dir, source=config["source"])
        ctx.out.extend(found.lines)
        return found.status, found.fields
    if out_arg:
        out_dir = Path(str(out_arg)).expanduser()
        if not out_dir.is_absolute():
            out_dir = root / out_dir
    elif debug:
        return _export_debug_needs_out(ctx)
    else:
        out_dir = root / "_out" / "web"
    found = run_export(
        root,
        out_dir,
        godot=getattr(ctx.args, "godot", None),
        preset=str(getattr(ctx.args, "preset", None) or config["preset"]),
        debug=debug,
        timeout=timeout,
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields


def _export_debug_needs_out(ctx) -> tuple[str, dict]:
    ctx.out.line(
        "--debug needs --out DIR (a scratch folder): _out/web/ ships the "
        "release export only, as in the demo."
    )
    return "INFO", {"found": 0}

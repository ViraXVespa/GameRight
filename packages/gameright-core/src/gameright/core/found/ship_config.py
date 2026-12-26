from __future__ import annotations
from pathlib import Path
from .ship import SHIP_DEFAULT_PRESET, SHIP_TARGETS, _SHIP_KEYS, _SHIP_SCALAR_KEYS, _ship_path_list
from .routesdata import _routes_data


def ship_config(root: Path) -> tuple[dict, str]:
    """(config, problem) for a tree's declared ship target.

    The config always carries the six keys, with defaults filled:

        target   "pages" (the default) or "itch"
        preset   the export preset name for the target
                 ("Web" when a pages tree declares none)
        channel  the itch channel / platform label ("" when a tree
                 declares none; an itch tree must declare one)
        source   the pages target's content source: a tree-relative
                 folder holding a static site (an index.html at its
                 top) that the export assembles as-is instead of
                 building a Godot Web export ("" when a tree
                 declares none — the pages target then means the
                 Web build it has always meant; a site folder merely
                 existing in the tree declares nothing)
        music    the streamed music the pages stamp copies next to
                 a Web export: a tuple of tree-relative file paths,
                 or None when the tree declares none — an undeclared
                 tree stamps with no streamed music (the stamp says
                 so), it does not owe any particular files
        mip_dirs the folders whose texture imports `ship mips`
                 flips: a tuple of tree-relative folder paths, or
                 None when the tree declares none — an undeclared
                 tree gets the default folders the command names
                 (assets/sprites, assets/tiles, assets/props,
                 assets/fx); a declaration replaces them wholesale

    A project declares its release target with a top-level ``ship``
    section in design/routes.yaml — the file that already declares
    the tree's layout to the tools (code_roots, file_types):

        ship:
          target: itch
          preset: "Windows Desktop"
          channel: windows

    A content site declares its folder instead of a preset:

        ship:
          target: pages
          source: site

    A pages game declares its streamed music and, when its texture
    imports live outside the default folders, its mip folders:

        ship:
          target: pages
          music:
            - assets/audio/music_dungeon.mp3
            - assets/audio/music_hub.wav
          mip_dirs: [assets/sprites, assets/tiles]

    Undeclared — no routes file, or no ship section in it — the
    config is the pages default and demo-era trees behave exactly
    as they did before targets existed.

    A routes.yaml that is present but unreadable, or a ship section
    that is malformed (not a mapping, unknown keys, a scalar value
    that is not a single string, a list value that is not a list of
    paths inside the tree, an unknown target, an itch target with
    no preset or no channel, a source that is not a folder inside
    the tree, a source declared for the itch target, or a source
    and a preset declared together), comes back as a problem in
    plain words alongside the best-effort config: the declaration
    is the one input the ship verdicts stand on, so a broken one
    is reported by the consumers, never silently defaulted past.
    The config returned with a problem carries what could be read,
    so a check can list the problem and still report on the rest
    of the tree.
    """
    config = {
        "target": "pages",
        "preset": SHIP_DEFAULT_PRESET,
        "channel": "",
        "source": "",
        "music": None,
        "mip_dirs": None,
    }
    data, problem = _routes_data(root)
    if problem:
        return config, problem
    if not isinstance(data, dict) or "ship" not in data:
        return config, ""
    raw = data["ship"]
    if not isinstance(raw, dict):
        return config, (
            "design/routes.yaml ship must be a mapping with target, "
            "preset, channel, source, music and mip_dirs, e.g. "
            "ship: {target: itch, "
            'preset: "Windows Desktop", channel: windows} written '
            "in block style"
        )
    if not raw:
        return config, ""
    unknown = [key for key in raw if key not in _SHIP_KEYS]
    if unknown:
        return config, (
            f"design/routes.yaml ship names unknown key(s): "
            f"{', '.join(unknown)} — a ship section declares only "
            "target, preset, channel, source, music and mip_dirs"
        )
    for key in _SHIP_SCALAR_KEYS:
        if key not in raw:
            continue
        value = raw[key]
        if not isinstance(value, str) or not value.strip():
            return config, (
                f"design/routes.yaml ship {key} must be a single "
                f"value, got {value!r}"
            )
        config[key] = value.strip()
    for key, kind in (("music", "file"), ("mip_dirs", "folder")):
        paths, list_problem = _ship_path_list(raw, key, kind)
        if list_problem:
            return config, list_problem
        config[key] = paths
    if config["target"] not in SHIP_TARGETS:
        return config, (
            f"design/routes.yaml ship target {config['target']!r} is "
            f"not a target the ship tools know — the targets are "
            f"{' and '.join(SHIP_TARGETS)}"
        )
    if "source" in raw:
        source = config["source"].replace("\\", "/").rstrip("/")
        config["source"] = source
        if (
            source.startswith("/")
            or source == "."
            or ".." in source.split("/")
        ):
            return config, (
                "design/routes.yaml ship source must be a folder "
                f"inside the tree, got {raw['source']!r} — name the "
                "folder holding the site, e.g. source: site"
            )
        if config["target"] == "itch":
            return config, (
                "design/routes.yaml ship declares a content source "
                f"({source}) but its target is itch — a source is a "
                "pages-target declaration: the itch target builds "
                "an export preset, and a content site is not built. "
                "Remove source, or declare target: pages"
            )
        if "preset" in raw:
            return config, (
                "design/routes.yaml ship declares both a content "
                f"source ({source}) and an export preset "
                f"({config['preset']!r}) — a content site has no "
                "preset: the export assembles the source as it "
                "stands. Remove preset, or remove source to go "
                "back to the Web build"
            )
    if config["target"] == "itch":
        if "preset" not in raw:
            config["preset"] = ""
            return config, (
                "design/routes.yaml ship declares the itch target "
                "but no preset — name the export preset the target "
                "builds, e.g. preset: \"Windows Desktop\""
            )
        if not config["channel"]:
            return config, (
                "design/routes.yaml ship declares the itch target "
                "but no channel — name the itch channel the build "
                "uploads to, e.g. channel: windows"
            )
    return config, ""

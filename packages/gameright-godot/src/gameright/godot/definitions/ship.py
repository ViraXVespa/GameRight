"""The ship group's command definitions.

One module per phase group, registered through the ``gameright.commands``
entry point (see this package's pyproject) — core discovers and merges
them with every other installed provider; nothing here is imported by
core. The group moved here from the root distribution's ``wdbtools``
in issue #98: every ship command works on a Godot tree, so the group
ships with the Godot toolset."""

from __future__ import annotations

from gameright.core.registry import Arg, Command, Registry, flag, read_form, stand_down, value

from gameright.core.definitions import register_about

ship_root_arg = Arg(
    "root",
    help="Game tree to work on (default: the project tree the working directory is in).",
)

def register(registry: Registry) -> None:
    registry.register(
        Command(
            name="mips",
            group="ship",
            help="Enable texture mipmaps on the 3D world imports (folders: the ship section's mip_dirs in design/routes.yaml, defaulting to assets/sprites, assets/tiles, assets/props, assets/fx).",
            handler="gameright.godot.ship:mips_command",
            args=(
                ship_root_arg,
                Arg("check", kind="flag", help="Report only: FAIL if any import is waiting on the flip."),
            ),
            access=lambda a: not flag(a, "check"),
            posture=read_form((("check", True),), "the check mode", specimens=({}, {"check": True})),
        )
    )
    registry.register(
        Command(
            name="export",
            group="ship",
            help="Export the tree's declared ship target (design/routes.yaml): pages (Web build + postexport stamp, or a declared content site assembled as-is), or itch (preset export, verified, version-stamped, optional upload zip).",
            handler="gameright.godot.ship:export_command",
            args=(
                ship_root_arg,
                Arg("out", help="Pages target: export folder (default: <root>/_out/web; a relative path is taken from --root)."),
                Arg("godot", help="Godot executable (default: $GODOT_BIN, then `godot` on PATH)."),
                Arg("preset", help="Export preset name (default: the tree's ship config preset, else Web)."),
                Arg("debug", kind="flag", help="Pages target: export the 'Web Debug' preset instead; needs --out (a scratch folder)."),
                Arg("zip", kind="flag", help="Itch target: also pack the export folder's contents as the upload zip, named with project, version and channel."),
                Arg("timeout", type="int", default=900, help="Per-step timeout in seconds (default 900)."),
            ),
            access="write",
            posture=stand_down("The ship export surface", "its export"),
        )
    )
    registry.register(
        Command(
            name="check",
            group="ship",
            help="Prove a tree's declared ship target is ready to export: config, preset, Godot binary, export templates for its version, version source — or, for a declared content site, its source folder and index page.",
            handler="gameright.godot.ship:check_command",
            args=(
                ship_root_arg,
                Arg("godot", help="Godot executable (default: $GODOT_BIN, then `godot` on PATH)."),
            ),
            access="read",
        )
    )
    registry.register(
        Command(
            name="postexport",
            group="ship",
            help="Stamp a Godot Web export: build id from the binary, cache-busted shell, notes script, and the streamed music the tree declares (ship section's music in design/routes.yaml, or --music) copied in; a tree that declares no music stamps without it.",
            handler="gameright.godot.ship:postexport_command",
            args=(
                Arg("target", kind="positional", help="The export folder to stamp (the one holding index.html)."),
                ship_root_arg,
                Arg("notes-only", kind="flag", help="Only ensure the notes script tag in index.html."),
                Arg(
                    "music",
                    help="Comma-separated streamed-music paths under --root, overriding the tree's declaration "
                    "(default: the music declared in the ship section of design/routes.yaml; a tree that declares none stamps with no streamed music).",
                ),
            ),
            access="write",
            posture=stand_down(
        "The ship postexport surface", "its post-export acts"
    ),
        )
    )
    registry.register(
        Command(
            name="notes",
            group="ship",
            help="Publish the version/changelog JSON onto a Pages site as loose data files and a notes.js payload.",
            handler="gameright.godot.ship:notes_command",
            args=(
                ship_root_arg,
                Arg("site", help="Site folder to write data/ into (default: <root>/site)."),
            ),
            access="write",
            posture=stand_down("The ship notes surface", "its notes writes"),
        )
    )

    registry.register(
        Command(
            name="pages-hash",
            group="ship",
            help="Print a stable hash of the game-affecting export inputs, so a Pages build can skip a full Godot export when it has not moved (restored from the demo's release pages-hash, generalised: the inputs are declared in design/pages-hash.toml, else project.godot, export_presets.cfg and the code roots). --out writes the hash to a stamp file. A tree with no project.godot or no inputs says so and hashes nothing.",
            handler="gameright.godot.ship.pageshash:pages_hash_cmd",
            args=(
                ship_root_arg,
                Arg("out", help="Optional stamp file to write the hash to."),
            ),
            access=lambda a: bool(value(a, "out")),
            posture=read_form((( "out", None),), "the hash read, no stamp written", specimens=({"out": "stamp.txt"}, {})),
        )
    )

    register_about(registry, "ship")

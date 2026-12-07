"""The ship group's command definitions.

One module per phase group, registered through the ``gameright.commands``
entry point (see the root pyproject) — core discovers and merges them
with every other installed provider; nothing here is imported by core."""

from __future__ import annotations

from gameright.core.registry import Arg, Command, Registry

from gameright.core.definitions import register_about

ship_root_arg = Arg(
    "root",
    help="Game tree to work on (default: this package's checkout).",
)

def register(registry: Registry) -> None:
    registry.register(
        Command(
            name="hash",
            group="ship",
            help="Hash the game-affecting export inputs, so Pages can skip a Godot export when it matches.",
            handler="wdbtools.ship:hash_command",
            args=(
                ship_root_arg,
                Arg("out", help="Optional stamp file to write the hash into."),
            ),
        )
    )
    registry.register(
        Command(
            name="mips",
            group="ship",
            help="Enable texture mipmaps on the 3D world imports (assets/sprites, tiles, props, fx).",
            handler="wdbtools.ship:mips_command",
            args=(
                ship_root_arg,
                Arg("check", kind="flag", help="Report only: FAIL if any import is waiting on the flip."),
            ),
        )
    )
    registry.register(
        Command(
            name="export",
            group="ship",
            help="Export the Web build: mips, import, Godot export, and the postexport stamp.",
            handler="wdbtools.ship:export_command",
            args=(
                ship_root_arg,
                Arg("out", help="Export folder (default: <root>/_out/web; a relative path is taken from --root)."),
                Arg("godot", help="Godot executable (default: $GODOT_BIN, then `godot` on PATH)."),
                Arg("preset", default="Web", help="Export preset name (default: Web)."),
                Arg("debug", kind="flag", help="Export the 'Web Debug' preset instead; needs --out (a scratch folder)."),
                Arg("timeout", type="int", default=900, help="Per-step timeout in seconds (default 900)."),
            ),
        )
    )
    registry.register(
        Command(
            name="postexport",
            group="ship",
            help="Stamp a Godot Web export: build id from the binary, cache-busted shell, notes script, streamed music.",
            handler="wdbtools.ship:postexport_command",
            args=(
                Arg("target", kind="positional", help="The export folder to stamp (the one holding index.html)."),
                ship_root_arg,
                Arg("notes-only", kind="flag", help="Only ensure the notes script tag in index.html."),
                Arg(
                    "music",
                    help="Comma-separated streamed-music paths under --root "
                    "(default: assets/audio/music_dungeon.mp3, assets/audio/music_hub.wav).",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="notes",
            group="ship",
            help="Publish the version/changelog JSON onto a Pages site as loose data files and a notes.js payload.",
            handler="wdbtools.ship:notes_command",
            args=(
                ship_root_arg,
                Arg("site", help="Site folder to write data/ into (default: <root>/site)."),
            ),
        )
    )

    register_about(registry, "ship")

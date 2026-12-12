"""The media group's command definitions.

This package registers through the ``gameright.commands`` entry point
(see this package's pyproject) — core discovers and merges these
definitions with every other installed provider; nothing here is
imported by core."""

from __future__ import annotations

from gameright.core.registry import Arg, Command, Registry

from gameright.core.definitions import register_about

root_arg = Arg(
    "root",
    help="Tree to look in (default: the project tree the working directory is in).",
)

def register(registry: Registry) -> None:
    registry.register(
        Command(
            name="animatic",
            group="media",
            help="Assemble an animatic from still panels: per-panel holds under slow push-ins, hard cuts, a white gutter-flash at page turns, and a sound-design cue layout (no score) — panels manifest + dwell map in, MP4 + timeline manifest out.",
            handler="gameright.media.animatic:animatic",
            args=(
                Arg(
                    "manifest",
                    kind="positional",
                    help="Panels manifest JSON: {panel_id: image} (the novel's FINAL-MANIFEST shape) or an ordered list of image paths / {id, file} objects.",
                ),
                Arg(
                    "dwells",
                    kind="positional",
                    help="Dwell map JSON: {panel_id: seconds} each panel is held.",
                ),
                Arg("pages", default="", help="Pages JSON: {panel_id: page} — a white gutter-flash lands where the page changes (default: no page turns)."),
                Arg("cues", default="", help="Sound-design cue sheet JSON: a list of {file, panel|at, offset, gain, fade_in, fade_out} (default: a silent track)."),
                Arg("out", help="Output MP4 (default: <root>/_logs/animatic/animatic.mp4)."),
                Arg("timeline", default="", help="Timeline manifest JSON path (default: beside --out, named <out stem>.timeline.json)."),
                Arg("size", default="1280x720", help="Output size: x, x-square, x-portrait or WxH (default: 1280x720)."),
                Arg("fps", type="int", default=30, help="Frames per second (default: 30)."),
                Arg("zoom", type="float", default=1.07, help="Push-in end zoom (default: 1.07; 1.0 holds each panel still)."),
                Arg("flash", type="float", default=0.13, help="Page-turn flash seconds (default: 0.13; 0 turns flashes off)."),
                root_arg,
            ),
        )
    )
    registry.register(
        Command(
            name="clip",
            group="media",
            help="ffmpeg clip edits: info, trim, crossfade join, caption, side-by-side, X/GIF export, crop, zoom, fit, wipe, pip, mark, plus the compose layer (ba, punch, callout, montage, spec).",
            handler="gameright.media.clip:clip",
            args=(
                Arg(
                    "op",
                    kind="positional",
                    help="What to do.",
                    choices=(
                        "info", "trim", "join", "caption", "sbs", "export",
                        "crop", "zoom", "fit", "wipe", "pip", "mark",
                        "ba", "punch", "callout", "montage", "spec",
                    ),
                ),
                Arg(
                    "inputs",
                    kind="positional",
                    many=True,
                    help="Input clip(s): one for most ops, two for sbs/wipe/pip/ba, two or more for join/montage; spec takes the JSON edit list.",
                ),
                Arg(
                    "root",
                    help="Tree the default output folder and tools/data/movies.json live in (default: the project tree the working directory is in).",
                ),
                Arg("out", help="Output path (default: <root>/_logs/clip/<op>.mp4)."),
                Arg("start", type="float", default=None, help="trim / caption / zoom start seconds (default: 0; punch: 0.5)."),
                Arg("end", type="float", default=0.0, help="trim / caption / zoom end seconds (0 = to the end)."),
                Arg("fade", type="float", default=0.5, help="join: crossfade seconds."),
                Arg("text", default="", help="caption text."),
                Arg("pos", default="bottom", choices=("top", "bottom"), help="caption position."),
                Arg(
                    "cue",
                    many=True,
                    help="caption: timed cue START,END,TEXT (repeatable; END 0 = to the end).",
                ),
                Arg("labels", default=None, help="sbs/wipe/ba: the two labels, comma separated (default: Before,After); montage: chip titles (default: none)."),
                Arg("font", default="", help="caption font file (default: fontconfig sans)."),
                Arg(
                    "kind",
                    default="x",
                    choices=("x", "gif", "portrait"),
                    help="export target (portrait: 720x1280 box fit, blurred fill unless --fill is set).",
                ),
                Arg("width", type="int", default=0, help="export width (x: max 1280; gif: default 640)."),
                Arg(
                    "box",
                    many=True,
                    help="crop/zoom/mark: X,Y,W,H in px or fractions, or a region name from tools/data/movies.json (repeatable for mark).",
                ),
                Arg("to", default="", help="zoom: end box (the view eases from --box to --to)."),
                Arg("movie", default="", help="Movie in tools/data/movies.json whose regions --box names."),
                Arg("size", default="", help="crop/zoom/fit/export: x, x-square, x-portrait or WxH."),
                Arg(
                    "fill",
                    default="pad",
                    choices=("pad", "crop", "blur", "track", "focus", "box"),
                    help="fit/export/montage: pad, crop, or blurred fill, or a portrait subject-tracking fill (track/focus crop to the callout regions, box needs --box).",
                ),
                Arg(
                    "transition",
                    default="fade",
                    help="join: xfade transition.",
                    choices=(
                        "fade", "dissolve", "fadeblack", "fadewhite", "wipeleft",
                        "wiperight", "wipeup", "wipedown", "slideleft", "slideright",
                        "slideup", "slidedown", "smoothleft", "smoothright",
                        "circleopen", "circleclose", "radial", "pixelize",
                    ),
                ),
                Arg("stack", default="h", choices=("h", "v"), help="sbs: h side by side, v before over after."),
                Arg("hold", type="float", default=None, help="wipe: seconds on before before the sweep (default: 0.6; punch: 1.2)."),
                Arg("sweep", type="float", default=None, help="wipe: seconds per sweep (default: 1.6; punch: 0.4)."),
                Arg("once", kind="flag", help="wipe: sweep once (no sweep back)."),
                Arg("corner", default="tr", choices=("tl", "tr", "bl", "br"), help="pip corner."),
                Arg("scale", type="float", default=0.33, help="pip inset width share."),
                Arg("color", default="#ffd23f", help="mark/callout colour."),
                Arg("no-arrows", kind="flag", help="mark: boxes only, no arrows."),
                Arg("shape", default="box", choices=("box", "ring"), help="callout outline shape."),
                Arg("leader", kind="flag", help="callout: chip offset with a leader line."),
                Arg("layout", default="auto", choices=("auto", "wipe", "sbs", "stack"), help="ba layout (auto: zoom + wipe for a small or subtle change, side by side for a big one)."),
                Arg("style", default="plain", choices=("plain", "promo"), help="wipe/ba: promo = chip labels, eased grip divider, one sweep."),
                Arg("subs", default="", help="wipe/ba --style promo: chip sublines, comma separated (e.g. Week 8,Week 9)."),
                Arg("end-card", default="", help="wipe/ba --style promo and montage: end card TITLE|SUBLINE after the comparison/montage."),
            ),
        )
    )
    registry.register(
        Command(
            name="frames", group="media",
            help="Sample stills from a clip (head/mid/tail by default; or 25%, 12.5s, f40) — one PNG and one manifest line per position.",
            handler="gameright.media.frames:frames",
            args=(
                Arg("clip", kind="positional", help="The clip."),
                Arg("at", many=True, help="Position: head, mid, tail, 25%, 12.5s or f40; repeatable."),
                Arg("out", help="Folder for the PNGs (default: <root>/_logs/frames)."), root_arg,
            ),
        )
    )
    registry.register(
        Command(
            name="sfx",
            group="media",
            help="Placeholder SFX wavs from a cue spec (sine/noise/mix/cat synth graphs).",
            handler="gameright.media.sfx:sfx",
            args=(
                root_arg,
                Arg("spec", default="tools/data/sfx-cues.json", help="Cue spec, relative to --root (default: tools/data/sfx-cues.json)."),
                Arg("only", help="Cue names to include, comma or space separated (default: all cues)."),
                Arg("prefix", default="", help="Only cues whose name starts with this, e.g. p2_."),
                Arg("out-dir", default="assets/audio", help="Where wavs are written, relative to --root (default: assets/audio)."),
                Arg("list", kind="flag", help="List the selected cue names and exit."),
                Arg("check", kind="flag", help="Render to memory and compare with the written wavs; write nothing."),
                Arg("dry-run", kind="flag", help="Report what would be written; write nothing."),
            ),
        )
    )

    register_about(registry, "media")

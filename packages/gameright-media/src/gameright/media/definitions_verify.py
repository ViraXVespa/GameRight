"""The media group's verification commands: the verify-side
reads and the stills they stand on (``frames``, ``seqextract``,
``joincheck``, ``freezescan``). Registered from
``gameright.media.definitions`` so the group's one entry point
stays the whole story; kept in their own module because the
family is one idea — proving things about media files — and
the cap is a real size (see docs/prove.md)."""

from __future__ import annotations

from gameright.core.registry import Arg, Registry, Command, stand_down


def register_verify(registry: Registry, root_arg: Arg) -> None:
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
            access="write",
            posture=stand_down("The media frames surface", "its frame writes"),
        )
    )
    registry.register(
        Command(
            name="seqextract", group="media",
            help="Extract named frames by sequential decode — the extractor that stays honest on joined files whose stream parameters change mid-stream, where ffmpeg's frame-counting filters restart their count.",
            handler="gameright.media.seqextract:seqextract",
            args=(
                Arg("clip", kind="positional", help="The clip."),
                Arg("at", many=True, help="Frame index: f40 or 40 (0-based, by the sequential count); repeatable. At least one is required."),
                Arg("out", help="Folder for the PNGs (default: <root>/_logs/seqextract)."), root_arg,
            ),
            access="write",
            posture=stand_down(
        "The media seqextract surface", "its still writes"
    ),
        )
    )
    registry.register(
        Command(
            name="joincheck", group="media",
            help="Verify a joined file against its source segments: sequential frame counts, boundary frames classified against both sides, and the exit frame held to its max-diff contract.",
            handler="gameright.media.joincheck:joincheck",
            args=(
                Arg("joined", kind="positional", help="The joined file."),
                Arg("segments", kind="positional", many=True, help="The source segments, in assembly order (two or more)."),
                Arg("tol", type="float", default=3.0, help="Boundary tolerance: the mean per-channel difference a frame may sit from its own side and still be that side's frame."),
                Arg("exit-tol", type="int", default=0, help="Exit contract: the largest channel difference allowed between the joined file's last frame and the last segment's."),
                root_arg,
            ),
            access="read",
        )
    )
    registry.register(
        Command(
            name="freezescan", group="media",
            help="Per-clip freeze statistics (runs, frozen total, worst run) from ffmpeg's freezedetect — the first-pass motion check, with optional verdict limits.",
            handler="gameright.media.freezescan:freezescan",
            args=(
                Arg("clips", kind="positional", many=True, help="The clip(s) to scan."),
                Arg("noise", type="float", default=-55.0, help="freezedetect noise threshold, dB (frames quieter than this count as frozen)."),
                Arg("min-dur", type="float", default=0.4, help="Shortest still stretch that counts as a freeze run, seconds."),
                Arg("max-worst", type="float", default=None, help="Fail any clip whose worst freeze run exceeds this many seconds."),
                Arg("max-total", type="float", default=None, help="Fail any clip whose frozen total exceeds this many seconds."),
                root_arg,
            ),
            access="read",
        )
    )


def register(registry: Registry) -> None:
    """The definitions composition entry (GR #2460): this
    module's register function takes the entry module's own
    ``root_arg`` beside the registry, imported at call time —
    the same lazy edge the entry's lazy import of this module
    stood on."""
    from gameright.media.definitions import root_arg

    register_verify(registry, root_arg)

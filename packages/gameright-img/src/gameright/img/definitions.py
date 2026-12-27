"""The img group's command definitions.

This package registers through the ``gameright.commands`` entry point
(see this package's pyproject) — core discovers and merges these
definitions with every other installed provider; nothing here is
imported by core. The handlers live in ``gameright.img.img``, the
thin surface over the ``imglib`` library folded into this same
distribution (the library itself registers nothing: it is
import-only)."""

from __future__ import annotations

from gameright.core.registry import Arg, Command, Registry, flag, read_form, stand_down, value

from gameright.core.definitions import register_about



def register(registry: Registry) -> None:
    registry.register(
        Command(
            name="key",
            group="img",
            help="Key one chroma plate to alpha with the imglib staged keyer (matte.key).",
            handler="gameright.img.img:key_cmd",
            args=(
                Arg("src", kind="positional", help="Plate picture to key (PNG/JPG)."),
                Arg("out", help="Output PNG (default: <src-stem>.keyed.png beside the source)."),
                Arg("band", type="int", help="Edge-band width in px (default: the keyer's size-based pick)."),
            ),
            access="write",
            posture=stand_down("The img key surface", "its image writes"),
        )
    )
    registry.register(
        Command(
            name="remap",
            group="img",
            help="Repaint a generated chroma plate to exact #FF00FF (the demo's plate-remap).",
            handler="gameright.img.img:remap_cmd",
            args=(
                Arg("src", kind="positional", help="Plate picture to remap (PNG/JPG)."),
                Arg("out", help="Output PNG (default: <src-stem>.remap.png beside the source)."),
                Arg("wand", type="float", default=48.0, help="Extra RGB distance to the nearest plate colour that still counts as plate (default 48)."),
                Arg("tol", type="float", help="Lab distance to the nearest plate colour that counts as plate (default: the library's)."),
                Arg("edge", type="int", default=4, help="Inward radius in px to hunt bleed (default 4)."),
                Arg("mask", help="Also write a debug mask PNG (magenta=plate, orange=bleed) here."),
            ),
            access="write",
            posture=stand_down("The img remap surface", "its image writes"),
        )
    )
    registry.register(
        Command(
            name="matte",
            group="img",
            help="Inspect a keyed picture: alpha facts plus the plate-bleed halo check; bleed fails.",
            handler="gameright.img.img:matte_cmd",
            args=(
                Arg("png", kind="positional", help="Keyed PNG to inspect."),
            ),
            access="read",
        )
    )
    registry.register(
        Command(
            name="compare",
            group="img",
            help="Pixel diff of two images with the imglib metrics (score, changed share, regions).",
            handler="gameright.img.img:compare_cmd",
            args=(
                Arg("before", kind="positional", help="Before image."),
                Arg("after", kind="positional", help="After image."),
                Arg("tol", type="int", default=0, help="Per-channel delta that still counts as unchanged (default 0)."),
                Arg("max-ratio", type="float", help="Fail when the changed share of pixels exceeds this fraction (e.g. 0.02)."),
                Arg("heatmap", help="Also write a heatmap PNG of the differences here."),
            ),
            access=lambda a: bool(value(a, "heatmap")),
            posture=read_form(
        (("heatmap", None),), "the report, without the heatmap", specimens=({"heatmap": "h.png"}, {})),
        )
    )
    registry.register(
        Command(
            name="info",
            group="img",
            help="Describe one image: size, alpha, content box, palette (imglib look.describe).",
            handler="gameright.img.img:info_cmd",
            args=(
                Arg("png", kind="positional", help="Image to describe."),
                Arg("colors", type="int", default=6, help="Palette colours to list (default 6)."),
            ),
            access="read",
        )
    )

    registry.register(
        Command(
            name="keytest",
            group="img",
            help="Golden-set keying regression against truth mattes (restored from the demo's media keytest): each truth is composited over a hard synthetic plate and keyed again, and the demo's metrics are judged against the expected-values file. --golden names the golden folder and --expect the expected-values file; --only picks names; --make-truth rewrites the truths. A missing golden folder or expectations file says so and checks nothing.",
            handler="gameright.img.img.keytest:keytest_cmd",
            args=(
                Arg("golden", help="Golden folder holding truth/, sources/ and keytest_expect.json (default: the set shipped beside the img tests)."),
                Arg("expect", help="Expected-values file (default: keytest_expect.json in the golden folder)."),
                Arg("only", help="Comma-separated golden names."),
                Arg("make-truth", kind="flag", help="Rewrite the truth mattes from the current key of the source plates."),
            ),
            access=lambda a: flag(a, "make_truth"),
            posture=read_form((( "make_truth", False),), "the golden-set check, truths kept", specimens=({"make_truth": True}, {})),
        )
    )

    register_about(registry, "img")

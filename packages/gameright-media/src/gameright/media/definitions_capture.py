"""The media group's capture command: the standing
visual-review capture (``capture-review-media``). Registered
from ``gameright.media.definitions`` so the group's one
entry point stays the whole story; kept in its own module
because the family is one idea — photographing a build's
pages for review — and the cap is a real size (see
docs/prove.md)."""

from __future__ import annotations

from gameright.core.registry import Arg, Command, Registry, stand_down

root_arg = Arg("root", help="Tree to look in (default: the working directory's project tree).")


def register_capture(registry: Registry) -> None:
    registry.register(Command(
        name="capture-review-media", group="media",
        help="Capture a build's pages for visual review: every HTML page under the build tree, photographed full-page at both widths (wide 1440x900, narrow 390x844) in a headless browser over a local serving, filed as one stamped set per build head — the standing capture a review step invokes instead of staffing screenshots by hand.",
        handler="gameright.media.capturereview:capture_review_media",
        args=(
            Arg("build", required=True, help="The build head (or state name) the captures are of: it names the set's folder under --out and is stamped on every capture and the set's manifest. When the build tree is a git checkout, a head given as a sha must match the tree's HEAD — captures never carry a stamp the tree does not bear."),
            Arg("widths", default="both", choices=("both", "wide", "narrow"), help="The widths to capture at: both (1440x900 and 390x844, the house's witness widths), wide only, or narrow only (default: both)."),
            Arg("out", help="The review folder the per-head sets land in (default: <root>/_logs/capture-review-media)."),
            Arg("wait", type="int", default=1000, help="Milliseconds to let each page settle after its load before its capture (default: 1000)."),
            root_arg,
        ),
        access="write",
        posture=stand_down(
        "The capture-review-media surface", "its capture writes"
    ),
        )
    )

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_capture

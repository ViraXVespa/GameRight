"""The panel-book commands' definitions (issue #379): ``media
letter`` and ``media book``, registered from
``gameright.media.definitions`` along the package's seam — the
two commands are one package face (the shared data model in
``gameright.media.panelbook``), and their definitions live
beside it rather than growing the media definitions file past
its cap."""

from __future__ import annotations

from gameright.core.registry import Arg, Command, Registry, stand_down

root_arg = Arg("root", help="Tree to look in (default: the project tree the working directory is in).")
MANIFEST_HELP = ("Panels manifest JSON: {panel_id: image} or a list of "
                 "paths / {id, file} / {id, card} objects.")
FONT_HELP = ("Font file (default: the first of the platform's "
             "standard sans fonts found).")


def register_panelbook(registry: Registry) -> None:
    registry.register(
        Command(
            name="book", group="media",
            help="Compose a panel book: panels paginated into comic pages (borders, gutters, page numbers) plus a PDF, text cards materialised, and the shared data model (manifest / pages / dwells) written back out in the shapes media animatic consumes.",
            handler="gameright.media.book:book",
            args=(
                Arg("manifest", kind="positional", help=MANIFEST_HELP),
                Arg("pages", kind="positional", help="Pages map JSON: {panel_id: page}."),
                Arg("dwells", default="", help="Dwell map JSON: {panel_id: seconds} — validated for full coverage and written into the data model (default: not carried)."),
                Arg("out-dir", help="Folder for the pages, PDF and data model (default: <root>/_logs/book)."),
                Arg("pdf", help="PDF path (default: <out-dir>/book.pdf)."),
                Arg("no-pdf", kind="flag", help="Write the pages and data model only, no PDF."),
                Arg("page-width", type="int", default=1280, help="Page width in px."),
                Arg("margin", type="int", default=32, help="Page margin in px."),
                Arg("gutter", type="int", default=18, help="Gap between stacked panels in px."),
                Arg("font", default="", help="Bold " + FONT_HELP),
                root_arg,
            ),
            access="write",
            posture=stand_down("The media book surface", "its book writes"),
        )
    )
    registry.register(
        Command(
            name="letter", group="media",
            help="Letter a panel book's panels from a lettering map: speech balloons with tails, double-border radio boxes, caption boxes and sfx, word-wrapped and auto-fit — lettered panels plus the manifest naming them out.",
            handler="gameright.media.lettering:letter",
            args=(
                Arg("manifest", kind="positional", help=MANIFEST_HELP),
                Arg("lettering", kind="positional", help="Lettering map JSON: {panel_id: [{text, kind, pos, size, maxw, tail, fit}]}."),
                Arg("out-dir", help="Folder for the lettered panels (default: <root>/_logs/letter)."),
                Arg("manifest-out", help="Where the lettered panels manifest lands (default: <out-dir>/manifest.json)."),
                Arg("font", default="", help="Bold " + FONT_HELP),
                Arg("font-italic", default="", help="Italic font file for radio boxes (default: the bold font's italic sibling, else the bold font)."),
                root_arg,
            ),
            access="write",
            posture=stand_down("The media letter surface", "its lettering writes"),
        )
    )

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_panelbook

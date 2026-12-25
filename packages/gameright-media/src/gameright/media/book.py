"""``gameright media book``: the panel-book composer — piece 2
of the panel-book package (issue #379), the generalisation of
the Video A novel build's composer script. It paginates a book's
panels into comic pages and a PDF, and writes the shared data
model (``gameright.media.panelbook``) back out in the strict
shapes ``media animatic`` consumes, so a book flows
letter → book → animatic on data alone.

The composition is the novel build's: panels stacked a page at
a time in manifest order, each scaled to the page's content
width and given a black border, on white, with the page number
— N — at the foot. Text cards (``{"card": text}`` manifest
entries) are materialised as generated card images, as the
build generated its "Later…" panels. Where the build kept its
maps inline in the script, the port's maps are the data model's
files — the composer reads the pages map (and, when given, the
dwell map, validating that every panel's hold is decided) and
writes ``manifest.json`` / ``pages.json`` / ``dwells.json``
beside the pages: the manifest of record, naming each panel's
image file (a card's generated PNG for a card), the pages map
as composed, and the dwells as given.

Every refusal is plain words and lands before anything is
written: a pages map naming an unknown panel, a panel with no
page, a panel with no dwell in a given dwell map. Outputs stage
in a scratch folder and move into place only when every page
has composed.
"""
from __future__ import annotations

import json
import os
import shutil
import tempfile
from pathlib import Path

from gameright.core.found import Found, _rel, _root

from .clip import ClipError
from .lettering import _source_image
from .panelbook import (load_dwells_map, load_pages_map, load_panels,
                        panel_filename)
from .panelbook_draw import _pil, resolve_fonts

FOOTER = 40


def _write_json(path: Path, doc: dict) -> None:
    part = path.with_name(f"{path.name}.part")
    part.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    os.replace(part, path)


def _compose_page(images: list, pno: int, fonts, *, width: int,
                  margin: int, gutter: int):
    """One page image: the panels stacked at the content width
    with their borders, the page number at the foot — the novel
    build's page, its geometry parameterised."""
    Image, ImageDraw, _ = _pil()
    pw = width - 2 * margin
    scaled = [(im, int(im.height * pw / im.width)) for im in images]
    height = margin * 2 + sum(h for _, h in scaled) \
        + gutter * (len(scaled) - 1) + FOOTER
    page = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(page)
    y = margin
    for im, h in scaled:
        page.paste(im.resize((pw, h)), (margin, y))
        draw.rectangle([margin - 2, y - 2, margin + pw + 1, y + h + 1],
                       outline="black", width=3)
        y += h + gutter
    k = width / 1280
    font = fonts.load(round(22 * k), regular=True)
    draw.text((width - 90 * k, height - 34 * k), f"— {pno} —",
              font=font, fill="black")
    return page


def build_book(root: Path, opts) -> Found:
    """Run the composer. ``opts`` is the parsed-args namespace
    (duck-typed, the animatic's shape)."""
    def get(name, default=None):
        return getattr(opts, name, default)

    fail = {"problems": 1, "found": 0}
    try:
        panels = load_panels(
            Path(str(get("manifest", ""))).expanduser().resolve())
        pages = load_pages_map(
            Path(str(get("pages", ""))).expanduser().resolve())
        known = {p["id"] for p in panels}
        for pid in pages:
            if pid not in known:
                raise ClipError(f"the pages map names panel {pid}, which "
                                "the manifest does not. Nothing was written.")
        for panel in panels:
            if panel["id"] not in pages:
                raise ClipError(f"panel {panel['id']} has no page in the "
                                "pages map: every panel's page is a "
                                "decision, never a default. "
                                "Nothing was written.")
            panel["page"] = pages[panel["id"]]
        dwells = None
        if get("dwells"):
            dwells = load_dwells_map(
                Path(str(get("dwells"))).expanduser().resolve())
            for panel in panels:
                if panel["id"] not in dwells:
                    raise ClipError(
                        f"panel {panel['id']} has no dwell in the dwell "
                        "map: every panel's hold is a decision, never a "
                        "default. Nothing was written.")
        width = int(get("page_width", 1280))
        margin = int(get("margin", 32))
        gutter = int(get("gutter", 18))
        if width - 2 * margin <= 0:
            raise ClipError(f"page width {width} with margin {margin} "
                            "leaves no room for a panel. "
                            "Nothing was written.")
        if margin < 0 or gutter < 0:
            raise ClipError("margin and gutter are 0 or more. "
                            "Nothing was written.")
        fonts = resolve_fonts(str(get("font", "") or ""))
        for panel in panels:
            if panel["card"] is not None:
                panel_filename(panel["id"])
    except ClipError as exc:
        return Found(lines=[f"book: {exc}"], status="FAIL", fields=fail)
    given = str(get("out_dir", "") or "")
    out_dir = Path(given) if given else root / "_logs" / "book"
    pdf_given = str(get("pdf", "") or "")
    pdf_path = Path(pdf_given) if pdf_given else out_dir / "book.pdf"
    if bool(get("no_pdf", False)):
        pdf_path = None
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
        if pdf_path is not None:
            pdf_path.parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        return Found(lines=[f"book: the output folder cannot be created "
                            f"({exc.strerror or exc}). Nothing was written."],
                     status="FAIL", fields=fail)
    staged = Path(tempfile.mkdtemp(prefix=".book-", dir=out_dir))
    lines: list[str] = []
    page_count = 0
    try:
        images = {}
        card_paths: dict[str, Path] = {}
        for panel in panels:
            img = _source_image(panel, fonts)
            images[panel["id"]] = img
            if panel["card"] is not None:
                dest = staged / "cards" / panel_filename(panel["id"])
                dest.parent.mkdir(parents=True, exist_ok=True)
                img.save(dest)
                card_paths[panel["id"]] = dest
        by_page: dict[int, list[dict]] = {}
        for panel in panels:
            by_page.setdefault(panel["page"], []).append(panel)
        page_images = []
        for pno in sorted(by_page):
            members = by_page[pno]
            page = _compose_page([images[p["id"]] for p in members],
                                 pno, fonts, width=width, margin=margin,
                                 gutter=gutter)
            name = f"page-{pno:02d}.png"
            page.save(staged / name)
            page_images.append((pno, name, page))
            lines.append(f"page {pno}: "
                         f"{', '.join(p['id'] for p in members)} -> "
                         f"{_rel(root, out_dir / name)} "
                         f"({page.width}x{page.height})")
        page_count = len(page_images)
        for _pno, name, _page in page_images:
            os.replace(staged / name, out_dir / name)
        if card_paths:
            (out_dir / "cards").mkdir(parents=True, exist_ok=True)
            for pid, src in card_paths.items():
                dest = out_dir / "cards" / panel_filename(pid)
                os.replace(src, dest)
                card_paths[pid] = dest
        if pdf_path is not None:
            first, rest = page_images[0][2], [p[2] for p in page_images[1:]]
            part = pdf_path.with_name(f"{pdf_path.name}.part")
            first.save(part, format="PDF", save_all=True,
                       append_images=rest)
            os.replace(part, pdf_path)
            lines.append(f"pdf -> {_rel(root, pdf_path)}")
        manifest_doc = {}
        for panel in panels:
            src = card_paths.get(panel["id"], panel["file"])
            manifest_doc[panel["id"]] = str(src)
        _write_json(out_dir / "manifest.json", manifest_doc)
        _write_json(out_dir / "pages.json",
                    {p["id"]: p["page"] for p in panels})
        model = ["manifest.json", "pages.json"]
        if dwells is not None:
            _write_json(out_dir / "dwells.json",
                        {p["id"]: dwells[p["id"]] for p in panels})
            model.append("dwells.json")
        lines.append(f"data model -> {_rel(root, out_dir)} "
                     f"({', '.join(model)})")
    except ClipError as exc:
        return Found(lines=[f"book: {exc}"], status="FAIL", fields=fail)
    finally:
        shutil.rmtree(staged, ignore_errors=True)
    head = (f"book {_rel(root, out_dir)}: {page_count} pages, "
            f"{len(panels)} panels")
    return Found(lines=[head, *lines], status="PASS",
                 fields={"out": _rel(root, out_dir),
                         "pdf": _rel(root, pdf_path) if pdf_path else "",
                         "pages": page_count, "panels": len(panels),
                         "problems": 0, "found": page_count})


def book(ctx) -> tuple[str, dict]:
    found = build_book(_root(ctx), ctx.args)
    ctx.out.extend(found.lines)
    return found.status, found.fields

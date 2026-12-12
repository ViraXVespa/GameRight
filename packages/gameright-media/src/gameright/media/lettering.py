"""``gameright media letter``: the comic lettering engine —
piece 1 of the panel-book package (issue #379), the
generalisation of the Video A novel build's ``letter()``
(``build_film.py``). It letters a book's panels from the shared
data model (``gameright.media.panelbook``): a panels manifest
and a lettering map in, lettered panels and the manifest that
names them out — the manifest is the strict FINAL-MANIFEST shape,
so ``media book`` and ``media animatic`` consume it unchanged.

The drawing is the novel build's, generalised: speech balloons
(rounded, white, black outline) with a tail — the item's ``tail``
tip, or below the box by default; radio boxes (a double border,
italic type); caption boxes (a single border); sfx as bare text,
white with a black stroke. Text wraps greedily at the item's
``maxw`` and the box is sized to the wrapped text; an item's
``fit`` shrinks the type until the box fits inside it — the
shrink-to-fit the novel build applied to one panel's sign,
generalised into the lettering data. Coordinates are panel
pixels, as they were in the build's LETTERING.json.

Two things in the original are deliberately NOT here, both
isekai-specific shapes: panel 1's warehouse sign (lettered in
post because the generator could not draw it) — a ``fit`` item
letters any such band now — and the build's inline fallbacks,
which the data model's validation replaces. Every refusal is
plain words and lands before anything is written: the inputs
are loaded and validated whole, the panels render into a
staging folder, and only then do the outputs move into place.
"""
from __future__ import annotations

import json
import os
import shutil
import tempfile
from pathlib import Path

from gameright.core.found import Found, _rel, _root

from .clip import ClipError
from .panelbook import load_lettering, load_panels, panel_filename
from .panelbook_draw import _pil, render_card, resolve_fonts, wrap_text

PAD_X, PAD_Y = 14, 10


def _metrics(draw, lines, font, size: int) -> tuple[int, int]:
    widest = max(draw.textlength(line, font=font) for line in lines)
    return int(widest) + 2 * PAD_X, (size + 8) * len(lines) + 2 * PAD_Y


def _fit_size(draw, item: dict, fonts) -> tuple[int, list[str], object]:
    """(size, lines, font) for a boxed item: at the item's size,
    or shrunk by 2s until the box fits the item's ``fit`` —
    refusing, in plain words, when even 8pt does not fit."""
    size = int(item["size"])
    fit = item["fit"]
    while True:
        font = fonts.load(size, italic=item["kind"] == "radio")
        maxw = item["maxw"] if fit is None else min(item["maxw"], fit[0] - 2 * PAD_X)
        lines = wrap_text(draw, item["text"], font, maxw)
        bw, bh = _metrics(draw, lines, font, size)
        if fit is None or (bw <= fit[0] and bh <= fit[1]) or size <= 8:
            break
        size -= 2
    if fit is not None and (bw > fit[0] or bh > fit[1]):
        raise ClipError(f"item {item['text'][:24]!r} does not fit its "
                        f"fit box {fit[0]:g}x{fit[1]:g} even at 8pt. "
                        "Nothing was written.")
    return size, lines, font


def letter_panel(img, items: list[dict], fonts, panel: str = "?"):
    """Letter one panel image with its items, in order. ``img``
    is a PIL image; the lettered copy is returned (the input is
    not mutated). Raises ClipError on a fit that cannot fit."""
    Image, ImageDraw, _ = _pil()
    img = img.convert("RGB")
    draw = ImageDraw.Draw(img)
    for item in items:
        kind = item["kind"]
        x, y = item["pos"]
        if kind == "sfx":
            font = fonts.load(int(item["size"]))
            draw.text((x, y), item["text"], font=font, fill="white",
                      stroke_width=3, stroke_fill="black")
            continue
        try:
            size, lines, font = _fit_size(draw, item, fonts)
        except ClipError as exc:
            raise ClipError(f"panel {panel}: {exc}") from None
        bw, bh = _metrics(draw, lines, font, size)
        if kind == "speech":
            draw.rounded_rectangle([x, y, x + bw, y + bh], radius=18,
                                   fill="white", outline="black", width=3)
            tx, ty = item["tail"] or (x + bw // 3 + 12, y + bh + 40)
            draw.polygon([(x + bw // 3, y + bh), (x + bw // 3 + 26, y + bh),
                          (tx, ty)], fill="white", outline="black")
            draw.line([(x + bw // 3 + 2, y + bh - 2),
                       (x + bw // 3 + 24, y + bh - 2)], fill="white", width=3)
        elif kind == "radio":
            draw.rectangle([x, y, x + bw, y + bh], fill="white",
                           outline="black", width=3)
            draw.rectangle([x + 5, y + 5, x + bw - 5, y + bh - 5],
                           outline="black", width=1)
        else:  # caption
            draw.rectangle([x, y, x + bw, y + bh], fill="white",
                           outline="black", width=3)
        for i, line in enumerate(lines):
            draw.text((x + PAD_X, y + PAD_Y + i * (size + 8)), line,
                      font=font, fill="black")
    return img


def _source_image(panel: dict, fonts):
    """A panel's image before lettering: its file, or its card
    rendered. A file PIL cannot read refuses in plain words."""
    Image, _, _ = _pil()
    if panel["card"] is not None:
        return render_card(panel["card"], fonts)
    try:
        with Image.open(panel["file"]) as src:
            return src.convert("RGB")
    except Exception as exc:
        raise ClipError(f"panel {panel['id']}'s image {panel['file']} "
                        f"could not be read as an image ({exc}). "
                        "Nothing was written.") from None


def build_letter(root: Path, opts) -> Found:
    """Run the letterer. ``opts`` is the parsed-args namespace
    (duck-typed, the animatic's shape)."""
    def get(name, default=None):
        return getattr(opts, name, default)

    fail = {"problems": 1, "found": 0}
    try:
        panels = load_panels(
            Path(str(get("manifest", ""))).expanduser().resolve())
        lettering = load_lettering(
            Path(str(get("lettering", ""))).expanduser().resolve())
        known = {p["id"] for p in panels}
        unknown = [pid for pid in lettering if pid not in known]
        if unknown:
            raise ClipError(f"the lettering map names panel {unknown[0]}, "
                            "which the manifest does not. "
                            "Nothing was written.")
        for panel in panels:
            panel_filename(panel["id"])
        fonts = resolve_fonts(str(get("font", "") or ""),
                              str(get("font_italic", "") or ""))
    except ClipError as exc:
        return Found(lines=[f"letter: {exc}"], status="FAIL", fields=fail)
    given = str(get("out_dir", "") or "")
    out_dir = Path(given) if given else root / "_logs" / "letter"
    manifest_given = str(get("manifest_out", "") or "")
    manifest_path = Path(manifest_given) if manifest_given \
        else out_dir / "manifest.json"
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        return Found(lines=[f"letter: the output folder cannot be created "
                            f"({exc.strerror or exc}). Nothing was written."],
                     status="FAIL", fields=fail)
    staged = Path(tempfile.mkdtemp(prefix=".letter-", dir=out_dir))
    written: dict[str, Path] = {}
    lines = []
    try:
        for panel in panels:
            img = _source_image(panel, fonts)
            items = lettering.get(panel["id"], [])
            if items:
                img = letter_panel(img, items, fonts, panel=panel["id"])
            dest = staged / panel_filename(panel["id"])
            img.save(dest)
            written[panel["id"]] = dest
            src = panel["file"] if panel["file"] is not None else "card"
            note = f" ({len(items)} items)" if items else ""
            lines.append(f"{panel['id']}: {src} -> "
                         f"{_rel(root, out_dir / dest.name)}{note}")
        final: dict[str, str] = {}
        for panel in panels:
            dest = out_dir / panel_filename(panel["id"])
            os.replace(written[panel["id"]], dest)
            final[panel["id"]] = os.path.relpath(dest, manifest_path.parent)
        part = manifest_path.with_name(f"{manifest_path.name}.part")
        part.write_text(json.dumps(final, indent=1) + "\n", encoding="utf-8")
        os.replace(part, manifest_path)
    except ClipError as exc:
        return Found(lines=[f"letter: {exc}"], status="FAIL", fields=fail)
    finally:
        shutil.rmtree(staged, ignore_errors=True)
    lettered = sum(1 for p in panels if lettering.get(p["id"]))
    cards = sum(1 for p in panels if p["card"] is not None)
    head = (f"letter {_rel(root, manifest_path)}: {len(panels)} panels, "
            f"{lettered} lettered, {cards} cards")
    return Found(lines=[head, *lines], status="PASS",
                 fields={"manifest": _rel(root, manifest_path),
                         "out": _rel(root, out_dir), "panels": len(panels),
                         "lettered": lettered, "cards": cards,
                         "problems": 0, "found": len(panels)})


def letter(ctx) -> tuple[str, dict]:
    found = build_letter(_root(ctx), ctx.args)
    ctx.out.extend(found.lines)
    return found.status, found.fields

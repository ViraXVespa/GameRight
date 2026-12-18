"""The trigger cards' captures (GR #1238).

One capture per card in the panel's census order,
taken from the live page the engine drives: the
census is read off the page, each card is scrolled
into the panel's window under its census name, and
its capture is its own rectangle cut where the
window cuts it. A card whose content runs past the
window is taken in two slices, head then tail.
"""

from __future__ import annotations

import re
from pathlib import Path

_SLUG = re.compile(r"[^a-z0-9]+")


def slugify(name: str) -> str:
    """A trigger card's filing slug from its name."""
    return _SLUG.sub("-", name.lower()).strip("-")

def capture_cards(page, staging: Path, dsf: int,
                  rows: list, wait) -> None:
    """Append every trigger card's capture to ``rows``,
    in census order. Raises ShootError when the section
    holds no card or a card's capture will not stand."""
    from gameright.signal.captureshoot import ShootError

    names = page.evaluate(
        "[...document.querySelectorAll("
        "'#triggerslot .trigger')].map(s => "
        "s.querySelector('.tname').textContent)")
    if not names:
        raise ShootError(
            "the panel's triggers section "
            "holds no card, so the trigger "
            "views cannot be taken.")
    # The page re-renders its sections on its
    # poll, snapshot or not, and a re-render
    # detaches the node under a capture in
    # flight — so a card's capture re-resolves
    # and retries, three attempts in all; the
    # census order, not the node, is the
    # capture's identity.
    for i, name in enumerate(names):
        view = (f"trigger-{i + 1:02d}-"
                f"{slugify(name)}")
        dest = staging / f"{view}.png"
        tall = False
        for attempt in range(3):
            try:
                page.evaluate(
                    "i => document."
                    "querySelectorAll("
                    "'#triggerslot .trigger')[i]"
                    ".scrollIntoView("
                    "{block: 'center'})", i)
                page.wait_for_timeout(200)
                # A re-render can also move
                # the census under the index —
                # the capture stands only when
                # the card at the index carries
                # the census name for it.
                actual = page.evaluate(
                    "i => { const c = document"
                    ".querySelectorAll("
                    "'#triggerslot .trigger')"
                    "[i]; return c ? c."
                    "querySelector('.tname')"
                    ".textContent : ''; }", i)
                if actual != name:
                    raise ShootError(
                        "the card at the "
                        "census index is not "
                        f"{name}.")
                # The element screenshot
                # mis-frames the deeper
                # cards — its clip and the
                # panel's scroll disagree.
                # A card's capture is its
                # own rectangle cut where
                # the panel's window cuts
                # it: shoot the viewport
                # and crop to the card's
                # rectangle intersected
                # with the window's. A card
                # taller than the window —
                # two stand in the census —
                # is taken in two slices,
                # its head, then scrolled
                # to its tail.
                from PIL import Image

                def slice_at(mode):
                    page.evaluate(
                        "(a) => { const c = "
                        "document.query"
                        "SelectorAll("
                        "'#triggerslot "
                        ".trigger')[a[0]]; "
                        "const w = c.closest"
                        "('.panelscroll'); "
                        "const cr = c."
                        "getBoundingClient"
                        "Rect(); const wr = "
                        "w.getBoundingClient"
                        "Rect(); w.scrollTop"
                        " += a[1] === 'head' ?"
                        " cr.top - wr.top : "
                        "cr.bottom - wr."
                        "bottom; }",
                        [i, mode])
                    page.wait_for_timeout(200)
                    rect = page.evaluate(
                        "i => { const c = "
                        "document.query"
                        "SelectorAll("
                        "'#triggerslot "
                        ".trigger')[i]; "
                        "const r = c."
                        "getBoundingClient"
                        "Rect(); const w = "
                        "c.closest("
                        "'.panelscroll')"
                        ".getBoundingClient"
                        "Rect(); return "
                        "[Math.max(r.left, "
                        "w.left), Math.max("
                        "r.top, w.top), "
                        "Math.min(r.right, "
                        "w.right), Math.min"
                        "(r.bottom, w.bottom)"
                        ", r.height, w."
                        "height, (() => { "
                        "let cb = 0; c.query"
                        "SelectorAll('*')"
                        ".forEach(d => { cb "
                        "= Math.max(cb, d."
                        "getBoundingClient"
                        "Rect().bottom); });"
                        " return cb > w."
                        "bottom + 1 ? 1 : 0;"
                        " })()]; }", i)
                    whole = (staging /
                             ".card.png")
                    page.screenshot(
                        path=str(whole))
                    with Image.open(
                            whole) as img:
                        box = tuple(
                            int(round(
                                v * dsf))
                            for v in
                            rect[:4])
                        img.crop(box).save(
                            dest if mode ==
                            "head" else
                            staging /
                            f"{view}-end.png")
                    whole.unlink()
                    # The tail slice stands
                    # only when the card's
                    # content — not its
                    # grid-stretched box —
                    # runs past the window.
                    return bool(rect[6])

                tall = slice_at("head")
                if tall:
                    slice_at("tail")
                break
            except Exception:
                if attempt == 2:
                    raise ShootError(
                        "a trigger card's "
                        "capture would not "
                        "stand through the "
                        "page's re-renders: "
                        f"{name}.")
                page.wait_for_timeout(300)
        rows.append({
            "view": view, "file": dest.name,
            "bytes": dest.stat().st_size,
            "note": f"trigger card: {name}"})
        if tall:
            tail = staging / f"{view}-end.png"
            rows.append({
                "view": f"{view}-end",
                "file": tail.name,
                "bytes": tail.stat().st_size,
                "note": f"trigger card: {name} "
                        "(tail)"})

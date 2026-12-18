"""The capture engine behind ``gameright signal
capture-review``: headless Chromium driven through
Playwright over the signaling page — the published page
by URL, or a local tree's ``site/`` served on an
ephemeral loopback port.

The command fetches the page and its feed itself and
hands both to the browser, which drives states, not
networks: a sandboxed browser's own egress is not the
page's property, and a run must not stand or fall on
it. The page's code path is untouched — it asks its
own URL for its document and its journal URL for its
feed, and the engine's routes answer both from the
copies fetched at the run's start, so a set is one
moment across its views. The engine waits on the
page's own standing signals, never on network idle:
the feed never idles, and a settle budget spent
waiting for it is the step that timed out in the
audit harness's record. Playwright is imported
lazily here; its absence is a refusal in the caller.
"""
from __future__ import annotations

import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
import re
import urllib.request

_SLUG = re.compile(r"[^a-z0-9]+")
_JOURNAL = re.compile(rb'JOURNAL_URL\s*=\s*"([^"]+)"')

INSTALL = (
    "Install the capture extra into the Python running "
    "gameright, then fetch its Chromium: "
    "`python3 -m playwright install chromium`."
)


def playwright_ready() -> bool:
    """True when the engine's module imports in this
    Python."""
    try:
        import playwright  # noqa: F401
    except ImportError:
        return False
    return True


class ShootError(Exception):
    """The engine cannot capture: the caller's refusal
    text."""


def _fetch(url: str) -> bytes:
    """One GET through the standard library, which
    honours the host's proxy configuration. A proxied
    read can drop mid-body (the feed is ten megabytes
    through a funnel, and a drop can land kilobytes
    short of whole); a dropped read resumes from the
    bytes already held, by range, six attempts in all,
    before the failure is the caller's."""
    import http.client

    held = b""
    last: Exception | None = None
    for _ in range(6):
        try:
            headers = {"User-Agent":
                       "gameright-signal capture-review"}
            if held:
                headers["Range"] = f"bytes={len(held)}-"
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(
                    req, timeout=90) as resp:
                body = resp.read()
            if held and resp.status == 200:
                held = b""  # the range went unhonoured
            return held + body
        except http.client.IncompleteRead as exc:
            held += exc.partial or b""
            last = exc
        except Exception as exc:  # a dropped read retries
            last = exc
    raise last if last is not None else RuntimeError(
        "fetch failed without an error")


def shoot(url: str, serve_root: Path | None, staging: Path,
          css: tuple[int, int], dsf: int,
          settle_ms: int) -> dict:
    """Drive the page through its named views, capturing
    each into ``staging``. Returns {"rows": the capture
    rows in the set's order, "feed_served_at": the
    feed's served-at stamp}. Raises ShootError, naming
    the state the page stood in, when a view cannot be
    taken."""
    from playwright.sync_api import sync_playwright

    server = None
    try:
        if serve_root is not None:
            class _Quiet(SimpleHTTPRequestHandler):
                def log_message(self, *args):
                    pass

            server = ThreadingHTTPServer(
                ("127.0.0.1", 0),
                partial(_Quiet, directory=str(serve_root)))
            threading.Thread(target=server.serve_forever,
                             daemon=True).start()
            url = (f"http://127.0.0.1:"
                   f"{server.server_address[1]}/signaling/")
        try:
            html = _fetch(url)
        except Exception as exc:
            raise ShootError(
                f"the page at {url} could not be fetched "
                f"({exc.__class__.__name__}: {exc})."
            ) from exc
        match = _JOURNAL.search(html)
        journal_url = match.group(1).decode() if match else ""
        feed, served_at = b"", None
        if journal_url:
            try:
                feed = _fetch(journal_url)
                served_at = json.loads(feed).get("served_at")
            except Exception as exc:
                raise ShootError(
                    "the page's feed at "
                    f"{journal_url} could not be fetched "
                    f"({exc.__class__.__name__}: {exc})."
                ) from exc
        rows: list[dict] = []

        def take(page, view: str) -> None:
            dest = staging / f"{view}.png"
            page.screenshot(path=str(dest))
            rows.append({"view": view, "file": dest.name,
                         "bytes": dest.stat().st_size,
                         "note": ""})

        def wait(page, js: str, ms: int = 5000) -> None:
            page.wait_for_function(js, timeout=ms)

        with sync_playwright() as pw:
            try:
                browser = pw.chromium.launch(
                    args=["--no-sandbox"])
            except Exception as exc:
                raise ShootError(
                    "playwright's Chromium cannot launch "
                    f"({exc.__class__.__name__}: {exc}). "
                    f"{INSTALL}") from exc
            try:
                context = browser.new_context(
                    viewport={"width": css[0],
                              "height": css[1]},
                    device_scale_factor=dsf)

                def route(route):
                    req = route.request
                    if journal_url and req.url == journal_url:
                        route.fulfill(
                            status=200, body=feed,
                            content_type="application/json",
                            headers={
                                "Access-Control-Allow-Origin":
                                "*"})
                    elif req.resource_type == "document":
                        route.fulfill(
                            status=200, body=html,
                            content_type="text/html")
                    else:
                        route.abort()

                context.route("**/*", route)
                page = context.new_page()
                try:
                    page.goto(url, wait_until="load",
                              timeout=60000)
                    wait(page,
                         "document.querySelectorAll('#tree "
                         "[data-node]').length > 0 || "
                         "!document.getElementById('empty')"
                         ".hidden", 60000)
                except Exception as exc:
                    raise ShootError(
                        "the page stood without its scene "
                        f"at {url} — no node and no empty "
                        "marker inside 60 s "
                        f"({exc.__class__.__name__})."
                    ) from exc
                page.wait_for_timeout(settle_ms)

                def set_depth(n: int) -> None:
                    page.click("#settingsbtn")
                    wait(page, "!document.getElementById("
                               "'settingspanel').hidden")
                    page.click(
                        f'#settingspanel [data-depth="{n}"]')
                    wait(page, "document.getElementById("
                               f"'main').className.includes("
                               f"'depth-{n}')")
                    page.click("#settingsbtn")
                    page.wait_for_timeout(settle_ms)

                wait(page, "document.getElementById('main')"
                           ".className.includes('depth-3')")
                take(page, "scene-depth3")
                set_depth(2)
                take(page, "scene-depth2")
                set_depth(1)
                take(page, "scene-depth1")
                set_depth(3)

                worker = page.query_selector(
                    '#tree [data-node^="worker:"]')
                if worker is None:
                    raise ShootError(
                        "no worker stands in the scene, so "
                        "the flyout view cannot be taken.")
                page.evaluate(
                    "el => el.dispatchEvent(new MouseEvent("
                    "'click', {bubbles: true}))", worker)
                wait(page, "!document.getElementById("
                           "'nodepanel').hidden")
                page.wait_for_timeout(300)
                take(page, "worker-flyout")
                page.keyboard.press("Escape")
                wait(page, "document.getElementById("
                           "'nodepanel').hidden")

                page.click('.mcell[data-monitor="desks"]')
                wait(page, "!document.getElementById("
                           "'monitorpanel').hidden")
                page.wait_for_timeout(settle_ms)
                take(page, "panel-standing")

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

                # A monitor's tap selects it; the tap on
                # the selected monitor expands it. The
                # panel stood opened on Desks, so Workers
                # takes two taps — click until the state
                # stands, at most twice.
                for _ in range(2):
                    page.click(
                        '.monitor[data-monitor="workers"]')
                    try:
                        wait(page,
                             "document.getElementById("
                             "'monitorpanel').classList"
                             ".contains('expanded')", 3000)
                        break
                    except Exception:
                        continue
                else:
                    raise ShootError(
                        "the panel would not expand on the "
                        "Workers monitor, so the expanded "
                        "view cannot be taken.")
                page.wait_for_timeout(settle_ms)
                take(page, "panel-expanded")
                context.close()
            finally:
                browser.close()
    finally:
        if server is not None:
            server.shutdown()
            server.server_close()
    return {"rows": rows, "feed_served_at": served_at}


def slugify(name: str) -> str:
    """A trigger card's filing slug from its name."""
    return _SLUG.sub("-", name.lower()).strip("-")

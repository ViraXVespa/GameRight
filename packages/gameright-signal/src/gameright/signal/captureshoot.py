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
moment across its views. The page's staged feed forms
— a limit, a before_seq backfill, a from_seq delta —
are sliced from that same captured feed. A state URL
is not the feed, so the page falls through to the
staged life. The engine waits on the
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

from gameright.signal import capturefetch
import json
import re
import urllib.parse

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


def _as_int(value: object) -> int | None:
    if type(value) is not int:
        return None
    return value


def _query_int(query: dict, name: str) -> int | None:
    values = query.get(name) if query else None
    if not values:
        return None
    raw = values[0] if isinstance(values, (list, tuple)) else values
    try:
        return int(raw)
    except (TypeError, ValueError):
        return None


def feed_request(url: str, journal_url: str) -> bool:
    """True when ``url`` is the captured journal, query aside."""
    if not url or not journal_url:
        return False
    bare = url.split("#", 1)[0].split("?", 1)[0]
    return bare == journal_url


def _newest(rows: list, limit: int) -> list:
    if limit <= 0:
        return []
    return rows[-limit:]


def slice_captured_feed(body: bytes, query: dict | None) -> bytes:
    """The staged feed forms, answered from one captured feed.

    ``?limit=K`` is the newest K events. ``?before_seq=N&limit=K``
    is the K newest with seq below N. ``?from_seq=N`` is the
    events after N. A ``wait`` on that form is ignored: the
    snapshot has no later append, and the answer returns at
    once. The bare URL is the captured feed whole. ``latest``
    stays the captured head.
    """
    raw = body.decode() if isinstance(body, bytes) else body
    feed = json.loads(raw)
    events = list(feed.get("events") or [])
    numbered: list[tuple[int, dict, int]] = []
    for index, event in enumerate(events):
        if not isinstance(event, dict):
            continue
        seq = _as_int(event.get("seq"))
        if seq is None:
            continue
        numbered.append((index, event, seq))
    latest = _as_int(feed.get("latest"))
    if latest is None:
        latest = max((seq for _, _, seq in numbered), default=0)
    query = query or {}
    from_seq = _query_int(query, "from_seq")
    before = _query_int(query, "before_seq")
    limit = _query_int(query, "limit")
    if from_seq is not None:
        chosen = [event for _, event, seq in numbered if seq > from_seq]
    elif before is not None and limit:
        below = [row for row in numbered if row[2] < before]
        below.sort(key=lambda row: row[2])
        picked = _newest(below, limit)
        picked.sort(key=lambda row: row[0])
        chosen = [event for _, event, _ in picked]
    elif limit:
        ordered = sorted(numbered, key=lambda row: row[2])
        picked = _newest(ordered, limit)
        picked.sort(key=lambda row: row[0])
        chosen = [event for _, event, _ in picked]
    else:
        chosen = list(events)
    out = dict(feed)
    out["events"] = chosen
    out["latest"] = latest
    return json.dumps(out).encode()


def answer_captured_feed(body: bytes, url: str,
                         journal_url: str) -> bytes | None:
    """The body a journal request is fulfilled with, or None
    when the request is not the captured feed."""
    if not feed_request(url, journal_url):
        return None
    query = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
    return slice_captured_feed(body, query)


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
            html = capturefetch.fetch(url)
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
                feed = capturefetch.fetch(journal_url)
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
                    body = answer_captured_feed(
                        feed, req.url, journal_url)
                    if body is not None:
                        route.fulfill(
                            status=200, body=body,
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

                from gameright.signal import capturecards
                capturecards.capture_cards(
                    page, staging, dsf, rows, wait)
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

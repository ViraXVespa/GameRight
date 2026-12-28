"""The capture engine behind ``gameright media
capture-review-media``: headless Chromium driven through
Playwright over a local HTTP serving of the build tree.

The serving is stdlib (``http.server`` on an ephemeral loopback
port): a build's pages are captured as a visitor's browser loads
them, and ``file://`` cannot do that work — Chromium refuses
module scripts and most fetches from file URLs, so a file-loaded
page photographs its own loading shell. Playwright is the
engine the house's page work already runs on, and it is this
toolset's one optional reach: imported lazily, here and nowhere
else, so the toolset imports clean without it. Its absence is a
plain-words refusal in the caller (the media deps declaration declares
it, not required, needed by the capture command only).
"""
from __future__ import annotations

import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote

INSTALL = (
    "Install it into the Python running gameright: "
    "`python3 -m pip install playwright`, then fetch its "
    "Chromium: `python3 -m playwright install chromium`."
)


class ShootError(Exception):
    """The engine cannot capture: the caller's refusal text."""


def _playwright():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return None
    return sync_playwright


def playwright_ready() -> bool:
    """True when the engine's module imports in this Python."""
    return _playwright() is not None


class _QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):  # the capture reports itself
        pass


def shoot(root: Path, jobs: list[dict], wait_ms: int) -> dict[str, str]:
    """Capture every job into its ``dest`` PNG path. A job is
    {page (root-relative URL path), width, height, dest, key}.
    Returns {key: settle note} — a note stands where a page's
    load did not settle inside its budget and the capture was
    taken as the page stood; an empty note means a clean load.
    Raises ShootError, before any capture, when the engine
    cannot run at all, and naming the page when a capture fails.
    """
    sync_playwright = _playwright()
    if sync_playwright is None:
        raise ShootError(
            "playwright is not installed, so no browser can be "
            f"driven. {INSTALL}")
    from playwright.sync_api import TimeoutError as PlaywrightTimeout

    handler = partial(_QuietHandler, directory=str(root))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    notes: dict[str, str] = {}
    try:
        with sync_playwright() as pw:
            try:
                browser = pw.chromium.launch()
            except Exception as exc:
                raise ShootError(
                    "playwright is installed but its Chromium "
                    f"cannot launch ({exc.__class__.__name__}: "
                    f"{exc}). {INSTALL}") from exc
            try:
                by_width: dict[tuple[int, int], list[dict]] = {}
                for job in jobs:
                    by_width.setdefault(
                        (job["width"], job["height"]), []).append(job)
                for (w, h), group in by_width.items():
                    context = browser.new_context(
                        viewport={"width": w, "height": h})
                    for job in group:
                        page = context.new_page()
                        url = (f"http://127.0.0.1:{port}/"
                               + quote(job["page"]))
                        note = ""
                        try:
                            page.goto(url, wait_until="networkidle",
                                      timeout=30000)
                        except PlaywrightTimeout:
                            note = ("the load did not settle in "
                                    "30 s; captured as the page "
                                    "stood")
                        except Exception as exc:
                            raise ShootError(
                                f"the capture of {job['page']} at "
                                f"{w}x{h} failed before it could "
                                f"be taken ({exc}).") from exc
                        if wait_ms > 0:
                            page.wait_for_timeout(wait_ms)
                        try:
                            page.screenshot(path=str(job["dest"]),
                                            full_page=True)
                        except Exception as exc:
                            raise ShootError(
                                f"the capture of {job['page']} at "
                                f"{w}x{h} failed ({exc}).") from exc
                        notes[job["key"]] = note
                        page.close()
                    context.close()
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()
    return notes

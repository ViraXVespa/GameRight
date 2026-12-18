"""The capture engine behind ``gameright signal
capture-review``: headless Chromium driven through
Playwright over the signaling page — the published page
by URL, or a local tree's ``site/`` served on an
ephemeral loopback port (a file-loaded page photographs
its own loading shell; the page's fetches need a real
origin).

The engine waits on the page's own standing signals —
the scene's first node or the empty marker, the depth
class, the panel's states — never on network idle: the
page's feed never idles, and a settle budget spent
waiting for it is the step that timed out in the audit
harness's record. Playwright is this toolset's one
optional reach for the capture, imported lazily here
and nowhere else; its absence is a plain-words refusal
in the caller (the package's deps.toml declares it,
not-required, needed by the capture command only).
"""
from __future__ import annotations

import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import re

_SLUG = re.compile(r"[^a-z0-9]+")

INSTALL = (
    "Install the capture extra into the Python running "
    "gameright: `python3 -m pip install "
    "\"gameright-signal[capture]\"`, then fetch its "
    "Chromium: `python3 -m playwright install chromium`."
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


def shoot(url: str, serve_root: Path | None, staging: Path,
          css: tuple[int, int], dsf: int,
          settle_ms: int) -> list[dict]:
    """Drive the page through its named views, capturing
    each into ``staging``. Returns the capture rows
    ({view, file, bytes, note}) in the set's order.
    Raises ShootError, naming the state the page stood
    in, when a view cannot be taken."""
    from playwright.sync_api import sync_playwright

    server = None
    if serve_root is not None:
        class _Quiet(SimpleHTTPRequestHandler):
            def log_message(self, *args):
                pass

        server = ThreadingHTTPServer(
            ("127.0.0.1", 0),
            partial(_Quiet, directory=str(serve_root)))
        port = server.server_address[1]
        threading.Thread(target=server.serve_forever,
                         daemon=True).start()
        url = f"http://127.0.0.1:{port}/signaling/"
    rows: list[dict] = []

    def take(page, view: str) -> None:
        dest = staging / f"{view}.png"
        page.screenshot(path=str(dest))
        rows.append({"view": view, "file": dest.name,
                     "bytes": dest.stat().st_size, "note": ""})

    try:
        with sync_playwright() as pw:
            try:
                browser = pw.chromium.launch(
                    args=["--no-sandbox"])
            except Exception as exc:
                raise ShootError(
                    "playwright is installed but its "
                    f"Chromium cannot launch "
                    f"({exc.__class__.__name__}: {exc}). "
                    f"{INSTALL}") from exc
            try:
                context = browser.new_context(
                    viewport={"width": css[0], "height": css[1]},
                    device_scale_factor=dsf)
                page = context.new_page()
                try:
                    try:
                        page.goto(url, wait_until="load",
                                  timeout=60000)
                    except Exception:
                        # A proxy tunnel can refuse a first
                        # attempt and carry the second; the
                        # page is the subject, not the
                        # tunnel, so one retry stands before
                        # any refusal is named.
                        page.goto(url, wait_until="load",
                                  timeout=60000)
                    page.wait_for_function(
                        "document.querySelectorAll("
                        "'#tree [data-node]').length > 0 || "
                        "!document.getElementById('empty')"
                        ".hidden", timeout=90000)
                except Exception as exc:
                    raise ShootError(
                        "the page stood without its scene "
                        f"at {url} — no node and no empty "
                        "marker inside 90 s, so there is "
                        "no standing page to capture "
                        f"({exc.__class__.__name__}).") from exc
                page.wait_for_timeout(settle_ms)

                def set_depth(n: int) -> None:
                    page.click("#settingsbtn")
                    page.wait_for_function(
                        "!document.getElementById("
                        "'settingspanel').hidden",
                        timeout=5000)
                    page.click(
                        f'#settingspanel [data-depth="{n}"]')
                    page.wait_for_function(
                        "document.getElementById('main')"
                        f".className.includes('depth-{n}')",
                        timeout=5000)
                    page.click("#settingsbtn")
                    page.wait_for_timeout(settle_ms)

                page.wait_for_function(
                    "document.getElementById('main')"
                    ".className.includes('depth-3')",
                    timeout=5000)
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
                        "the flyout view cannot be taken: "
                        "the set is a review of a standing "
                        "house, and this run's scene holds "
                        "no worker.")
                page.evaluate(
                    "el => el.dispatchEvent(new MouseEvent("
                    "'click', {bubbles: true}))", worker)
                page.wait_for_function(
                    "!document.getElementById('nodepanel')"
                    ".hidden", timeout=5000)
                page.wait_for_timeout(300)
                take(page, "worker-flyout")
                page.keyboard.press("Escape")
                page.wait_for_function(
                    "document.getElementById('nodepanel')"
                    ".hidden", timeout=5000)

                page.click('.mcell[data-monitor="desks"]')
                page.wait_for_function(
                    "!document.getElementById("
                    "'monitorpanel').hidden", timeout=5000)
                page.wait_for_timeout(settle_ms)
                take(page, "panel-standing")

                names = page.evaluate(
                    "[...document.querySelectorAll("
                    "'#triggerslot .trigger')].map(s => "
                    "s.querySelector('.tname').textContent)")
                if not names:
                    raise ShootError(
                        "the panel's triggers section holds "
                        "no card, so the trigger views "
                        "cannot be taken — the census view "
                        "the set exists to read is absent "
                        "from the page.")
                cards = page.locator("#triggerslot .trigger")
                for i, name in enumerate(names):
                    page.evaluate(
                        "i => { const c = document."
                        "querySelectorAll('#triggerslot "
                        ".trigger')[i]; const sc = document."
                        "querySelector('.panelscroll'); "
                        "sc.scrollTop += c."
                        "getBoundingClientRect().top - sc."
                        "getBoundingClientRect().top - 8; }",
                        i)
                    page.wait_for_timeout(200)
                    view = (f"trigger-{i + 1:02d}-"
                            f"{slugify(name)}")
                    dest = staging / f"{view}.png"
                    cards.nth(i).screenshot(path=str(dest))
                    rows.append({
                        "view": view, "file": dest.name,
                        "bytes": dest.stat().st_size,
                        "note": f"trigger card: {name}"})

                page.click('.monitor[data-monitor="workers"]')
                page.wait_for_function(
                    "document.getElementById("
                    "'monitorpanel').classList.contains("
                    "'expanded')", timeout=5000)
                page.wait_for_timeout(settle_ms)
                take(page, "panel-expanded")
                context.close()
            finally:
                browser.close()
    finally:
        if server is not None:
            server.shutdown()
            server.server_close()
    return rows


def slugify(name: str) -> str:
    """A trigger card's filing slug: its name lowered,
    runs of non-alphanumerics folded to one dash."""
    return _SLUG.sub("-", name.lower()).strip("-")




def stamp(path: Path, texts: dict[str, str]) -> None:
    """Write the stamp into a capture's PNG text
    metadata."""
    from PIL import Image
    from PIL.PngImagePlugin import PngInfo

    info = PngInfo()
    for key, value in texts.items():
        info.add_text(key, value)
    with Image.open(path) as image:
        image.save(path, pnginfo=info)



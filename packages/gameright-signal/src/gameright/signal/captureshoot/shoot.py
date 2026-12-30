from __future__ import annotations
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from gameright.signal import capturefetch
import json
from .feed import INSTALL, ShootError, _STATE, answer_captured_state


def shoot(url: str, serve_root: Path | None, staging: Path,
          css: tuple[int, int], dsf: int,
          settle_ms: int) -> dict:
    """Drive the page through its named views, capturing
    each into ``staging``. Returns {"rows": the capture
    rows in the set's order, "served_at": the captured
    state document's served-at stamp}. Raises
    ShootError, naming the state the page stood in,
    when a view cannot be taken."""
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
        match = _STATE.search(html)
        state_url = match.group(1).decode() if match else ""
        document, served_at = b"", None
        if state_url:
            try:
                document = capturefetch.fetch(state_url)
                served_at = json.loads(document).get("served_at")
            except Exception as exc:
                raise ShootError(
                    "the page's state document at "
                    f"{state_url} could not be fetched "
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
                    body = answer_captured_state(
                        document, req.url, state_url)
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
                    # The page's depth control is the
                    # settings panel's slider (GR #2020's
                    # reduction, PR #2432): its first
                    # three stops stand at depths 1, 2
                    # and 3, and the scene answers on the
                    # slider's input event. The panel's
                    # retired depth buttons stand nowhere
                    # in the page; this leg drives the
                    # slider that stands.
                    page.click("#settingsbtn")
                    wait(page, "!document.getElementById("
                               "'settingspanel').hidden")
                    page.evaluate(
                        "(n) => { const s = document"
                        ".getElementById('depthslider');"
                        " s.value = String(n - 1);"
                        " s.dispatchEvent(new Event("
                        "'input', {bubbles: true})); }",
                        n)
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

                # The bar's widgets carry their panel's
                # key (the panel census, GR #1351): the
                # agents widget opens the panel on the
                # selected monitor — Desks standing.
                page.click('.mwidget[data-panel="agents"]')
                wait(page, "!document.getElementById("
                           "'monitorpanel').hidden")
                page.wait_for_timeout(settle_ms)
                take(page, "panel-standing")

                # The trigger cards stand in their
                # own panel page, hidden while another
                # panel stands: open the Triggers panel
                # before the cards' captures, or every
                # card's rectangle reads as the hidden
                # page's zero.
                page.click('.mwidget[data-panel='
                           '"triggers"]')
                wait(page, "!document.getElementById("
                           "'panel-triggers').hidden")
                page.wait_for_timeout(settle_ms)

                from gameright.signal import capturecards
                capturecards.capture_cards(
                    page, staging, dsf, rows, wait)
                # A monitor's tap selects it; the tap on
                # the selected monitor expands it. The
                # cards' captures stood on the Triggers
                # panel, so re-open the agents panel
                # first; Workers then takes two taps —
                # click until the state stands, at most
                # twice.
                page.click('.mwidget[data-panel='
                           '"agents"]')
                wait(page, "!document.getElementById("
                           "'panel-agents').hidden")
                page.wait_for_timeout(settle_ms)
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
    return {"rows": rows, "served_at": served_at}

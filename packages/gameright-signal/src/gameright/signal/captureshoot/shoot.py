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
    when a view cannot be taken.

    The views are the rebuilt page's own (GR #3214):
    the scene at its standing depths (workers, desks,
    surfaces — the Settings panel's depth control is
    the road between them), a worker's flyout, and the
    dock's panels standing open (Agents, Work, Board,
    Triggers). The retired generation's views — the
    depth slider's stops, the trigger cards' census,
    the monitor expansion — stood retired with the page
    they drove.
    """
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
                         "[data-node]').length > 0", 60000)
                except Exception as exc:
                    raise ShootError(
                        "the page stood without its scene "
                        f"at {url} — no node inside 60 s "
                        f"({exc.__class__.__name__})."
                    ) from exc
                page.wait_for_timeout(settle_ms)

                def set_depth(n: int) -> None:
                    # The page's depth control is the
                    # Settings panel's segmented control
                    # (GR #3214): its stops stand at the
                    # page's depths 0..3 — the Author
                    # alone, + surfaces, + desks,
                    # + workers and jobs. The set's depth
                    # views name the standing stops 3, 2
                    # and 1, as the retired set's did.
                    page.click('[data-panel="settings"]')
                    wait(page, "document.querySelector("
                               "'.panel') !== null")
                    page.click(f'[data-depth="{n}"]')
                    page.wait_for_timeout(settle_ms)
                    page.click("#panelclose")
                    page.wait_for_timeout(300)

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
                # The flyout stands in the page's flow
                # below the scene: the capture's frame
                # is brought to it, or the view shows
                # whatever the scroll left standing.
                page.evaluate(
                    "document.getElementById('nodepanel')"
                    ".scrollIntoView({block: 'center'})")
                page.wait_for_timeout(300)
                take(page, "worker-flyout")
                page.click("#nodepanel .close")
                wait(page, "document.getElementById("
                           "'nodepanel').hidden")

                def panel(page, key: str, view: str) -> None:
                    page.click(f'[data-panel="{key}"]')
                    wait(page, "document.querySelector("
                               "'.panel') !== null")
                    page.wait_for_timeout(settle_ms)
                    take(page, view)
                    page.click("#panelclose")
                    page.wait_for_timeout(300)

                panel(page, "agents", "panel-standing")
                panel(page, "work", "panel-work")
                panel(page, "board", "panel-board")
                panel(page, "triggers", "panel-triggers")
                context.close()
            finally:
                browser.close()
    finally:
        if server is not None:
            server.shutdown()
            server.server_close()
    return {"rows": rows, "served_at": served_at}

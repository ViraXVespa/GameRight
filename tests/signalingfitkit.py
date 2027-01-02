"""Shared setup for the signaling fit suite (restated
whole at GR #3214: the suite renders the rebuilt page
against bindings documents stated in the layer's own
shape — tests/signalingfitdocs.py — and asserts the
page's fit and behaviour in a real browser)."""
from __future__ import annotations

import importlib.util
import json
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlparse

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover - environment without the browser
    sync_playwright = None

ROOT = Path(__file__).resolve().parents[1]

# A 1x1 transparent PNG: the assets route's stand-in,
# so a fixture page's identity pictures load as images
# (the marks stand on their circles either way).
_PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d494844520000000100000001"
    "08060000001f15c4890000000a49444154789c6360000000"
    "02000148c6435c0000000049454e44ae426082")


def _page_html() -> str:
    spec = importlib.util.spec_from_file_location(
        "showcase", ROOT / "tools" / "showcase.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    files, problems = module.build(ROOT)
    assert problems == [], problems
    return files["signaling/index.html"]


@unittest.skipUnless(
    sync_playwright is not None,
    "playwright is not installed on this machine — "
    "the fit assertion runs wherever a browser stands")
class SignalingFitFixture(unittest.TestCase):
    """The fit suite's shared browser setup and helpers.

    The page is opened against routes fulfilled from the
    test's own document holder: the state route answers
    the holder's document (re-read at every ask, so a
    test's mid-course change of the document carries —
    the wake channel is aborted, so the page's named
    fallback poll is the road that re-reads), the feed
    route answers 410 (the standing serve's answer for
    the retired route), the session answers as the
    holder states, and the assets route answers a
    standing image.
    """

    @classmethod
    def setUpClass(cls) -> None:
        cls._pw = sync_playwright().start()
        try:
            cls._browser = cls._pw.chromium.launch(
                args=["--no-sandbox"])
        except Exception as exc:  # no browser stands here
            cls._pw.stop()
            raise unittest.SkipTest(
                f"no browser stands on this machine ({exc}) — "
                "the fit assertion runs wherever a browser "
                "stands") from exc
        cls._html = _page_html()

    @classmethod
    def tearDownClass(cls) -> None:
        cls._browser.close()
        cls._pw.stop()

    def _open(self, holder: dict, width: int = 360,
              height: int = 800, dsf: float = 2,
              url: str | None = None):
        page = self._browser.new_page(
            viewport={"width": width, "height": height},
            device_scale_factor=dsf)
        holder.setdefault("session", None)
        holder.setdefault("device", None)
        page.route("**/*", lambda r: r.abort())

        def state_route(route):
            route.fulfill(
                status=200, content_type="application/json",
                body=json.dumps(holder["document"]))

        def feed_route(route):
            route.fulfill(status=410, content_type="text/plain",
                          body="gone")

        def session_route(route):
            if holder["session"] is None:
                route.fulfill(
                    status=401, content_type="application/json",
                    body='{"error": "no session stands"}')
            else:
                route.fulfill(
                    status=200, content_type="application/json",
                    body=json.dumps(holder["session"]))

        def assets_route(route):
            route.fulfill(status=200, content_type="image/png",
                          body=_PNG)

        def device_start(route):
            route.fulfill(
                status=200, content_type="application/json",
                body=json.dumps(holder["device"] or {}))

        def device_poll(route):
            answer = holder.get("device_poll") or {
                "state": "signed-in", "owner": "ViraXVespa"}
            route.fulfill(
                status=200, content_type="application/json",
                body=json.dumps(answer))

        def notes_route(route):
            if route.request.method == "POST":
                holder.setdefault("notes_posted", []).append(
                    route.request.post_data)
                route.fulfill(
                    status=201, content_type="application/json",
                    body='{"ok": true}')
            else:
                route.fulfill(
                    status=200, content_type="application/json",
                    body=json.dumps(
                        {"notes": holder.get("notes", [])}))

        def replay_route(route):
            # The replay's two reads (GR #3216): the
            # window's index, and the frame at the
            # stated moment — the holder states both,
            # the frames keyed by their moments, and
            # the keying is by the parsed instant (the
            # page re-states the moment in its own
            # ISO spelling, as a reader would).
            query = parse_qs(urlparse(route.request.url).query)
            if "at" in query:
                from datetime import datetime

                def _ms(text):
                    parsed = datetime.fromisoformat(
                        text.replace("Z", "+00:00"))
                    return int(parsed.timestamp() * 1000)

                asked = _ms(query["at"][0])
                frame = None
                for key, stated in (
                        holder.get("replay_frames") or {}).items():
                    if _ms(key) == asked:
                        frame = stated
                        break
                if frame is None:
                    route.fulfill(
                        status=404,
                        content_type="application/json",
                        body='{"error": "no frame stands"}')
                else:
                    route.fulfill(
                        status=200,
                        content_type="application/json",
                        body=json.dumps(frame))
            else:
                route.fulfill(
                    status=200, content_type="application/json",
                    body=json.dumps(holder.get("replay_index") or {
                        "window": {}, "moments": [],
                        "frame": {}, "timings": {}}))

        page.route("**/state", state_route)
        page.route("**/replay**", replay_route)
        page.route("**/feed", feed_route)
        page.route("**/auth/session", session_route)
        page.route("**/auth/device/start", device_start)
        page.route("**/auth/device/poll", device_poll)
        page.route("**/intake/notes", notes_route)
        page.route("**/assets**", assets_route)
        if url is not None:
            def doc_route(route):
                route.fulfill(status=200,
                              content_type="text/html",
                              body=self._html)

            page.route("http://signaling.test/**", doc_route)
            page.goto(url)
        else:
            page.set_content(self._html)
        page.wait_for_selector("#tree [data-node]",
                               timeout=15000)
        page.wait_for_timeout(500)
        return page

    def _fit_facts(self, page) -> dict:
        return page.evaluate("""() => {
          const box = document.getElementById('tree');
          const br = box.getBoundingClientRect();
          const nodes = [...document.querySelectorAll(
            '#tree [data-node]')];
          let outside = 0;
          for (const n of nodes) {
            const r = n.getBoundingClientRect();
            if (r.left < br.left - 1.5 || r.right > br.right + 1.5 ||
                r.top < br.top - 1.5 || r.bottom > br.bottom + 1.5) {
              outside++;
            }
          }
          return {
            scrollW: box.scrollWidth, clientW: box.clientWidth,
            scrollH: box.scrollHeight, clientH: box.clientHeight,
            nodes: nodes.length, outside,
            docW: document.documentElement.scrollWidth,
            winW: window.innerWidth
          };
        }""")

    def _open_panel(self, page, name: str) -> None:
        page.click(f'[data-panel="{name}"]')
        page.wait_for_selector(".panel", timeout=5000)
        page.wait_for_timeout(250)

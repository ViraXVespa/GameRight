"""Shared helpers for the signaling fit suite, part 1 (issue #1942)."""
from __future__ import annotations
import json
import time
import unittest
from pathlib import Path


try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover - environment without the browser
    sync_playwright = None

from signalingfitfeeds_a import CORS  # noqa: F401
from signalingfitfeeds_i import PREPARED_DOCUMENT, _page_html  # noqa: F401



class SignalingFitKitA:
    @classmethod
    def setUpClass(cls) -> None:
        cls._pw = sync_playwright().start()
        try:
            cls._browser = cls._pw.chromium.launch(args=["--no-sandbox"])
        except Exception as exc:  # no browser stands here
            cls._pw.stop()
            raise unittest.SkipTest(
                f"no browser stands on this machine ({exc}) — the fit "
                "assertion runs wherever a browser stands") from exc
        cls._html = _page_html()

    @classmethod
    def tearDownClass(cls) -> None:
        cls._browser.close()
        cls._pw.stop()

    def _open(self, feed_holder: dict, width: int = 360, height: int = 800,
              url: str | None = None, dsf: float | None = None):
        page_kwargs: dict = {"viewport": {"width": width,
                                           "height": height}}
        if dsf is not None:
            page_kwargs["device_scale_factor"] = dsf
        page = self._browser.new_page(**page_kwargs)
        page.route("**/*", lambda r: r.abort())

        def feed_route(route):
            route.fulfill(status=200, content_type="application/json",
                          headers=CORS,
                          body=json.dumps(feed_holder["feed"]))

        def github_route(route):
            route.fulfill(status=200, content_type="application/json",
                          headers=CORS, body="{}")

        page.route("**/feed**", feed_route)
        page.route("https://api.github.com/**", github_route)
        if url is not None:
            # The page opened at its own URL — the form the
            # livestream specimens need, since they open the
            # page at a URL carrying the `livestream` query
            # parameter and judge that it enables nothing
            # (issues #1168, #1449).
            def doc_route(route):
                route.fulfill(status=200, content_type="text/html",
                              body=self._html)

            page.route("http://signaling.test/**", doc_route)
            page.goto(url)
        else:
            page.set_content(self._html)
        page.wait_for_selector("#tree [data-node]", timeout=15000)
        # The fit's transform transition settles before any
        # rendered box is measured.
        page.wait_for_timeout(700)
        return page

    def _fit_facts(self, page) -> dict:
        return page.evaluate("""() => {
          const box = document.getElementById('tree');
          const br = box.getBoundingClientRect();
          const nodes = [...document.querySelectorAll('#tree [data-node]')];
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
            scale: treeFit.s, nodes: nodes.length, outside,
            docW: document.documentElement.scrollWidth,
            winW: window.innerWidth
          };
        }""")

    def _stack_rows(self, page) -> dict:
        return page.evaluate("""() => {
          const nodes = [...nodeById.values()];
          const desk = nodes.find(
            n => n.id === 'desk:GameRight');
          const workers = nodes.filter(n => n.kind === 'worker')
            .map(n => ({ id: n.id, x: n.x, y: n.y }));
          const rows = [];
          for (const w of workers) {
            const row = rows.find(r => Math.abs(r.y - w.y) < 2);
            if (row) row.members.push(w); else rows.push({y: w.y, members: [w]});
          }
          rows.sort((a, b) => a.y - b.y);
          for (const r of rows) r.members.sort((a, b) => a.x - b.x);
          return {
            axis: desk.x,
            rows: rows.map(r => ({
              size: r.members.length,
              meanX: r.members.reduce((s, m) => s + m.x, 0) / r.members.length,
              order: r.members.map(m => m.id)
            })),
            readingOrder: rows.flatMap(r => r.members.map(m => m.id))
          };
        }""")

    def _desk_places(self, page) -> dict:
        return page.evaluate("""() => {
          const out = {};
          for (const n of nodeById.values()) {
            if (n.kind === 'desk') out[n.id] = { x: n.x, y: n.y };
          }
          return out;
        }""")

    def _panel_facts(self, page) -> dict:
        return page.evaluate("""() => {
          const panel = document.getElementById('monitorpanel');
          const visible = e => !!e && e.getBoundingClientRect().height > 0;
          const counts = {};
          for (const stat of document.querySelectorAll(
              '#monitorsrow .mstat')) {
            counts[stat.dataset.monitor] =
              stat.querySelector('.mcount').textContent;
          }
          const exp = document.querySelector('.monitor.expanded');
          const ident = document.querySelector(
            '#monitorwidgets .mwidget.identity');
          const sel = document.querySelector(
            '#monitorsrow .monitor.selected');
          const openPage = [...document.querySelectorAll(
            '.panelpage')].find(p => !p.hidden);
          return {
            panelHidden: panel.hidden,
            panelVisible: visible(panel),
            counts,
            figures: document.querySelectorAll(
              '#figstrip .widget').length,
            figuresVisible: visible(
              document.getElementById('figstrip')),
            expanded: exp ? exp.dataset.monitor : null,
            selected: sel ? sel.dataset.monitor : null,
            openPanel: openPage
              ? openPage.id.replace('panel-', '') : null,
            identity: ident ? ident.dataset.identity : null
          };
        }""")

    def _figures(self, page) -> dict:
        return page.evaluate("""() => {
          const out = {};
          for (const w of document.querySelectorAll(
              '#figstrip .widget')) {
            out[w.querySelector('span').textContent] =
              w.querySelector('b').textContent;
          }
          return out;
        }""")

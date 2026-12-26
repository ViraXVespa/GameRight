"""Shared helpers for the signaling fit suite, part 4 (issue #1942)."""
from signalingfitkit_a import *  # noqa: F401,F403


class SignalingFitKitD:
    def _open_prepared(self, holder):
        """Open the page against an endpoint that answers
        the state route with the prepared document (GR
        #1732): the feed route serves a journal whose fold
        disagrees with the document — the live-shaped feed
        stands many workers where the document stands
        three — so the panels' reading the document, never
        the fold, is the specimen. The state life rejects
        the document by its own shape check (it carries no
        signaling-state envelope) and the page lives the
        feed life for its scene, as it stands."""
        page = self._browser.new_page(
            viewport={"width": 360, "height": 800},
            device_scale_factor=2)
        page.route("**/*", lambda r: r.abort())

        def state_route(route):
            route.fulfill(status=200, content_type="application/json",
                          headers=CORS,
                          body=json.dumps(holder["prepared"]))

        def feed_route(route):
            route.fulfill(status=200, content_type="application/json",
                          headers=CORS,
                          body=json.dumps(holder["feed"]))

        page.route("**/state**", state_route)
        page.route("**/feed**", feed_route)
        page.route("https://api.github.com/**", lambda r: r.fulfill(
            status=200, content_type="application/json", body="{}"))
        page.set_content(self._html)
        page.wait_for_selector("#tilesslot .pwork li",
                               state="attached", timeout=15000)
        page.wait_for_timeout(700)
        return page

    def _staged_document(self, triggers):
        """A staged domain document in the serve's current
        answer shape (GR #1860): the frozen prepared
        document's state with its triggers member replaced
        by the staged rows, and the answer's own members
        the serve now carries — served_at, viewers, and
        the series the truth pass bound (GR #1818). The
        frozen document predates the series member; the
        staged form completes it to the answer the serve
        stands on today, so the page renders the document
        whole."""
        import copy
        doc = copy.deepcopy(PREPARED_DOCUMENT)
        doc["state"]["triggers"] = triggers
        now = time.time()
        doc["served_at"] = now
        doc["viewers"] = 1
        doc["series"] = {"t0": (now - 600) * 1000,
                         "t1": now * 1000, "pts": []}
        return doc

    def _open_staged_document(self, holder, count):
        """Open the page against an endpoint that answers
        the state route with the staged domain document
        (GR #1860): the routes stand as _open_prepared's
        do, and the wait stands on the surface under test —
        the Triggers widget stating the staged table's
        extent — rather than on the Work panel's lines,
        whose first-render binding in the domain life is a
        separate standing matter (the prepared tests' wait
        stands on those lines, and in this life they bind
        only on a later render)."""
        page = self._browser.new_page(
            viewport={"width": 360, "height": 800},
            device_scale_factor=2)
        page.route("**/*", lambda r: r.abort())

        def state_route(route):
            route.fulfill(status=200,
                          content_type="application/json",
                          headers=CORS,
                          body=json.dumps(holder["prepared"]))

        def feed_route(route):
            route.fulfill(status=200,
                          content_type="application/json",
                          headers=CORS,
                          body=json.dumps(holder["feed"]))

        page.route("**/state**", state_route)
        page.route("**/feed**", feed_route)
        page.route("https://api.github.com/**", lambda r: r.fulfill(
            status=200, content_type="application/json",
            body="{}"))
        page.set_content(self._html)
        page.wait_for_function(
            """(n) => {
              const w = document.querySelector(
                '#monitorwidgets .mwidget'
                + '[data-panel="triggers"] .mwcount');
              return w && w.textContent === n;
            }""", arg=str(count), timeout=15000)
        return page

    def _scene_facts(self, page, flyouts=()) -> dict:
        facts = page.evaluate("""() => {
          const nodes = [...document.querySelectorAll(
            '#tree [data-node]')].map(g => ({
            id: g.getAttribute('data-node'),
            aria: g.getAttribute('aria-label'),
            phase: g.getAttribute('data-phase'),
            phaseSource: g.getAttribute('data-phase-source'),
            door: g.getAttribute('data-door'),
            cls: g.getAttribute('class'),
            texts: [...g.querySelectorAll('text')]
              .map(t => t.textContent)
          }));
          nodes.sort((a, b) => a.id < b.id ? -1 : 1);
          const monitors = [...document.querySelectorAll(
            '#monitorsrow .mstat')].map(s => ({
            name: s.querySelector('.mname').textContent,
            count: s.querySelector('.mcount').textContent }));
          const figures = [...document.querySelectorAll(
            '#figstrip .widget')].map(w =>
              w.querySelector('span').textContent + '=' +
              w.querySelector('b').textContent);
          const triggers = [...document.querySelectorAll(
            '#triggerslot .trigger')].map(s => ({
            name: s.querySelector('.tname').textContent,
            state: s.querySelector('.tstate').textContent,
            last: s.querySelector('.tlast').textContent }));
          return { nodes, monitors, figures, triggers,
            feedline: document.getElementById('feedline')
              .textContent };
        }""")
        panels = {}
        for node_id in flyouts:
            panels[node_id] = page.evaluate("""(id) => {
              const g = document.querySelector(
                '[data-node="' + id + '"]');
              if (!g) return null;
              g.dispatchEvent(new MouseEvent('click',
                {bubbles: true}));
              const p = document.getElementById('nodepanel');
              return p.hidden ? null : p.textContent;
            }""", node_id)
        facts["panels"] = panels
        return facts

    def _norm_facts(self, facts) -> str:
        import re
        text = json.dumps(facts, sort_keys=True)
        text = re.sub(r"served .*? CST", "served T", text)
        text = re.sub(r"\d+h \d+m|\d+d \d+h|\d+m|under a minute"
                      r"|just now", "T", text)
        return text

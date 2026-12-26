"""Shared helpers for the signaling fit suite, part 3 (issue #1942)."""
from signalingfitkit_a import *  # noqa: F401,F403


class SignalingFitKitC:
    def _assert_trigger_depth(self, page):
        """The fit and the depth law of the trigger points, split
        out of test_the_triggers_stand_as_points_in_the_graph."""
        fit = self._fit_facts(page)
        self.assertLessEqual(fit["docW"], fit["winW"])
        self.assertLessEqual(fit["scrollW"], fit["clientW"])
        self.assertLessEqual(fit["scrollH"], fit["clientH"])
        self.assertEqual(fit["outside"], 0)
        # The depth law: the points stand only at the
        # workers' depth — at the desks' depth and at
        # the head's depth the scene carries
        # their homes alone, and no branch head stands
        # at any depth.
        page.click("#settingsbtn")
        page.wait_for_timeout(300)
        page.click('#settingspanel [data-depth="2"]')
        page.wait_for_timeout(700)
        depth2 = page.evaluate("""() => ({
          boards: !!document.querySelector(
            '#tree [data-node="triggers:boards"]'),
          staffing: !!document.querySelector(
            '#tree [data-node="triggers:staffing"]'),
          points: document.querySelectorAll(
            '#tree [data-node^="trigger:"]').length
        })""")
        self.assertFalse(depth2["boards"])
        self.assertFalse(depth2["staffing"])
        self.assertEqual(depth2["points"], 0)
        page.click('#settingspanel [data-depth="1"]')
        page.wait_for_timeout(700)
        depth1 = page.evaluate("""() => ({
          boards: !!document.querySelector(
            '#tree [data-node="triggers:boards"]'),
          staffing: !!document.querySelector(
            '#tree [data-node="triggers:staffing"]'),
          points: document.querySelectorAll(
            '#tree [data-node^="trigger:"]').length
        })""")
        self.assertFalse(depth1["boards"])
        self.assertFalse(depth1["staffing"])
        self.assertEqual(depth1["points"], 0)

    def _stand_full_set(self, page):
        """Stand the whole layer set on an opened page.

        The Author's defaults (GR #1464) stand a fresh
        view down to the Orchestrator and the workers;
        a test whose subject is the full-set scene — a
        placement, a banding, a form — stands the layers
        up first, in the switches' own terms. The
        switches' wiring and the defaults are the layer
        test's own subject; this helper only deals the
        set those tests read.
        """
        page.evaluate("""() => {
          layerOn.triggers = true;
          layerOn.boards = true;
          layerOn.gpu = true;
          layerOn.holders = true;
          if (lastFeed) render(lastFeed);
        }""")
        page.wait_for_timeout(500)

    def _open_staged(self, holder):
        """Open the page against a feed endpoint that serves
        the sequence contract (#1223): the route answers the
        staged forms from the holder's events — the newest
        slice, the backfill stage below a seq, the delta after
        a cursor — recording every query it is asked, holding
        a wait answer briefly the way the endpoint's own wait
        stands, and holding a backfill answer long enough for
        the first paint to be read before the window stands
        whole."""
        import urllib.parse
        page = self._browser.new_page(
            viewport={"width": 360, "height": 800},
            device_scale_factor=2)
        page.route("**/*", lambda r: r.abort())

        def feed_route(route):
            url = route.request.url
            query = (url.split("?", 1)[1] if "?" in url else "")
            holder.setdefault("queries", []).append(query)
            q = urllib.parse.parse_qs(query)
            events = holder["feed"]["events"]

            def serve(picked):
                body = {
                    "envelope": "signaling-journal/1",
                    "served_at": holder["feed"]["served_at"],
                    "viewers": 1,
                    "latest": max(
                        (e["seq"] for e in events), default=0),
                    "events": picked,
                }
                route.fulfill(
                    status=200, content_type="application/json",
                    headers=CORS, body=json.dumps(body))

            if "from_seq" in q:
                if "wait" in q:
                    time.sleep(0.7)
                n = int(q["from_seq"][0])
                if holder.get("hole"):
                    # The cursor has fallen out of the
                    # window (GR #1511): the head moved and
                    # this answer carries nothing the page
                    # can apply. One hole, then the resync
                    # reads the slice.
                    holder["hole"] = False
                    body = {
                        "envelope": "signaling-journal/1",
                        "served_at": holder["feed"]["served_at"],
                        "viewers": 1,
                        "latest": n + 40,
                        "events": [],
                    }
                    route.fulfill(
                        status=200, content_type="application/json",
                        headers=CORS, body=json.dumps(body))
                    return
                serve([e for e in events if e["seq"] > n])
            elif "before_seq" in q:
                time.sleep(0.8)
                n = int(q["before_seq"][0])
                k = int(q["limit"][0])
                serve([e for e in events if e["seq"] < n][-k:])
            elif "limit" in q:
                serve(events[-int(q["limit"][0]):])
            else:
                serve(events)

        page.route("**/feed**", feed_route)
        page.route("https://api.github.com/**", lambda r: r.fulfill(
            status=200, content_type="application/json", body="{}"))
        page.set_content(self._html)
        return page

    def _open_state(self, holder):
        """Open the page against an endpoint that serves the
        state form (GR #1260): the route answers the state
        forms from the holder's journal through the host fold
        itself (_state_answer), recording every query it is
        asked; the feed route stands as a trap that records
        and refuses, so a page living the state life proves
        it by never asking the feed at all."""
        import urllib.parse
        page = self._browser.new_page(
            viewport={"width": 360, "height": 800},
            device_scale_factor=2)
        page.route("**/*", lambda r: r.abort())
        holder.setdefault("queries", [])
        holder.setdefault("feed_queries", [])

        def state_route(route):
            url = route.request.url
            query = url.split("?", 1)[1] if "?" in url else ""
            holder["queries"].append(query)
            if "wait=" in query:
                # A wait answer stands briefly, the way the
                # endpoint's own long-poll wait stands — an
                # instant answer would spin the page's gather
                # at a rate no live endpoint produces.
                time.sleep(0.7)
            answer = _state_answer(
                holder, urllib.parse.parse_qs(query))
            route.fulfill(status=200, content_type="application/json",
                          headers=CORS, body=json.dumps(answer))

        def feed_trap(route):
            holder["feed_queries"].append(route.request.url)
            route.fulfill(status=404, content_type="application/json",
                          headers=CORS, body="{}")

        page.route("**/state**", state_route)
        page.route("**/feed**", feed_trap)
        page.route("https://api.github.com/**", lambda r: r.fulfill(
            status=200, content_type="application/json", body="{}"))
        page.set_content(self._html)
        page.wait_for_selector("#tree [data-node]", timeout=15000)
        page.wait_for_timeout(700)
        return page

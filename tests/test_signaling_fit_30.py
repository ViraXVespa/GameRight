from signalingfitkit import *  # noqa: F401,F403
from signalingfitkit import SignalingFitFixture
from signalingfitfeeds_a import *  # noqa: F401,F403
from signalingfitfeeds_b import *  # noqa: F401,F403
from signalingfitfeeds_c import *  # noqa: F401,F403
from signalingfitfeeds_d import *  # noqa: F401,F403
from signalingfitfeeds_e import *  # noqa: F401,F403
from signalingfitfeeds_f import *  # noqa: F401,F403
from signalingfitfeeds_g import *  # noqa: F401,F403
from signalingfitfeeds_h import *  # noqa: F401,F403
from signalingfitfeeds_i import *  # noqa: F401,F403


class SignalingFit30Tests(SignalingFitFixture):
    def test_an_assignment_travels_from_the_assigner(self):
        # The flow layer's assignment act (GR #1345): the
        # shadow's computation travels from the assigner
        # point to the worker the freed seat stands as, in
        # the triggers' own hue, and the worker takes the
        # flowed-assignment form as it lands.
        def assign_feed():
            now = int(time.time())
            events = [
                _worker("GameRight", "w-seat", "GameRight#1201",
                        now - 900),
            ]
            return {"events": events, "served_at": now,
                    "viewers": 1}

        holder = {"feed": assign_feed()}
        page = self._open(holder)
        try:
            self._stand_full_set(page)
            page.click("#settingsbtn")
            page.check("#animswitch")
            now = int(time.time())
            feed = assign_feed()
            feed["events"].append({
                "type": "assignment.shadow",
                "event_id": "flow-assign-1",
                "occurred_at": now, "provenance": "derived",
                "ingress": "assigner",
                "sub_contact": "GameRight",
                "repo": "ViraXVespa/GameRight",
                "refs": {"form": "computed",
                         "landing_issue": 1199,
                         "landing_worker": "w-seat",
                         "assigned": 1202,
                         "desk": "GameRight"},
                "summary": "Shadow assignment for the landing "
                           "of GameRight#1199: the freed seat "
                           "would take GameRight#1202."})
            feed["events"].sort(key=lambda e: e["occurred_at"])
            feed["served_at"] = now
            holder["feed"] = feed
            page.evaluate("load()")
            page.wait_for_function(
                "document.querySelectorAll("
                "'#tree .flowpulse.assignment').length === 1",
                timeout=15000)
            page.wait_for_function(
                "document.querySelector("
                "'#tree [data-node=\"worker:GameRight|w-seat\"]')"
                ".classList.contains('flowed-assignment')",
                timeout=15000)
        finally:
            page.close()

    def test_an_unusable_patch_resyncs_from_a_first_slice(self):
        # GR #1511: a patch the cursor can no longer use
        # is not applied. The page asks for a fresh first
        # slice, and until that answer is current the face
        # says reconnecting — never quiet, never live.
        feed = parity_feed()
        holder = {"events": feed["events"],
                  "served_at": feed["served_at"]}
        page = self._open_state(holder)
        try:
            self.assertEqual(holder["queries"][0], "initial=1")
            holder["force_reset"] = True
            page.wait_for_function(
                """() => livenessLog.indexOf('Reconnecting') >= 0
                   && document.getElementById('feedline')
                        .textContent.indexOf('Quiet') === 0
                   && document.getElementById('feedline')
                        .textContent.indexOf('gap 0') >= 0""",
                timeout=20000)
            self.assertGreaterEqual(
                holder["queries"].count("initial=1"), 2)
            self.assertEqual(holder["feed_queries"], [])
            text = page.evaluate(
                "() => document.getElementById('feedline')"
                ".textContent")
            self.assertNotIn("Behind", text)
            self.assertNotIn("live from the journal", text)
            cls = page.evaluate(
                "() => document.getElementById('statusdot')"
                ".className")
            self.assertIn("live", cls)
            self.assertNotIn("stale", cls)
        finally:
            page.close()

    def test_a_feed_hole_resyncs_from_a_first_slice(self):
        # The feed life's hole (GR #1511): an empty delta
        # past the cursor is not a cursor advance. The
        # page takes a fresh first slice.
        holder = {"feed": staged_feed(small=True), "hole": True}
        page = self._open_staged(holder)
        try:
            page.wait_for_function(
                """() => livenessLog.indexOf('Reconnecting') >= 0
                   && document.getElementById('feedline')
                        .textContent.indexOf('gap 0') >= 0""",
                timeout=20000)
            limits = [q for q in holder["queries"]
                      if q.startswith("limit=")]
            self.assertGreaterEqual(len(limits), 2)
            text = page.evaluate(
                "() => document.getElementById('feedline')"
                ".textContent")
            self.assertTrue(text.startswith("Quiet"), text)
            self.assertNotIn("Behind", text)
        finally:
            page.close()

    def test_a_background_tab_reestablishes_its_pull(self):
        # Returning to the foreground (GR #1511) starts a
        # pull again. No manual reload.
        feed = parity_feed()
        holder = {"events": feed["events"],
                  "served_at": feed["served_at"]}
        page = self._open_state(holder)
        try:
            before = len(holder["queries"])
            page.evaluate("""() => {
              Object.defineProperty(document, 'hidden', {
                configurable: true,
                get() { return window.__tabHidden === true; }
              });
              window.__tabHidden = true;
              document.dispatchEvent(new Event('visibilitychange'));
              window.__tabHidden = false;
              document.dispatchEvent(new Event('visibilitychange'));
            }""")
            page.wait_for_function(
                "() => livenessLog.indexOf('Reconnecting') >= 0",
                timeout=15000)
            self.assertGreater(len(holder["queries"]), before)
            page.wait_for_function(
                """() => document.getElementById('feedline')
                     .textContent.indexOf('Quiet') === 0""",
                timeout=15000)
        finally:
            page.close()

    def test_the_face_names_the_quiet_and_the_gap(self):
        # GR #1493: a consumed journal reads quiet with the
        # last firing's time and a zero gap. A gap is a
        # fault and never reads as quiet. The dot stays
        # one circle; colour carries the state (GR #1513).
        feed = parity_feed()
        holder = {"events": feed["events"],
                  "served_at": feed["served_at"]}
        page = self._open_state(holder, )
        try:
            behind = page.evaluate("""() => {
              journalMark = consumedSeq + 4;
              render(lastFeed);
              const dot = document.getElementById('statusdot');
              return {
                text: document.getElementById('feedline').textContent,
                cls: dot.className
              };
            }""")
            self.assertIn("Behind", behind["text"])
            self.assertIn("gap 4", behind["text"])
            self.assertIn("last firing", behind["text"])
            self.assertNotIn("Quiet", behind["text"])
            self.assertIn("behind", behind["cls"])
            quiet = page.evaluate("""() => {
              journalMark = consumedSeq;
              render(lastFeed);
              const dot = document.getElementById('statusdot');
              const shapes = {};
              for (const state of ['live', 'stale', 'down', 'behind']) {
                dot.className = 'statusdot ' + state;
                const s = getComputedStyle(dot);
                shapes[state] = { w: s.width, h: s.height,
                  r: s.borderRadius };
              }
              dot.className = 'statusdot live';
              return {
                text: document.getElementById('feedline').textContent,
                shapes
              };
            }""")
            self.assertTrue(quiet["text"].startswith("Quiet"),
                            quiet["text"])
            self.assertIn("gap 0", quiet["text"])
            self.assertIn("last firing", quiet["text"])
            self.assertNotIn("Behind", quiet["text"])
            live = quiet["shapes"]["live"]
            self.assertEqual(live["w"], live["h"])
            for state, box in quiet["shapes"].items():
                self.assertEqual(box["w"], live["w"], state)
                self.assertEqual(box["h"], live["h"], state)
                self.assertEqual(box["r"], live["r"], state)
        finally:
            page.close()

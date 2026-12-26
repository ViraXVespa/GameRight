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


class SignalingFit21Tests(SignalingFitFixture):
    def test_the_board_binds_the_prepared_state(self):
        holder = {"feed": live_shaped_feed(),
                  "prepared": PREPARED_DOCUMENT}
        page = self._open_prepared(holder)
        try:
            page.click(
              '#monitorwidgets .mwidget[data-panel="board"]')
            page.wait_for_timeout(300)
            facts = page.evaluate("""() => {
              const slot = document.getElementById('boardslot');
              return {
                rowHidden: document.getElementById('boardrow')
                  .hidden,
                tabs: [...slot.querySelectorAll('.btabs button')]
                  .map(b => b.textContent),
                rows: [...slot.querySelectorAll('.btable tr')]
                  .filter(tr => tr.querySelector('td'))
                  .map(tr => [...tr.querySelectorAll('td')]
                    .map(td => td.textContent)),
                headers: [...slot.querySelectorAll('.btable th')]
                  .map(th => th.textContent)
              };
            }""")
            # The fold form's monitors row stands hidden;
            # the prepared tabs stand in its place.
            self.assertTrue(facts["rowHidden"])
            self.assertEqual(facts["tabs"],
                             ["Open issues", "Recently completed"])
            self.assertEqual(len(facts["rows"]), 6)
            numbers = sorted(r[1] for r in facts["rows"])
            self.assertEqual(numbers, ["#9001", "#9001", "#9002",
                                       "#9002", "#9003", "#9004"])
            holders = {r[1] + r[0]: r[4] for r in facts["rows"]}
            self.assertEqual(holders["#9001GameRight"],
                             "gr-alpha-seat")
            self.assertEqual(holders["#9003GameRight"], "—")
            # Filtering by repo narrows the drawing alone.
            page.select_option("#boardslot .bfilters select",
                               "ViraXVespa/DepthDriver")
            page.wait_for_timeout(300)
            rows = page.evaluate("""() => [...document
              .querySelectorAll('#boardslot .btable tr')]
              .map(tr => [...tr.querySelectorAll('td')]
                .map(td => td.textContent))
              .filter(cells => cells.length)""")
            self.assertEqual(len(rows), 2)
            self.assertTrue(all(r[0] == "DepthDriver" for r in rows))
            page.select_option("#boardslot .bfilters select", "")
            page.wait_for_timeout(300)
            # Filtering by milestone: the configuration the
            # rows carry — Signaling narrows to its four.
            page.select_option(
                "#boardslot .bfilters select >> nth=1", "Signaling")
            page.wait_for_timeout(300)
            count = page.evaluate(
                "document.querySelectorAll("
                "'#boardslot .btable td.bnum').length")
            self.assertEqual(count, 4)
            page.select_option(
                "#boardslot .bfilters select >> nth=1", "")
            page.wait_for_timeout(300)
            # A header tap sorts; a second tap reverses.
            # The board stands sorted by number ascending,
            # so the first tap on its header reverses it.
            page.click("#boardslot .btable th >> nth=1")
            page.wait_for_timeout(300)
            first = page.evaluate(
                "document.querySelector("
                "'#boardslot .btable td.bnum').textContent")
            self.assertEqual(first, "#9004")
            page.click("#boardslot .btable th >> nth=1")
            page.wait_for_timeout(300)
            first = page.evaluate(
                "document.querySelector("
                "'#boardslot .btable td.bnum').textContent")
            self.assertEqual(first, "#9001")
            # The completed tab binds the work_records
            # member the read layer now carries (GR #1786):
            # the finished Job stands as its row — worker,
            # item, desk and door as they stood, its finish
            # and outcome — and the tab's stated-absence
            # form stands nowhere.
            page.click("#boardslot .btabs button >> nth=1")
            page.wait_for_timeout(300)
            done = page.evaluate("""() => {
              const slot = document.getElementById('boardslot');
              return {
                text: slot.textContent,
                rows: [...slot.querySelectorAll('.btable tr')]
                  .filter(tr => tr.querySelector('td'))
                  .map(tr => [...tr.querySelectorAll('td')]
                    .map(td => td.textContent)),
                headers: [...slot.querySelectorAll('.btable th')]
                  .map(th => th.textContent)
              };
            }""")
            self.assertNotIn("no completed-work panel yet",
                             done["text"])
            self.assertEqual(done["headers"],
                             ["Worker", "Item", "Desk", "Door",
                              "Finished", "Outcome"])
            self.assertEqual(len(done["rows"]), 1)
            row = done["rows"][0]
            self.assertEqual(row[0], "gr-done-seat")
            self.assertEqual(
                row[1],
                "GameRight#9003 — The read layer carries no"
                " completed-work panel")
            self.assertEqual(row[2], "GameRight")
            self.assertEqual(row[3], "signal.page")
            self.assertNotEqual(row[4], "—")
            self.assertEqual(row[5], "finished")
            fit = self._fit_facts(page)
            self.assertLessEqual(fit["scrollW"], fit["clientW"])
            self.assertLessEqual(fit["scrollH"], fit["clientH"])
        finally:
            page.close()

    def test_the_triggers_bind_the_prepared_state(self):
        # The triggers read the standing table (GR #1860):
        # a staged document whose triggers member holds one
        # row — size-sweep, its last firing failed, one
        # failed firing on its record — and the page states
        # that row: the widget's count is the table's
        # extent, the panel carries the row with its state
        # folded from its own marks, and no census name or
        # census prose stands anywhere in the panel (the
        # baked census's 31 journal-era entries stated 31
        # against the table's rows before the cure).
        from datetime import datetime, timezone

        def iso(seconds_ago):
            return datetime.fromtimestamp(
                time.time() - seconds_ago,
                timezone.utc).isoformat()

        doc = self._staged_document([
            {"config": {}, "failed_fires": 1, "id": 1,
             "last_fire_at": iso(120), "last_success_at": None,
             "name": "size-sweep"},
        ])
        holder = {"feed": live_shaped_feed(), "prepared": doc}
        page = self._open_staged_document(holder, 1)
        try:
            page.click(
              '#monitorwidgets .mwidget[data-panel="triggers"]')
            page.wait_for_selector("#triggerslot .trigger",
                                   state="attached",
                                   timeout=10000)
            facts = page.evaluate("""() => {
              const slot = document.getElementById('triggerslot');
              return {
                text: slot.textContent,
                rows: [...slot.querySelectorAll('.trigger')]
                  .map(sec => ({
                    name: sec.querySelector('.tname')
                      .textContent,
                    state: sec.querySelector('.tstate')
                      .textContent,
                    last: sec.querySelector('.tlast')
                      .textContent,
                    detail: sec.querySelector('.tdetail')
                      ? sec.querySelector('.tdetail')
                          .textContent
                      : ''
                  }))
              };
            }""")
            self.assertEqual(len(facts["rows"]), 1)
            row = facts["rows"][0]
            self.assertEqual(row["name"], "size-sweep")
            self.assertEqual(row["state"], "failed")
            self.assertIn("last firing", row["last"])
            self.assertEqual(row["detail"], "1 failed firing")
            self.assertNotIn("Queue poller", facts["text"])
            self.assertNotIn("reads the journal", facts["text"])
            fit = self._fit_facts(page)
            self.assertLessEqual(fit["scrollW"], fit["clientW"])
            self.assertLessEqual(fit["scrollH"], fit["clientH"])
        finally:
            page.close()

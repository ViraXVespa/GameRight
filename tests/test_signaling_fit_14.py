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


class SignalingFit14Tests(SignalingFitFixture):
    def test_the_workers_monitor_groups_by_kind(self):
        holder = {"feed": grouped_workers_feed()}
        page = self._open(holder)
        try:
            # GR #1351 over #1453's marking: the Workers
            # monitor's class account states the classes
            # apart — one active, one read-only — and its
            # expanded form groups the workers themselves.
            page.click(
              '#monitorwidgets .mwidget[data-panel="agents"]')
            page.wait_for_timeout(700)
            account = page.evaluate(
                "document.querySelector("
                "'.monitor[data-monitor=\"workers\"] .mclasses')"
                ".textContent")
            self.assertIn("Active 1", account)
            self.assertIn("Read-only 1", account)
            page.click('.monitor[data-monitor="workers"]')
            page.wait_for_timeout(300)
            page.click('.monitor[data-monitor="workers"]')
            page.wait_for_timeout(700)
            # Together, the standing form: one list, the
            # read-only worker tagged with its class.
            together = page.evaluate("""() => {
              const card = document.querySelector(
                '.monitor[data-monitor="workers"]');
              return {
                names: [...card.querySelectorAll(
                  '.wlist .wname')].map(s => s.textContent),
                tags: [...card.querySelectorAll(
                  '.wlist .wtag')].map(s => s.textContent),
                account: !!card.querySelector('.seataccount')
              };
            }""")
            self.assertEqual(together["names"],
                             ["w-active", "w-reader"])
            self.assertEqual(together["tags"], ["read-only"])
            # No staffing section stands in this life's
            # record, so no seat account stands: the
            # monitor shows what the record states.
            self.assertFalse(together["account"])
            # Apart: two headed groups, each with its own.
            page.click(
              '.wswitch button[data-classview="apart"]')
            page.wait_for_timeout(300)
            apart = page.evaluate("""() => {
              const card = document.querySelector(
                '.monitor[data-monitor="workers"]');
              return [...card.querySelectorAll('.wgroup')]
                .map(g => ({
                  head: g.querySelector('.wghead')
                    .textContent,
                  names: [...g.querySelectorAll(
                    '.wlist .wname')].map(
                      s => s.textContent)
                }));
            }""")
            self.assertEqual(apart, [
                {"head": "Active · 1", "names": ["w-active"]},
                {"head": "Read-only · 1",
                 "names": ["w-reader"]}])
            # One class without the other: the read-only
            # group stands alone.
            page.click(
              '.wswitch button[data-classview="readonly"]')
            page.wait_for_timeout(300)
            only = page.evaluate("""() => {
              const card = document.querySelector(
                '.monitor[data-monitor="workers"]');
              return [...card.querySelectorAll(
                '.wlist .wname')].map(s => s.textContent);
            }""")
            self.assertEqual(only, ["w-reader"])
        finally:
            page.close()

    def test_the_seat_account_reads_the_staffing_section(self):
        feed = parity_feed()
        holder = {"events": feed["events"],
                  "served_at": feed["served_at"],
                  "staffing": {"pools": [{
                      "name": "GameRight", "desk": "GameRight",
                      "order": 7, "open": 5, "readonly": 1,
                      "reserved": 1}]}}
        page = self._open_state(holder)
        try:
            # GR #1351's reserved-seat term, on a staged
            # record carrying the staffing section in the
            # form GR #1550's supply leg will serve: the
            # expanded Workers monitor carries the seat
            # account — the pool's working seats, its
            # read-only seats named apart, its reserved
            # seat standing as a seat, and its order.
            page.click(
              '#monitorwidgets .mwidget[data-panel="agents"]')
            page.wait_for_timeout(700)
            page.click('.monitor[data-monitor="workers"]')
            page.wait_for_timeout(300)
            page.click('.monitor[data-monitor="workers"]')
            page.wait_for_timeout(700)
            text = page.evaluate(
                "document.querySelector("
                "'.monitor[data-monitor=\"workers\"] "
                ".seataccount')?.textContent || ''")
            self.assertIn("GameRight", text)
            self.assertIn("5 working", text)
            self.assertIn("1 read-only", text)
            self.assertIn("1 reserved", text)
            self.assertIn("order 7", text)
        finally:
            page.close()

    def test_the_figures_state_the_hours_rates(self):
        holder = {"feed": figures_hour_feed()}
        page = self._open(holder)
        try:
            # The hand-counted hour, stated exactly — the
            # counts themselves, each labelled with the hour.
            self.assertEqual(self._figures(page), {
                "Issues per hour · last hour": "2",
                "PRs per hour · last hour": "1",
                "Landings per hour · last hour": "1",
                "Started per hour · last hour": "3",
                "Finished per hour · last hour": "1",
            })
        finally:
            page.close()

    def test_the_figures_fall_back_to_the_day_together(self):
        holder = {"feed": figures_day_feed()}
        page = self._open(holder)
        try:
            # Nothing moved in the last hour, so the whole
            # row reads the last day — the day's counts
            # divided by its hours, each labelled with the
            # day, never a mix of windows.
            self.assertEqual(self._figures(page), {
                "Issues per hour · last day": "0.5",
                "PRs per hour · last day": "1",
                "Landings per hour · last day": "2",
                "Started per hour · last day": "0.5",
                "Finished per hour · last day": "0",
            })
        finally:
            page.close()

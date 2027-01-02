"""The signaling demo suite (its notes stand in tests/signalingdemonotes_a.py and tests/signalingdemonotes_b.py)."""
from signalingdemokit import *  # noqa: F401,F403
from signalingdemokit import SignalingPageFixture


class SignalingDemoTriggersTests(SignalingPageFixture):
    def test_triggers_stand_last_in_the_dock(self):
        # The triggers view stands last among the dock's
        # widgets, as the panel order states.
        page = self._page()
        widgets = page.split("const WIDGETS = [")[1].split("];")[0]
        self.assertLess(widgets.index('"agents"'), widgets.index('"triggers"'))
        self.assertLess(widgets.index('"board"'), widgets.index('"triggers"'))
        self.assertLess(widgets.index('"triggers"'), widgets.index('"settings"'))

    def test_the_triggers_table_reads_the_rows(self):
        # Every standing trigger with what it watches or
        # delivers (its deliver summary where the record
        # carries one), its last success, its last
        # firing, and its failed fires with their unit.
        page = self._page()
        self.assertIn("<th>Name</th><th>Watches / delivers</th>", page)
        self.assertIn("cfg.deliver.summary", page)
        self.assertIn("t.failed_fires", page)
        self.assertIn('t.failed_fires === 1 ? " fire" : " fires"', page)

    def test_every_notify_stands_readable_in_the_triggers_panel(self):
        # The NOTIFY record stands in the panel: every
        # notice the document carries, its channel in
        # the layer's own words, its payload as fired —
        # the payload rides as fired, never parsed.
        page = self._page()
        self.assertIn("The NOTIFY record — every wake the ", page)
        self.assertIn("CHANNEL_WORDS", page)
        self.assertIn("gameright_domain", page)
        self.assertIn("String(n.payload).slice(0, 140)", page)

    def test_flag_stops_stand_named_in_the_triggers_panel(self):
        # A stopped worker is a flag stop, and its
        # standing stands here: the worker, the stop's
        # age, its species, its act.
        page = self._page()
        self.assertIn("<h3>Flag stops standing open</h3>", page)
        self.assertIn("f.open", page)
        self.assertIn("No flag stop stands open.", page)

    def test_conditions_and_corrections_stand_in_the_panel(self):
        page = self._page()
        self.assertIn("<h3>Standing conditions</h3>", page)
        self.assertIn("s.condition_kinds || []", page)
        self.assertIn("<h3>Corrections</h3>", page)
        self.assertIn("s.correction_kinds || []", page)

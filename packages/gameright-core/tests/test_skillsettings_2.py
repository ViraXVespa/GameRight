from skillsettingskit import *  # noqa: F401,F403
import unittest
from pathlib import Path
from skillsettingskit import VALUED, VALUED_TWO_GROUPS, render


class ValuedRenderTests(unittest.TestCase):
    def test_each_value_serves_its_own_passage(self):
        for value, kept in (
                ("pooled", "2. Pooled step."),
                ("sequential", "2. Sequential step."),
                ("labelled", "2. Labelled step.")):
            rendered = render(VALUED, {"changelog_mode": value})
            self.assertIn(kept, rendered)
            self.assertIn("3. Omega step.", rendered)
            self.assertNotIn("gameright-setting", rendered)
            for other in ("Pooled", "Sequential", "Labelled"):
                if other not in kept:
                    self.assertNotIn(f"{other} step.", rendered)

    def test_an_unrecorded_value_uses_the_default(self):
        rendered = render(VALUED, {})
        self.assertIn("2. Sequential step.", rendered)

    def test_a_group_of_one_stands_only_under_its_value(self):
        pooled = render(VALUED_TWO_GROUPS, {"changelog_mode": "pooled"})
        self.assertIn("Pooled tail.", pooled)
        labelled = render(
            VALUED_TWO_GROUPS, {"changelog_mode": "labelled"})
        self.assertNotIn("Pooled tail.", labelled)
        self.assertNotIn("gameright-setting", labelled)

    def test_the_bundled_changelog_text_renders_per_mode(self):
        store = Path(__file__).resolve().parent.parent / "src" / (
            "gameright") / "core" / "data" / "skills"
        text = (store / "write-changelog-entry.md").read_text(
            encoding="utf-8")
        renders = {
            mode: render(text, {"changelog_mode": mode})
            for mode in ("pooled", "sequential", "labelled")
        }
        for rendered in renders.values():
            self.assertNotIn("gameright-setting", rendered)
        self.assertIn("Name the file for the pool",
                      renders["pooled"])
        self.assertIn("One stray minor", renders["pooled"])
        self.assertNotIn("versionless working name",
                         renders["pooled"])
        self.assertNotIn("the landing step runs",
                         renders["pooled"])
        self.assertIn("versionless working name",
                      renders["sequential"])
        self.assertIn("the landing step runs on its branch",
                      renders["sequential"])
        self.assertNotIn("chain walk", renders["sequential"])
        self.assertIn("provisional", renders["labelled"])
        self.assertIn("chain walk", renders["labelled"])
        self.assertNotIn("Name the file for the pool",
                         renders["labelled"])

    def test_the_bundled_adoption_text_renders_per_scenario(self):
        # Issue #1444: past the scenario decision, the
        # adoption text in force is the decided
        # scenario's form — the shared form names its
        # coordination checks outright, the solo form
        # carries none, and neither carries the other
        # scenario's branch as a conditional.
        store = Path(__file__).resolve().parent.parent / "src" / (
            "gameright") / "core" / "data" / "skills"
        text = (store / "install-and-adopt.md").read_text(
            encoding="utf-8")
        shared = render(text, {"scenario": "shared"})
        solo = render(text, {"scenario": "solo"})
        for rendered in (shared, solo):
            self.assertNotIn("gameright-setting", rendered)
            self.assertNotIn("on a shared tree", rendered)
        self.assertIn("wires the three coordination checks",
                      shared)
        self.assertIn("status claims-check", shared)
        self.assertIn("6. The boundaries", shared)
        self.assertNotIn("claims-check", solo)
        self.assertIn("5. Prove the adoption took", solo)
        self.assertIn("6. The boundaries", solo)

    def test_the_bundled_report_text_renders_per_status_settings(self):
        # Issue #1445: the report text served for a
        # tree carries only its configuration's route —
        # the declared mode's packet-file form, and the
        # wired route's text where a checkpoint stands
        # declared, the packet route's where none does.
        store = Path(__file__).resolve().parent.parent / "src" / (
            "gameright") / "core" / "data" / "skills"
        text = (store / "render-status-report.md").read_text(
            encoding="utf-8")

        def bundled(mode, route):
            return render(
                text, {"status_mode": mode, "status_route": route})

        packet = bundled("rolling", "packet")
        self.assertIn("`status-packet.json` in the watching tree",
                      packet)
        self.assertIn("gameright status packet --requester",
                      packet)
        self.assertNotIn("gameright status report", packet)
        self.assertIn("5. The tool section rides the report",
                      packet)
        archived = bundled("archive", "packet")
        self.assertIn("the stamped file under `status-packets/`",
                      archived)
        self.assertNotIn("status-packet.json", archived)
        wired = bundled("rolling", "wired")
        self.assertIn("gameright status report --requester",
                      wired)
        self.assertIn("2. Run the wired route", wired)
        self.assertNotIn("gameright status packet", wired)
        self.assertNotIn("Run it once", wired)
        self.assertNotIn("The tool section rides the report",
                         wired)
        for rendered in (packet, archived, wired):
            self.assertNotIn("gameright-setting", rendered)

    def test_the_bundled_flow_texts_render_per_toggle(self):
        store = Path(__file__).resolve().parent.parent / "src" / (
            "gameright") / "core" / "data" / "skills"

        def bundled(name, values):
            text = (store / name).read_text(encoding="utf-8")
            return render(text, values)

        understand_on = bundled(
            "flow-understand.md", {"flow_gather": "on"})
        understand_off = bundled(
            "flow-understand.md", {"flow_gather": "off"})
        self.assertNotIn("gameright-setting", understand_on)
        self.assertNotIn("close the seed", understand_on)
        # The web-search setting stands at its default
        # (off) in these values, so the seed-closing step
        # renumbers to 4; with the search step standing
        # it reads 5, as the stored numbering carries it.
        self.assertIn("4. There is no packet: close the seed",
                      understand_off)
        understand_off_searching = bundled(
            "flow-understand.md",
            {"flow_gather": "off", "understand_web_search": True})
        self.assertIn("5. There is no packet: close the seed",
                      understand_off_searching)
        self.assertNotIn("With gather off", understand_off)
        terse_on = bundled(
            "flow-understand-terse.md", {"flow_gather": "on"})
        terse_off = bundled(
            "flow-understand-terse.md", {"flow_gather": "off"})
        self.assertNotIn("No packet", terse_on)
        self.assertIn("No packet: close the seed", terse_off)
        self.assertNotIn("(gather off)", terse_off)
        for rendered in (terse_on, terse_off):
            self.assertIn("Ask only what is missing", rendered)
            self.assertNotIn("\n\n\n", rendered)
        implement_on = bundled(
            "flow-implement.md", {"flow_understand": "on"})
        implement_off = bundled(
            "flow-implement.md", {"flow_understand": "off"})
        self.assertIn(
            "1. Implement the named outcome the approach states.",
            implement_on)
        self.assertIn("the approach's declared scope", implement_on)
        self.assertNotIn("the whole brief", implement_on)
        self.assertIn("There is no approach: the task and the "
                      "packet are the whole brief", implement_off)
        self.assertIn("the brief's declared scope", implement_off)
        self.assertNotIn("the approach's declared scope",
                         implement_off)
        self.assertNotIn("gameright-setting", implement_off)

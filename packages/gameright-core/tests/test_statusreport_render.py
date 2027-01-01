from statusreportkit import *  # noqa: F401,F403
import io
import unittest
from pathlib import Path
from types import SimpleNamespace
from gameright.core import definitions, found, mcp, statuspacket, statusreport, statustool
from gameright.core.registry import Context, Registry
from gameright.core.contract import Reporter
from statusreportkit import CONFIG, GOLDEN, T0, _counts, _section, clean_gh, make_tree, patched, report_tree, run_report, seed_state


class RenderTests(unittest.TestCase):
    def seeded_report_tree(self, **kwargs):
        tmp, root = report_tree(**kwargs)
        self.addCleanup(tmp.cleanup)
        seed_state(
            root,
            {"hub": {"acme/widgets": T0}},
            roadmaps={
                "hub": {
                    "acme/widgets": {"done": 0, "total": 2, "percent": 40}
                }
            },
        )
        return root

    def test_golden_render(self):
        root = self.seeded_report_tree()
        found, text = run_report(root, clean_gh())
        self.assertEqual(found.status, "PASS")
        self.assertEqual(text, GOLDEN)
        self.assertEqual(found.fields["active"], 2)
        self.assertTrue(found.fields["packet"].endswith("status-packet.json"))
        # The fixture's block names gadgets, which the pool
        # does not watch, and widgets stands with no open PR
        # and no live claim: the cross-check (issue #493)
        # prints both in the golden's Active Work area, and
        # the run's fields carry the state.
        self.assertEqual(found.fields["active_check"], "mismatch")
        self.assertEqual(found.fields["active_problems"], 2)
        # The claims ledger (issue #508) prints in the same
        # area and carries its state in the same fields shape:
        # this fixture's boards carry no claims at all.
        self.assertEqual(found.fields["claims_check"], "clean")
        self.assertEqual(found.fields["claims_collisions"], 0)
        self.assertEqual(found.fields["claims_lapsed"], 0)
        # The gauges (issue #511) print in the same area and
        # carry their state in the same fields shape: this
        # fixture's checkout carries no badge (unmeasured)
        # and is no git checkout (named unversioned).
        self.assertEqual(found.fields["gauges_check"], "flagged")
        self.assertEqual(found.fields["gauges_diverged"], 0)
        self.assertEqual(found.fields["gauges_unmeasured"], 1)

    def test_no_bullets_file_renders_no_notable_work(self):
        root = self.seeded_report_tree(bullets=None)
        found, text = run_report(root, clean_gh())
        self.assertEqual(found.status, "PASS")
        self.assertNotIn("~Notable Work~", text)

    def test_handler_dispatch(self):
        # The handler runs at the real instant (no pinned now),
        # so its config declares a deadline safely in the future;
        # the pinned-shape assertions live in test_golden_render.
        # The deadline derives from the run's own instant — a
        # calendar date in this seat is a bomb with a known
        # fuse: the 2027-01-01 date stood "safely in the
        # future" until the night it arrived, and the test
        # went red on main with no change near it
        # (GR #3016's course, 2027-01-01).
        from datetime import datetime, timedelta, timezone
        deadline = (
            datetime.now(timezone.utc) + timedelta(days=30)
        ).strftime("%Y-%m-%dT%H:%M:%SZ")
        config = CONFIG.replace(
            "2026-01-20T00:00:00Z", deadline
        )
        root = self.seeded_report_tree(config=config)
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "report")
        args = SimpleNamespace(
            root=str(root), requester="hub", repo=None, mode="", read=""
        )
        stream = io.StringIO()
        out = Reporter(stream)
        ctx = Context(command, args, out, registry)
        gh_patch, path_patch, pypi_patch = patched(clean_gh())
        with gh_patch, path_patch, pypi_patch:
            status, fields = statusreport.report(ctx)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["active"], 2)
        self.assertTrue(
            out.buffered[0].startswith("Time Remaining Until Deadline: ")
        )
        self.assertIn("Roadmap Progress - 10%", out.buffered)
        self.assertIn(
            "1 - widgets - Wiring the status report", out.buffered
        )

    def test_mcp_classification_is_a_write(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "report")
        self.assertTrue(mcp.command_writes(command, {}))


class DocsWiringExampleTests(unittest.TestCase):
    def test_docs_report_wiring_block_parses(self):
        docs = (
            Path(__file__).resolve().parents[3] / "docs" / "status" / "report.md"
        ).read_text(encoding="utf-8")
        blocks = [
            part.split("```", 1)[0]
            for part in docs.split("```yaml")[1:]
        ]
        wiring = [b for b in blocks if "deadlines:" in b]
        self.assertEqual(len(wiring), 1)
        tmp, root = make_tree({"design/status.yaml": wiring[0]})
        self.addCleanup(tmp.cleanup)
        config, problems = statuspacket.load_config(root)
        self.assertEqual(problems, [])
        hub = config.requesters["hub"]
        self.assertEqual(
            hub.deadlines, {"game release": "2027-01-01 00:00 America/Chicago"}
        )
        self.assertTrue(hub.checkpoint.endswith("driver-checkpoint.md"))
        self.assertTrue(hub.bullets.endswith("status-bullets.md"))


class ByDoorRenderTests(unittest.TestCase):
    """The By Door section (issue #1331): the packet's door
    axis rendered in the template's fields — one line per
    door in the packet's order, then the unaddressed line;
    a section carrying no axis prints its Unaddressed line
    alone, from its own totals."""

    def render(self, sections):
        packet = {
            "clocks": {
                "deadline": {"state": "live", "remaining": "01:00:00"},
                "since_last_report": {
                    "state": "measured", "elapsed": "02:00:00",
                },
            },
            "repos": sections,
        }
        prior = {
            section["repo"]: {"percent": 40} for section in sections
        }
        lines, problem = statusreport._render(
            packet, [("widgets", "Wiring the status report")], {}, prior
        )
        self.assertEqual(problem, "")
        return lines

    def test_axis_renders_in_packet_order_then_unaddressed(self):
        axis = {
            "counts": {
                "status": _counts(new=1, open_=5, merged=2),
                "prove": _counts(closed=2, open_=1, open_prs=1),
            },
            "unaddressed": _counts(new=3, closed=0, open_=3,
                                   merged=1, open_prs=0),
        }
        lines = self.render([_section("acme/widgets", doors=axis)])
        start = lines.index("By Door:")
        self.assertEqual(
            lines[start:start + 5],
            [
                "By Door:",
                "-- widgets --",
                "status - Open 5 - New 1 - Closed 0 "
                "- PRs Merged 2 - PRs Open 0",
                "prove - Open 1 - New 0 - Closed 2 "
                "- PRs Merged 0 - PRs Open 1",
                "Unaddressed - Open 3 - New 3 - Closed 0 "
                "- PRs Merged 1 - PRs Open 0",
            ],
        )

    def test_no_axis_prints_unaddressed_alone_from_the_totals(self):
        lines = self.render([_section("acme/widgets")])
        start = lines.index("By Door:")
        self.assertEqual(
            lines[start:start + 3],
            [
                "By Door:",
                "-- widgets --",
                "Unaddressed - Open 9 - New 4 - Closed 2 "
                "- PRs Merged 3 - PRs Open 1",
            ],
        )

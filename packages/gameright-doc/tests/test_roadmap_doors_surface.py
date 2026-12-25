from doorkit import *  # noqa: F401,F403
import unittest
from gameright.core.doclayout import tree_path
from unittest import mock
from gameright.core import found as found_mod
from gameright.doc.roadmap import board_read as board_read_mod
from roadmapkit import TreeCase, gh_issue
from labelskit import M1
from rowskit import CODEMAP, RowsGh, view
from doorkit import DOORS_SOURCE, MISS_SOURCE, ROUTES, ROUTES_DOORLESS, doors_gh


class DoorSurfaceTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", DOORS_SOURCE)
        self.write("design/code-map.md", CODEMAP)
        self.write("design/routes.yaml", ROUTES)
        self.write(
            "design/alpha-guide.md",
            "# Alpha guide\n\n## Details\n\nText.\n",
        )

    def run_action(self, action, gh, **opts):
        opts.setdefault("repo", "Owner/Repo")
        with mock.patch.object(found_mod, "_gh", gh), mock.patch.object(
            board_read_mod, "_gh_on_path", lambda: True
        ):
            return self.roadmap(action, **opts)

    def test_triage_by_door_groups_derived_and_joined(self):
        found = self.run_action("list", doors_gh(), triage="door")
        self.assertEqual(found.status, "PASS")
        text = "\n".join(found.lines)
        self.assertIn("door: scenes (2)", text)
        self.assertIn("door: alpha-guide (1)", text)
        self.assertIn("door: beta-guide (2)", text)
        self.assertIn(
            "door-measured — Door measured (done) — #61"
            " — row: (none) — measured door",
            text,
        )
        self.assertIn(
            "door-predicted — Door predicted (planned) — #62"
            " — row: (none) — predicted door",
            text,
        )
        self.assertIn(
            "row-piece — Row piece (planned) — #64"
            " — row: alpha (predicted) — via the row join",
            text,
        )
        self.assertIn("— area: none — programme", text)

    def test_triage_by_row_names_join_doors_on_headers(self):
        found = self.run_action("list", doors_gh(), triage="row")
        text = "\n".join(found.lines)
        self.assertIn(
            "row: alpha (2) — door: alpha-guide (join)", text
        )
        self.assertIn("row: beta (1) — door: beta-guide (join)", text)

    def test_triage_by_state_carries_door_suffixes(self):
        found = self.run_action("list", doors_gh(), triage="state")
        text = "\n".join(found.lines)
        self.assertIn("— door: scenes (predicted)", text)
        self.assertIn("— door: alpha-guide (join)", text)
        self.assertIn("— door: beta-guide (measured)", text)

    def test_show_names_door_join_and_exception(self):
        shown = self.run_action("show", doors_gh(), id="door-predicted")
        self.assertIn(
            "door: scenes (predicted)", "\n".join(shown.lines)
        )
        shown = self.run_action("show", doors_gh(), id="row-piece")
        self.assertIn(
            "door: alpha-guide (via the row join in "
            "design/routes.yaml)",
            "\n".join(shown.lines),
        )
        shown = self.run_action("show", doors_gh(), id="programme-piece")
        self.assertIn(
            "area: none — programme", "\n".join(shown.lines)
        )

    def test_no_routes_degrades_the_door_axis_by_name(self):
        tree_path(self.root, "design/routes.yaml").unlink()
        found = self.run_action("list", doors_gh(), triage="door")
        text = "\n".join(found.lines)
        self.assertIn("door: (none) (6)", text)
        self.assertIn(
            "door axis UNMEASURED: no design/routes.yaml in this "
            "tree — doors not derived",
            text,
        )

    def test_check_fails_an_incomplete_declared_join(self):
        found = self.run_action("check", doors_gh())
        self.assertEqual(found.status, "FAIL")
        text = "\n".join(found.lines)
        self.assertIn("row gamma-delta has no join decision", text)

    def test_check_passes_a_complete_declared_join(self):
        self.write("design/routes.yaml", ROUTES_DOORLESS)
        found = self.run_action("check", doors_gh())
        self.assertEqual(found.status, "PASS")
        self.assertNotIn("join decision", "\n".join(found.lines))


class BatchTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", DOORS_SOURCE)
        self.write("design/code-map.md", CODEMAP)
        self.write("design/routes.yaml", ROUTES)
        self.write(
            "design/alpha-guide.md",
            "# Alpha guide\n\n## Details\n\nText.\n",
        )

    def run_action(self, action, gh, **opts):
        opts.setdefault("repo", "Owner/Repo")
        with mock.patch.object(found_mod, "_gh", gh), mock.patch.object(
            board_read_mod, "_gh_on_path", lambda: True
        ):
            return self.roadmap(action, **opts)

    def test_batch_packet_for_a_governed_row(self):
        found = self.run_action("batch", doors_gh(), row="alpha")
        self.assertEqual(found.status, "PASS")
        text = "\n".join(found.lines)
        self.assertIn("# door-batch packet: row alpha", text)
        self.assertIn(
            "door: alpha-guide — documentation/design/alpha-guide.md "
            "(join declared in design/routes.yaml)",
            text,
        )
        self.assertIn(
            "read_when: working on the alpha system's design", text
        )
        self.assertIn("# Alpha guide", text)
        self.assertIn("queue — planned (1):", text)
        self.assertIn("row-piece — Row piece (planned) — #64", text)
        self.assertIn("done: 1 item(s) already done", text)

    def test_batch_refuses_an_undecided_row(self):
        found = self.run_action("batch", doors_gh(), row="gamma-delta")
        self.assertEqual(found.status, "FAIL")
        text = "\n".join(found.lines)
        self.assertIn("row gamma-delta has no join decision", text)
        self.assertIn("a batch is never silently doorless", text)

    def test_batch_on_a_declared_doorless_row(self):
        self.write("design/routes.yaml", ROUTES_DOORLESS)
        found = self.run_action("batch", doors_gh(), row="gamma-delta")
        self.assertEqual(found.status, "PASS")
        text = "\n".join(found.lines)
        self.assertIn("declared doorless in design/routes.yaml", text)
        self.assertIn("queue: no open items derive this row", text)

    def test_batch_refusals(self):
        found = self.run_action("batch", doors_gh())
        self.assertEqual(found.status, "FAIL")
        self.assertIn("needs --row", "\n".join(found.lines))
        found = self.run_action("batch", doors_gh(), row="nowhere")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("no row 'nowhere'", "\n".join(found.lines))
        tree_path(self.root, "design/routes.yaml").unlink()
        found = self.run_action("batch", doors_gh(), row="alpha")
        self.assertEqual(found.status, "FAIL")
        self.assertIn(
            "reads its door card from design/routes.yaml",
            "\n".join(found.lines),
        )


class DoorDriftReadTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", MISS_SOURCE)
        self.write("design/code-map.md", CODEMAP)
        self.write("design/routes.yaml", ROUTES)

    def test_undeclared_predicted_door_is_a_miss(self):
        board = [gh_issue(67, "OPEN", [M1], "Door miss")]
        views = {67: view(body="Row: none — door:backstage")}
        gh = RowsGh(labelled={M1: board}, views=views, prs=[], sweep=[])
        found = self.run_issues(gh)
        self.assertEqual(found.status, "FAIL")
        text = "\n".join(found.lines)
        self.assertIn(
            "issue #67's derivation record names door backstage, "
            "which design/routes.yaml does not declare",
            text,
        )


if __name__ == "__main__":
    unittest.main()

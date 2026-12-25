"""Roadmap door-axis tests (#469): the door side of the
adopted door/row triage — door derivation for doc-shaped
items (measured from a closing PR's design-doc files,
predicted from the record's `Row: none — door:<name>`
exception line), the declared row→door join in
design/routes.yaml (a door's `systems:` list, the
`doorless_systems:` decisions, checked like the code-map),
and the `batch` door-batch packet.

The fixtures stand in the settled shapes: routes data as
core's routes reader parses it, the record grammar of
test_roadmap_rows.py, and DD's live exception population —
`Row: none — door:story-scenes` — in miniature.
"""
import sys
import unittest
from gameright.core.doclayout import tree_path
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core import found as found_mod
from gameright.doc import codemap, roadmap as roadmap_mod
from gameright.doc.roadmap import board_read as board_read_mod
from gameright.doc import roadmap_doors

from test_roadmap import TreeCase, gh_issue
from test_roadmap_labels import M1
from test_roadmap_rows import CODEMAP, RowsGh, view


ROUTES = """\
version: 1

doors:
  alpha-guide:
    file: design/alpha-guide.md
    read_when: "working on the alpha system's design"
    systems: [Alpha]
  beta-guide:
    file: design/beta-guide.md
    read_when: "working on the beta system's design"
    systems: [Beta]
  scenes:
    file: design/scenes.md
    read_when: "authored scenes for the moment"
"""

ROUTES_DOORLESS = ROUTES + """
doorless_systems: [Gamma & delta]
"""

DOORS_SOURCE = """\
milestones:
  M1: Core

items:
  - id: door-measured
    title: Door measured
    milestone: M1
    issue: 61
    status: done
  - id: door-predicted
    title: Door predicted
    milestone: M1
    issue: 62
    status: planned
  - id: programme-piece
    title: Programme piece
    milestone: M1
    issue: 63
    status: planned
  - id: row-piece
    title: Row piece
    milestone: M1
    issue: 64
    status: planned
  - id: door-and-row
    title: Door and row
    milestone: M1
    issue: 65
    status: done
  - id: row-beta-piece
    title: Row beta piece
    milestone: M1
    issue: 66
    status: planned
"""


def doors_gh():
    board = [
        gh_issue(61, "CLOSED", [M1], "Door measured"),
        gh_issue(62, "OPEN", [M1], "Door predicted"),
        gh_issue(63, "OPEN", [M1], "Programme"),
        gh_issue(64, "OPEN", [M1], "Row piece"),
        gh_issue(65, "CLOSED", [M1], "Door and row"),
        gh_issue(66, "OPEN", [M1], "Row beta"),
    ]
    views = {
        61: view(state="CLOSED"),
        62: view(body="Row: none — door:scenes"),
        63: view(body="Row: none — programme"),
        64: view(body="Row (predicted): alpha"),
        65: view(state="CLOSED"),
        66: view(body="Row (predicted): beta"),
    }
    prs = [
        {
            "number": 601,
            "files": [{"path": "documentation/design/scenes.md"}],
            "closingIssuesReferences": [{"number": 61}],
        },
        {
            "number": 602,
            "files": [
                {"path": "src/alpha/a.py"},
                {"path": "src/alpha/b.py"},
                {"path": "documentation/design/beta-guide.md"},
            ],
            "closingIssuesReferences": [{"number": 65}],
        },
    ]
    return RowsGh(labelled={M1: board}, views=views, prs=prs, sweep=[])


class ParseTests(unittest.TestCase):
    def test_parse_doors_reads_the_join_declaration(self):
        data = {
            "doors": {
                "alpha-guide": {
                    "file": "design/alpha-guide.md",
                    "read_when": "alpha design",
                    "systems": ["Alpha", "Beta"],
                },
                "scenes": {"file": "design/scenes.md"},
            }
        }
        doors, problems = roadmap_doors.parse_doors(data)
        self.assertEqual(problems, [])
        self.assertEqual([d.name for d in doors], ["alpha-guide", "scenes"])
        self.assertEqual(doors[0].systems, ("Alpha", "Beta"))
        self.assertEqual(doors[0].file, "design/alpha-guide.md")
        self.assertEqual(doors[1].systems, ())

    def test_malformed_systems_is_a_problem_not_a_guess(self):
        data = {"doors": {"x": {"file": "d.md", "systems": {"a": 1}}}}
        doors, problems = roadmap_doors.parse_doors(data)
        self.assertEqual(doors[0].systems, ())
        self.assertEqual(len(problems), 1)
        self.assertIn("not a list of system names", problems[0])

    def test_parse_doorless(self):
        names, problems = roadmap_doors.parse_doorless(
            {"doorless_systems": ["Gamma & delta"]}
        )
        self.assertEqual(names, ("Gamma & delta",))
        self.assertEqual(problems, [])
        names, problems = roadmap_doors.parse_doorless({})
        self.assertEqual(names, ())
        self.assertEqual(problems, [])


class DoorMathTests(unittest.TestCase):
    def test_predicted_door_reads_only_the_door_class(self):
        self.assertEqual(
            roadmap_doors.predicted_door("door:story-scenes"),
            "story-scenes",
        )
        self.assertIsNone(roadmap_doors.predicted_door("programme"))
        self.assertIsNone(roadmap_doors.predicted_door("door:"))

    def test_measured_door_primary_and_satellites(self):
        doors, _ = roadmap_doors.parse_doors({
            "doors": {
                "beta-guide": {"file": "design/beta-guide.md"},
                "alpha-guide": {"file": "design/alpha-guide.md"},
                "scenes": {"file": "design/scenes.md"},
            }
        })
        name, sats = roadmap_doors.measured_door(
            ["design/scenes.md", "design/alpha-guide.md", "src/x.py"],
            doors,
        )
        self.assertEqual(name, "alpha-guide")
        self.assertEqual(sats, ("scenes",))
        self.assertEqual(
            roadmap_doors.measured_door(["src/x.py"], doors),
            (None, ()),
        )

    def test_item_door_election_and_exception(self):
        issues = [
            roadmap_doors.IssueDoor(num=1, predicted="scenes"),
            roadmap_doors.IssueDoor(num=2, measured_door="scenes"),
            roadmap_doors.IssueDoor(num=3, exception="programme"),
        ]
        item = roadmap_doors.item_door(issues)
        self.assertEqual(item.name, "scenes")
        self.assertEqual(item.kinds, ("measured", "predicted"))
        only_exception = roadmap_doors.item_door([issues[2]])
        self.assertIsNone(only_exception.name)
        self.assertEqual(only_exception.exception, "programme")


class JoinTests(unittest.TestCase):
    def rows(self):
        return codemap.parse_rows(CODEMAP)

    def test_undeclared_join_has_no_undecided_rows(self):
        doors, _ = roadmap_doors.parse_doors(
            {"doors": {"scenes": {"file": "design/scenes.md"}}}
        )
        join = roadmap_doors.build_join(doors, (), self.rows())
        self.assertFalse(join.declared)
        self.assertEqual(join.undecided, ())
        self.assertEqual(join.problems, [])

    def test_declared_join_names_undecided_rows(self):
        doors, problems = roadmap_doors.parse_doors({
            "doors": {
                "alpha-guide": {"file": "a.md", "systems": ["Alpha"]},
                "beta-guide": {"file": "b.md", "systems": ["Beta"]},
            }
        })
        join = roadmap_doors.build_join(doors, (), self.rows(), problems)
        self.assertTrue(join.declared)
        self.assertEqual(join.doors_for("alpha"), ("alpha-guide",))
        self.assertEqual(join.undecided, ("gamma-delta",))
        lines = roadmap_doors.join_problem_lines(join)
        self.assertEqual(len(lines), 1)
        self.assertIn("row gamma-delta has no join decision", lines[0])

    def test_doorless_decision_completes_the_join(self):
        doors, _ = roadmap_doors.parse_doors({
            "doors": {
                "alpha-guide": {"file": "a.md", "systems": ["Alpha"]},
                "beta-guide": {"file": "b.md", "systems": ["Beta"]},
            }
        })
        join = roadmap_doors.build_join(
            doors, ("Gamma & delta",), self.rows()
        )
        self.assertEqual(join.undecided, ())
        self.assertIn("gamma-delta", join.doorless)
        self.assertEqual(roadmap_doors.join_problem_lines(join), [])

    def test_undeclared_system_and_contradiction_are_problems(self):
        doors, _ = roadmap_doors.parse_doors({
            "doors": {
                "alpha-guide": {
                    "file": "a.md", "systems": ["Alpha", "Nowhere"],
                },
            }
        })
        join = roadmap_doors.build_join(
            doors, ("Alpha",), self.rows()
        )
        text = "\n".join(join.problems)
        self.assertIn("names 'Nowhere'", text)
        self.assertIn("the two decisions contradict", text)


class ExternalJoinTests(unittest.TestCase):
    """The coupled-system form (issue #1376): a door may
    govern a system whose code-map row stands in another
    tree's map, when `external_systems:` declares the
    system and the tree that carries its row."""

    def rows(self):
        return codemap.parse_rows(CODEMAP)

    def doors(self, systems):
        doors, problems = roadmap_doors.parse_doors({
            "doors": {
                "alpha-guide": {"file": "a.md", "systems": systems},
            }
        })
        self.assertEqual(problems, [])
        return doors

    def test_declared_external_system_joins_without_a_problem(self):
        external, problems = roadmap_doors.parse_external(
            {"external_systems": {"Coupled prove": "GameRight"}}
        )
        self.assertEqual(problems, [])
        join = roadmap_doors.build_join(
            self.doors(["Alpha", "Coupled prove"]),
            (), self.rows(), external=external,
        )
        self.assertEqual(join.problems, [])
        self.assertEqual(
            join.external_doors_for("coupled-prove"), ("alpha-guide",)
        )
        self.assertEqual(
            join.external_trees["coupled-prove"], "GameRight"
        )
        self.assertEqual(join.doors_for("alpha"), ("alpha-guide",))

    def test_external_list_form_declares_the_same(self):
        external, problems = roadmap_doors.parse_external({
            "external_systems": [
                {"system": "Coupled prove", "tree": "GameRight"},
            ]
        })
        self.assertEqual(problems, [])
        join = roadmap_doors.build_join(
            self.doors(["Coupled prove"]), (), self.rows(),
            external=external,
        )
        self.assertEqual(join.problems, [])
        self.assertEqual(
            join.external_doors_for("coupled-prove"), ("alpha-guide",)
        )

    def test_undeclared_coupled_system_is_still_refused(self):
        join = roadmap_doors.build_join(
            self.doors(["Coupled prove"]), (), self.rows()
        )
        text = "\n".join(join.problems)
        self.assertIn("names 'Coupled prove'", text)
        self.assertIn("external_systems:", text)
        self.assertEqual(join.external, {})

    def test_external_and_local_declarations_contradict(self):
        external, problems = roadmap_doors.parse_external(
            {"external_systems": {"Alpha": "Elsewhere"}}
        )
        self.assertEqual(problems, [])
        join = roadmap_doors.build_join(
            self.doors(["Alpha"]), (), self.rows(), external=external
        )
        text = "\n".join(join.problems)
        self.assertIn("the two declarations contradict", text)

    def test_doorless_naming_an_external_system_is_a_problem(self):
        external, _ = roadmap_doors.parse_external(
            {"external_systems": {"Coupled prove": "GameRight"}}
        )
        join = roadmap_doors.build_join(
            self.doors(["Alpha"]), ("Coupled prove",), self.rows(),
            external=external,
        )
        text = "\n".join(join.problems)
        self.assertIn("needs no doorless decision here", text)

    def test_malformed_external_declarations_are_problems(self):
        _, problems = roadmap_doors.parse_external(
            {"external_systems": {"Coupled prove": ""}}
        )
        self.assertIn("with no tree", "\n".join(problems))
        _, problems = roadmap_doors.parse_external({
            "external_systems": [
                {"system": "Coupled prove", "tree": "GameRight"},
                {"system": "coupled-prove", "tree": "Other"},
            ]
        })
        self.assertIn("declares 'coupled-prove' twice", "\n".join(problems))
        _, problems = roadmap_doors.parse_external(
            {"external_systems": "GameRight"}
        )
        self.assertIn("nor a list of", "\n".join(problems))
        external, problems = roadmap_doors.parse_external({})
        self.assertEqual((external, problems), ((), []))


ROUTES_EXTERNAL = """\
version: 1

doors:
  alpha-guide:
    file: design/alpha-guide.md
    read_when: "working on the alpha system's design"
    systems: [Alpha, Coupled prove]
  beta-guide:
    file: design/beta-guide.md
    read_when: "working on the beta system's design"
    systems: [Beta]

doorless_systems: [Gamma & delta]

external_systems:
  Coupled prove: OtherTree
"""


class ExternalSurfaceTests(TreeCase):
    """The coupled-system form on a real tree (issue #1376):
    `doc roadmap check` honours the routes file's
    `external_systems:` declaration, and refuses the same
    join without it."""

    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", DOORS_SOURCE)
        self.write("design/code-map.md", CODEMAP)
        self.write(
            "design/alpha-guide.md",
            "# Alpha guide\n\n## Details\n\nText.\n",
        )

    def run_check(self, gh):
        with mock.patch.object(found_mod, "_gh", gh), mock.patch.object(
            board_read_mod, "_gh_on_path", lambda: True
        ):
            return self.roadmap("check", repo="Owner/Repo")

    def test_check_honours_the_external_declaration(self):
        self.write("design/routes.yaml", ROUTES_EXTERNAL)
        found = self.run_check(doors_gh())
        self.assertEqual(found.status, "PASS", "\n".join(found.lines))

    def test_check_refuses_the_join_without_the_declaration(self):
        self.write(
            "design/routes.yaml",
            ROUTES_EXTERNAL.replace(
                "\nexternal_systems:\n  Coupled prove: OtherTree\n", ""
            ),
        )
        found = self.run_check(doors_gh())
        text = "\n".join(found.lines)
        self.assertEqual(found.status, "FAIL")
        self.assertIn("names 'Coupled prove'", text)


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


MISS_SOURCE = """\
milestones:
  M1: Core

items:
  - id: door-miss-piece
    title: Door miss piece
    milestone: M1
    issue: 67
    status: planned
"""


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

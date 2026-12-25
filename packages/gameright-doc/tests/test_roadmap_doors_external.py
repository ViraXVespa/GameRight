from doorkit import *  # noqa: F401,F403
import unittest
from unittest import mock
from gameright.core import found as found_mod
from gameright.doc import codemap, roadmap as roadmap_mod
from gameright.doc.roadmap import board_read as board_read_mod
from gameright.doc import roadmap_doors
from roadmapkit import TreeCase, gh_issue
from rowskit import CODEMAP, RowsGh, view
from doorkit import DOORS_SOURCE, ROUTES_EXTERNAL, doors_gh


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

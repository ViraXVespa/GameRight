from doorkit import *  # noqa: F401,F403
import unittest
from gameright.doc import codemap, roadmap as roadmap_mod
from gameright.doc import roadmap_doors
from rowskit import CODEMAP, RowsGh, view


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

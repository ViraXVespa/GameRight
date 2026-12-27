"""Verdict doors (issue #1008): the umbrella's verdict lines
carry the owning door the tree's routes state — the
row→door join (a door's `systems:` list) over a check's
implementing system and a case's covers — stamped at emission
so a report routes a verdict from the verdict's own fields.

The join is the tree's stated form, never a guess: the
fixtures here declare their own doors, and the degradation
tests pin the unstamped shape where no join governs.
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.prove.cases import prove_cases
from gameright.prove.doorjoin import case_doors, check_doors, routes_join
from gameright.prove.prove import prove_diff
from test_caserunner import git, write


ROUTES = """version: 1
doors:
  prove:
    file: docs/prove.md
    read_when: the prove checks or the diff-driven umbrella
    systems: [gameright-prove]
    jobs: {}
  godot:
    file: docs/godot.md
    read_when: the Godot toolset or the godot-qa kit
    systems: [gameright-godot]
    jobs: {}
  godot-ship:
    file: docs/godot-ship.md
    read_when: the ship group, web export, or post-export stamping
    systems: [gameright-godot]
    jobs: {}
  fight:
    file: docs/fight.md
    read_when: the fighting
    systems: [combat]
    jobs: {}
  quiet:
    file: docs/quiet.md
    read_when: a door governing nothing
    jobs: {}
doorless_systems: [boot]
"""

CODE_MAP = """# Code map

| System | Live files |
| --- | --- |
| combat — the fighting | `src/combat/` |
| boot — the startup | `src/boot/` |
"""


def routes_tree(routes_text: str | None = ROUTES) -> Path:
    root = Path(tempfile.mkdtemp())
    if routes_text is not None:
        write(root, "design/routes.yaml", routes_text)
    return root


class JoinReadTests(unittest.TestCase):
    def test_join_names_each_door_for_the_systems_it_governs(self):
        join = routes_join(routes_tree())
        self.assertEqual(join["gameright-prove"], ("prove",))
        # Two doors legitimately share one row: both are named,
        # in declaration order — the join as declared, not a pick.
        self.assertEqual(join["gameright-godot"], ("godot", "godot-ship"))
        self.assertEqual(join["combat"], ("fight",))
        # A door governing nothing joins nothing; a doorless
        # system is not in the join at all.
        self.assertNotIn("boot", join)
        self.assertEqual(len(join), 3)

    def test_no_routes_file_reads_no_join(self):
        self.assertEqual(routes_join(routes_tree(None)), {})

    def test_unreadable_routes_reads_no_join(self):
        root = routes_tree("doors: [not, a, mapping\n")
        self.assertEqual(routes_join(root), {})


class CheckDoorTests(unittest.TestCase):
    def test_every_check_joins_to_its_systems_doors(self):
        doors = check_doors(routes_join(routes_tree()))
        self.assertEqual(doors["file-cap"], ("prove",))
        self.assertEqual(doors["conditional-deps"], ("prove",))
        self.assertEqual(doors["mcp-parity"], ("prove",))
        self.assertEqual(doors["word-ban"], ("prove",))
        self.assertEqual(doors["load-graph"], ("prove",))
        self.assertEqual(doors["selftests"], ("prove",))
        self.assertEqual(doors["script-cap"], ("godot", "godot-ship"))
        self.assertEqual(doors["gd-load"], ("godot", "godot-ship"))
        self.assertEqual(len(doors), 15)

    def test_an_ungoverned_system_stamps_nothing(self):
        doors = check_doors({})
        self.assertEqual(doors, {})


class CaseDoorTests(unittest.TestCase):
    DECL = """cases:
  guard:
    covers: [combat]
    when: ["src/combat/*"]
    run: '{PY} tools/pass_result.py'
    judge: result
  boot-guard:
    covers: [boot]
    when: ["src/combat/*"]
    run: '{PY} tools/pass_result.py'
    judge: result
  both:
    covers: [boot, combat]
    when: ["src/combat/*"]
    run: '{PY} tools/pass_result.py'
    judge: result
"""

    def _cases(self, root: Path):
        write(root, "design/code-map.md", CODE_MAP)
        write(root, "design/prove_cases.yaml", self.DECL)
        cases, problem = prove_cases(root)
        assert problem == "", problem
        assert cases is not None
        return {case.id: case for case in cases}

    def test_a_case_carries_its_areas_doors(self):
        root = routes_tree()
        cases = self._cases(root)
        join = routes_join(root)
        self.assertEqual(case_doors(cases["guard"], join), ("fight",))
        # boot stands doorless in the fixture's routes: its
        # case carries no door, and naming it beside a governed
        # area adds nothing.
        self.assertEqual(case_doors(cases["boot-guard"], join), ())
        self.assertEqual(case_doors(cases["both"], join), ("fight",))


def mixed_tree(routes_text: str | None = ROUTES) -> Path:
    """A git tree whose change set selects a generic check, a
    Godot-side check, and a declared case — the mixed report
    the issue's test names."""
    root = Path(tempfile.mkdtemp())
    write(root, "design/code-map.md", CODE_MAP)
    if routes_text is not None:
        write(root, "design/routes.yaml", routes_text)
    write(
        root,
        "design/prove_cases.yaml",
        "cases:\n  guard:\n    covers: [combat]\n"
        '    when: ["src/combat/*"]\n'
        f"    run: '{sys.executable} tools/pass_result.py'\n"
        "    judge: result\n",
    )
    write(root, "src/combat/guard.gd", "extends Node\n")
    write(root, "src/boot/main.gd", "extends Node\n")
    write(root, "tools/pass_result.py", "print('RESULT PASS')\n")
    write(root, "scripts/small.py", "x = 1\n")
    git(root, "init", "-q", ".")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "baseline")
    return root


class UmbrellaStampTests(unittest.TestCase):
    def test_a_mixed_report_routes_every_verdict_from_its_own_line(self):
        root = mixed_tree()
        write(root, "src/combat/guard.gd", "extends Node\n# touched\n")
        write(root, "scene.gd", "extends Node\n")
        found = prove_diff(root)
        lines = found.lines
        # The case's line carries its area's door (its detail
        # rides after the parenthetical, as it always has).
        case_lines = [ln for ln in lines if ln.startswith("case guard:")]
        self.assertEqual(len(case_lines), 1)
        self.assertTrue(
            case_lines[0].startswith("case guard: PASS (door: fight)"),
            case_lines[0],
        )
        # The Godot-side check carries both doors its row joins.
        script_cap = [ln for ln in lines if ln.startswith("check script-cap:")]
        self.assertEqual(len(script_cap), 1)
        self.assertIn("door: godot", script_cap[0])
        self.assertIn("door: godot-ship", script_cap[0])
        # Every check line the report carries is stamped.
        check_lines = [ln for ln in lines if ln.startswith("check ")]
        self.assertTrue(check_lines)
        for line in check_lines:
            self.assertIn("door: ", line, line)

    def test_a_failing_check_carries_its_classes_then_its_door(self):
        root = Path(tempfile.mkdtemp())
        write(root, "design/routes.yaml", ROUTES)
        write(
            root,
            "design/prove_rules.yaml",
            "checks:\n  file-cap:\n    classes: [drift]\n",
        )
        write(root, "scripts/small.py", "x = 1\n")
        git(root, "init", "-q", ".")
        git(root, "add", "-A")
        git(root, "commit", "-qm", "baseline")
        write(root, "scripts/big.py", "x = '" + "a" * 11000 + "'\n")
        found = prove_diff(root)
        self.assertIn(
            "check file-cap: FAIL (drift, door: prove)", found.lines
        )

    def test_no_routes_keeps_the_unstamped_shape(self):
        root = mixed_tree(routes_text=None)
        write(root, "src/combat/guard.gd", "extends Node\n# touched\n")
        found = prove_diff(root)
        body = "\n".join(found.lines)
        self.assertIn("case guard: PASS", body)
        self.assertNotIn("door: ", body)


if __name__ == "__main__":
    unittest.main()

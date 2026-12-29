import io
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-godot" / "src"))

from gameright.core.cli import main
from gameright.prove.baselinereport import baselines_report
from gameright.prove.filecap import file_cap

CAP = "design/file-cap-baseline.json"
ROUTES = (
    "code_roots: [src]\nfile_types:\n  python:\n"
    "    extensions: [.py]\n    limit: 100\n"
)
MOVEMENT_HEADS = ("NEW\t", "GREW\t", "STALE\t")


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def sized(root: Path, rel: str, size: int) -> Path:
    return write(root, rel, "x" * size)


def plant(root: Path, recorded: int = 30) -> None:
    """A tree whose file-cap baseline stands recorded, then
    moves: half its entries grow, and unrecorded over-limit
    files arrive — a change set whose whole form runs to
    dozens of per-record movement lines."""
    write(root, "design/routes.yaml", ROUTES)
    for i in range(recorded):
        sized(root, f"src/mod{i:02d}.py", 150)
    saved = file_cap(root, save_baseline=CAP)
    assert saved.status == "PASS", saved.lines
    for i in range(0, recorded, 2):
        sized(root, f"src/mod{i:02d}.py", 200)
    for i in range(10):
        sized(root, f"src/new{i:02d}.py", 300)


def movement_lines(lines):
    return [ln for ln in lines if ln.startswith(MOVEMENT_HEADS)]


class DiffFormTests(unittest.TestCase):
    def setUp(self):
        self._tmp = TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        plant(self.root)

    def test_default_body_is_the_diff_form_inside_the_budget(self):
        found = baselines_report(self.root)
        self.assertEqual(found.fields["file_cap"], "raise")
        self.assertEqual(movement_lines(found.lines), [])
        movement = [ln for ln in found.lines if ln.startswith("movement: ")]
        self.assertEqual(len(movement), 1, found.lines)
        self.assertIn("GREW 15", movement[0])
        self.assertIn("NEW 10", movement[0])
        body = "\n".join(found.lines)
        # The output contract's budget (issue #2712's form):
        # 46 lines, 15,575 chars, read whole with no store
        # round-trip.
        self.assertLessEqual(len(found.lines), 46)
        self.assertLessEqual(len(body), 15_575)
        self.assertTrue(
            any(ln.startswith("population:") for ln in found.lines),
            found.lines,
        )

    def test_all_form_is_the_standing_composition_whole(self):
        whole = baselines_report(self.root, detail=True)
        moves = movement_lines(whole.lines)
        self.assertEqual(len(moves), 25, whole.lines)
        diff = baselines_report(self.root)
        # Every non-movement line of the diff form stands in
        # the whole form, in order: the cure holds lines back,
        # it does not rewrite them.
        carried = [
            ln for ln in diff.lines
            if not ln.startswith(("movement: ", "population:"))
        ]
        rest = [ln for ln in whole.lines if ln in carried]
        self.assertEqual(rest, carried)
        self.assertEqual(whole.fields, diff.fields)
        self.assertEqual(whole.status, diff.status)

    def test_scoped_form_serves_the_member_whole_under_its_verdict(self):
        found = baselines_report(self.root, only="file-cap")
        self.assertEqual(found.fields["baselines"], 1)
        self.assertEqual(found.fields["check"], "file-cap")
        self.assertEqual(found.fields["raise"], 1)
        self.assertEqual(len(movement_lines(found.lines)), 25)
        self.assertFalse(
            any(ln.startswith("population:") for ln in found.lines)
        )

    def test_defect_member_carries_its_own_lines_in_the_diff_form(self):
        write(self.root, CAP, "not a baseline\n")
        found = baselines_report(self.root)
        self.assertEqual(found.fields["file_cap"], "defect")
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any("could not be read" in ln or "not a baseline" in ln
                or "defect" in ln.lower() for ln in found.lines),
            found.lines,
        )


class CliFormTests(unittest.TestCase):
    def setUp(self):
        self._tmp = TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        plant(self.root, recorded=6)

    def run_cli(self, *extra):
        out = io.StringIO()
        with redirect_stdout(out):
            status = main(
                ["prove", "baselines", "--root", str(self.root), *extra]
            )
        return status, out.getvalue()

    def test_cli_default_and_all_serve_their_forms(self):
        status, text = self.run_cli()
        self.assertIn("movement: ", text)
        self.assertNotIn("\nNEW\t", text)
        status, text = self.run_cli("--all")
        self.assertIn("\nNEW\t", text)
        self.assertNotIn("movement: ", text)

    def test_cli_refusals_name_themselves(self):
        status, text = self.run_cli("--all", "--check", "file-cap")
        self.assertEqual(status, 1)
        self.assertIn("error=baselines-forms-combined", text)
        status, text = self.run_cli("--all", "--save")
        self.assertEqual(status, 1)
        self.assertIn("error=baselines-form-with-act", text)
        status, text = self.run_cli("--check", "nope")
        self.assertEqual(status, 1)
        self.assertIn("error=check-names-no-standing-member", text)
        self.assertIn("file-cap", text)


if __name__ == "__main__":
    unittest.main()

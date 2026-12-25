from provekit import *  # noqa: F401,F403
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from gameright.godot.prove import (
    dupes_check,
    format_check,
    script_cap,
    style_check,
    unused_check,
)
import fixtures
from fakebin import executable_form, filesystem_is_case_sensitive  # noqa: E402
from provekit import write


class ScriptCapChangeBaseTests(unittest.TestCase):
    """Issue #873: script-cap's change judgement — file-cap's
    form carried to this check. The change is judged against
    the baseline at the base ref, the working file read only
    as claims; stale banks at landing, and strays — never
    baseline debt — fail as they always have."""

    BASELINE = "design/script-cap-baseline.json"

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self._git("init", "-q")
        self._git("config", "user.email", "test@example.com")
        self._git("config", "user.name", "Test")

    def _git(self, *args):
        result = subprocess.run(
            ["git", "-C", str(self.root), *args],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def _commit_all(self, message):
        self._git("add", "-A")
        self._git("commit", "-qm", message)

    def _write_baseline(self, records):
        write(self.root, self.BASELINE, json.dumps(records, indent=2) + "\n")

    def _base_with_debt(self):
        write(self.root, "scripts/big.gd", "#" * 10_000)
        self._write_baseline([{"path": "scripts/big.gd", "bytes": 10_000}])
        self._commit_all("standing debt, baselined")

    def test_growth_without_a_claim_fails(self):
        self._base_with_debt()
        write(self.root, "scripts/big.gd", "#" * 11_000)
        self._write_baseline([{"path": "scripts/big.gd", "bytes": 11_000}])
        found = script_cap(self.root, change_base="HEAD")
        self.assertEqual(found.status, "FAIL", found.lines)

    def test_growth_with_a_chained_claim_stands(self):
        self._base_with_debt()
        write(self.root, "scripts/big.gd", "#" * 11_000)
        self._write_baseline(
            [
                {
                    "path": "scripts/big.gd",
                    "bytes": 11_000,
                    "raises": [
                        {
                            "from": 10_000,
                            "to": 11_000,
                            "reason": "recorded growth",
                            "issue": "#873",
                        }
                    ],
                }
            ]
        )
        found = script_cap(self.root, change_base="HEAD")
        self.assertEqual(found.status, "PASS", found.lines)

    def test_shrink_is_reported_and_never_taxed(self):
        self._base_with_debt()
        write(self.root, "scripts/big.gd", "#" * 5_000)
        found = script_cap(self.root, change_base="HEAD")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue(
            any("banks at landing" in line for line in found.lines),
            found.lines,
        )

    def test_a_stray_still_fails_the_change_judgement(self):
        self._base_with_debt()
        write(self.root, "elsewhere/stray.gd", "extends Node\n")
        found = script_cap(self.root, change_base="HEAD")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any(line.startswith("STRAY") for line in found.lines),
            found.lines,
        )


class DispatchTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.log_root = self._tmp.name
        self.tree = Path(self._tmp.name) / "tree"
        self.tree.mkdir()
        write(self.tree, "scripts/a.gd", "extends Node\n")

    def test_prove_group_lists_the_new_commands(self):
        code, lines = fixtures.run_cli(["prove", "about"], self.log_root, lines=True)
        self.assertEqual(code, 0)
        # The group listing outgrew the stdout budget when
        # affected-tests joined it (issue #844): the served lines
        # name the omitted body's detail file, and the listing
        # this test judges is the whole body, served and stored
        # together.
        for line in lines:
            if "detail=" in line:
                detail = Path(line.rsplit("detail=", 1)[1].strip())
                lines = lines + detail.read_text(encoding="utf-8").splitlines()
                break
        for name in ("contracts", "catalogs", "script-cap", "load-graph",
                     "docs-size", "selftests", "prove"):
            self.assertTrue(any(f"gameright prove {name}" in line for line in lines), name)

    def test_script_cap_dispatches_and_passes(self):
        code, lines = fixtures.run_cli(["prove", "script-cap", "--root", str(self.tree)], self.log_root, lines=True)
        self.assertEqual(code, 0)
        self.assertTrue(lines[-1].startswith("RESULT PASS"))

    @unittest.skipUnless(
        filesystem_is_case_sensitive(),
        "the witness plants two names differing only by case; "
        "this host's filesystem folds case, so the pair cannot "
        "stand side by side to be caught",
    )
    def test_failing_check_exits_1(self):
        write(self.tree, "scripts/A.gd", "extends Node\n")
        code, lines = fixtures.run_cli(["prove", "script-cap", "--root", str(self.tree)], self.log_root, lines=True)
        self.assertEqual(code, 1)
        self.assertTrue(lines[-1].startswith("RESULT FAIL"))

"""Prove tests for the Godot half: script-cap and the group's
dispatch surface, in the Godot toolset since step 5.

The generic half's tests (contracts, catalogs, load-graph, docs-size,
selftests, the prove umbrella) live in packages/gameright-prove/tests,
mirroring the step-4 split; the gates' tests are in test_gates.py and
the godot-qa bridges' in the root suite's gameright-godot bridge test."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.godot.prove import (
    dupes_check,
    format_check,
    script_cap,
    style_check,
    unused_check,
)

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fixtures
from fakebin import executable_form, filesystem_is_case_sensitive  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


class ScriptCapTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def test_clean_tree_passes(self):
        write(self.root, "scripts/a.gd", "extends Node\n")
        write(self.root, "scripts/deep/b.gd", "extends Node\n")
        found = script_cap(self.root)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["checked"], 2)

    def test_coupling_checkout_is_outside_the_judgement(self):
        # Issue #1289: partner scripts under .coupling/ are not judged.
        write(self.root, "scripts/a.gd", "extends Node\n")
        write(self.root, "scripts/shot_driver.gd", "extends Node\n")
        nest = ".coupling/GameRight/"
        write(self.root, nest + "shot_driver.gd", "extends Node\n")
        write(self.root, nest + "scripts/huge.gd", "#" * 20_000)
        write(self.root, nest + "addons/plugin.gd", "extends Node\n")
        found = script_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["checked"], 2)
        self.assertFalse(any(".coupling" in line for line in found.lines))
        from gameright.prove.baselinejudge import judge
        judged = judge("script-cap", self.root)
        self.assertEqual(judged.status, "PASS", judged.lines)
        self.assertEqual(judged.fields["checked"], 2)

    def test_duplicate_basename_any_casing_fails(self):
        write(self.root, "scripts/x/foo.gd", "extends Node\n")
        write(self.root, "scripts/y/FOO.gd", "extends Node\n")
        found = script_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["dupes"], 1)
        self.assertTrue(any(line.startswith("DUPE") for line in found.lines))

    def test_stray_outside_scripts_fails_but_tools_is_fine(self):
        write(self.root, "scripts/a.gd", "extends Node\n")
        write(self.root, "tools/util.gd", "extends Node\n")
        write(self.root, "scenes/door.gd", "extends Node\n")
        found = script_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["stray"], 1)
        self.assertTrue(any("scenes/door.gd" in line for line in found.lines))

    def test_oversize_fails_and_a_bigger_limit_passes(self):
        write(self.root, "scripts/big.gd", "#" * 10_000)
        found = script_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["over"], 1)
        self.assertEqual(script_cap(self.root, limit=20_000).status, "PASS")

    def test_band_script_is_pressure_not_a_failure(self):
        # Issue #278: the demo's second tier — at or over half
        # the 10,000 cap and under it is a BAND row, and the
        # verdict stands exactly as it did without the band.
        write(self.root, "scripts/mid.gd", "#" * 6_000)
        found = script_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["band"], 1)
        self.assertEqual(found.fields["over"], 0)
        self.assertTrue(
            any(line.startswith("BAND\t") and "scripts/mid.gd" in line
                for line in found.lines),
            found.lines,
        )

    def test_band_floor_moves_with_the_limit(self):
        # The band derives from the cap in force: at a 20,000
        # limit the floor is 10,000, so a 6,000-byte script is
        # under the band, not in it.
        write(self.root, "scripts/mid.gd", "#" * 6_000)
        found = script_cap(self.root, limit=20_000)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["band"], 0)

    def test_oversize_script_is_not_also_a_band_row(self):
        write(self.root, "scripts/big.gd", "#" * 12_000)
        found = script_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["over"], 1)
        self.assertEqual(found.fields["band"], 0)
        self.assertFalse(
            any(line.startswith("BAND\t") for line in found.lines),
            found.lines,
        )

    def test_vendored_addons_are_not_capped_or_duped(self):
        write(self.root, "scripts/a.gd", "extends Node\n")
        write(self.root, "addons/plugin/big.gd", "#" * 20_000)
        write(self.root, "addons/plugin/a.gd", "extends Node\n")
        found = script_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["vendored"], 2)
        self.assertEqual(found.fields["checked"], 1)

    def test_no_scripts_degrades_to_info(self):
        write(self.root, "README.md", "hi\n")
        self.assertEqual(script_cap(self.root).status, "INFO")

    def test_missing_root_degrades_to_info(self):
        self.assertEqual(script_cap(self.root / "gone").status, "INFO")

    def test_all_vendored_tree_is_info_not_a_vacuous_pass(self):
        # Issue #64: a tree whose only scripts are vendored has
        # nothing of its own to cap; PASS here examined nothing.
        write(self.root, "addons/plugin/a.gd", "extends Node\n")
        write(self.root, "addons/plugin/b.gd", "extends Node\n")
        found = script_cap(self.root)
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["checked"], 0)
        self.assertEqual(found.fields["vendored"], 2)

    def test_declared_src_roots_pass_with_no_strays(self):
        write(self.root, "design/routes.yaml", "code_roots: [src]\n")
        write(self.root, "src/a.gd", "extends Node\n")
        write(self.root, "src/deep/b.gd", "extends Node\n")
        found = script_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["checked"], 2)
        self.assertEqual(found.fields["stray"], 0)
        self.assertEqual(found.fields["roots"], "src")

    def test_src_tree_without_a_declaration_reports_strays(self):
        # The pre-#64 behaviour, kept as the undeclared default: a
        # src/ layout is outside the demo's roots, so its scripts
        # are strays until the tree declares its roots.
        write(self.root, "src/a.gd", "extends Node\n")
        found = script_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["stray"], 1)

    def test_declared_roots_still_catch_strays_and_oversize(self):
        write(self.root, "design/routes.yaml", "code_roots: [src]\n")
        write(self.root, "src/big.gd", "#" * 10_000)
        write(self.root, "scenes/door.gd", "extends Node\n")
        found = script_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["over"], 1)
        self.assertEqual(found.fields["stray"], 1)
        self.assertTrue(any("scenes/door.gd" in line for line in found.lines))

    def test_broken_declaration_fails_plainly(self):
        write(self.root, "design/routes.yaml", "code_roots: src\n")
        write(self.root, "src/a.gd", "extends Node\n")
        found = script_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "code-roots-unreadable")
        self.assertEqual(found.fields["checked"], 0)

    def test_declared_stray_ok_acquits_fixture_folders(self):
        # Issue #283: the demo's STRAY_OK as the tree's own data —
        # fixture scripts in a declared folder are not strays.
        write(
            self.root,
            "design/routes.yaml",
            "code_roots: [scripts]\nstray_ok: [examples]\n",
        )
        write(self.root, "scripts/a.gd", "extends Node\n")
        write(self.root, "examples/sample/game.gd", "extends Node\n")
        found = script_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["stray"], 0)
        self.assertTrue(
            any("stray_ok" in line and "examples/sample/game.gd" not in line
                for line in found.lines),
            found.lines,
        )

    def test_undeclared_folder_still_strays_beside_a_declaration(self):
        # The declaration acquits the folders it names, no others.
        write(
            self.root,
            "design/routes.yaml",
            "code_roots: [scripts]\nstray_ok: [examples]\n",
        )
        write(self.root, "scripts/a.gd", "extends Node\n")
        write(self.root, "examples/sample/game.gd", "extends Node\n")
        write(self.root, "scenes/door.gd", "extends Node\n")
        found = script_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["stray"], 1)
        self.assertTrue(any("scenes/door.gd" in line for line in found.lines))

    def test_stray_ok_files_are_still_capped_and_duped(self):
        # The acquittal is the stray rule only: the cap and the
        # duplicate rule judge fixture files exactly as before.
        write(
            self.root,
            "design/routes.yaml",
            "code_roots: [scripts]\nstray_ok: [examples]\n",
        )
        write(self.root, "scripts/a.gd", "extends Node\n")
        write(self.root, "examples/one/big.gd", "#" * 10_000)
        write(self.root, "examples/two/big.gd", "extends Node\n")
        found = script_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["stray"], 0)
        self.assertEqual(found.fields["over"], 1)
        self.assertEqual(found.fields["dupes"], 1)

    def test_broken_stray_ok_declaration_fails_plainly(self):
        write(
            self.root,
            "design/routes.yaml",
            "code_roots: [scripts]\nstray_ok: examples\n",
        )
        write(self.root, "scripts/a.gd", "extends Node\n")
        found = script_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "stray-ok-unreadable")
        self.assertEqual(found.fields["checked"], 0)


class ScriptCapBaselineTests(unittest.TestCase):
    """Issue #338: script-cap ratchets against a cap baseline —
    file-cap's discipline carried to this check. Standing oversize
    and dupe debt recorded in design/script-cap-baseline.json
    stands; new, grown, or stale entries fail; strays are never
    baselined."""

    BASELINE = "design/script-cap-baseline.json"

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def _debt_tree(self) -> None:
        write(self.root, "scripts/big.gd", "#" * 10_000)
        write(self.root, "scripts/x/dup.gd", "extends Node\n")
        write(self.root, "scripts/y/dup.gd", "extends Node\n")

    def _save(self, **kwargs) -> None:
        found = script_cap(self.root, save_baseline=self.BASELINE, **kwargs)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_no_baseline_file_is_the_longstanding_behaviour(self):
        self._debt_tree()
        found = script_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertNotIn("baseline", found.fields)

    def test_saved_baseline_acquits_standing_over_and_dupe(self):
        self._debt_tree()
        saved = script_cap(self.root, save_baseline=self.BASELINE)
        self.assertEqual(saved.status, "PASS", saved.lines)
        self.assertEqual(saved.fields["baselined"], 1)
        self.assertEqual(saved.fields["dupes_baselined"], 1)
        records = json.loads(
            (self.root / self.BASELINE).read_text(encoding="utf-8")
        )
        self.assertIn({"path": "scripts/big.gd", "bytes": 10_000}, records)
        self.assertIn(
            {
                "dupe": "dup.gd",
                "paths": ["scripts/x/dup.gd", "scripts/y/dup.gd"],
            },
            records,
        )
        found = script_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        # The debt is still listed and counted — the baseline
        # acquits the verdict, never the report.
        self.assertEqual(found.fields["over"], 1)
        self.assertEqual(found.fields["dupes"], 1)
        self.assertEqual(found.fields["baselined"], 1)
        self.assertEqual(found.fields["dupes_baselined"], 1)
        self.assertEqual(found.fields["dupes_unbaselined"], 0)

    def test_resave_carries_entry_notes_forward(self):
        # Issue #463: script-cap writes through the shared cap
        # baseline writer — a re-save carries the user's own
        # keys on size and dupe records alike, updating only
        # the judged values.
        self._debt_tree()
        write(
            self.root,
            self.BASELINE,
            json.dumps(
                [
                    {
                        "path": "scripts/big.gd",
                        "bytes": 9_000,
                        "note": "release-check: allow",
                    },
                    {
                        "dupe": "dup.gd",
                        "paths": ["scripts/x/dup.gd", "scripts/y/dup.gd"],
                        "ticket": "DD-680",
                    },
                ],
                indent=2,
            )
            + "\n",
        )
        # The re-save raises the size entry (9000 -> 10000), so
        # under #472 it lands only with the raise allowance; the
        # allowance's record rides the entry it authorises.
        self._save(allow_raise=("the script grew on purpose", "#472"))
        records = json.loads(
            (self.root / self.BASELINE).read_text(encoding="utf-8")
        )
        self.assertIn(
            {
                "path": "scripts/big.gd",
                "bytes": 10_000,
                "note": "release-check: allow",
                "raises": [
                    {
                        "from": 9_000,
                        "to": 10_000,
                        "reason": "the script grew on purpose",
                        "issue": "#472",
                    }
                ],
            },
            records,
        )
        self.assertIn(
            {
                "dupe": "dup.gd",
                "paths": ["scripts/x/dup.gd", "scripts/y/dup.gd"],
                "ticket": "DD-680",
            },
            records,
        )

    def test_stray_still_fails_under_a_baseline(self):
        self._debt_tree()
        write(self.root, "scenes/door.gd", "extends Node\n")
        saved = script_cap(self.root, save_baseline=self.BASELINE)
        # The save writes the cap and dupe debt; its own verdict
        # already carries the un-baselined stray failure.
        self.assertEqual(saved.status, "FAIL")
        self.assertTrue((self.root / self.BASELINE).is_file())
        found = script_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["stray"], 1)
        self.assertEqual(found.fields["baselined"], 1)
        self.assertEqual(found.fields["dupes_baselined"], 1)

    def test_grown_oversize_fails_as_grown_debt(self):
        self._debt_tree()
        self._save()
        write(self.root, "scripts/big.gd", "#" * 11_000)
        found = script_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["unbaselined"], 1)
        self.assertTrue(
            any(
                line.startswith("GREW\t") and "scripts/big.gd" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_new_dupe_fails_as_new_debt(self):
        self._debt_tree()
        self._save()
        write(self.root, "scripts/x/other.gd", "extends Node\n")
        write(self.root, "scripts/y/other.gd", "extends Node\n")
        found = script_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["dupes_unbaselined"], 1)
        self.assertTrue(
            any(
                line.startswith("DUPE-NEW\t") and "other.gd" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_limit_override_does_not_consult_the_baseline(self):
        self._debt_tree()
        self._save()
        found = script_cap(self.root, limit=20_000)
        # The override clears the oversize script, but the dupe —
        # baselined under the declared cap — fails unbaselined
        # here: the baseline was not consulted.
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["dupes"], 1)
        self.assertNotIn("baselined", found.fields)
        self.assertTrue(
            any("was not consulted" in line for line in found.lines),
            found.lines,
        )

    def test_resave_refuses_a_raise_bare_and_records_it_with_the_allowance(
        self,
    ):
        # Issue #472: script-cap's writer shares the never-up
        # enforcement — a bare re-save that would raise the
        # recorded entry is refused and writes nothing; with
        # the allowance the raise lands and its record rides
        # the entry.
        self._debt_tree()
        self._save()
        before = (self.root / self.BASELINE).read_text(encoding="utf-8")
        write(self.root, "scripts/big.gd", "#" * 12_000)
        found = script_cap(self.root, save_baseline=self.BASELINE)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any(
                "scripts/big.gd" in line and "10000 -> 12000" in line
                for line in found.lines
            ),
            found.lines,
        )
        self.assertEqual(
            (self.root / self.BASELINE).read_text(encoding="utf-8"), before
        )
        found = script_cap(
            self.root,
            save_baseline=self.BASELINE,
            allow_raise=("the script grew on purpose", "#472"),
        )
        self.assertEqual(found.status, "PASS", found.lines)
        records = json.loads(
            (self.root / self.BASELINE).read_text(encoding="utf-8")
        )
        (record,) = [r for r in records if r.get("path") == "scripts/big.gd"]
        self.assertEqual(record["bytes"], 12_000)
        self.assertEqual(
            record["raises"],
            [
                {
                    "from": 10_000,
                    "to": 12_000,
                    "reason": "the script grew on purpose",
                    "issue": "#472",
                }
            ],
        )

    def test_save_baseline_with_a_limit_override_is_refused(self):
        code, lines = fixtures.run_cli(
            [
                "prove", "script-cap", "--root", str(self.root),
                "--limit", "20000",
                "--save-baseline", self.BASELINE,
            ],
            self._tmp.name,
            lines=True,
        )
        self.assertEqual(code, 1, lines)
        self.assertTrue(lines[-1].startswith("RESULT FAIL"), lines)
        self.assertFalse((self.root / self.BASELINE).exists())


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


class NegativeDisplayLimitTests(unittest.TestCase):
    """Round-11 audit F5: a negative --top/--limit sliced from the
    end and invented elided rows ("... 101 more rows" over a 3-row
    result). Both display limits now refuse plainly, the way the
    img/shot diff commands refuse a negative --tol/--max-ratio;
    honest values are the control (their elision counts are real).
    """

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(self._tmp.name)

    def test_dupes_negative_top_refused(self):
        tree = fixtures.dupes_tree(self.base / "dupes")
        found = dupes_check(tree, top=-100)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "negative-top")
        code, text = fixtures.run_cli(
            ["prove", "dupes", "--top", "-100", "--root", str(tree)], self.base)
        self.assertEqual(code, 1, text)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("--top must be 0 or more", text)
        self.assertNotIn("more rows", text)

    def test_dupes_honest_top_counts_real_elision(self):
        tree = fixtures.dupes_tree(self.base / "dupes")
        found = dupes_check(tree, top=1)
        body = "\n".join(found.lines)
        total = found.fields["findings"]
        self.assertIn(f"... {total - 1} more rows", body)

    def test_unused_negative_limit_refused(self):
        tree = fixtures.unused_tree(self.base / "unused")
        found = unused_check(tree, limit=-1)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "negative-limit")
        code, text = fixtures.run_cli(
            ["prove", "unused", "--limit", "-1", "--root", str(tree)], self.base)
        self.assertEqual(code, 1, text)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("--limit must be 0 or more", text)
        self.assertNotIn("more rows", text)

    def test_unused_honest_limit_runs(self):
        tree = fixtures.unused_tree(self.base / "unused")
        found = unused_check(tree, limit=1)
        self.assertNotEqual(found.fields.get("error"), "negative-limit")
        self.assertIn("... ", "\n".join(found.lines))


class NegativeThresholdTests(unittest.TestCase):
    """Round-14 audit F1: dupes' threshold options accepted
    negatives silently, and --min-lines -2 changed the findings
    (rows the default and 0/unset never report). Every threshold
    refuses plainly now, in the --top/--limit shape; script-cap's
    --limit had the same hole (a negative cap puts every script
    over it). Honest values are the control."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(self._tmp.name)

    def test_dupes_negative_thresholds_refused(self):
        tree = fixtures.dupes_tree(self.base / "dupes")
        for kw, error in (
            ({"min_lines": -2}, "negative-min-lines"),
            ({"min_block": -1}, "negative-min-block"),
            ({"min_run": -1}, "negative-min-run"),
            ({"min_clone": -1}, "negative-min-clone"),
            ({"gate_score": -5}, "negative-gate-score"),
        ):
            found = dupes_check(tree, **kw)
            self.assertEqual(found.status, "FAIL", (kw, found.lines))
            self.assertEqual(found.fields["error"], error)
        code, text = fixtures.run_cli(
            ["prove", "dupes", "--min-lines", "-2", "--root", str(tree)], self.base)
        self.assertEqual(code, 1, text)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("--min-lines must be 0 or more", text)

    def test_dupes_honest_thresholds_run(self):
        tree = fixtures.dupes_tree(self.base / "dupes")
        found = dupes_check(tree, min_lines=4, min_block=8, gate_score=12)
        self.assertNotIn("error", found.fields)
        self.assertGreater(found.fields["findings"], 0)

    def test_script_cap_negative_limit_refused(self):
        tree = self.base / "cap"
        write(tree, "scripts/a.gd", "extends Node\n")
        found = script_cap(tree, limit=-1)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "negative-limit")
        code, text = fixtures.run_cli(
            ["prove", "script-cap", "--limit", "-1", "--root", str(tree)], self.base)
        self.assertEqual(code, 1, text)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("--limit must be 0 or more", text)
        # Control: the same tree passes under the default cap.
        self.assertEqual(script_cap(tree).status, "PASS")


FAKE_GDFORMAT = '''\
import sys

bad = 0
for name in sys.argv[2:]:
    text = open(name, encoding="utf-8").read()
    if "BROKEN" in text:
        sys.stderr.write(
            name + ":\\n\\nBROKEN\\n^\\n\\n"
            "Unexpected token Token('COLON', ':') at line 1, column 1.\\n"
        )
        bad += 1
    elif "MESSY" in text:
        sys.stderr.write("would reformat " + name + "\\n")
        bad += 1
if bad:
    sys.stderr.write("%d files would be reformatted\\n" % bad)
sys.exit(1 if bad else 0)
'''

FAKE_GDLINT = '''\
import sys

problems = 0
for name in sys.argv[1:]:
    lines = open(name, encoding="utf-8").read().splitlines()
    if any("BROKEN" in line for line in lines):
        sys.stderr.write(
            name + ":\\n\\nBROKEN\\n^\\n\\n"
            "Unexpected token Token('COLON', ':') at line 1, column 1.\\n"
        )
        problems += 1
        continue
    for n, line in enumerate(lines, 1):
        if "BadName" in line:
            sys.stderr.write(
                '%s:%d: Error: Class-scope variable name "BadName" '
                "is not valid (class-variable-name)\\n" % (name, n)
            )
            problems += 1
if problems:
    sys.stderr.write("Failure: %d problems found\\n" % problems)
else:
    print("Success: no problems found")
sys.exit(1 if problems else 0)
'''


def plant_fake(bin_dir: Path, name: str, source: str) -> None:
    script = bin_dir / name
    script.write_text(f"#!{sys.executable}\n" + source, encoding="utf-8")
    script.chmod(0o755)
    executable_form(script)


class GdtoolkitSurfaceTests(unittest.TestCase):
    """Issue #1005: prove format / prove style — the gdtoolkit pair.

    The specimens run against fake gdformat/gdlint programs planted
    on PATH (the deps machinery's own resolution finds them there),
    each fake speaking the real program's output grammar, verified
    against gdtoolkit 4.8.0: gdformat --check prints a `would
    reformat <path>` line per file to stderr and exits 1 when any
    stand, gdlint prints `<path>:<line>: Error: <words> (<rule>)`
    per problem to stderr, and both print an unparseable file as a
    block headed by the file's path alone.
    """

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(self._tmp.name)
        self.tree = self.base / "tree"
        self.tree.mkdir()
        self.bin = self.base / "bin"
        self.bin.mkdir()
        plant_fake(self.bin, "gdformat", FAKE_GDFORMAT)
        plant_fake(self.bin, "gdlint", FAKE_GDLINT)
        self._old_path = os.environ.get("PATH", "")
        os.environ["PATH"] = str(self.bin)
        self.addCleanup(self._restore_path)

    def _restore_path(self):
        os.environ["PATH"] = self._old_path

    def test_gdtoolkit_pair_declared_in_the_godot_manifest(self):
        from gameright.core.deps import parse_manifest

        text = (
            REPO_ROOT / "src" / "gameright" / "godot" / "data" / "deps.toml"
        ).read_text(encoding="utf-8")
        deps = {d.name: d for d in parse_manifest(text)}
        for name in ("gdformat", "gdlint"):
            self.assertIn(name, deps)
            self.assertEqual(deps[name].kind, "program")
            self.assertFalse(deps[name].required)
            self.assertEqual(deps[name].find, (name,))

    def test_format_clean_tree_passes(self):
        write(self.tree, "scripts/clean.gd", "extends RefCounted\n")
        found = format_check(self.tree)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["files"], 1)
        self.assertEqual(found.fields["reformat"], 0)
        self.assertEqual(found.fields["unreadable"], 0)

    def test_format_messy_files_as_findings_and_writes_nothing(self):
        messy = write(
            self.tree, "scripts/messy.gd", "# MESSY\nextends RefCounted\n"
        )
        before = messy.read_bytes()
        found = format_check(self.tree)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["reformat"], 1)
        self.assertIn("FORMAT\tscripts/messy.gd", found.lines)
        # The read-only pin: the check changed no byte of the tree.
        self.assertEqual(messy.read_bytes(), before)

    def test_format_unreadable_file_is_named(self):
        write(self.tree, "scripts/broken.gd", "# BROKEN\nextends RefCounted\n")
        found = format_check(self.tree)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["unreadable"], 1)
        self.assertTrue(
            any(
                line.startswith("UNREADABLE\tscripts/broken.gd\t")
                and "Unexpected token" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_format_no_scripts_passes_with_none_counted(self):
        found = format_check(self.tree)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["files"], 0)

    def test_format_missing_tool_is_the_named_info(self):
        empty = self.base / "empty"
        empty.mkdir()
        os.environ["PATH"] = str(empty)
        write(self.tree, "scripts/a.gd", "extends RefCounted\n")
        found = format_check(self.tree)
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["gdformat"], "missing")
        self.assertIn("declared, not installed", "\n".join(found.lines))

    def test_style_clean_tree_passes(self):
        write(self.tree, "scripts/clean.gd", "extends RefCounted\n")
        found = style_check(self.tree)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["problems"], 0)

    def test_style_violation_rows_carry_the_rule(self):
        write(
            self.tree,
            "scripts/linty.gd",
            "extends RefCounted\n\nvar BadName: int = 1\n",
        )
        found = style_check(self.tree)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["problems"], 1)
        self.assertTrue(
            any(
                line.startswith("STYLE\tscripts/linty.gd:3\tclass-variable-name\t")
                for line in found.lines
            ),
            found.lines,
        )

    def test_style_unreadable_file_is_named(self):
        write(self.tree, "scripts/broken.gd", "# BROKEN\nextends RefCounted\n")
        found = style_check(self.tree)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["unreadable"], 1)

    def test_style_missing_tool_is_the_named_info(self):
        empty = self.base / "empty"
        empty.mkdir()
        os.environ["PATH"] = str(empty)
        write(self.tree, "scripts/a.gd", "extends RefCounted\n")
        found = style_check(self.tree)
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["gdlint"], "missing")

    def test_negative_limit_and_timeout_refused(self):
        write(self.tree, "scripts/a.gd", "extends RefCounted\n")
        found = format_check(self.tree, limit=-1)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "negative-limit")
        found = style_check(self.tree, timeout=-5)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "negative-timeout")

    def test_cli_dispatches_both_checks(self):
        write(self.tree, "scripts/messy.gd", "# MESSY\nextends RefCounted\n")
        code, text = fixtures.run_cli(
            ["prove", "format", "--root", str(self.tree)], self.base
        )
        self.assertEqual(code, 1, text)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("FORMAT\tscripts/messy.gd", text)
        code, text = fixtures.run_cli(
            ["prove", "style", "--root", str(self.tree)], self.base
        )
        self.assertEqual(code, 0, text)
        self.assertIn("RESULT PASS", text)

    def test_no_fixing_form_exists(self):
        # The stated form refuses a fixing form by name: neither
        # command carries an argument that could rewrite the tree.
        from gameright.core.registry import load_registry

        commands = {c.id: c for c in load_registry().commands()}
        for cid in ("prove format", "prove style"):
            self.assertIn(cid, commands)
            for arg in commands[cid].args:
                self.assertNotIn("fix", arg.name, (cid, arg.name))
                self.assertNotIn("write", arg.name, (cid, arg.name))
                self.assertNotIn("apply", arg.name, (cid, arg.name))


if __name__ == "__main__":
    unittest.main()

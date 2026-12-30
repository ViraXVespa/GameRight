from provekit import *  # noqa: F401,F403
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
from provekit import write


from provekit import ScriptCapCase  # noqa: E402


class ScriptCapChangeBaseTests(ScriptCapCase):
    """Issue #2841: the script-cap change form. The movement —
    new, grown and stale alike — is measurement, the weekly
    consolidation act's working list; the claims' form is
    the one failure the form carries beside strays, which
    are placement errors and fail in every form."""
    def _git(self, *argv: str) -> None:
        import subprocess
        subprocess.run(
            ["git", "-C", str(self.root), *argv],
            check=True, capture_output=True, text=True,
        )
    def _commit_all(self, message: str) -> None:
        self._git("add", "-A")
        self._git("commit", "-qm", message)
    def _base_with_debt(self) -> None:
        self._git("init", "-q")
        self._git("config", "user.email", "test@example.com")
        self._git("config", "user.name", "Test")
        write(self.root, "scripts/big.gd", "#" * 12_000)
        write(self.root, "scripts/old.gd", "#" * 12_000)
        found = script_cap(
            self.root, save_baseline="design/script-cap-baseline.json"
        )
        self.assertEqual(found.status, "PASS", found.lines)
        self._commit_all("standing scripts, baselined")
    def test_movement_is_measurement_in_the_change_form(self):
        self._base_with_debt()
        write(self.root, "scripts/big.gd", "#" * 13_000)
        write(self.root, "scripts/old.gd", "#" * 10_500)
        write(self.root, "scripts/new.gd", "#" * 11_000)
        found = script_cap(self.root, change_base="HEAD")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields.get("unbaselined"), 2)
        self.assertEqual(found.fields.get("stale"), 1)
        # The same tree in the bare form: the chain's verdict
        # stands as it stands today.
        found = script_cap(self.root)
        self.assertEqual(found.status, "FAIL", found.lines)
    def test_a_stray_still_fails_in_the_change_form(self):
        self._base_with_debt()
        write(self.root, "scenes/door.gd", "extends Node\n")
        found = script_cap(self.root, change_base="HEAD")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields.get("stray"), 1)

class ScriptCapTests(ScriptCapCase):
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

"""``setup hook-estate`` (GR #2903): the runtime hook
estate's install and drift read, fixture-proved against
planted homes.

The carried set is the package's own data, so the fixtures
plant homes: an empty home installs whole and checks
clean; a drifted standing file refuses the install in
plain words and is restated under --force; a file standing
that the carried set does not name reads as unrecorded; a
definition restamped by the runtime (its bookkeeping
stamps only) still reads as carried; the uninstall removes
what stands as carried and leaves a differing file
standing, named. The index test holds estate.md to the
set: every carried file is named in it, so the
documentation cannot silently lose a member.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import hookestate


def _home() -> Path:
    return Path(tempfile.mkdtemp(prefix="hookestate-home-"))


class CarriedSetTests(unittest.TestCase):
    def test_the_carried_set_stands_whole(self):
        carried = hookestate.carried_files()
        self.assertEqual(
            len([r for r in carried if r.startswith("definitions/")]), 18
        )
        self.assertEqual(
            len([r for r in carried if r.startswith("archive/")]), 6
        )
        self.assertEqual(
            len([r for r in carried if r.startswith("scripts/")]), 26
        )

    def test_the_index_names_every_carried_file(self):
        from importlib import resources

        index = (
            resources.files("gameright.core") / "data" / "hook-estate" / "estate.md"
        ).read_text(encoding="utf-8")
        for rel in hookestate.carried_files():
            self.assertIn(Path(rel).name, index)


class InstallAndCheckTests(unittest.TestCase):
    def test_empty_home_installs_and_checks_clean(self):
        home = _home()
        found = hookestate.build_hook_estate(home)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["written"], len(hookestate.carried_files()))
        checked = hookestate.build_hook_estate(home, check=True)
        self.assertEqual(checked.status, "PASS")

    def test_drifted_file_refuses_and_force_restates(self):
        home = _home()
        hookestate.build_hook_estate(home)
        target = home / "hooks" / "scripts" / "wiring-fired.sh"
        target.write_bytes(target.read_bytes() + b"\n# drift\n")
        checked = hookestate.build_hook_estate(home, check=True)
        self.assertEqual(checked.status, "FAIL")
        self.assertIn("differs scripts/wiring-fired.sh", "\n".join(checked.lines))
        refused = hookestate.build_hook_estate(home)
        self.assertEqual(refused.status, "FAIL")
        restated = hookestate.build_hook_estate(home, force=True)
        self.assertEqual(restated.status, "PASS")
        self.assertEqual(restated.fields["restated"], 1)
        self.assertEqual(
            hookestate.build_hook_estate(home, check=True).status, "PASS"
        )

    def test_unrecorded_file_is_named_by_the_check(self):
        home = _home()
        hookestate.build_hook_estate(home)
        extra = home / "hooks" / "scripts" / "a-hook-nobody-recorded.sh"
        extra.write_bytes(b"#!/usr/bin/env bash\n")
        checked = hookestate.build_hook_estate(home, check=True)
        self.assertEqual(checked.status, "FAIL")
        self.assertIn(
            "unrecorded scripts/a-hook-nobody-recorded.sh",
            "\n".join(checked.lines),
        )

    def test_a_restamped_definition_still_reads_as_carried(self):
        home = _home()
        hookestate.build_hook_estate(home)
        target = home / "hooks" / "definitions" / "library-sweep.json"
        record = json.loads(target.read_text(encoding="utf-8"))
        record["updated_at_ms"] = record.get("updated_at_ms", 0) + 1
        target.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        self.assertEqual(
            hookestate.build_hook_estate(home, check=True).status, "PASS"
        )

    def test_a_changed_definition_fails_the_check(self):
        home = _home()
        hookestate.build_hook_estate(home)
        target = home / "hooks" / "definitions" / "library-sweep.json"
        record = json.loads(target.read_text(encoding="utf-8"))
        record["enabled"] = False
        target.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        checked = hookestate.build_hook_estate(home, check=True)
        self.assertEqual(checked.status, "FAIL")
        self.assertIn(
            "differs definitions/library-sweep.json", "\n".join(checked.lines)
        )

    def test_uninstall_removes_carried_and_leaves_drift(self):
        home = _home()
        hookestate.build_hook_estate(home)
        target = home / "hooks" / "scripts" / "wiring-fired.sh"
        target.write_bytes(target.read_bytes() + b"\n# drift\n")
        found = hookestate.build_hook_estate(home, uninstall=True)
        self.assertEqual(found.status, "PASS")
        self.assertFalse(
            (home / "hooks" / "definitions" / "library-sweep.json").exists()
        )
        self.assertTrue(target.exists())
        self.assertIn("left standing scripts/wiring-fired.sh", "\n".join(found.lines))


if __name__ == "__main__":
    unittest.main()

from provekit import *  # noqa: F401,F403
import json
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
from provekit import write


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

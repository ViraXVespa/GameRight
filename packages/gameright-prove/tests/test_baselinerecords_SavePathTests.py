import json
import tempfile
import unittest
import unittest.mock
from pathlib import Path
from gameright.prove import baselinerecords, baselines
from gameright.prove.filecap import file_cap
from test_baselinerecords_FoldTests import CAP, bank, record, write


class SavePathTests(unittest.TestCase):
    """Issue #1874 at the check's own save: a forked tree's
    save cures through the derivation (a curable fork) or
    refuses as a stated refusal on the result's lines (a
    genuine conflict) — never an exception escaping."""

    ROUTES = (
        "code_roots: [src]\n"
        "file_types:\n"
        "  python:\n"
        "    extensions: [.py]\n"
        "    limit: 100\n"
    )

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name) / "tree"
        self.root.mkdir()
        write(self.root, "design/routes.yaml", self.ROUTES)
        write(self.root, "src/big.py", "x" * 5000)
        first = bank(
            self.root, CAP, {"path": "src/big.py", "bytes": 5000},
            {"path": "src/big.py"},
        )
        self.head = baselinerecords.record_digest(first)

    def test_a_save_over_a_curable_fork_cures_and_banks(self):
        from gameright.prove.prove import file_cap

        for to in (5100, 5200):
            record(
                self.root,
                CAP,
                {
                    "baseline": CAP,
                    "kind": "raise",
                    "key": {"path": "src/big.py"},
                    "after": [self.head],
                    "entry": {
                        "path": "src/big.py",
                        "bytes": to,
                        "raises": [
                            {"from": 5000, "to": to, "reason": "g", "issue": "#1"}
                        ],
                    },
                },
            )
        found = file_cap(self.root, save_baseline=CAP)
        self.assertEqual(found.status, "PASS", found.lines)
        payload, _heads, problem = baselinerecords.fold_baseline(
            self.root, CAP
        )
        self.assertEqual(problem, "")
        self.assertEqual(
            {e["path"]: e["bytes"] for e in payload}["src/big.py"], 5000
        )

    def test_a_save_over_a_genuine_conflict_refuses_in_its_lines(self):
        from gameright.prove.prove import file_cap

        record(
            self.root,
            CAP,
            {
                "baseline": CAP,
                "kind": "raise",
                "key": {"path": "src/big.py"},
                "after": [self.head],
                "entry": {
                    "path": "src/big.py",
                    "bytes": 5100,
                    "raises": [
                        {"from": 5000, "to": 5100, "reason": "g", "issue": "#1"}
                    ],
                },
            },
        )
        record(
            self.root,
            CAP,
            {
                "baseline": CAP,
                "kind": "remove",
                "key": {"path": "src/big.py"},
                "after": [self.head],
                "entry": None,
            },
        )
        found = file_cap(self.root, save_baseline=CAP)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any("genuine conflict" in line for line in found.lines),
            found.lines,
        )


class RecordsBackedReadTests(unittest.TestCase):
    """The baselines module reads and writes the fold
    wherever records stand — the JSON file need not stand
    at all."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name) / "tree"
        self.root.mkdir()

    def test_loaders_read_the_fold_with_no_file_standing(self):
        bank(self.root, CAP, {"path": "src/a.py", "bytes": 100}, {"path": "src/a.py"})
        bank(self.root, CAP, {"dupe": "x.py", "paths": ["src/x.py"]}, {"dupe": "x.py"})
        self.assertFalse((self.root / CAP).is_file())
        sizes, dupes, components, problem = baselines._load_cap_baseline(
            self.root, CAP
        )
        self.assertEqual(problem, "")
        self.assertEqual(sizes, {"src/a.py": 100})
        self.assertEqual(dupes, {"x.py": ["src/x.py"]})
        self.assertEqual(components, {})

    def test_a_plain_store_records_the_move_as_claims_and_writes_no_file(self):
        # Issue #2027's decoupling: an in-branch store
        # claims the moves — the decisions stand unchained
        # — and writes no baseline file; the materialized
        # file is the landing act's output, not the
        # branch's payload.
        bank(self.root, CAP, {"path": "src/a.py", "bytes": 100}, {"path": "src/a.py"})
        baselines._store_baseline(
            self.root,
            CAP,
            [
                {
                    "path": "src/a.py",
                    "bytes": 150,
                    "raises": [
                        {"from": 100, "to": 150, "reason": "g", "issue": "#1"}
                    ],
                },
                {"path": "src/b.py", "bytes": 40},
            ],
        )
        claims, problem = baselinerecords.claims_standing(self.root, CAP)
        self.assertEqual(problem, "")
        self.assertEqual(len(claims), 2)
        for _filename, claim in claims:
            self.assertNotIn("after", claim)
        self.assertFalse((self.root / CAP).is_file())
        payload, _heads, problem = baselinerecords.fold_baseline(self.root, CAP)
        self.assertEqual(problem, "")
        self.assertEqual(
            [entry["path"] for entry in payload], ["src/a.py", "src/b.py"]
        )

    def test_a_landing_store_chains_the_claims_and_materializes_the_fold(self):
        first = bank(
            self.root, CAP, {"path": "src/a.py", "bytes": 100},
            {"path": "src/a.py"},
        )
        payload = [
            {
                "path": "src/a.py",
                "bytes": 150,
                "raises": [
                    {"from": 100, "to": 150, "reason": "g", "issue": "#1"}
                ],
            },
            {"path": "src/b.py", "bytes": 40},
        ]
        baselines._store_baseline(self.root, CAP, payload)
        baselines._store_baseline(self.root, CAP, payload, landing=True)
        claims, problem = baselinerecords.claims_standing(self.root, CAP)
        self.assertEqual((claims, problem), ([], ""))
        folded, heads, problem = baselinerecords.fold_baseline(self.root, CAP)
        self.assertEqual(problem, "")
        self.assertEqual(
            [entry["path"] for entry in folded], ["src/a.py", "src/b.py"]
        )
        on_disk = json.loads((self.root / CAP).read_text())
        self.assertEqual(on_disk, folded)
        folder = self.root / baselinerecords.records_dir_rel(CAP, self.root)
        chained = [
            json.loads(path.read_text(encoding="utf-8"))
            for path in sorted(folder.glob("*.json"))
        ]
        raised = next(r for r in chained if r["kind"] == "raise")
        self.assertEqual(
            raised["after"], [baselinerecords.record_digest(first)]
        )


class ClaimConflictSaveTests(unittest.TestCase):
    """Issue #2550: a save whose move stands against a
    standing claim in the fold's refused pairing — one
    discharges the entry, the other carries it standing
    — refuses in plain words before writing anything.
    The shape the flights met: the save wrote a remove
    claim against an earlier save's standing claim, the
    per-check save reported success, and the re-judgement
    read DEFECT (0 growth, 0 stale) over a baseline the
    write itself had made unreadable, so the seats
    reverted their saves whole and their own changes'
    claims rode unrecorded."""

    ROUTES = SavePathTests.ROUTES

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name) / "tree"
        self.root.mkdir()
        write(self.root, "design/routes.yaml", self.ROUTES)
        write(self.root, "src/big.py", "x" * 5000)
        bank(
            self.root, CAP, {"path": "src/big.py", "bytes": 5000},
            {"path": "src/big.py"},
        )

    def _record_names(self):
        folder = self.root / baselinerecords.records_dir_rel(CAP, self.root)
        return sorted(path.name for path in folder.glob("*.json"))

    def _claim(self, kind, key, entry):
        record(
            self.root,
            CAP,
            {"baseline": CAP, "kind": kind, "key": key, "entry": entry},
        )

    def test_a_discharge_against_a_standing_claim_refuses_and_writes_nothing(self):
        # An earlier save's claim carries src/gone.py
        # standing; the file has since vanished, so this
        # save's payload drops the entry and its move is
        # the discharge the pairing refuses.
        self._claim(
            "bank",
            {"path": "src/gone.py"},
            {
                "path": "src/gone.py",
                "bytes": 4000,
                "raises": [
                    {"from": None, "to": 4000, "reason": "g", "issue": "#1"}
                ],
            },
        )
        write(self.root, "src/big.py", "x" * 5100)
        before = self._record_names()
        found = file_cap(
            self.root,
            save_baseline=CAP,
            allow_raise=("specimen growth", "#2550"),
        )
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["error"], "baseline-raise-refused")
        self.assertTrue(
            any(
                "cannot claim its move for path src/gone.py" in line
                for line in found.lines
            ),
            found.lines,
        )
        self.assertTrue(
            any("genuine conflict" in line for line in found.lines),
            found.lines,
        )
        # The refusal is whole: not even the claimable
        # growth on src/big.py was written.
        self.assertEqual(self._record_names(), before)
        # And the baseline still judges — no DEFECT was
        # manufactured by the write.
        judged = file_cap(self.root)
        self.assertNotIn("error", judged.fields)
        self.assertIn("baselined", judged.fields)

    def test_a_standing_move_against_a_discharge_claim_refuses(self):
        # The mirrored pairing: a discharge claim stands
        # for src/back.py, and the file stands over the
        # cap again, so the save's move carries it
        # standing against the claim that discharges it.
        self._claim("remove", {"path": "src/back.py"}, None)
        write(self.root, "src/back.py", "x" * 3000)
        before = self._record_names()
        found = file_cap(
            self.root,
            save_baseline=CAP,
            allow_raise=("specimen growth", "#2550"),
        )
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any(
                "cannot claim its move for path src/back.py" in line
                for line in found.lines
            ),
            found.lines,
        )
        self.assertEqual(self._record_names(), before)
        judged = file_cap(self.root)
        self.assertNotIn("error", judged.fields)

    def test_the_report_form_refuses_and_the_read_still_judges(self):
        # The flights' command form, end to end: the
        # baselines save over the pairing refuses, and a
        # later read judges the baseline (RAISE over the
        # unbanked growth) instead of the DEFECT the
        # unguarded write manufactured.
        from gameright.prove.baselinereport import baselines_report

        self._claim(
            "bank",
            {"path": "src/gone.py"},
            {
                "path": "src/gone.py",
                "bytes": 4000,
                "raises": [
                    {"from": None, "to": 4000, "reason": "g", "issue": "#1"}
                ],
            },
        )
        write(self.root, "src/big.py", "x" * 5100)
        before = self._record_names()
        refused = baselines_report(
            self.root,
            save=True,
            allowance=("specimen growth", "#2550"),
        )
        self.assertEqual(refused.status, "FAIL", refused.lines)
        self.assertEqual(refused.fields["file_cap"], "refused")
        self.assertEqual(self._record_names(), before)
        read = baselines_report(self.root)
        self.assertEqual(read.fields["file_cap"], "raise")
        self.assertNotIn("error", read.fields)


class SaveReadBackTests(unittest.TestCase):
    """Issue #2550, the read-back half: a save's written
    baseline is read back as the save's verification, and
    a read-back problem is the save's stated refusal —
    never a PASS reported over a state that does not
    stand as recorded. Both save stages dropped the
    problem the loader returned and reported success
    with it standing."""

    ROUTES = SavePathTests.ROUTES

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name) / "tree"
        self.root.mkdir()
        write(self.root, "design/routes.yaml", self.ROUTES)
        write(self.root, "src/big.py", "x" * 5000)
        bank(
            self.root, CAP, {"path": "src/big.py", "bytes": 5000},
            {"path": "src/big.py"},
        )

    def test_a_file_cap_save_whose_read_back_fails_does_not_report_success(self):
        with unittest.mock.patch(
            "gameright.prove.filecaprun.stage3._load_cap_baseline",
            return_value=(None, None, None, "specimen read-back problem"),
        ):
            found = file_cap(self.root, save_baseline=CAP)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["error"], "size-baseline-unreadable")
        self.assertTrue(
            any("could not be read back" in line for line in found.lines),
            found.lines,
        )
        self.assertTrue(
            any(
                "specimen read-back problem" in line
                for line in found.lines
            ),
            found.lines,
        )

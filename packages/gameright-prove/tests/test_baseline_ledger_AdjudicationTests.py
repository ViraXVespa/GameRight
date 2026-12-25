import json
from gameright.prove.baselinereport import baselines_report
from gameright.prove.baselines import assemble_ledger, ledger_base_problems
from gameright.prove.filecap import file_cap
from test_baseline_ledger_AssemblyTests import CAP, LEDGER, LedgerTreeTests, ledger_text, sized, write


class AdjudicationTests(LedgerTreeTests):
    def test_a_rose_entry_without_its_record_fails(self):
        base = self._bank_base()
        self._git("checkout", "-b", "feature")
        sized(self.root, "src/big.py", 200)
        # The baseline edited by hand: the entry rose and
        # no raise record stands on it anywhere.
        write(
            self.root, CAP,
            json.dumps([{"path": "src/big.py", "bytes": 200}]) + "\n",
        )
        self._commit_all("feature: big.py grows, baseline edited by hand")
        problems = ledger_base_problems(self.root, base)
        self.assertEqual(len(problems), 1)
        self.assertIn("rose from 150 bytes to 200 bytes", problems[0])
        self.assertIn("no record in design/baseline-growth.json", problems[0])
        # The assembly refuses on the same fact and
        # writes nothing.
        before = (self.root / LEDGER).read_bytes()
        appended, refused = assemble_ledger(self.root, base)
        self.assertEqual(appended, [])
        self.assertEqual(len(refused), 1)
        self.assertIn("no raise record standing on the entry", refused[0])
        self.assertEqual((self.root / LEDGER).read_bytes(), before)

    def test_a_record_without_its_move_fails(self):
        base = self._bank_base()
        self._git("checkout", "-b", "feature")
        records = self._ledger()
        records.append({
            "baseline": CAP,
            "path": "src/ghost.py",
            "from": 10,
            "to": 20,
            "reason": "a record ahead of its move",
            "issue": "#114",
        })
        write(self.root, LEDGER, ledger_text(records))
        self._commit_all("feature: a ledger record lands alone")
        problems = ledger_base_problems(self.root, base)
        self.assertEqual(len(problems), 1)
        self.assertIn("names no upward move", problems[0])
        appended, refused = assemble_ledger(self.root, base)
        self.assertEqual(appended, [])
        self.assertTrue(
            any("names no upward move" in line for line in refused),
            refused,
        )

    def test_the_history_is_append_only(self):
        base = self._bank_base()
        self._git("checkout", "-b", "feature")
        records = self._ledger()
        records[0] = {**records[0], "reason": "rewritten after the fact"}
        write(self.root, LEDGER, ledger_text(records))
        self._commit_all("feature: the seed record is edited")
        problems = ledger_base_problems(self.root, base)
        self.assertTrue(
            any(
                "edited or removed" in p and "append-only" in p
                for p in problems
            ),
            problems,
        )

    def test_a_malformed_added_record_cannot_stand(self):
        base = self._bank_base()
        self._grow_branch()
        records = self._ledger()
        records.append({
            "baseline": CAP,
            "path": "src/big.py",
            "from": 150,
            "to": 200,
            "reason": "",
            "issue": "#111",
        })
        write(self.root, LEDGER, ledger_text(records))
        self._commit_all("feature: a record with no reason")
        problems = ledger_base_problems(self.root, base)
        self.assertTrue(
            any("cannot stand: it states no reason" in p for p in problems),
            problems,
        )


class TwoLandingsTests(LedgerTreeTests):
    def test_two_landings_never_collide_on_the_tail(self):
        base = self._bank_base()
        # Landing A banks its growth and lands on main;
        # its record is assembled against the base.
        self._grow_branch()
        appended, problems = assemble_ledger(self.root, base)
        self.assertEqual(problems, [])
        self.assertEqual(len(appended), 1)
        self._commit_all("landing A: record assembled")
        self._git("checkout", "main")
        self._git("merge", "--no-ff", "-m", "land A", "feature")
        # Landing B, branched from the same base, banks a
        # different entry's growth; the merge-in conflicts
        # on the baseline and the landing derivation takes
        # it, then the assembly appends B's record beside
        # A's — neither landing ever carried the other's
        # tail, and the ledger holds both.
        self._git("checkout", "-b", "branch-b", base)
        sized(self.root, "src/other.py", 180)
        saved = file_cap(
            self.root, save_baseline=CAP,
            allow_raise=("beta entry", "#222"),
        )
        self.assertEqual(saved.status, "PASS", saved.lines)
        self._commit_all("branch B: other.py enters at 180")
        self._git("merge", "--no-commit", "--no-ff", "main", check=False)
        derived = baselines_report(
            self.root, save=True, landing_with="MERGE_HEAD"
        )
        self.assertEqual(derived.status, "PASS", derived.lines)
        self._commit_all("landing B: baseline derived at landing")
        landing_base = self._git("merge-base", base, "main").stdout.strip()
        self.assertEqual(landing_base, base)
        appended, problems = assemble_ledger(self.root, base)
        self.assertEqual(problems, [])
        self.assertEqual(len(appended), 1)
        self.assertEqual(appended[0]["path"], "src/other.py")
        records = self._ledger()
        self.assertEqual(
            [r["path"] for r in records],
            ["src/old.py", "src/big.py", "src/other.py"],
        )
        self.assertEqual(ledger_base_problems(self.root, base), [])
        again, problems = assemble_ledger(self.root, base)
        self.assertEqual((again, problems), ([], []))

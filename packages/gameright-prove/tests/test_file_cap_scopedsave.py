"""The scoped save (issue #2841): a save run from a change's
own tree judges against the union of the claims standing in
that change — the merge base's records, the change's own
side (HEAD with the working copy folded in), and the base
ref's records as they now stand — and mints only what the
union does not cover. The whole-tree form, which mints a
record for every grown entry in the tree under the running
change's pair, stands only where the weekly consolidation
act's charter invokes it by name: the baselines report's
whole-population invocation (issue #2887 — the report's
plain save is the scoped form; the whole-tree form is
named by whole_tree_save at the route and by
--whole-tree-save at the command).

The specimen geometry is DepthDriver's, read firsthand by
that desk: a long-lived change whose working baseline is
its fork point's copy, while the base side has since
banked growth of its own on another entry. The seat's save
used to harvest that entry under the seat's pair (131
records minted from one tree, 128 for files the change
never touched); the landing derivation over the same tree
minted exactly the change's own record. The two now read
the same."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from gameright.prove.prove import file_cap
from gameright.prove.baselinereport import baselines_report

from filecapbasekit import PY_ROUTES, git, sized, write

BASELINE = "design/file-cap-baseline.json"
R0 = {
    "from": 100,
    "to": 150,
    "reason": "the standing record",
    "issue": "#873",
}
R1 = {
    "from": 150,
    "to": 190,
    "reason": "a sibling landing's growth",
    "issue": "#999",
}
PAIR = ("the change's own growth, declared", "#2841")


class ScopedSaveTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        write(self.root, "design/routes.yaml", PY_ROUTES)
        write(
            self.root,
            "design/prove_rules.yaml",
            "checks:\n  file-cap:\n    change-base: moved-base\n",
        )
        git(self.root, "init", "-q")
        git(self.root, "config", "user.email", "test@example.com")
        git(self.root, "config", "user.name", "Test")

    def _commit_all(self, message: str) -> None:
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", message)

    def _head(self) -> str:
        import subprocess

        return subprocess.run(
            ["git", "-C", str(self.root), "rev-parse", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()

    def _write_baseline(self, records: list) -> None:
        write(self.root, BASELINE, json.dumps(records, indent=2) + "\n")

    def _baseline(self) -> list:
        return json.loads((self.root / BASELINE).read_text("utf-8"))

    def _entry(self, path: str) -> dict:
        for record in self._baseline():
            if record.get("path") == path:
                return record
        raise AssertionError(f"no entry for {path}")

    def _seat_tree(self) -> None:
        """The fork point records alpha and beta at 150; the
        base side then banks beta's growth to 190 under its
        own record and stands as the moved-base ref; the
        seat's tree carries beta's grown file with the fork
        point's baseline, and grows alpha — its own change —
        to 180, uncommitted."""
        sized(self.root, "src/alpha.py", 150)
        sized(self.root, "src/beta.py", 150)
        self._write_baseline(
            [
                {"path": "src/alpha.py", "bytes": 150},
                {"path": "src/beta.py", "bytes": 150, "raises": [R0]},
            ]
        )
        self._commit_all("the fork point")
        fork = self._head()
        sized(self.root, "src/beta.py", 190)
        self._write_baseline(
            [
                {"path": "src/alpha.py", "bytes": 150},
                {
                    "path": "src/beta.py",
                    "bytes": 190,
                    "raises": [R0, R1],
                },
            ]
        )
        self._commit_all("the base banks beta's growth")
        git(self.root, "branch", "moved-base")
        git(self.root, "checkout", "-q", fork)
        git(self.root, "checkout", "moved-base", "--", "src/beta.py")
        sized(self.root, "src/alpha.py", 180)

    def test_a_seat_save_mints_only_the_changes_own_records(self):
        self._seat_tree()
        found = file_cap(
            self.root, save_baseline=BASELINE, allow_raise=PAIR
        )
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields.get("save_form"), "scoped")
        alpha = self._entry("src/alpha.py")
        self.assertEqual(alpha["bytes"], 180)
        self.assertEqual(len(alpha["raises"]), 1)
        self.assertEqual(alpha["raises"][0]["from"], 150)
        self.assertEqual(alpha["raises"][0]["to"], 180)
        self.assertEqual(alpha["raises"][0]["issue"], "#2841")
        beta = self._entry("src/beta.py")
        self.assertEqual(beta["bytes"], 190)
        # Beta's growth stands under the base side's own
        # record, carried from the union — the save mints
        # nothing for a file the change never touched.
        self.assertEqual(beta["raises"], [R0, R1])

    def test_the_report_save_under_a_pair_is_the_scoped_form(self):
        # Issue #2887: the baselines report's plain save —
        # the invocation a seat runs under its change's
        # raise pair — is the scoped form, not the weekly
        # act's whole-population write. The two specimens
        # on the card (DD #3080, DD #3167) ran exactly this
        # invocation and got the population.
        self._seat_tree()
        banked = baselines_report(self.root, save=True, allowance=PAIR)
        self.assertEqual(banked.status, "PASS", banked.lines)
        self.assertEqual(banked.fields.get("save_form"), "scoped")
        self.assertTrue(
            any(
                line.startswith("save form: scoped")
                for line in banked.lines
            ),
            banked.lines,
        )
        alpha = self._entry("src/alpha.py")
        self.assertEqual(alpha["bytes"], 180)
        self.assertEqual(len(alpha["raises"]), 1)
        self.assertEqual(alpha["raises"][0]["issue"], "#2841")
        beta = self._entry("src/beta.py")
        self.assertEqual(beta["bytes"], 190)
        # Beta's growth stands under the base side's own
        # records, as at the check's own save: the report's
        # scoped save mints nothing under the pair for a
        # file the change never touched.
        self.assertEqual(beta["raises"], [R0, R1])

    def test_the_weekly_acts_save_keeps_the_whole_tree_form(self):
        self._seat_tree()
        banked = baselines_report(
            self.root, save=True, allowance=PAIR, whole_tree_save=True
        )
        self.assertEqual(banked.status, "PASS", banked.lines)
        # The whole-population form is named in the act's
        # own output (issue #2887): the field and the line
        # read differently from the scoped form's.
        self.assertEqual(banked.fields.get("save_form"), "whole-tree")
        self.assertTrue(
            any(
                line.startswith("save form: whole-tree")
                for line in banked.lines
            ),
            banked.lines,
        )
        beta = self._entry("src/beta.py")
        self.assertEqual(beta["bytes"], 190)
        minted = [
            record
            for record in beta["raises"]
            if record.get("issue") == "#2841"
        ]
        # The chartered invocation judges against the
        # working baseline alone: beta's growth mints under
        # the act's own pair, as the whole-tree form stands.
        self.assertEqual(len(minted), 1)
        self.assertEqual(minted[0]["from"], 150)
        self.assertEqual(minted[0]["to"], 190)

    def test_an_unreadable_change_base_refuses_the_seat_save(self):
        self._seat_tree()
        write(
            self.root,
            "design/prove_rules.yaml",
            "checks:\n  file-cap:\n    change-base: no-such-ref\n",
        )
        before = (self.root / BASELINE).read_text("utf-8")
        found = file_cap(
            self.root, save_baseline=BASELINE, allow_raise=PAIR
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(
            found.fields["error"], "change-claims-unreadable"
        )
        self.assertEqual(
            (self.root / BASELINE).read_text("utf-8"), before
        )


class WholeTreeFlagBoundaryTests(unittest.TestCase):
    """The command boundary's refusals for --whole-tree-save
    (issue #2887): the whole-population form is named, and
    the naming refuses where it selects nothing or doubles
    a form — before any write."""

    def _ctx(self, **over):
        from types import SimpleNamespace

        args = SimpleNamespace(
            root=None,
            save=False,
            allow_raise=None,
            raise_issue=None,
            render=False,
            landing_with=None,
            all=False,
            check=None,
            assemble_ledger=None,
            ledger_base=None,
            whole_tree_save=False,
        )
        for key, value in over.items():
            setattr(args, key, value)
        return SimpleNamespace(args=args, out=[])

    def test_whole_tree_save_without_save_refuses(self):
        from gameright.prove.baselinecmd import baselines_cmd

        status, fields = baselines_cmd(self._ctx(whole_tree_save=True))
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "whole-tree-save-without-save")

    def test_whole_tree_save_with_landing_refuses(self):
        from gameright.prove.baselinecmd import baselines_cmd

        status, fields = baselines_cmd(
            self._ctx(save=True, whole_tree_save=True, landing_with="HEAD")
        )
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "whole-tree-save-with-landing")


RECORDS_PAIR = ("the change's own growth, declared", "#2887")
POPULATION = ("src/alpha.py", "src/beta.py", "src/gamma.py", "src/delta.py")


class RecordsPopulationTests(unittest.TestCase):
    """Issue #2887's acceptance specimen, over a records
    population composed for it (never a live baseline): the
    baseline stands as chained records — one file per entry
    under the records directory — in the seat geometry of
    ScopedSaveTests. A scoped save through the baselines
    report's route leaves every standing record outside the
    pair byte-identical and writes only the pair's claim;
    the whole-population form, invoked by name, writes the
    population's moves under the pair and names itself."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        write(self.root, "design/routes.yaml", PY_ROUTES)
        write(
            self.root,
            "design/prove_rules.yaml",
            "checks:\n  file-cap:\n    change-base: moved-base\n",
        )
        git(self.root, "init", "-q")
        git(self.root, "config", "user.email", "test@example.com")
        git(self.root, "config", "user.name", "Test")

    def _commit_all(self, message: str) -> None:
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", message)

    def _head(self) -> str:
        import subprocess

        return subprocess.run(
            ["git", "-C", str(self.root), "rev-parse", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()

    def _records_dir(self) -> Path:
        from gameright.prove import baselinerecords

        return self.root / baselinerecords.records_dir_rel(BASELINE, self.root)

    def _snapshot(self) -> dict[str, bytes]:
        folder = self._records_dir()
        return {
            path.name: path.read_bytes()
            for path in sorted(folder.iterdir())
            if path.is_file()
        }

    def _seat_records_tree(self) -> None:
        """The fork point banks every population entry at
        150 as a chained record (beta's carrying R0); the
        base side then banks beta's growth to 190 under its
        own raise record and stands as moved-base; the
        seat's tree carries beta's grown file with the fork
        point's records, and grows alpha — its own change —
        to 180, uncommitted."""
        from test_baselinerecords_FoldTests import bank, record

        from gameright.prove import baselinerecords

        banked = {}
        for path in POPULATION:
            sized(self.root, path, 150)
            entry = {"path": path, "bytes": 150}
            if path == "src/beta.py":
                entry["raises"] = [R0]
            banked[path] = bank(self.root, BASELINE, entry, {"path": path})
        self._commit_all("the fork point")
        fork = self._head()
        sized(self.root, "src/beta.py", 190)
        record(
            self.root,
            BASELINE,
            {
                "baseline": BASELINE,
                "kind": "raise",
                "key": {"path": "src/beta.py"},
                "after": [baselinerecords.record_digest(banked["src/beta.py"])],
                "entry": {
                    "path": "src/beta.py",
                    "bytes": 190,
                    "raises": [R0, R1],
                },
            },
        )
        self._commit_all("the base banks beta's growth")
        git(self.root, "branch", "moved-base")
        git(self.root, "checkout", "-q", fork)
        git(self.root, "checkout", "moved-base", "--", "src/beta.py")
        sized(self.root, "src/alpha.py", 180)

    def _new_records(self, before: dict[str, bytes]) -> list[dict]:
        after = self._snapshot()
        return [
            json.loads(text)
            for name, text in after.items()
            if name not in before
        ]

    def _assert_standing_untouched(self, before: dict[str, bytes]) -> None:
        after = self._snapshot()
        for name, text in before.items():
            self.assertIn(name, after)
            self.assertEqual(after[name], text, name)

    def test_a_scoped_save_leaves_the_population_byte_identical(self):
        self._seat_records_tree()
        before = self._snapshot()
        self.assertEqual(len(before), len(POPULATION))
        banked = baselines_report(
            self.root, save=True, allowance=RECORDS_PAIR
        )
        self.assertEqual(banked.status, "PASS", banked.lines)
        self.assertEqual(banked.fields.get("save_form"), "scoped")
        # Every standing record outside the pair stands
        # byte-identical; nothing was moved, nothing pruned.
        self._assert_standing_untouched(before)
        new = self._new_records(before)
        # The additions are claims (no "after": unchained),
        # and the pair's own claim stands among them — for
        # alpha, the change's entry, under the pair.
        self.assertTrue(new)
        for claim in new:
            self.assertNotIn("after", claim)
        alpha = [
            claim for claim in new
            if claim["key"] == {"path": "src/alpha.py"}
        ]
        self.assertEqual(len(alpha), 1)
        self.assertEqual(alpha[0]["entry"]["bytes"], 180)
        self.assertEqual(
            alpha[0]["entry"]["raises"],
            [
                {
                    "from": 150,
                    "to": 180,
                    "reason": RECORDS_PAIR[0],
                    "issue": "#2887",
                }
            ],
        )
        # No record minted under the pair names an entry
        # the change never touched, and the untouched
        # population (gamma, delta) gains no file at all.
        for claim in new:
            for raise_record in (claim.get("entry") or {}).get("raises", []):
                if raise_record.get("issue") == "#2887":
                    self.assertEqual(claim["key"], {"path": "src/alpha.py"})
            self.assertNotIn(
                claim["key"],
                ({"path": "src/gamma.py"}, {"path": "src/delta.py"}),
            )
        # The derivation's union carry stands as exactly
        # one further claim (issue #2887's priced specimen):
        # beta's entry restated verbatim from the base
        # side's own records — the base's own raises under
        # the base's own issues, nothing minted under this
        # pair. It is load-bearing, not leakage: without it
        # the seat tree's own fold would read beta's banked
        # growth as unrecorded, and the report's re-judgement
        # could not stand CURRENT — the records form of the
        # carry ScopedSaveTests asserts in the baseline's
        # own span.
        self.assertEqual(len(new), 2)
        beta = [
            claim for claim in new
            if claim["key"] == {"path": "src/beta.py"}
        ]
        self.assertEqual(len(beta), 1)
        self.assertEqual(
            beta[0]["entry"],
            {"path": "src/beta.py", "bytes": 190, "raises": [R0, R1]},
        )

    def test_the_whole_tree_form_writes_the_population_and_names_itself(self):
        self._seat_records_tree()
        before = self._snapshot()
        banked = baselines_report(
            self.root,
            save=True,
            allowance=RECORDS_PAIR,
            whole_tree_save=True,
        )
        self.assertEqual(banked.status, "PASS", banked.lines)
        self.assertEqual(banked.fields.get("save_form"), "whole-tree")
        self.assertTrue(
            any(
                line.startswith("save form: whole-tree")
                for line in banked.lines
            ),
            banked.lines,
        )
        self._assert_standing_untouched(before)
        new = self._new_records(before)
        # Judged against the working records alone, beta's
        # growth mints under the act's own pair — the
        # whole-population write the scoped form refuses.
        beta = [
            claim for claim in new
            if claim["key"] == {"path": "src/beta.py"}
        ]
        self.assertEqual(len(beta), 1)
        self.assertEqual(beta[0]["entry"]["bytes"], 190)
        self.assertEqual(
            beta[0]["entry"]["raises"],
            [
                R0,
                {
                    "from": 150,
                    "to": 190,
                    "reason": RECORDS_PAIR[0],
                    "issue": "#2887",
                },
            ],
        )


if __name__ == "__main__":
    unittest.main()

from sweepretirekit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from gameright.core import retirecollect, retireverify, retirewatch
from gameright.core.retireverify import Evidence, disposition
from sweepretirekit import RepoFixture, git, run_handler


class TableTests(unittest.TestCase):
    """The pure table's precedence: disqualified facts
    outrank unmerged work; unreadable outranks all."""

    def base(self, **kw):
        ev = Evidence(path="/x", name="x", kind="git", branch="b",
                      head="abc", main_ref="origin/main",
                      head_in_main=True, commits_not_in_main=0,
                      unpushed=0, open_prs=[], process_pids=[])
        for key, value in kw.items():
            setattr(ev, key, value)
        return ev

    def test_unreadable_outranks_everything(self):
        ev = self.base(kind="unreadable", unreadable="boom",
                       process_pids=[1], modified=3)
        cls, reason = disposition(ev)
        self.assertEqual(cls, retireverify.DISQUALIFIED)
        self.assertIn("state unreadable", reason)

    def test_process_ref_outranks_dirty(self):
        ev = self.base(process_pids=[9], modified=3)
        cls, reason = disposition(ev)
        self.assertEqual(cls, retireverify.DISQUALIFIED)
        self.assertIn("live process", reason)

    def test_consumer_ref_outranks_unmerged(self):
        ev = self.base(consumer_config_refs=["/s/tool.py"],
                       head_in_main=False, commits_not_in_main=2)
        cls, _ = disposition(ev)
        self.assertEqual(cls, retireverify.DISQUALIFIED)


class ProcessTableTests(unittest.TestCase):
    def test_supplied_table_parses_and_matches(self):
        with tempfile.TemporaryDirectory() as tmp:
            table = Path(tmp) / "table.tsv"
            table.write_text(
                "101\t/work/tree\tvim file\n"
                "102\t/elsewhere\tsleep 1\n"
                "junk row\n"
                "103\t/\teditor /work/tree/deep/f\n")
            rows = retirewatch.read_process_table(table)
        self.assertEqual(len(rows), 3)
        self.assertEqual(
            retirewatch.process_refs(rows, "/work/tree"),
            [101, 103])

    def test_no_table_anywhere_reads_none(self):
        with mock.patch.object(retirewatch.os.path, "isdir",
                               return_value=False), \
                mock.patch.object(retirewatch, "_native_rows", return_value=None):
            self.assertIsNone(retirewatch.read_process_table())


class ConsumerScanTests(unittest.TestCase):
    def test_catalogue_and_self_are_not_consumers(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cand = root / "cand"
            cand.mkdir()
            (cand / "own.py").write_text('X = "/cand"\n')
            surfaces = root / "surfaces"
            surfaces.mkdir()
            (surfaces / "INDEX.md").write_text("cand\n")
            (surfaces / "INDEX.json").write_text('{"cand": 1}\n')
            refs = retirewatch.consumer_refs(
                ["cand"], [surfaces, cand], [cand])
        self.assertEqual(refs["cand"], ([], []))


class HandlerTests(RepoFixture):
    def test_no_paths_refuses(self):
        (status, fields), _ = run_handler()
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "no-paths")

    def test_missing_consumer_root_refuses(self):
        (status, fields), _ = run_handler(
            paths=str(self.candidate),
            consumer_root=str(self.root / "nope"))
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "consumer-root-missing")

    def test_safe_specimen_passes_with_counts(self):
        git(self.candidate, "checkout", "-b", "done")
        with mock.patch("gameright.core.found._gh_json",
                        return_value=[]):
            (status, fields), ctx = run_handler(
                paths=str(self.candidate))
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["verified"], 1)
        self.assertEqual(fields["safe_to_remove"], 1)
        self.assertTrue(any("disposition: safe-to-remove" in ln
                            for ln in ctx.out.lines))


if __name__ == "__main__":
    unittest.main()

"""The worktree assignment pool (GR #1731): the
derivation's rules and the journal forms that carry
them — the journal layer's own read of its historical
pool events, standing as that layer stands.

The rule specimens judge `worktreepool.pool_change`
and `worktreepool.fold_pool` pure: a prepared tree
stands free; an assignment holds it; a second worker's
assignment does not displace the live hold; a release
by a non-holder changes nothing; preparation never
frees a held tree; a quarantine strikes the row. The
journal specimens judge the carried form: an append
projects the row in its transaction — carried here by
the in-memory journal fake (fakejournalkit), the
stores themselves standing archived (GR #2037); the
prime and JSONL-fold specimens judged the stores' own
forms and archived with them. The pool's acts
themselves — prepare,
release, cycle, and the draw that takes what they
stand — are judged on the domain layer in
`test_domainpool` (GR #1958, where the acts moved).
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import worktreepool  # noqa: E402
from gameright.signal.envelope import make_event  # noqa: E402
from fakejournalkit import FakeJournal  # noqa: E402

T0 = 1_000_000.0
P1 = "/trees/GameRight/pool-1"
P2 = "/trees/GameRight/pool-2"


def env(kind, at=T0, worker="", path=P1, branch="",
        expires=0.0, repo="GameRight"):
    refs = {"worktree": path}
    if branch:
        refs["branch"] = branch
    if expires:
        refs["expires_at"] = expires
    return make_event(
        kind, occurred_at=at, observed_at=at,
        provenance="reported",
        source_key=f"t:{kind}:{at}:{path}:{worker}",
        ingress="test", repo=repo, worker=worker,
        sub_contact="GameRight", refs=refs,
        summary=f"{kind} specimen",
    ).to_dict()


class PoolChangeRuleTests(unittest.TestCase):
    def test_a_prepared_tree_stands_free(self):
        change = worktreepool.pool_change(env("worktree.prepared"))
        self.assertIsNotNone(change)
        self.assertEqual(change.action, "prepared")
        rows = worktreepool.fold_pool([env("worktree.prepared")])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["worker"], "")

    def test_an_event_naming_no_tree_effects_nothing(self):
        bare = env("worktree.prepared")
        bare["refs"] = {}
        self.assertIsNone(worktreepool.pool_change(bare))
        self.assertIsNone(worktreepool.pool_change(
            env("worker.started", worker="seat-a")))

    def test_the_fold_holds_the_first_live_hold(self):
        rows = worktreepool.fold_pool([
            env("worktree.prepared"),
            env("worktree.assigned", worker="seat-a",
                branch="seat/a", expires=T0 + 7200),
            env("worktree.assigned", at=T0 + 1, worker="seat-b",
                branch="seat/b", expires=T0 + 7200),
        ])
        self.assertEqual(rows[0]["worker"], "seat-a")
        self.assertEqual(rows[0]["branch"], "seat/a")

    def test_a_release_by_a_non_holder_changes_nothing(self):
        rows = worktreepool.fold_pool([
            env("worktree.prepared"),
            env("worktree.assigned", worker="seat-a",
                branch="seat/a"),
            env("worktree.released", at=T0 + 1, worker="seat-b"),
        ])
        self.assertEqual(rows[0]["worker"], "seat-a")
        rows = worktreepool.fold_pool([
            env("worktree.prepared"),
            env("worktree.assigned", worker="seat-a",
                branch="seat/a"),
            env("worktree.released", at=T0 + 1, worker="seat-a"),
        ])
        self.assertEqual(rows[0]["worker"], "")

    def test_preparation_never_frees_a_held_tree(self):
        rows = worktreepool.fold_pool([
            env("worktree.prepared"),
            env("worktree.assigned", worker="seat-a",
                branch="seat/a"),
            env("worktree.prepared", at=T0 + 5),
        ])
        self.assertEqual(rows[0]["worker"], "seat-a")

    def test_a_quarantine_strikes_the_row(self):
        rows = worktreepool.fold_pool([
            env("worktree.prepared"),
            env("worktree.prepared", path=P2),
            env("worktree.quarantined", at=T0 + 5),
        ])
        self.assertEqual([r["path"] for r in rows], [P2])


class SlotFormTests(unittest.TestCase):
    """The slot form's geometry and configuration
    (GR #2361): the arrangement is the stock's count
    where one is configured; a slot's paths name its
    tree, install, and scratch; the config file's
    ``seats`` figure loads as the arrangement."""

    def _pool(self, **kw):
        return worktreepool.RepoPool(
            repo="GameRight", clone="/clone",
            pool_root="/trees/GameRight", **kw)

    def test_the_arrangement_is_the_stock_count(self):
        self.assertEqual(self._pool(size=2).stock, 2)
        self.assertEqual(self._pool(size=2, seats=7).stock, 7)
        self.assertEqual(self._pool(size=2, seats=0).stock, 2)

    def test_a_slots_paths_name_its_storage(self):
        pool = self._pool()
        self.assertEqual(pool.slot_dir(3), "/trees/GameRight/slot-3")
        self.assertEqual(pool.slot_tree(3),
                         "/trees/GameRight/slot-3/tree")
        self.assertEqual(pool.slot_venv(3),
                         "/trees/GameRight/slot-3/venv")
        self.assertEqual(pool.slot_scratch(3),
                         "/trees/GameRight/slot-3/scratch")
        self.assertEqual(pool.slot_number(pool.slot_tree(3)), 3)
        self.assertEqual(pool.slot_number(pool.slot_dir(3)), 3)
        self.assertIsNone(pool.slot_number("/trees/GameRight/pool-1"))
        self.assertIsNone(
            pool.slot_number("/trees/GameRight/some-course"))
        self.assertIsNone(pool.slot_number("/elsewhere/slot-1/tree"))

    def test_the_config_file_loads_the_arrangement(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pools.json"
            path.write_text(
                '{"repos": {"GameRight": {"seats": 5}}}')
            config = worktreepool.load_config(path, tmp)
        self.assertEqual(config.repo("GameRight").seats, 5)
        self.assertEqual(config.repo("GameRight").stock, 5)

    def test_a_missing_workspace_root_refuses_in_plain_words(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "no-such-workspace"
            with self.assertRaises(
                    worktreepool.PoolRefusal) as raised:
                worktreepool.load_config(None, missing)
        self.assertIn(str(missing), str(raised.exception))
        self.assertIn("--workspace", str(raised.exception))


class CarriedPoolTests(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.path = Path(self._tmpdir.name) / "journal.db"
        self.journal = FakeJournal(self.path)

    def tearDown(self):
        self.journal.close()
        self._tmpdir.cleanup()

    def _append(self, kind, at, worker="", path=P1, branch=""):
        self.journal.append(make_event(
            kind, occurred_at=at, observed_at=at,
            provenance="reported",
            source_key=f"j:{kind}:{at}:{path}:{worker}",
            ingress="test", repo="GameRight", worker=worker,
            sub_contact="GameRight",
            refs={"worktree": path,
                  **({"branch": branch} if branch else {})},
            summary=f"{kind} specimen",
        ))

    def test_an_append_projects_the_pool_in_its_transaction(self):
        self._append("worktree.prepared", T0)
        rows = self.journal.standing_worktrees()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["worker"], "")
        self._append("worktree.assigned", T0 + 1,
                     worker="seat-a", branch="seat/a")
        rows = self.journal.standing_worktrees()
        self.assertEqual(rows[0]["worker"], "seat-a")
        self._append("worktree.released", T0 + 2, worker="seat-a")
        rows = self.journal.standing_worktrees()
        self.assertEqual(rows[0]["worker"], "")
if __name__ == "__main__":
    unittest.main()

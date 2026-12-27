"""Worktrees born at dispatch (GR #2246): the
dispatch act — ``domaindispatch.create_course_tree``,
and the ``signal emit started --course`` binding that
carries it — over a real Postgres server and a scratch
repo. The dispatch borns the course's branch and tree
in one git act and the queue row records the take; a
second dispatch of the same course reads its own act
back; a standing foreign branch and a tree standing
off the act each refuse in plain words.
"""

from __future__ import annotations

import io
import os
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import cli  # noqa: E402
from gameright.signal import domaindispatch  # noqa: E402
from test_domainpool import (  # noqa: E402
    REPO, WorktreeQueueWorld, _git,
)


class DispatchTreeTests(WorktreeQueueWorld):
    """The act itself, over the scratch world."""

    def _dispatch(self, course, worker="seat-a"):
        return domaindispatch.create_course_tree(
            self.db, repo=REPO, course=course,
            worker=worker, at=self.now, config=self.config)

    def test_the_dispatch_borns_the_tree_and_records_the_take(self):
        tree = self._dispatch("specimen-course")
        self.assertTrue(tree["created"])
        path = Path(tree["path"])
        self.assertTrue(path.is_dir())
        out = _git("branch", "--show-current", cwd=path)
        self.assertEqual(out.stdout.strip(), "seat/specimen-course")
        out = _git("status", "--porcelain", cwd=path)
        self.assertEqual(out.stdout.strip(), "")
        rows = self._queue_rows()
        self.assertEqual(len(rows), 1)
        name, _path, state = rows[0]
        self.assertEqual(name, "specimen-course")
        self.assertEqual(state, "taken")
        taken_at = self.db.execute(
            "SELECT taken_at FROM worktree_queue").fetchone()[0]
        self.assertIsNotNone(taken_at)

    def test_a_second_dispatch_reads_its_own_act_back(self):
        first = self._dispatch("standing-course")
        second = self._dispatch("standing-course")
        self.assertTrue(first["created"])
        self.assertFalse(second["created"])
        self.assertEqual(first["path"], second["path"])
        self.assertEqual(len(self._queue_rows()), 1)

    def test_a_standing_foreign_branch_refuses(self):
        _git("branch", "seat/clashing-course", "origin/main",
             cwd=self.clone)
        with self.assertRaises(domaindispatch.DispatchRefusal) as got:
            self._dispatch("clashing-course")
        self.assertIn("seat/clashing-course", str(got.exception))
        self.assertEqual(self._queue_rows(), [])

    def test_a_tree_standing_off_the_act_refuses(self):
        path = self.pool_root / "hand-course"
        _git("worktree", "add", "-b", "seat/other-course",
             str(path), "origin/main", cwd=self.clone)
        with self.assertRaises(domaindispatch.DispatchRefusal):
            self._dispatch("hand-course")


class DispatchEmissionTests(WorktreeQueueWorld):
    """The binding: a started emission naming a course
    borns its tree in the act, through the real CLI
    surface, the world standing in the house's shape —
    a home whose workspace holds the clone and the
    worktrees bucket."""

    def setUp(self):
        super().setUp()
        self._old_home = os.environ.get("HOME")
        self._old_dsn = os.environ.get("GAMERIGHT_DOMAIN_DSN")
        home = Path(self._tmpdir.name) / "home"
        workspace = home / "workspace"
        workspace.mkdir(parents=True)
        (workspace / "worktrees").mkdir()
        clone = workspace / "GameRight"
        _git("clone", str(self.origin), str(clone),
             cwd=Path(self._tmpdir.name))
        os.environ["HOME"] = str(home)
        os.environ["GAMERIGHT_DOMAIN_DSN"] = self.dsn

    def tearDown(self):
        if self._old_home is None:
            os.environ.pop("HOME", None)
        else:
            os.environ["HOME"] = self._old_home
        if self._old_dsn is None:
            os.environ.pop("GAMERIGHT_DOMAIN_DSN", None)
        else:
            os.environ["GAMERIGHT_DOMAIN_DSN"] = self._old_dsn
        super().tearDown()

    def test_a_started_emission_borns_the_course_tree(self):
        emissions = Path(self._tmpdir.name) / "emissions.jsonl"
        stream = io.StringIO()
        code = cli.main(
            ["signal", "emit", "started",
             "--worker", "seat-a", "--issue", "GameRight#2246",
             "--desk", "GameRight",
             "--line", "a specimen dispatch",
             "--course", "emit-course",
             "--file", str(emissions)],
            stream=stream, log_root=Path(self._tmpdir.name))
        out = stream.getvalue()
        self.assertEqual(code, 0, out)
        self.assertIn("dispatch tree:", out)
        home = Path(self._tmpdir.name) / "home"
        tree = home / "workspace" / "worktrees" / "GameRight" \
            / "emit-course"
        self.assertTrue(tree.is_dir())
        branch = _git("branch", "--show-current", cwd=tree)
        self.assertEqual(branch.stdout.strip(), "seat/emit-course")
        rows = self._queue_rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][0], "emit-course")
        self.assertEqual(rows[0][2], "taken")
        self.assertIn('"started"', emissions.read_text())


if __name__ == "__main__":
    unittest.main()

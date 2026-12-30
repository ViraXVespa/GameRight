"""The emission derives its course (GR #2790): a
``started`` emission naming no course takes its
tree in the act where the worker id carries the
course form — the desk's standing dispatch form,
which names the worker and the issue and no
course. An explicit course wins over the derived
one; a read-only worker (the Audit form, which
takes no tree) derives nothing; an id carrying no
course form emits exactly as before.
"""

from __future__ import annotations

import os
import sys
import types
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.emit.run import _course_from_worker, run_emit  # noqa: E402
from emitcommandkit import SpecimenServe, specimen_surface  # noqa: E402
from test_domainpool import REPO, WorktreeQueueWorld, _git  # noqa: E402


class CourseFormTests(unittest.TestCase):
    """The derivation's shape, read off the id alone."""

    def test_a_course_form_id_derives_its_course(self):
        self.assertEqual(
            _course_from_worker("gr-2790-worktree-queue-feed"),
            "2790-worktree-queue-feed")
        self.assertEqual(
            _course_from_worker("gr-2246-queue-design-home"),
            "2246-queue-design-home")

    def test_an_id_without_the_course_form_derives_nothing(self):
        for worker_id in ("main", "gr-watch", "seat-a",
                          "gr-2790", "gr-2790-", ""):
            self.assertEqual(_course_from_worker(worker_id), "")


class DerivedTakeTests(WorktreeQueueWorld):
    """The derived take, over the scratch world: the
    emission's own act, its DSN naming the scratch
    database, its workspace the scratch root."""

    def setUp(self):
        super().setUp()
        self._dsn_before = os.environ.get("GAMERIGHT_DOMAIN_DSN")
        os.environ["GAMERIGHT_DOMAIN_DSN"] = self.dsn
        self.workspace = str(Path(self.clone).parent)
        # The carriage (GR #2820): a specimen serve
        # standing and a specimen surface store the
        # emission's signing resolves — the publish
        # lands on the specimen, and the take stands
        # on the scratch layer as before.
        self.serve = SpecimenServe()
        xdg = Path(self._tmpdir.name) / "xdg"
        specimen_surface(xdg, self.serve.url)
        self._xdg_before = os.environ.get("XDG_CONFIG_HOME")
        os.environ["XDG_CONFIG_HOME"] = str(xdg)

    def tearDown(self):
        if self._xdg_before is None:
            os.environ.pop("XDG_CONFIG_HOME", None)
        else:
            os.environ["XDG_CONFIG_HOME"] = self._xdg_before
        self.serve.stop()
        if self._dsn_before is None:
            os.environ.pop("GAMERIGHT_DOMAIN_DSN", None)
        else:
            os.environ["GAMERIGHT_DOMAIN_DSN"] = self._dsn_before
        super().tearDown()

    def _emit_started(self, worker, **overrides):
        args = types.SimpleNamespace(
            kind="started", worker=worker, issue=f"{REPO}#2790",
            desk="GameRight", line="specimen dispatch stands",
            course="", readonly=False, repo=REPO,
            workspace=self.workspace, deployment="",
            file="")
        for key, value in overrides.items():
            setattr(args, key, value)
        return run_emit(args)

    def test_a_started_emission_takes_its_tree_on_the_derived_course(self):
        found = self._emit_started("gr-2790-derived-course")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["course"], "2790-derived-course")
        tree = Path(found.fields["tree"])
        self.assertTrue(tree.is_dir())
        out = _git("branch", "--show-current", cwd=tree)
        self.assertEqual(out.stdout.strip(), "seat/2790-derived-course")
        rows = self.db.execute(
            "SELECT state, worker FROM worktree_queue"
            " WHERE name = '2790-derived-course'",
        ).fetchall()
        self.assertEqual(rows, [("taken", "gr-2790-derived-course")])

    def test_an_explicit_course_wins_over_the_derived_one(self):
        found = self._emit_started(
            "gr-2790-derived-course", course="named-course")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["course"], "named-course")
        rows = self.db.execute(
            "SELECT name FROM worktree_queue WHERE state = 'taken'",
        ).fetchall()
        self.assertEqual(rows, [("named-course",)])

    def test_a_readonly_worker_derives_nothing(self):
        found = self._emit_started(
            "gr-2790-derived-course", readonly=True)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertNotIn("course", found.fields)
        self.assertEqual(self._queue_rows(), [])

    def test_an_id_without_the_course_form_emits_as_before(self):
        found = self._emit_started("gr-watch")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertNotIn("course", found.fields)
        self.assertEqual(self._queue_rows(), [])


if __name__ == "__main__":
    unittest.main()

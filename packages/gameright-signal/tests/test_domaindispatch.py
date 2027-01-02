"""The dispatch's tree act (GR #2246):
``domaindispatch.create_course_tree``, and the
``signal emit started --course`` binding that carries
it — over a real Postgres server and a scratch repo.
The dispatch takes a prepared tree from the pool and
binds it to its course in its slot (GR #2361's slot
form: the row re-keyed at the slot tree's own path,
the slot named in the return, the Job linked where
one stands); the pool's slots stand ready behind
the take; a prepared tree that cannot verify is
quarantined and the next taken; where the pool
stands empty the dispatch-born creation stands as
the fallback; a second dispatch of the same course
reads its own act back; a standing foreign branch
and a tree standing off the act each refuse in
plain words.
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
from gameright.signal import (  # noqa: E402
    domaindispatch, domainassign, domainpool,
)
from emitcommandkit import SpecimenServe, specimen_surface  # noqa: E402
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


class DispatchTakeTests(WorktreeQueueWorld):
    """The take: the pool's prepared tree, bound to
    its course in the dispatch act."""

    def _dispatch(self, course, worker="seat-a"):
        return domaindispatch.create_course_tree(
            self.db, repo=REPO, course=course,
            worker=worker, at=self.now, config=self.config)

    def _standing(self):
        return domainpool.read_queue(self.db, REPO)

    def test_the_dispatch_takes_a_prepped_tree_and_binds_it(self):
        self.pool.prepare(REPO, self.now)
        tree = self._dispatch("taken-course")
        self.assertTrue(tree["created"])
        self.assertTrue(tree["took"])
        path = Path(tree["path"])
        self.assertTrue(path.is_dir())
        out = _git("branch", "--show-current", cwd=path)
        self.assertEqual(out.stdout.strip(), "seat/taken-course")
        out = _git("status", "--porcelain", cwd=path)
        self.assertEqual(out.stdout.strip(), "")
        # The slot form (GR #2361): the tree stands in
        # its slot, bound in place — the slot dir the
        # take names, its tree the row's path, the
        # second slot standing ready behind it.
        slot = self.pool_root / "slot-1"
        self.assertEqual(path, slot / "tree")
        self.assertEqual(tree["slot"], str(slot))
        self.assertTrue((self.pool_root / "slot-2").is_dir())
        standing = self._standing()
        taken = [r for r in standing if r["state"] == "taken"]
        prepped = [r for r in standing if r["state"] == "prepped"]
        self.assertEqual(len(taken), 1)
        self.assertEqual(taken[0]["name"], "taken-course")
        self.assertEqual(taken[0]["path"], str(path))
        self.assertIsNotNone(taken[0]["taken_at"])
        self.assertIsNone(taken[0]["job_id"])
        self.assertEqual([r["name"] for r in prepped], ["slot-2"])

    def test_the_take_links_the_workers_open_job(self):
        seat, _repo, issue = self._seat_world()
        self.pool.prepare(REPO, self.now)
        # The link is the Job's own act's statement
        # (GR #3191, on GR #3182's verdict): the Job's
        # record names the row it will hold — the
        # assignment draw's form — and the binding
        # honors that link and no ambient other.
        prepped = self.db.execute(
            "SELECT id FROM worktree_queue"
            " WHERE state = 'prepped'"
            " ORDER BY prepped_at, id LIMIT 1").fetchone()[0]
        job = self.db.execute(
            "INSERT INTO work_records (worker_id, issue_id,"
            " desk, door, worktree_queue_id)"
            " VALUES (%s, %s, 'GameRight', '', %s)"
            " RETURNING id",
            (seat, issue, prepped),
        ).fetchone()[0]
        self.db.commit()
        self._dispatch("linked-course")
        taken = [r for r in self._standing()
                 if r["state"] == "taken"]
        self.assertEqual(len(taken), 1)
        self.assertEqual(taken[0]["job_id"], job)

    def test_the_assignment_draw_links_a_dispatch_bound_row(self):
        seat, _repo, _issue = self._seat_world()
        self.pool.prepare(REPO, self.now)
        self._dispatch("drawn-course")
        bound = [r for r in self._standing()
                 if r["state"] == "taken"][0]
        self.assertIsNone(bound["job_id"])
        got = domainassign.assign_next(self.db, seat)
        self.assertIsNotNone(got)
        self.assertEqual(got.worktree_queue_id, bound["id"])
        self.assertEqual(got.worktree_name, "drawn-course")
        row = [r for r in self._standing()
               if r["id"] == bound["id"]][0]
        self.assertEqual(row["job_id"], got.job_id)

    def test_the_pool_refills_behind_the_take(self):
        # Re-formed for the slot form (GR #2361): the
        # stock is the arrangement's slots, standing
        # taken or free — a take leaves its slot bound,
        # the fill stands the arrangement whole behind
        # it, and the next dispatch takes the free slot.
        self.pool.prepare(REPO, self.now)
        self._dispatch("first-course")
        self.pool.prepare(REPO, self.now + 60)
        standing = self._standing()
        prepped = [r for r in standing if r["state"] == "prepped"]
        taken = [r for r in standing if r["state"] == "taken"]
        self.assertEqual(len(prepped), 1)
        self.assertEqual(len(taken), 1)
        tree = self._dispatch("second-course")
        self.assertTrue(tree["took"])
        self.assertEqual(tree["slot"],
                         str(self.pool_root / "slot-2"))

    def test_an_empty_pool_falls_back_to_the_dispatch_birth(self):
        tree = self._dispatch("fallback-course")
        self.assertTrue(tree["created"])
        self.assertFalse(tree["took"])
        self.assertEqual(tree["slot"], "")
        rows = self._queue_rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][0], "fallback-course")
        self.assertEqual(rows[0][2], "taken")

    def test_a_fallback_tree_returns_into_a_slot_on_release(self):
        # The fallback's stated limit cures itself at
        # the return: the pool's release adopts a tree
        # standing outside a slot into the lowest free
        # slot (GR #2361), and the slot's row stands.
        tree = self._dispatch("returning-course")
        result = self.pool.release(REPO, self.now + 5,
                                   path=tree["path"])
        slot = self.pool_root / "slot-1"
        self.assertEqual(result["path"], str(slot / "tree"))
        self.assertEqual(result["slot"], str(slot))
        self.assertFalse(Path(tree["path"]).exists())
        standing = self._standing()
        self.assertEqual(len(standing), 1)
        self.assertEqual(standing[0]["state"], "prepped")
        self.assertEqual(standing[0]["path"], str(slot / "tree"))
        out = _git("branch", "--list", "seat/returning-course",
                   cwd=self.clone)
        self.assertEqual(out.stdout.strip(), "")

    def test_a_prepped_tree_that_cannot_verify_is_quarantined(self):
        self.pool.prepare(REPO, self.now)
        broken = self.pool_root / "slot-1" / "tree"
        (broken / ".git").write_text("not a worktree pointer\n")
        tree = self._dispatch("next-course")
        self.assertTrue(tree["took"])
        spent = self.db.execute(
            "SELECT count(*) FROM worktree_queue"
            " WHERE path = %s AND state = 'spent'",
            (str(broken),),
        ).fetchone()[0]
        self.assertEqual(spent, 1)
        standing = self._standing()
        taken = [r for r in standing if r["state"] == "taken"]
        self.assertEqual(len(taken), 1)
        self.assertEqual(taken[0]["name"], "next-course")


class DispatchEmissionTests(WorktreeQueueWorld):
    """The binding: a started emission naming a course
    borns its tree in the act, through the real CLI
    surface, the world standing in the house's shape —
    a home whose workspace holds the clone and the
    worktrees bucket. The emission names the repo by
    its bare name, so the record's canonical row
    stands in the world first (GR #3180: a bare name
    resolves through the record or refuses — it
    creates nothing)."""

    def setUp(self):
        super().setUp()
        from gameright.signal.domainwrite import (
            ensure_repository,
        )
        ensure_repository(self.db, REPO)
        self.db.commit()
        self._old_home = os.environ.get("HOME")
        self._old_dsn = os.environ.get("GAMERIGHT_DOMAIN_DSN")
        self._old_xdg = os.environ.get("XDG_CONFIG_HOME")
        # The carriage (GR #2820): the emission
        # publishes through a specimen serve under a
        # specimen surface store — the tree act stands
        # on the scratch layer as before, and the
        # publish lands on the specimen.
        self.serve = SpecimenServe()
        self.captured = self.serve.captured
        xdg = Path(self._tmpdir.name) / "xdg"
        specimen_surface(xdg, self.serve.url)
        os.environ["XDG_CONFIG_HOME"] = str(xdg)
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
        if self._old_xdg is None:
            os.environ.pop("XDG_CONFIG_HOME", None)
        else:
            os.environ["XDG_CONFIG_HOME"] = self._old_xdg
        self.serve.stop()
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
             "--course", "emit-course"],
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
        self.assertEqual(
            [event["type"] for event in self.captured],
            ["worker.started"])
        self.assertFalse(emissions.exists())

    def test_a_missing_workspace_root_refuses_and_emits_nothing(self):
        bare = Path(self._tmpdir.name) / "bare-home"
        bare.mkdir()
        os.environ["HOME"] = str(bare)
        emissions = Path(self._tmpdir.name) / "emissions.jsonl"
        stream = io.StringIO()
        code = cli.main(
            ["signal", "emit", "started",
             "--worker", "seat-a", "--issue", "GameRight#2324",
             "--desk", "GameRight",
             "--line", "a specimen dispatch",
             "--course", "lost-course"],
            stream=stream, log_root=Path(self._tmpdir.name))
        out = stream.getvalue()
        self.assertNotEqual(code, 0, out)
        self.assertIn(str(bare / "workspace"), out)
        self.assertFalse(emissions.exists())
        self.assertEqual(self.captured, [])
        self.assertEqual(self._queue_rows(), [])

    def test_a_named_workspace_root_binds_its_tree(self):
        other = Path(self._tmpdir.name) / "other-workspace"
        other.mkdir()
        (other / "worktrees").mkdir()
        _git("clone", str(self.origin), str(other / "GameRight"),
             cwd=Path(self._tmpdir.name))
        emissions = Path(self._tmpdir.name) / "emissions.jsonl"
        stream = io.StringIO()
        code = cli.main(
            ["signal", "emit", "started",
             "--worker", "seat-a", "--issue", "GameRight#2324",
             "--desk", "GameRight",
             "--line", "a specimen dispatch",
             "--course", "elsewhere-course",
             "--workspace", str(other)],
            stream=stream, log_root=Path(self._tmpdir.name))
        out = stream.getvalue()
        self.assertEqual(code, 0, out)
        tree = other / "worktrees" / "GameRight" \
            / "elsewhere-course"
        self.assertTrue(tree.is_dir())
        branch = _git("branch", "--show-current", cwd=tree)
        self.assertEqual(branch.stdout.strip(),
                         "seat/elsewhere-course")
        rows = self._queue_rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][0], "elsewhere-course")
        self.assertEqual(rows[0][2], "taken")
        self.assertEqual(
            [event["type"] for event in self.captured],
            ["worker.started"])
        self.assertFalse(emissions.exists())


class DispatchRepoResolutionTests(unittest.TestCase):
    """The dispatch's repo resolution is the pool
    config's one resolution, read in the dispatch's
    refusal form (GR #3167): no second copy of the
    rule stands here."""

    def _config(self, *keys):
        from gameright.signal.worktreepool import (
            PoolConfig, RepoPool,
        )

        return PoolConfig(repos={
            key: RepoPool(repo=key, clone="/clone",
                          pool_root=f"/trees/{key}")
            for key in keys})

    def test_a_full_name_resolves_to_the_short_keyed_pool(self):
        config = self._config("GameRight")
        self.assertEqual(
            domaindispatch._resolve_repo(
                config, "ViraXVespa/GameRight"),
            "GameRight")

    def test_a_full_named_key_resolves_as_itself(self):
        # The deployment runner's form: pools keyed by
        # the repos' full names, the cycle's standing
        # unharmed by the shared resolution.
        config = self._config("ViraXVespa/GameRight")
        self.assertEqual(
            domaindispatch._resolve_repo(
                config, "ViraXVespa/GameRight"),
            "ViraXVespa/GameRight")

    def test_an_unknown_repo_refuses_in_the_dispatchs_form(self):
        config = self._config("GameRight")
        with self.assertRaises(
                domaindispatch.DispatchRefusal) as raised:
            domaindispatch._resolve_repo(
                config, "ViraXVespa/NoSuchRepo")
        self.assertIn("'ViraXVespa/NoSuchRepo'",
                      str(raised.exception))
        self.assertIn("GameRight", str(raised.exception))


if __name__ == "__main__":
    unittest.main()

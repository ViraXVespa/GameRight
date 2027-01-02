"""The session documents on the domain layer
(GR #2361, slice 4 of the worktree queue's full
form): a taken row under the Gather role stands
with its session documents prepared by the queue —
``session-plan.md`` seeded by the slice machinery's
mechanical seed, ``session-context.md`` its packet
built from the card's index — at the dispatch take
(the first phase's preparation, the address judged
before the binding stands) and at every Gather
phase boundary (the cycle's prep turn: the packet
rebuilt from the standing card, the card seeded
where none stands, addressed by the row's Job's
door). The preparation is the machinery's own acts
(``gameright.core``'s sliceplan seed and
sliceexpand); a standing card is never re-seeded
over. A stated address the tree's carried map
does not resolve refuses the take whole, in plain
words; a Gather course stating no address takes
no preparation, as a course with no role takes
no cut. A preparation the machinery refuses at
the prep turn leaves the row unready, named
(``session_refused``), the standing card untouched.
A course under any other role, or none, takes no
session preparation. The scratch world is the pool
suites' shared world, its specimen repo seeded
with a small corpus carrying a door and the
declared role table.
"""

from __future__ import annotations

import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import (  # noqa: E402
    domaindispatch, domainpool, domainschema,
)
from gameright.signal.domainwrite import DomainWriter  # noqa: E402
from gameright.signal.worktreepool import (  # noqa: E402
    PoolConfig, RepoPool,
)
from gameright.signal.worktreepool.cuts import cut_files  # noqa: E402
from gameright.signal.worktreepool.sessiondocs import (  # noqa: E402
    SessionRefusal, address_refusal, prepare_session_documents,
    session_files, split_address, standing_address,
)
from test_domainpool import (  # noqa: E402
    DomainPoolWorld, REPO, _git,
)

COURSE = "session-course"

ROUTES = """\
# doors: the specimen corpus's carried map, in small
# form — one door, two jobs, their docs standing.
doors:
  signal:
    file: design/signal.md
    systems: [gameright-signal]
    jobs:
      queue: design/signal-queue.md
      pool: design/signal-pool.md
# worktree_roles: the cutting's declared sets, in
# the specimen corpus's small form — the trunk
# named as trunk, each role's units and files
# (GR #3058).
worktree_roles:
  trunk: [protocol/worker.md, protocol/slice-cycle.md]
  gather:
    units: [G]
    files: [protocol/slice.md]
  uip:
    units: [U, I, P]
    files: [protocol/slice.md]
  audit:
    units: [A]
    files: [protocol/filing.md]
"""

CORPUS_FILES = {
    "protocol/worker.md": "the worker protocol\n",
    "protocol/slice-cycle.md": "the slice cycle\n",
    "protocol/gather.md": "the Gather unit\n",
    "protocol/understand.md": "the Understand unit\n",
    "protocol/implement.md": "the Implement unit\n",
    "protocol/prove.md": "the Prove unit\n",
    "protocol/audit.md": "the Audit unit\n",
    "protocol/slice.md": "the slice form\n",
    "protocol/filing.md": "the filing family\n",
    "design/signal.md": "the signal door\n",
    "design/signal-queue.md":
        "the queue job; the change reaches "
        "`protocol/guip.md` in its course\n",
    "design/signal-pool.md": "the pool job\n",
    "design/extra.md": "an extra doc\n",
}

BOTH = ["session-plan.md", "session-context.md"]


def _add_core_item(tree: Path, ref: str):
    """A core item added to the standing card's index
    by hand, in the index's own line form — the
    standing a worker's own adjust act leaves, naming
    a file the address judge does not carry."""
    from gameright.core import sliceexpand

    card_path = tree / "session-plan.md"
    lines = card_path.read_text().splitlines()
    at = lines.index("### Core")
    lines.insert(
        at + 2, f"- C99 doc `{ref}` - the worker's own addition")
    card_path.write_text("\n".join(lines) + "\n")
    idx = sliceexpand.load(tree)
    item = idx.find(ref)
    assert item is not None and item.core, (
        "the added item does not stand as core")


def _corpus_repo(root: Path):
    """A bare origin holding one seed commit — the
    specimen corpus: the carried map, the declared
    cut table, and the files they name — and a clone
    of it named for the repo the pool serves."""
    origin = root / "origin.git"
    clone = root / "GameRight"
    seed = root / "seed"
    _git("init", "--bare", str(origin), cwd=root)
    _git("init", "-b", "main", str(seed), cwd=root)
    (seed / "README.md").write_text("specimen\n")
    (seed / "design").mkdir()
    (seed / "design" / "routes.yaml").write_text(ROUTES)
    for rel, text in CORPUS_FILES.items():
        target = seed / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)
    _git("add", ".", cwd=seed)
    _git("commit", "-m", "seed", cwd=seed)
    _git("push", str(origin), "main", cwd=seed)
    _git("clone", str(origin), str(clone), cwd=root)
    return origin, clone


class SessionDerivationTests(unittest.TestCase):
    """The preparation alone, over a plain tree: the
    seed and the packet as the machinery stands them,
    and the refusals in plain words, no database
    standing."""

    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tree = Path(self._tmpdir.name)
        (self.tree / "design").mkdir()
        (self.tree / "design" / "routes.yaml").write_text(ROUTES)
        for rel, text in CORPUS_FILES.items():
            target = self.tree / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text)

    def tearDown(self):
        self._tmpdir.cleanup()

    def test_the_address_statement_splits(self):
        self.assertEqual(
            split_address("signal.queue"), ("signal", "queue"))
        self.assertEqual(split_address("signal"), ("signal", ""))
        self.assertEqual(split_address(""), ("", ""))

    def test_the_preparation_stands_both_documents(self):
        self.assertEqual(
            prepare_session_documents(
                self.tree, "signal", "queue", area="specimen"),
            BOTH)
        self.assertEqual(session_files(self.tree), BOTH)
        card = (self.tree / "session-plan.md").read_text()
        self.assertIn("- door: signal", card)
        self.assertIn("- job: signal.queue", card)
        self.assertIn("- area: specimen", card)
        packet = (self.tree / "session-context.md").read_text()
        self.assertIn("the queue job", packet)
        self.assertEqual(
            standing_address(self.tree), ("signal", "queue"))

    def test_no_card_stands_no_address_reads(self):
        self.assertIsNone(standing_address(self.tree))
        self.assertEqual(session_files(self.tree), [])

    def test_the_address_judges_without_writing(self):
        self.assertIsNone(address_refusal(self.tree, "signal.queue"))
        self.assertIsNone(address_refusal(self.tree, "signal"))
        self.assertIn(
            "is not declared",
            address_refusal(self.tree, "nosuch.queue"))
        self.assertIn(
            "is not carried by door",
            address_refusal(self.tree, "signal.nosuch"))
        self.assertIn(
            "names no door", address_refusal(self.tree, ""))
        self.assertEqual(session_files(self.tree), [])

    def test_a_tree_with_no_map_resolves_no_address(self):
        (self.tree / "design" / "routes.yaml").unlink()
        self.assertIn(
            "no carried map",
            address_refusal(self.tree, "signal.queue"))
        with self.assertRaises(SessionRefusal):
            prepare_session_documents(self.tree, "signal", "queue")
        self.assertEqual(session_files(self.tree), [])

    def test_an_unresolvable_address_writes_nothing(self):
        with self.assertRaises(SessionRefusal) as caught:
            prepare_session_documents(self.tree, "signal", "nosuch")
        self.assertIn("does not resolve", str(caught.exception))
        self.assertEqual(session_files(self.tree), [])

    def test_a_standing_card_is_never_reseeded(self):
        prepare_session_documents(
            self.tree, "signal", "queue", area="specimen")
        card_path = self.tree / "session-plan.md"
        text = card_path.read_text()
        text = text.replace(
            "## Outcome\n",
            "## Outcome\n\nlanded whole, by hand\n", 1)
        card_path.write_text(text)
        (self.tree / "session-context.md").unlink()
        self.assertEqual(
            prepare_session_documents(
                self.tree, "signal", "queue", area="specimen"),
            BOTH)
        self.assertIn(
            "landed whole, by hand", card_path.read_text())
        self.assertEqual(session_files(self.tree), BOTH)

    def test_a_packet_that_cannot_build_true_does_not_stand(self):
        prepare_session_documents(self.tree, "signal", "queue")
        _add_core_item(self.tree, "design/extra.md")
        (self.tree / "design" / "extra.md").unlink()
        with self.assertRaises(SessionRefusal) as caught:
            prepare_session_documents(self.tree, "signal", "queue")
        self.assertIn("does not build", str(caught.exception))
        # The standing card stands untouched; the packet
        # that names what does not stand does not stand.
        self.assertTrue((self.tree / "session-plan.md").is_file())
        self.assertFalse((self.tree / "session-context.md").exists())


class SessionWorld(DomainPoolWorld):
    """The pool world over the corpus-seeded repo,
    with a course taken by the dispatch act under a
    declared role and a stated address."""

    def setUp(self):
        import psycopg

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        self._tmpdir = tempfile.TemporaryDirectory()
        root = Path(self._tmpdir.name)
        self.origin, self.clone = _corpus_repo(root)
        self.pool_root = root / "worktrees" / "GameRight"
        self.config = PoolConfig(repos={
            REPO: RepoPool(
                repo=REPO, clone=str(self.clone),
                pool_root=str(self.pool_root), size=2),
        })
        self.pool = domainpool.DomainPool(self.config, self.db)
        self.now = time.time()

    def _row(self, name=COURSE):
        return self.db.execute(
            "SELECT ready, in_use, job_phase, state, role"
            " FROM worktree_queue WHERE name = %s"
            " ORDER BY id DESC LIMIT 1",
            (name,),
        ).fetchone()

    def _taken_course(self, role="", address="", door=""):
        seat, _repo, issue = self._seat_world()
        job = self.db.execute(
            "INSERT INTO work_records (worker_id, issue_id, door)"
            " VALUES (%s, %s, %s) RETURNING id",
            (seat, issue, door),
        ).fetchone()[0]
        self.db.commit()
        self.pool.prepare(REPO, self.now)
        got = domaindispatch.create_course_tree(
            self.db, repo=REPO, course=COURSE,
            worker="seat-a", at=self.now,
            config=self.config, role=role, address=address)
        # The course's job link, placed by the Job's
        # own act in the assignment draw's form
        # (GR #3191): the Job's record names the taken
        # row, and the row records the Job — the
        # binding honors a link so placed and no
        # ambient other.
        row_id = self.db.execute(
            "SELECT id FROM worktree_queue WHERE path = %s"
            " AND state = 'taken'",
            (got["path"],)).fetchone()[0]
        self.db.execute(
            "UPDATE work_records SET worktree_queue_id = %s"
            " WHERE id = %s", (row_id, job))
        self.db.execute(
            "UPDATE worktree_queue SET job_id = %s"
            " WHERE id = %s", (job, row_id))
        self.db.commit()
        return got, job


class SessionTakeTests(SessionWorld):
    """The take: under the Gather role the session
    documents stand in the bound tree addressed by
    the dispatch's stated door; a stated address the
    map does not resolve refuses the dispatch whole;
    no address stated, or any other role, takes no
    preparation."""

    def test_the_take_prepares_the_first_phase(self):
        got, _job = self._taken_course(
            role="gather", address="signal.queue")
        self.assertTrue(got["took"])
        self.assertEqual(got["role"], "gather")
        self.assertTrue(got["session"])
        self.assertEqual(self._row(), (1, 0, 0, "taken", "gather"))
        tree = Path(got["path"])
        self.assertEqual(session_files(tree), BOTH)
        self.assertEqual(
            standing_address(tree), ("signal", "queue"))
        self.assertNotEqual(cut_files(tree), [])

    def test_a_repeated_dispatch_reads_the_documents_back(self):
        got, _job = self._taken_course(
            role="gather", address="signal.queue")
        again = domaindispatch.create_course_tree(
            self.db, repo=REPO, course=COURSE,
            worker="seat-a", at=self.now + 1,
            config=self.config, role="gather",
            address="signal.queue")
        self.assertFalse(again["created"])
        self.assertEqual(again["path"], got["path"])
        self.assertTrue(again["session"])
        self.assertEqual(
            session_files(Path(got["path"])), BOTH)

    def test_a_gather_take_with_no_address_takes_no_preparation(self):
        got, _job = self._taken_course(role="gather")
        self.assertTrue(got["took"])
        self.assertEqual(got["role"], "gather")
        self.assertFalse(got["session"])
        self.assertEqual(self._row(), (1, 0, 0, "taken", "gather"))
        self.assertEqual(session_files(Path(got["path"])), [])
        self.assertNotEqual(cut_files(Path(got["path"])), [])

    def test_an_unresolvable_address_refuses_the_take(self):
        self.pool.prepare(REPO, self.now)
        with self.assertRaises(
                domaindispatch.DispatchRefusal) as caught:
            domaindispatch.create_course_tree(
                self.db, repo=REPO, course=COURSE,
                worker="seat-a", at=self.now,
                config=self.config, role="gather",
                address="signal.nosuch")
        self.assertIn("is not carried by door", str(caught.exception))
        standing = self.pool.state(REPO)
        self.assertTrue(
            all(r["state"] == "prepped" for r in standing))

    def test_the_fallback_take_prepares_too(self):
        got = domaindispatch.create_course_tree(
            self.db, repo=REPO, course=COURSE,
            worker="seat-a", at=self.now,
            config=self.config, role="gather",
            address="signal.queue")
        self.assertTrue(got["created"])
        self.assertFalse(got["took"])
        self.assertTrue(got["session"])
        self.assertEqual(self._row(), (1, 0, 0, "taken", "gather"))
        self.assertEqual(session_files(Path(got["path"])), BOTH)

    def test_the_fallback_refuses_an_unresolvable_address(self):
        with self.assertRaises(
                domaindispatch.DispatchRefusal) as caught:
            domaindispatch.create_course_tree(
                self.db, repo=REPO, course=COURSE,
                worker="seat-a", at=self.now,
                config=self.config, role="gather",
                address="nosuch.queue")
        self.assertIn("is not declared", str(caught.exception))
        self.assertFalse((self.pool_root / COURSE).exists())
        self.assertIsNone(self._row())

    def test_another_role_takes_no_preparation(self):
        got, _job = self._taken_course(
            role="uip", address="signal.queue")
        self.assertFalse(got["session"])
        self.assertEqual(session_files(Path(got["path"])), [])

    def test_no_role_takes_no_preparation(self):
        got, _job = self._taken_course()
        self.assertFalse(got["session"])
        self.assertEqual(session_files(Path(got["path"])), [])


class SessionPrepTurnTests(SessionWorld):
    """The boundary and the prep turn: at a Gather
    boundary the documents stand before ready does —
    the packet rebuilt from the standing card, the
    card seeded from the Job's door where none
    stands — and a refused preparation leaves the
    row unready, named."""

    def test_the_prep_turn_rebuilds_the_packet(self):
        got, _job = self._taken_course(
            role="gather", address="signal.queue")
        tree = Path(got["path"])
        card_path = tree / "session-plan.md"
        text = card_path.read_text()
        card_path.write_text(text.replace(
            "## Outcome\n",
            "## Outcome\n\nlanded whole, by hand\n", 1))
        (tree / "session-context.md").unlink()
        writer = DomainWriter(self.db)
        writer.worktree_phase_entered(COURSE)
        writer.worktree_phase_exited(COURSE)
        self.assertEqual(self._row(), (0, 0, 1, "taken", "gather"))
        result = self.pool.cycle(REPO, self.now + 10)
        self.assertEqual(
            [a["job_phase"] for a in result["phase_prepped"]], [1])
        self.assertEqual(result["session_refused"], [])
        self.assertEqual(self._row(), (1, 0, 1, "taken", "gather"))
        self.assertIn(
            "landed whole, by hand", card_path.read_text())
        self.assertEqual(session_files(tree), BOTH)

    def test_a_gather_boundary_seeds_from_the_jobs_door(self):
        got, _job = self._taken_course(role="uip", door="signal")
        tree = Path(got["path"])
        self.assertEqual(session_files(tree), [])
        writer = DomainWriter(self.db)
        writer.worktree_phase_entered(COURSE)
        writer.worktree_phase_exited(COURSE, next_role="gather")
        self.assertEqual(self._row(), (0, 0, 1, "taken", "gather"))
        result = self.pool.cycle(REPO, self.now + 10)
        self.assertEqual(len(result["phase_prepped"]), 1)
        self.assertEqual(result["session_refused"], [])
        self.assertEqual(self._row(), (1, 0, 1, "taken", "gather"))
        self.assertEqual(session_files(tree), BOTH)
        self.assertEqual(standing_address(tree), ("signal", ""))

    def test_a_gather_boundary_with_no_address_prepares_nothing(self):
        got, _job = self._taken_course(role="uip")
        writer = DomainWriter(self.db)
        writer.worktree_phase_entered(COURSE)
        writer.worktree_phase_exited(COURSE, next_role="gather")
        self.assertEqual(self._row(), (0, 0, 1, "taken", "gather"))
        result = self.pool.cycle(REPO, self.now + 10)
        self.assertEqual(len(result["phase_prepped"]), 1)
        self.assertEqual(result["session_refused"], [])
        self.assertEqual(self._row(), (1, 0, 1, "taken", "gather"))
        self.assertEqual(session_files(Path(got["path"])), [])

    def test_a_failed_packet_leaves_the_row_unready(self):
        got, _job = self._taken_course(
            role="gather", address="signal.queue")
        tree = Path(got["path"])
        _add_core_item(tree, "design/extra.md")
        (tree / "design" / "extra.md").unlink()
        writer = DomainWriter(self.db)
        writer.worktree_phase_entered(COURSE)
        writer.worktree_phase_exited(COURSE)
        result = self.pool.cycle(REPO, self.now + 10)
        self.assertEqual(result["phase_prepped"], [])
        self.assertEqual(len(result["session_refused"]), 1)
        self.assertIn(
            "does not build", result["session_refused"][0]["refusal"])
        self.assertEqual(self._row(), (0, 0, 1, "taken", "gather"))
        self.assertTrue((tree / "session-plan.md").is_file())
        self.assertFalse((tree / "session-context.md").exists())

    def test_the_release_returns_the_slot_without_the_documents(self):
        got, job = self._taken_course(
            role="gather", address="signal.queue")
        self.assertEqual(session_files(Path(got["path"])), BOTH)
        self._finish_job(job)
        result = self.pool.cycle(REPO, self.now + 10)
        self.assertEqual(len(result["reaped"]), 1)
        self.assertEqual(session_files(Path(got["path"])), [])
        self.assertFalse(
            (Path(got["path"]) / "session-plan.md").exists())
        self.assertFalse(
            (Path(got["path"]) / "session-context.md").exists())


if __name__ == "__main__":
    unittest.main()

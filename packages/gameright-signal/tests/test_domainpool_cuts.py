"""The protocol cutting on the domain layer
(GR #2361, slice 3 of the worktree queue's full
form): a taken row carries its declared role, and
the queue cuts the tree's protocol and skill set to
exactly what the role requires — at the dispatch
take (the first phase's cut, the set verified
before the binding stands) and at every phase
boundary (the terminating worker's exit states the
next role; the cycle's prep turn swaps the standing
cut for exactly that role's set before ``ready``
stands). The sets stand declared in the tree's own
corpus (``design/routes.yaml``'s ``worktree_roles``);
a role the corpus does not declare, or a set naming
a file the tree does not carry, refuses the take
and the prep alike, in plain words, with no partial
cut standing. A course declaring no role is never
cut. The scratch world is the pool suites' shared
world, its specimen repo seeded with a small corpus
carrying the declared table.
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
from gameright.signal.worktreepool.cuts import (  # noqa: E402
    CutRefusal, apply_cut, cut_files, cut_set,
)
from gameright.signal.worktreepool.routings import (  # noqa: E402
    routing_workers,
)
from test_domainpool import (  # noqa: E402
    DomainPoolWorld, REPO, _git,
)

COURSE = "cut-course"

ROUTES = """\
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
  build:
    units: [G, U, I, P, D]
    files: [protocol/slice.md]
  document:
    units: [D]
    files: [protocol/slice.md]
  audit:
    units: [A]
    files: [protocol/filing.md]
  broken:
    units: [G]
    files: [protocol/no-such-file.md]
  oldform:
    - protocol/worker.md
  badletter:
    units: [Z]
    files: [protocol/slice.md]

# worktree_routings: the declared groupings the
# acceptance specimen reads its workers from.
worktree_routings:
  gather-uip-document:
    gather: [gather]
    uip: [understand, implement, prove]
    document: [document]
  whole-course:
    build: [gather, understand, implement, prove, document]
"""

CORPUS_FILES = {
    "protocol/worker.md": "the worker protocol\n",
    "protocol/slice-cycle.md": "the slice cycle\n",
    "protocol/gather.md": "the Gather unit\n",
    "protocol/understand.md": "the Understand unit\n",
    "protocol/implement.md": "the Implement unit\n",
    "protocol/prove.md": "the Prove unit\n",
    "protocol/document.md": "the Document unit\n",
    "protocol/audit.md": "the Audit unit\n",
    "protocol/slice.md": "the slice form\n",
    "protocol/filing.md": "the filing family\n",
}

GATHER_SET = [
    "protocol/gather.md", "protocol/slice-cycle.md",
    "protocol/slice.md", "protocol/worker.md",
]
UIP_SET = [
    "protocol/implement.md", "protocol/prove.md",
    "protocol/slice-cycle.md", "protocol/slice.md",
    "protocol/understand.md", "protocol/worker.md",
]
AUDIT_SET = [
    "protocol/audit.md", "protocol/filing.md",
    "protocol/slice-cycle.md", "protocol/worker.md",
]


def _corpus_repo(root: Path):
    """A bare origin holding one seed commit — the
    specimen corpus: the declared cut table and the
    files it names — and a clone of it named for the
    repo the pool serves."""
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


class CutDerivationTests(unittest.TestCase):
    """The derivation alone, over a plain tree: the
    declared set read as it stands, and the refusals
    in plain words, no database standing."""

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

    def test_the_declared_set_derives_as_it_stands(self):
        self.assertEqual(
            cut_set(self.tree, "gather"),
            ["protocol/worker.md", "protocol/slice-cycle.md",
             "protocol/gather.md", "protocol/slice.md"])

    def test_gather_and_uip_differ_exactly_in_their_units(self):
        # The design's acceptance specimen (statement
        # 131): the two roles' assembled sets differ
        # exactly where their step sets differ, and
        # read the same where they do not — the trunk
        # and the shared files stand in both, the
        # unit pieces stand apart.
        gather = set(cut_set(self.tree, "gather"))
        uip = set(cut_set(self.tree, "uip"))
        self.assertEqual(
            gather - uip, {"protocol/gather.md"})
        self.assertEqual(
            uip - gather,
            {"protocol/understand.md",
             "protocol/implement.md", "protocol/prove.md"})
        self.assertEqual(
            gather & uip,
            {"protocol/worker.md", "protocol/slice-cycle.md",
             "protocol/slice.md"})

    def test_the_routings_workers_differ_where_their_steps_differ(self):
        # The card's acceptance form: the routing's
        # three workers' assembled sets differ
        # pairwise exactly in the units their step
        # sets name, and whole-course's one worker
        # carries every unit the three carry apart.
        workers = routing_workers(
            self.tree, "gather-uip-document")
        sets = {
            role: set(cut_set(self.tree, role))
            for role, _steps in workers
        }
        self.assertEqual(
            sets["gather"] ^ sets["uip"],
            {"protocol/gather.md", "protocol/understand.md",
             "protocol/implement.md", "protocol/prove.md"})
        self.assertEqual(
            sets["gather"] ^ sets["document"],
            {"protocol/gather.md", "protocol/document.md"})
        self.assertEqual(
            sets["uip"] ^ sets["document"],
            {"protocol/understand.md", "protocol/implement.md",
             "protocol/prove.md", "protocol/document.md"})
        shared = sets["gather"] & sets["uip"] & sets["document"]
        self.assertEqual(
            shared,
            {"protocol/worker.md", "protocol/slice-cycle.md",
             "protocol/slice.md"})
        whole = set(cut_set(self.tree, "build"))
        self.assertEqual(
            whole,
            sets["gather"] | sets["uip"] | sets["document"])

    def test_the_file_list_form_refuses_in_plain_words(self):
        with self.assertRaises(CutRefusal) as caught:
            cut_set(self.tree, "oldform")
        self.assertIn("file-list form", str(caught.exception))
        self.assertIn("oldform", str(caught.exception))

    def test_a_unit_the_alphabet_does_not_carry_refuses(self):
        with self.assertRaises(CutRefusal) as caught:
            cut_set(self.tree, "badletter")
        self.assertIn("'Z'", str(caught.exception))
        self.assertIn("does not carry", str(caught.exception))

    def test_an_undeclared_role_refuses_in_plain_words(self):
        with self.assertRaises(CutRefusal) as caught:
            cut_set(self.tree, "wizard")
        self.assertIn("declares no cut", str(caught.exception))
        self.assertIn("wizard", str(caught.exception))

    def test_a_set_naming_a_missing_file_refuses(self):
        with self.assertRaises(CutRefusal) as caught:
            cut_set(self.tree, "broken")
        self.assertIn("no-such-file.md", str(caught.exception))

    def test_a_tree_with_no_table_declares_no_roles(self):
        (self.tree / "design" / "routes.yaml").write_text(
            "human:\n  - README.md\n")
        with self.assertRaises(CutRefusal):
            cut_set(self.tree, "gather")

    def test_the_cut_stands_exact_and_swaps_exact(self):
        apply_cut(self.tree, "gather", 0)
        self.assertEqual(cut_files(self.tree), GATHER_SET)
        record = (self.tree / "protocol-cut" / "cut.md").read_text()
        self.assertIn("Role: gather", record)
        self.assertIn("Phase: 0", record)
        self.assertIn(
            "Trunk: protocol/worker.md, protocol/slice-cycle.md",
            record)
        self.assertIn("Units: G", record)
        copied = (self.tree / "protocol-cut" / "protocol"
                  / "gather.md").read_text()
        self.assertEqual(copied, "the Gather unit\n")
        apply_cut(self.tree, "uip", 2)
        self.assertEqual(cut_files(self.tree), UIP_SET)
        record = (self.tree / "protocol-cut" / "cut.md").read_text()
        self.assertIn("Role: uip", record)
        self.assertIn("Phase: 2", record)
        # The tracked corpus itself stands untouched.
        self.assertEqual(
            (self.tree / "protocol" / "slice.md").read_text(),
            "the slice form\n")


class CutWorld(DomainPoolWorld):
    """The pool world over the corpus-seeded repo,
    with a course taken by the dispatch act under a
    declared role."""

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

    def _taken_course(self, role=""):
        seat, _repo, issue = self._seat_world()
        job = self.db.execute(
            "INSERT INTO work_records (worker_id, issue_id)"
            " VALUES (%s, %s) RETURNING id",
            (seat, issue),
        ).fetchone()[0]
        self.db.commit()
        self.pool.prepare(REPO, self.now)
        got = domaindispatch.create_course_tree(
            self.db, repo=REPO, course=COURSE,
            worker="seat-a", at=self.now,
            config=self.config, role=role)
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


class CutTakeTests(CutWorld):
    """The take: the binding records the declared
    role, the first phase's cut stands in the bound
    tree, and a defective declaration refuses the
    dispatch whole."""

    def test_the_take_cuts_the_first_phase(self):
        got, _job = self._taken_course(role="gather")
        self.assertTrue(got["took"])
        self.assertEqual(got["role"], "gather")
        self.assertEqual(self._row(), (1, 0, 0, "taken", "gather"))
        tree = Path(got["path"])
        self.assertEqual(cut_files(tree), GATHER_SET)
        record = (tree / "protocol-cut" / "cut.md").read_text()
        self.assertIn("Role: gather", record)

    def test_a_repeated_dispatch_reads_its_cut_back(self):
        got, _job = self._taken_course(role="gather")
        again = domaindispatch.create_course_tree(
            self.db, repo=REPO, course=COURSE,
            worker="seat-a", at=self.now + 1,
            config=self.config, role="gather")
        self.assertFalse(again["created"])
        self.assertEqual(again["path"], got["path"])
        self.assertEqual(again["role"], "gather")
        self.assertEqual(cut_files(Path(got["path"])), GATHER_SET)

    def test_an_undeclared_role_refuses_the_take(self):
        self.pool.prepare(REPO, self.now)
        with self.assertRaises(domaindispatch.DispatchRefusal) as caught:
            domaindispatch.create_course_tree(
                self.db, repo=REPO, course=COURSE,
                worker="seat-a", at=self.now,
                config=self.config, role="wizard")
        self.assertIn("declares no cut", str(caught.exception))
        standing = self.pool.state(REPO)
        self.assertTrue(
            all(r["state"] == "prepped" for r in standing))

    def test_a_missing_file_set_refuses_the_take(self):
        self.pool.prepare(REPO, self.now)
        with self.assertRaises(domaindispatch.DispatchRefusal) as caught:
            domaindispatch.create_course_tree(
                self.db, repo=REPO, course=COURSE,
                worker="seat-a", at=self.now,
                config=self.config, role="broken")
        self.assertIn("no-such-file.md", str(caught.exception))
        standing = self.pool.state(REPO)
        self.assertTrue(
            all(r["state"] == "prepped" for r in standing))

    def test_the_fallback_take_cuts_too(self):
        got = domaindispatch.create_course_tree(
            self.db, repo=REPO, course=COURSE,
            worker="seat-a", at=self.now,
            config=self.config, role="audit")
        self.assertTrue(got["created"])
        self.assertFalse(got["took"])
        self.assertEqual(self._row(), (1, 0, 0, "taken", "audit"))
        self.assertEqual(cut_files(Path(got["path"])), AUDIT_SET)

    def test_no_role_declared_no_cut_stands(self):
        got, _job = self._taken_course()
        self.assertEqual(got["role"], "")
        self.assertEqual(self._row(), (1, 0, 0, "taken", ""))
        self.assertEqual(cut_files(Path(got["path"])), [])
        self.assertFalse(
            (Path(got["path"]) / "protocol-cut").exists())


class CutPrepTurnTests(CutWorld):
    """The boundary and the prep turn: the exit's
    stated role stands on the row in its act, and the
    cycle's prep swaps the cut to exactly that role's
    set before ready stands — or refuses the prep,
    named, with the standing cut untouched."""

    def test_the_prep_turn_swaps_the_cut(self):
        got, _job = self._taken_course(role="gather")
        writer = DomainWriter(self.db)
        self.assertEqual(
            writer.worktree_phase_entered(COURSE),
            ["worktree.phase_entered"])
        self.assertEqual(
            writer.worktree_phase_exited(COURSE, next_role="uip"),
            ["worktree.phase_exited"])
        self.assertEqual(self._row(), (0, 0, 1, "taken", "uip"))
        result = self.pool.cycle(REPO, self.now + 10)
        self.assertEqual(
            [a["job_phase"] for a in result["phase_prepped"]], [1])
        self.assertEqual(result["cut_refused"], [])
        self.assertEqual(self._row(), (1, 0, 1, "taken", "uip"))
        self.assertEqual(cut_files(Path(got["path"])), UIP_SET)
        record = (Path(got["path"]) / "protocol-cut"
                  / "cut.md").read_text()
        self.assertIn("Role: uip", record)
        self.assertIn("Phase: 1", record)

    def test_an_undeclared_next_role_refuses_the_prep(self):
        got, _job = self._taken_course(role="gather")
        writer = DomainWriter(self.db)
        writer.worktree_phase_entered(COURSE)
        writer.worktree_phase_exited(COURSE, next_role="wizard")
        self.assertEqual(self._row(), (0, 0, 1, "taken", "wizard"))
        result = self.pool.cycle(REPO, self.now + 10)
        self.assertEqual(result["phase_prepped"], [])
        self.assertEqual(len(result["cut_refused"]), 1)
        refusal = result["cut_refused"][0]
        self.assertEqual(refusal["role"], "wizard")
        self.assertIn("declares no cut", refusal["refusal"])
        # Ready stands 0, and the standing cut is the
        # previous phase's, whole — no partial swap.
        self.assertEqual(self._row(), (0, 0, 1, "taken", "wizard"))
        self.assertEqual(cut_files(Path(got["path"])), GATHER_SET)

    def test_the_standing_role_carries_unstated(self):
        got, _job = self._taken_course(role="audit")
        writer = DomainWriter(self.db)
        writer.worktree_phase_entered(COURSE)
        writer.worktree_phase_exited(COURSE)
        self.assertEqual(self._row(), (0, 0, 1, "taken", "audit"))
        result = self.pool.cycle(REPO, self.now + 10)
        self.assertEqual(len(result["phase_prepped"]), 1)
        self.assertEqual(cut_files(Path(got["path"])), AUDIT_SET)

    def test_no_role_walks_the_course_uncut(self):
        got, _job = self._taken_course()
        writer = DomainWriter(self.db)
        writer.worktree_phase_entered(COURSE)
        writer.worktree_phase_exited(COURSE)
        result = self.pool.cycle(REPO, self.now + 10)
        self.assertEqual(len(result["phase_prepped"]), 1)
        self.assertEqual(result["cut_refused"], [])
        self.assertEqual(self._row(), (1, 0, 1, "taken", ""))
        self.assertFalse(
            (Path(got["path"]) / "protocol-cut").exists())

    def test_the_release_returns_the_slot_without_the_cut(self):
        got, job = self._taken_course(role="gather")
        self.assertEqual(cut_files(Path(got["path"])), GATHER_SET)
        self._finish_job(job)
        result = self.pool.cycle(REPO, self.now + 10)
        self.assertEqual(len(result["reaped"]), 1)
        self.assertEqual(cut_files(Path(got["path"])), [])
        self.assertFalse(
            (Path(got["path"]) / "protocol-cut").exists())


class CutSchemaEnsureTests(CutWorld):
    """A database standing without the role column
    gains it by the schema's ensures, in apply's
    standing idempotent form."""

    def test_a_standing_database_gains_the_role(self):
        self.db.execute(
            "ALTER TABLE worktree_queue DROP COLUMN role CASCADE")
        self.db.execute(
            "UPDATE schema_standings"
            " SET statements_hash = 'pre-cutting'"
            " WHERE id = 1")
        self.db.commit()
        domainschema.apply_schema(self.db)
        repo_id = self.db.execute(
            "SELECT id FROM repositories"
            " WHERE owner = 'ViraXVespa' AND name = 'GameRight'",
        ).fetchone()
        if repo_id is None:
            repo_id = self.db.execute(
                "INSERT INTO repositories (owner, name)"
                " VALUES ('ViraXVespa', 'GameRight') RETURNING id",
            ).fetchone()
        row = self.db.execute(
            "INSERT INTO worktree_queue"
            " (name, path, repository_id)"
            " VALUES ('slot-x', '/scratch/slot-x', %s)"
            " RETURNING role",
            (repo_id[0],),
        ).fetchone()
        self.db.commit()
        self.assertEqual(row, ("",))


if __name__ == "__main__":
    unittest.main()

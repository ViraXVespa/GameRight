"""The routing variable on the domain layer
(GR #2361, slice 6 of the worktree queue's full
form): a taken row carries its declared routing,
and the queue serves it — the take stands the
routing's first worker's role and cuts the first
phase to it; the cycle's prep turn derives each
standing phase's worker from the routing the
tree's own corpus declares (its
``design/routes.yaml``'s ``worktree_routings``),
cuts and prepares for that worker's role, and
stands the derived role on the row; and the
course's completion stands its token cost on the
routing measure's record, read back by routing as
the comparison the sweet spot is adopted on. A
routing the corpus does not declare, a worker
carrying no steps, a worker under an undeclared
role, or a stated role naming a different first
worker refuses the take whole, in plain words; a
derivation the corpus refuses at a boundary
leaves the row unready, named in the cycle's
acts; a course under no routing walks and
measures exactly as before this slice — it does
not measure at all. The scratch world is the pool
suites' shared world, its specimen repo seeded
with a small corpus carrying the declared tables.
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
from gameright.signal.worktreepool.routings import (  # noqa: E402
    RoutingRefusal, declared_routings, role_at_phase,
    routing_workers,
)
from test_domainpool import (  # noqa: E402
    DomainPoolWorld, REPO, _git,
)

COURSE = "routed-course"
OTHER = "whole-course-course"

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

# worktree_routings: the routing variable's
# declared groupings, in the specimen corpus's
# small form — the worked example's shape and a
# single-worker routing over the same steps.
worktree_routings:
  gather-uip-document:
    gather: [gather]
    uip: [understand, implement, prove]
    document: [document]
  whole-course:
    build: [gather, understand, implement, prove, document]
  audit-then-gather:
    audit: [audit]
    gather: [gather]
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

GATHER_SET = sorted([
    "protocol/gather.md", "protocol/slice-cycle.md",
    "protocol/slice.md", "protocol/worker.md",
])
UIP_SET = sorted([
    "protocol/implement.md", "protocol/prove.md",
    "protocol/slice-cycle.md", "protocol/slice.md",
    "protocol/understand.md", "protocol/worker.md",
])
BUILD_SET = sorted([
    "protocol/document.md", "protocol/gather.md",
    "protocol/implement.md", "protocol/prove.md",
    "protocol/slice-cycle.md", "protocol/slice.md",
    "protocol/understand.md", "protocol/worker.md",
])
DOCUMENT_SET = sorted([
    "protocol/document.md", "protocol/slice-cycle.md",
    "protocol/slice.md", "protocol/worker.md",
])
AUDIT_SET = sorted([
    "protocol/audit.md", "protocol/filing.md",
    "protocol/slice-cycle.md", "protocol/worker.md",
])


def _corpus_repo(root: Path):
    """A bare origin holding one seed commit — the
    specimen corpus: the declared role and routing
    tables and the files they name — and a clone of
    it named for the repo the pool serves."""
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


class RoutingDerivationTests(unittest.TestCase):
    """The derivation alone, over a plain tree: the
    declared table read as it stands, the worker
    standing at a phase, and the refusals in plain
    words, no database standing."""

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

    def test_the_declared_table_reads_as_it_stands(self):
        table = declared_routings(self.tree)
        self.assertEqual(
            sorted(table),
            ["audit-then-gather", "gather-uip-document",
             "whole-course"])

    def test_the_workers_stand_in_declaration_order(self):
        self.assertEqual(
            routing_workers(self.tree, "gather-uip-document"),
            [("gather", ["gather"]),
             ("uip", ["understand", "implement", "prove"]),
             ("document", ["document"])])

    def test_the_worker_at_a_phase_follows_the_runs(self):
        workers = routing_workers(
            self.tree, "gather-uip-document")
        self.assertEqual(
            [role_at_phase(workers, phase) for phase in range(6)],
            ["gather", "uip", "uip", "uip", "document", None])
        whole = routing_workers(self.tree, "whole-course")
        self.assertEqual(
            [role_at_phase(whole, phase) for phase in range(6)],
            ["build"] * 5 + [None])

    def test_an_undeclared_routing_refuses_in_plain_words(self):
        with self.assertRaises(RoutingRefusal) as caught:
            routing_workers(self.tree, "wizardry")
        self.assertIn("declares no routing", str(caught.exception))
        self.assertIn("wizardry", str(caught.exception))

    def test_a_worker_carrying_no_steps_refuses(self):
        (self.tree / "design" / "routes.yaml").write_text(
            ROUTES + "\n  hollow:\n    gather: []\n")
        with self.assertRaises(RoutingRefusal) as caught:
            routing_workers(self.tree, "hollow")
        self.assertIn("carries no steps", str(caught.exception))

    def test_a_worker_under_an_undeclared_role_refuses(self):
        (self.tree / "design" / "routes.yaml").write_text(
            ROUTES + "\n  wizard-led:\n    wizard: [gather]\n")
        with self.assertRaises(RoutingRefusal) as caught:
            routing_workers(self.tree, "wizard-led")
        self.assertIn("declares no cut", str(caught.exception))
        self.assertIn("wizard", str(caught.exception))

    def test_a_tree_with_no_table_declares_no_routings(self):
        (self.tree / "design" / "routes.yaml").write_text(
            "human:\n  - README.md\n")
        self.assertEqual(declared_routings(self.tree), {})
        with self.assertRaises(RoutingRefusal):
            routing_workers(self.tree, "gather-uip-document")


class RoutingWorld(DomainPoolWorld):
    """The pool world over the corpus-seeded repo,
    with a course taken by the dispatch act under a
    declared routing."""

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
            "SELECT ready, in_use, job_phase, state, role, routing"
            " FROM worktree_queue WHERE name = %s"
            " ORDER BY id DESC LIMIT 1",
            (name,),
        ).fetchone()

    def _seat_issue(self):
        # The seat world stands once per test: its
        # issue is unique per repository, and a test
        # taking two courses seats both against it.
        if not hasattr(self, "_seat_issue_pair"):
            seat, _repo, issue = self._seat_world()
            self._seat_issue_pair = (seat, issue)
        return self._seat_issue_pair

    def _taken_course(self, course=COURSE, routing="",
                      role="", prepare=True):
        seat, issue = self._seat_issue()
        job = self.db.execute(
            "INSERT INTO work_records (worker_id, issue_id)"
            " VALUES (%s, %s) RETURNING id",
            (seat, issue),
        ).fetchone()[0]
        self.db.commit()
        if prepare:
            self.pool.prepare(REPO, self.now)
        got = domaindispatch.create_course_tree(
            self.db, repo=REPO, course=course,
            worker="seat-a", at=self.now,
            config=self.config, role=role, routing=routing)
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


class RoutingTakeTests(RoutingWorld):
    """The take: the binding records the declared
    routing, the first phase stands under the
    routing's first worker's role cut to its set,
    and a defective declaration refuses the dispatch
    whole."""

    def test_the_take_stands_the_routing_and_its_first_role(self):
        got, _job = self._taken_course(
            routing="gather-uip-document")
        self.assertTrue(got["took"])
        self.assertEqual(got["routing"], "gather-uip-document")
        self.assertEqual(got["role"], "gather")
        self.assertEqual(
            self._row(),
            (1, 0, 0, "taken", "gather", "gather-uip-document"))
        self.assertEqual(cut_files(Path(got["path"])), GATHER_SET)

    def test_a_repeated_dispatch_reads_its_routing_back(self):
        got, _job = self._taken_course(
            routing="gather-uip-document")
        again = domaindispatch.create_course_tree(
            self.db, repo=REPO, course=COURSE,
            worker="seat-a", at=self.now + 1,
            config=self.config, routing="gather-uip-document")
        self.assertFalse(again["created"])
        self.assertEqual(again["path"], got["path"])
        self.assertEqual(again["routing"], "gather-uip-document")
        self.assertEqual(again["role"], "gather")

    def test_the_fallback_take_stands_the_routing_too(self):
        got, _job = self._taken_course(
            routing="whole-course", prepare=False)
        self.assertTrue(got["created"])
        self.assertFalse(got["took"])
        self.assertEqual(got["routing"], "whole-course")
        self.assertEqual(got["role"], "build")
        self.assertEqual(
            self._row(),
            (1, 0, 0, "taken", "build", "whole-course"))
        self.assertEqual(cut_files(Path(got["path"])), BUILD_SET)

    def test_an_undeclared_routing_refuses_the_take(self):
        self.pool.prepare(REPO, self.now)
        with self.assertRaises(domaindispatch.DispatchRefusal) as caught:
            domaindispatch.create_course_tree(
                self.db, repo=REPO, course=COURSE,
                worker="seat-a", at=self.now,
                config=self.config, routing="wizardry")
        self.assertIn("declares no routing", str(caught.exception))
        standing = self.pool.state(REPO)
        self.assertTrue(
            all(r["state"] == "prepped" for r in standing))

    def test_a_disagreeing_stated_role_refuses_the_take(self):
        self.pool.prepare(REPO, self.now)
        with self.assertRaises(domaindispatch.DispatchRefusal) as caught:
            domaindispatch.create_course_tree(
                self.db, repo=REPO, course=COURSE,
                worker="seat-a", at=self.now,
                config=self.config, role="uip",
                routing="gather-uip-document")
        self.assertIn("different first phases",
                      str(caught.exception))
        standing = self.pool.state(REPO)
        self.assertTrue(
            all(r["state"] == "prepped" for r in standing))

    def test_an_agreeing_stated_role_stands(self):
        got, _job = self._taken_course(
            routing="gather-uip-document", role="gather")
        self.assertEqual(got["role"], "gather")
        self.assertEqual(
            self._row(),
            (1, 0, 0, "taken", "gather", "gather-uip-document"))

    def test_no_routing_declared_no_routing_stands(self):
        got, _job = self._taken_course(role="audit")
        self.assertEqual(got["routing"], "")
        self.assertEqual(
            self._row(), (1, 0, 0, "taken", "audit", ""))


class RoutingPrepTurnTests(RoutingWorld):
    """The boundary and the prep turn under a
    routing: the queue derives the next phase's
    worker from the routing, stands its role on the
    row in the prep act, and swaps the cut to
    exactly that role's set before ready stands —
    or refuses the prep, named, with the row
    standing as it stood."""

    def test_the_prep_serves_the_routing_across_a_course(self):
        got, _job = self._taken_course(
            routing="gather-uip-document")
        writer = DomainWriter(self.db)
        tree = Path(got["path"])
        self.assertEqual(
            writer.worktree_phase_entered(COURSE),
            ["worktree.phase_entered"])
        # The Gather worker exits stating no role:
        # the routing puts the boundary.
        self.assertEqual(
            writer.worktree_phase_exited(COURSE),
            ["worktree.phase_exited"])
        self.assertEqual(
            self._row(),
            (0, 0, 1, "taken", "gather", "gather-uip-document"))
        result = self.pool.cycle(REPO, self.now + 10)
        self.assertEqual(
            [a["job_phase"] for a in result["phase_prepped"]], [1])
        self.assertEqual(result["routing_refused"], [])
        self.assertEqual(
            self._row(),
            (1, 0, 1, "taken", "uip", "gather-uip-document"))
        self.assertEqual(cut_files(tree), UIP_SET)
        record = (tree / "protocol-cut" / "cut.md").read_text()
        self.assertIn("Role: uip", record)
        self.assertIn("Phase: 1", record)
        # The UIP worker advances within its phase,
        # then exits at the routing's next edge.
        writer.worktree_phase_entered(COURSE)
        writer.worktree_phase_advanced(COURSE)
        writer.worktree_phase_advanced(COURSE)
        self.assertEqual(
            writer.worktree_phase_exited(COURSE),
            ["worktree.phase_exited"])
        self.assertEqual(
            self._row(),
            (0, 0, 4, "taken", "uip", "gather-uip-document"))
        result = self.pool.cycle(REPO, self.now + 20)
        self.assertEqual(
            [a["job_phase"] for a in result["phase_prepped"]], [4])
        self.assertEqual(
            self._row(),
            (1, 0, 4, "taken", "document", "gather-uip-document"))
        self.assertEqual(cut_files(tree), DOCUMENT_SET)
        # The Document worker's exit ends the course:
        # the standing phase stands past the routing's
        # last step, and the prep leaves the row for
        # the reap — nothing prepped, nothing refused.
        writer.worktree_phase_entered(COURSE)
        writer.worktree_phase_exited(COURSE)
        self.assertEqual(
            self._row(),
            (0, 0, 5, "taken", "document", "gather-uip-document"))
        result = self.pool.cycle(REPO, self.now + 30)
        self.assertEqual(result["phase_prepped"], [])
        self.assertEqual(result["routing_refused"], [])
        self.assertEqual(
            self._row(),
            (0, 0, 5, "taken", "document", "gather-uip-document"))

    def test_the_derived_role_swaps_at_a_later_boundary(self):
        got, _job = self._taken_course(
            routing="audit-then-gather")
        writer = DomainWriter(self.db)
        self.assertEqual(
            self._row(),
            (1, 0, 0, "taken", "audit", "audit-then-gather"))
        self.assertEqual(cut_files(Path(got["path"])), AUDIT_SET)
        writer.worktree_phase_entered(COURSE)
        writer.worktree_phase_exited(COURSE)
        result = self.pool.cycle(REPO, self.now + 10)
        self.assertEqual(len(result["phase_prepped"]), 1)
        self.assertEqual(
            self._row(),
            (1, 0, 1, "taken", "gather", "audit-then-gather"))
        self.assertEqual(cut_files(Path(got["path"])), GATHER_SET)

    def test_a_routing_the_corpus_no_longer_declares_refuses(self):
        got, _job = self._taken_course(
            routing="gather-uip-document")
        writer = DomainWriter(self.db)
        # The corpus on the course's branch drops the
        # routing mid-course: the derivation the prep
        # turn reads is the tree's own, as it stands.
        routes = Path(got["path"]) / "design" / "routes.yaml"
        routes.write_text(
            routes.read_text().split("worktree_routings:")[0])
        writer.worktree_phase_entered(COURSE)
        writer.worktree_phase_exited(COURSE)
        result = self.pool.cycle(REPO, self.now + 10)
        self.assertEqual(result["phase_prepped"], [])
        self.assertEqual(len(result["routing_refused"]), 1)
        refusal = result["routing_refused"][0]
        self.assertEqual(refusal["routing"], "gather-uip-document")
        self.assertIn("declares no routing", refusal["refusal"])
        # Ready stands 0, the role the row carried,
        # and the standing cut is the first phase's,
        # whole — no partial service.
        self.assertEqual(
            self._row(),
            (0, 0, 1, "taken", "gather", "gather-uip-document"))
        self.assertEqual(cut_files(Path(got["path"])), GATHER_SET)


class RoutingMeasureTests(RoutingWorld):
    """The measure: the finishing worker's stated
    cost stands on the record against the course's
    row and Job, under its routing; the unrouted
    course and the missing take are refused by
    name; a second statement writes nothing; and
    the comparison read renders the record by
    routing."""

    def _measure_rows(self):
        return self.db.execute(
            "SELECT routing, worktree_queue_id, job_id,"
            " token_cost FROM routing_measures"
            " ORDER BY id",
        ).fetchall()

    def test_the_stated_cost_stands_on_the_record(self):
        got, job = self._taken_course(
            routing="gather-uip-document")
        writer = DomainWriter(self.db)
        self.assertEqual(
            writer.worktree_routing_measured(COURSE, 1200),
            ["worktree.routing_measured"])
        queue_id = self.db.execute(
            "SELECT id FROM worktree_queue WHERE name = %s",
            (COURSE,),
        ).fetchone()[0]
        self.assertEqual(
            self._measure_rows(),
            [("gather-uip-document", queue_id, job, 1200)])

    def test_a_second_statement_writes_nothing(self):
        self._taken_course(routing="gather-uip-document")
        writer = DomainWriter(self.db)
        writer.worktree_routing_measured(COURSE, 1200)
        self.assertEqual(
            writer.worktree_routing_measured(COURSE, 999),
            ["worktree.routing_measure_standing"])
        self.assertEqual(len(self._measure_rows()), 1)
        self.assertEqual(self._measure_rows()[0][3], 1200)

    def test_an_unrouted_course_accumulates_no_measure(self):
        self._taken_course(role="audit")
        writer = DomainWriter(self.db)
        self.assertEqual(
            writer.worktree_routing_measured(COURSE, 1200),
            ["worktree.routing_undeclared"])
        self.assertEqual(self._measure_rows(), [])

    def test_a_course_with_no_take_measures_nothing(self):
        writer = DomainWriter(self.db)
        self.assertEqual(
            writer.worktree_routing_measured("no-such-course", 5),
            ["worktree.routing_no_take"])

    def test_a_negative_cost_is_refused_by_name(self):
        self._taken_course(routing="gather-uip-document")
        writer = DomainWriter(self.db)
        self.assertEqual(
            writer.worktree_routing_measured(COURSE, -1),
            ["worktree.routing_bad_cost"])
        self.assertEqual(self._measure_rows(), [])

    def test_the_comparison_read_renders_by_routing(self):
        self._taken_course(routing="gather-uip-document")
        self._taken_course(course=OTHER, routing="whole-course")
        writer = DomainWriter(self.db)
        writer.worktree_routing_measured(COURSE, 900)
        writer.worktree_routing_measured(OTHER, 1500)
        blank = {
            "token_rows": 1, "cached_input_tokens": None,
            "cached_input_rows": 0, "input_tokens": None,
            "input_rows": 0, "output_tokens": None,
            "output_rows": 0, "reasoning_tokens": None,
            "reasoning_rows": 0, "unit": None,
        }
        self.assertEqual(
            domainpool.read_routing_measures(self.db, REPO),
            [{"routing": "gather-uip-document", "jobs": 1,
              "token_cost": 900, "cost_per_job": 900.0, **blank},
             {"routing": "whole-course", "jobs": 1,
              "token_cost": 1500, "cost_per_job": 1500.0,
              **blank}])

    def test_the_kinds_stand_as_their_own_figures(self):
        # GR #3059: the four kinds stated beside the
        # total stand as their own columns, cached
        # apart from input; a kind no statement
        # carries reads back null, never zero.
        self._taken_course(routing="gather-uip-document")
        writer = DomainWriter(self.db)
        self.assertEqual(
            writer.worktree_routing_measured(
                COURSE, 1200,
                kinds={"cached_input": 800, "input": 300,
                       "output": 100}),
            ["worktree.routing_measured"])
        row = self.db.execute(
            "SELECT token_cost, cached_input_tokens,"
            " input_tokens, output_tokens,"
            " reasoning_tokens, unit FROM routing_measures",
        ).fetchone()
        self.assertEqual(row, (1200, 800, 300, 100, None, None))
        got = domainpool.read_routing_measures(self.db, REPO)
        self.assertEqual(len(got), 1)
        self.assertEqual(got[0]["cached_input_tokens"], 800)
        self.assertEqual(got[0]["cached_input_rows"], 1)
        self.assertEqual(got[0]["input_tokens"], 300)
        self.assertEqual(got[0]["reasoning_tokens"], None)
        self.assertEqual(got[0]["reasoning_rows"], 0)

    def test_a_kinds_only_unit_row_states_no_total(self):
        # A unit-grain row carrying cached apart from
        # input, with output and reasoning unstated:
        # the row states no total (a derived total
        # would be the silent derivation the shape
        # refuses), and the read states the unit
        # group beside the routing grain's absence.
        self._taken_course(routing="gather-uip-document")
        writer = DomainWriter(self.db)
        self.assertEqual(
            writer.worktree_routing_measured(
                COURSE, kinds={"cached_input": 500,
                               "input": 125},
                unit="G"),
            ["worktree.routing_measured"])
        row = self.db.execute(
            "SELECT token_cost, cached_input_tokens,"
            " input_tokens, output_tokens,"
            " reasoning_tokens, unit FROM routing_measures",
        ).fetchone()
        self.assertEqual(row, (None, 500, 125, None, None, "G"))
        got = domainpool.read_routing_measures(self.db, REPO)
        self.assertEqual(len(got), 1)
        self.assertEqual(got[0]["unit"], "G")
        self.assertEqual(got[0]["token_cost"], None)
        self.assertEqual(got[0]["token_rows"], 0)
        self.assertEqual(got[0]["cost_per_job"], None)
        self.assertEqual(got[0]["cached_input_tokens"], 500)
        self.assertEqual(got[0]["input_tokens"], 125)
        self.assertEqual(got[0]["output_tokens"], None)

    def test_each_grain_completes_once(self):
        self._taken_course(routing="gather-uip-document")
        writer = DomainWriter(self.db)
        writer.worktree_routing_measured(COURSE, 1200)
        self.assertEqual(
            writer.worktree_routing_measured(
                COURSE, kinds={"input": 10}, unit="G"),
            ["worktree.routing_measured"])
        self.assertEqual(
            writer.worktree_routing_measured(
                COURSE, kinds={"input": 99}, unit="G"),
            ["worktree.routing_measure_standing"])
        self.assertEqual(
            writer.worktree_routing_measured(
                COURSE, kinds={"input": 20}, unit="U"),
            ["worktree.routing_measured"])
        self.assertEqual(len(self._measure_rows()), 3)

    def test_a_bad_unit_and_an_empty_statement_refuse(self):
        self._taken_course(routing="gather-uip-document")
        writer = DomainWriter(self.db)
        self.assertEqual(
            writer.worktree_routing_measured(
                COURSE, 10, unit="X"),
            ["worktree.routing_bad_unit"])
        self.assertEqual(
            writer.worktree_routing_measured(COURSE),
            ["worktree.routing_no_measure"])
        self.assertEqual(
            writer.worktree_routing_measured(
                COURSE, kinds={"input": -1}),
            ["worktree.routing_bad_cost"])
        self.assertEqual(self._measure_rows(), [])

    def test_the_fragment_restates_the_old_shape(self):
        # The carried-forward fragment (ORDER 18)
        # over a table stood in the pre-#3059 shape:
        # the old row's data stands, the new columns
        # and checks stand, the old one-row unique is
        # gone, and both grains' rows stand for one
        # queue row under the partial indexes.
        from gameright.signal.domainschema import (
            migrations_routing_measures as fragment,
        )
        self._taken_course(routing="whole-course")
        queue_id = self.db.execute(
            "SELECT id FROM worktree_queue"
            " WHERE name = %s",
            (COURSE,),
        ).fetchone()
        self.db.execute("DROP TABLE routing_measures")
        self.db.execute(
            "CREATE TABLE routing_measures ("
            " id BIGINT GENERATED ALWAYS AS IDENTITY"
            " PRIMARY KEY,"
            " routing TEXT NOT NULL,"
            " worktree_queue_id BIGINT NOT NULL"
            " REFERENCES worktree_queue(id),"
            " job_id BIGINT REFERENCES work_records(id),"
            " token_cost BIGINT NOT NULL,"
            " recorded_at TIMESTAMPTZ NOT NULL"
            " DEFAULT now(),"
            " UNIQUE (worktree_queue_id),"
            " CHECK (token_cost >= 0))")
        if queue_id is not None:
            self.db.execute(
                "INSERT INTO routing_measures"
                " (routing, worktree_queue_id, token_cost)"
                " VALUES ('whole-course', %s, 700)",
                (queue_id[0],))
        for statement in fragment.STATEMENTS:
            self.db.execute(statement)
        self.db.commit()
        columns = {
            r[0] for r in self.db.execute(
                "SELECT column_name FROM"
                " information_schema.columns"
                " WHERE table_name = 'routing_measures'",
            ).fetchall()}
        self.assertTrue({
            "unit", "cached_input_tokens", "input_tokens",
            "output_tokens", "reasoning_tokens",
        } <= columns)
        nullable = self.db.execute(
            "SELECT is_nullable FROM"
            " information_schema.columns"
            " WHERE table_name = 'routing_measures'"
            " AND column_name = 'token_cost'",
        ).fetchone()[0]
        self.assertEqual(nullable, "YES")
        if queue_id is not None:
            self.assertEqual(
                self.db.execute(
                    "SELECT token_cost FROM"
                    " routing_measures").fetchone()[0],
                700)
            self.db.execute(
                "INSERT INTO routing_measures"
                " (routing, worktree_queue_id, unit,"
                " cached_input_tokens, input_tokens)"
                " VALUES ('whole-course', %s, 'G', 40, 9)",
                (queue_id[0],))
            with self.assertRaises(Exception):
                self.db.execute(
                    "INSERT INTO routing_measures"
                    " (routing, worktree_queue_id, unit,"
                    " input_tokens)"
                    " VALUES ('whole-course', %s, 'G', 1)",
                    (queue_id[0],))
            self.db.rollback()
            with self.assertRaises(Exception):
                self.db.execute(
                    "INSERT INTO routing_measures"
                    " (routing, worktree_queue_id, unit,"
                    " input_tokens)"
                    " VALUES ('whole-course', %s, 'X', 1)",
                    (queue_id[0],))
            self.db.rollback()


class CourseCompletionReadTests(RoutingWorld):
    """The course's completion read, in the suites'
    scratch form: two comparable courses walked
    whole through the queue's preparation under the
    corpus's two declared routings — every phase's
    tree standing ready before its worker enters,
    each boundary's next worker derived by the
    queue, neither worker preparing its own ground —
    each course's cost stated at its completion,
    and the comparison read taken over the two."""

    def test_two_routings_run_their_courses_and_measure(self):
        writer = DomainWriter(self.db)
        got_a, job_a = self._taken_course(
            routing="gather-uip-document")
        got_b, job_b = self._taken_course(
            course=OTHER, routing="whole-course")
        # Course A: gather, then uip across its three
        # steps, then document — the queue prepping
        # each phase before its worker enters.
        for expected_phase, advances in ((0, 0), (1, 2), (4, 0)):
            row = self._row()
            self.assertEqual(row[0], 1)
            self.assertEqual(row[2], expected_phase)
            writer.worktree_phase_entered(COURSE)
            for _ in range(advances):
                writer.worktree_phase_advanced(COURSE)
            writer.worktree_phase_exited(COURSE)
            self.pool.cycle(REPO, self.now + 10)
        self.assertEqual(
            writer.worktree_routing_measured(COURSE, 900),
            ["worktree.routing_measured"])
        # Course B: one worker carries the whole
        # course, advancing through its steps.
        row = self._row(OTHER)
        self.assertEqual(row[0], 1)
        self.assertEqual(row[4], "build")
        writer.worktree_phase_entered(OTHER)
        for _ in range(4):
            writer.worktree_phase_advanced(OTHER)
        writer.worktree_phase_exited(OTHER)
        self.assertEqual(
            writer.worktree_routing_measured(OTHER, 1500),
            ["worktree.routing_measured"])
        # The routing measure stands on the record
        # for both routings over the comparable work,
        # and the comparison read renders it.
        blank = {
            "token_rows": 1, "cached_input_tokens": None,
            "cached_input_rows": 0, "input_tokens": None,
            "input_rows": 0, "output_tokens": None,
            "output_rows": 0, "reasoning_tokens": None,
            "reasoning_rows": 0, "unit": None,
        }
        self.assertEqual(
            domainpool.read_routing_measures(self.db, REPO),
            [{"routing": "gather-uip-document", "jobs": 1,
              "token_cost": 900, "cost_per_job": 900.0, **blank},
             {"routing": "whole-course", "jobs": 1,
              "token_cost": 1500, "cost_per_job": 1500.0,
              **blank}])
        self.assertEqual(cut_files(Path(got_a["path"])),
                         DOCUMENT_SET)
        self.assertEqual(cut_files(Path(got_b["path"])),
                         BUILD_SET)


class RoutingSchemaEnsureTests(RoutingWorld):
    """A database standing without the routing
    column and the measure's table gains both by
    the schema's adoption, in apply's standing
    idempotent form."""

    def test_a_standing_database_gains_the_routing_form(self):
        self.db.execute(
            "ALTER TABLE worktree_queue DROP COLUMN routing CASCADE")
        self.db.execute("DROP TABLE routing_measures")
        self.db.execute(
            "UPDATE schema_standings"
            " SET statements_hash = 'pre-routing'"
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
            " RETURNING id, routing",
            (repo_id[0],),
        ).fetchone()
        self.db.execute(
            "INSERT INTO routing_measures"
            " (routing, worktree_queue_id, token_cost)"
            " VALUES ('whole-course', %s, 42)",
            (row[0],),
        )
        self.db.commit()
        self.assertEqual(row[1], "")


if __name__ == "__main__":
    unittest.main()

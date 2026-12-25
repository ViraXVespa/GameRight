"""The write side (GR #1765): the three ingress points
write the domain tables — ordinary INSERTs and UPDATEs on
natural keys, each signal in its own transaction, NOTIFY
fired at commit with a key payload.

The specimens: a redelivered webhook of each family
updates or no-ops and never double-records; the
relations land from their events — a blocked_by change
and a parentage change each written by the
``issue_dependencies`` / ``sub_issues`` delivery itself,
with no outbound query anywhere on the path (the module
imports no GitHub reader, and the shape tests pin that);
a claim comment takes the claim for the holder the
signal names, a label transition names none and moves no
claim column; a worker's start opens its Job and its
finish closes it and clears the claims it holds, the
declaim on the claims channel (GR #1823); the
launcher's terminal write (GR #1822) closes a wrapped
process's worker the same way — finished on a clean
exit, died with its exit state on any other, and a
death named without an exit state refused; a flat-form
start — no parent field in its refs — joins its desk
from the envelope's sub_contact and seats under
assign_next, an explicit parent still governs over the
derivation, an underivable desk mints nothing, and a
parentless seat joins its desk at its next write
(GR #1817); the resource carriage's transitions and
the pool's movements land as their queues' rows.
"""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import domainschema, domainwrite  # noqa: E402
from gameright.signal.envelope import make_event  # noqa: E402
from gameright.signal.githubadapter import AdapterConfig  # noqa: E402
from gameright.signal.worktreepool import PoolChange  # noqa: E402

DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"
REPO = "ViraXVespa/GameRight"


def _issue(number=1765, title="the write side", state="open", labels=()):
    return {
        "number": number, "title": title, "state": state,
        "milestone": {"title": "Signaling"},
        "labels": [{"name": name} for name in labels],
        "html_url": f"https://github.com/{REPO}/issues/{number}",
        "created_at": "2026-12-22T08:00:00Z",
        "updated_at": "2026-12-22T08:00:00Z",
        "closed_at": "2026-12-22T09:00:00Z" if state == "closed" else None,
    }


def _payload(action, **kw):
    return {"action": action, "repository": {"full_name": REPO}, **kw}


class DomainWriteShapeTests(unittest.TestCase):
    """The denomination and the boundary, no server: the
    payloads are keys in the channels' own form, and the
    write side carries no outbound GitHub reader — the
    boundary law as an import fact."""

    def test_domain_payload_is_a_key_not_a_record(self):
        self.assertEqual(
            domainwrite.domain_payload("issues", 7, f"{REPO}#1765"),
            '{"id":7,"key":"ViraXVespa/GameRight#1765","table":"issues"}',
        )

    def test_claim_payload_names_the_movement(self):
        self.assertEqual(
            domainwrite.claim_payload(REPO, 1765, "seat-a", "taken", 12.5),
            '{"action":"taken","at":12.5,"number":1765,'
            '"repo":"ViraXVespa/GameRight","worker":"seat-a"}',
        )

    def test_module_imports_no_outbound_reader(self):
        source = "".join(
            piece.read_text(encoding="utf-8")
            for piece in sorted(Path(domainwrite.__file__).parent.glob("*.py")))
        for forbidden in ("github_live", "ghaccess", "subprocess",
                          "GhGitHubSource", "urllib"):
            self.assertNotIn(forbidden, source)


class DomainWritePostgresTests(unittest.TestCase):
    """The write side over a real Postgres server, in the
    domain schema tests' standing form: the class stands
    only where ``GAMERIGHT_TEST_POSTGRES_DSN`` names a
    reachable server the run may create a scratch
    database on; elsewhere it skips with the reason
    named."""

    @classmethod
    def setUpClass(cls):
        dsn = os.environ.get(DSN_ENV)
        if not dsn:
            raise unittest.SkipTest(
                f"{DSN_ENV} is not set — no Postgres server stands for this proof"
            )
        try:
            import psycopg
            from psycopg import conninfo
        except ImportError:
            raise unittest.SkipTest("psycopg is not installed — the postgres extra is the cure")
        try:
            maint = psycopg.connect(dsn, connect_timeout=5, autocommit=True)
        except Exception as exc:
            raise unittest.SkipTest(f"the named Postgres server does not answer: {exc}")
        import uuid

        cls._scratch = f"gr_write_test_{uuid.uuid4().hex[:12]}"
        create = psycopg.sql.SQL("CREATE DATABASE {}")
        maint.execute(create.format(psycopg.sql.Identifier(cls._scratch)))
        maint.close()
        cls._maint_dsn = dsn
        cls.dsn = conninfo.make_conninfo(dsn, dbname=cls._scratch)

    @classmethod
    def tearDownClass(cls):
        import psycopg

        maint = psycopg.connect(cls._maint_dsn, connect_timeout=5, autocommit=True)
        maint.execute(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = %s",
            (cls._scratch,),
        )
        drop = psycopg.sql.SQL("DROP DATABASE IF EXISTS {}")
        maint.execute(drop.format(psycopg.sql.Identifier(cls._scratch)))
        maint.close()

    def setUp(self):
        import psycopg

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        self.writer = domainwrite.DomainWriter(self.db)

    def tearDown(self):
        self.db.close()

    # -- small standing reads --

    def _one(self, sql, params=()):
        return self.db.execute(sql, params).fetchone()

    def _count(self, table):
        return self._one(f"SELECT count(*) FROM {table}")[0]

    def _seed_issue(self, number=1765):
        return self.writer.github_webhook(
            "issues", _payload("opened", issue=_issue(number)))

    # -- the GitHub ingress: issues --

    def test_issue_webhook_upserts_and_redelivery_noops(self):
        self._seed_issue()
        row = self._one(
            "SELECT title, state, milestone FROM issues WHERE number = 1765")
        self.assertEqual(row, ("the write side", "open", "Signaling"))
        # The same delivery again: an update in place,
        # never a second record, never an error.
        self._seed_issue()
        self.assertEqual(self._count("issues"), 1)
        # A state change lands from its own delivery.
        self.writer.github_webhook(
            "issues", _payload("closed", issue=_issue(state="closed")))
        self.assertEqual(
            self._one("SELECT state FROM issues WHERE number = 1765")[0],
            "closed")

    def test_issue_labels_replace_whole(self):
        self.writer.github_webhook(
            "issues", _payload("opened", issue=_issue(labels=("a", "b"))))
        self.writer.github_webhook(
            "issues", _payload("labeled", issue=_issue(labels=("b", "c")),
                               label={"name": "c"}))
        labels = [r[0] for r in self.db.execute(
            "SELECT label FROM issue_labels ORDER BY label").fetchall()]
        self.assertEqual(labels, ["b", "c"])

    # -- the GitHub ingress: claims from comments --

    def _comment_payload(self, body, author="ViraXVespa", number=1765):
        return _payload(
            "created", issue=_issue(number),
            comment={"id": 4242, "body": body,
                     "user": {"login": author},
                     "created_at": "2026-12-22T08:30:00Z",
                     "html_url": f"https://github.com/{REPO}/issues/{number}#issuecomment-4242"})

    def test_claim_record_comment_takes_for_the_named_claimant(self):
        self._seed_issue()
        body = ("Claimant: gr-seat-a\n"
                "Expected next movement: the build lands\n"
                "By when: 2026-12-22 12:00 CST\n")
        writes = self.writer.github_webhook(
            "issue_comment", self._comment_payload(body))
        self.assertIn("claim.taken", writes)
        holder = self._one(
            "SELECT w.name FROM issues i JOIN workers w"
            " ON w.id = i.claimed_by WHERE i.number = 1765")
        self.assertEqual(holder[0], "gr-seat-a")
        self.assertIsNotNone(
            self._one("SELECT claimed_at FROM issues WHERE number = 1765")[0])
        # A take against the live hold by another changes
        # zero rows: the first live hold stands.
        writes = self.writer.github_webhook(
            "issue_comment", self._comment_payload("/claim", author="other"))
        self.assertIn("claim.take_held_by_another", writes)
        holder = self._one(
            "SELECT w.name FROM issues i JOIN workers w"
            " ON w.id = i.claimed_by WHERE i.number = 1765")
        self.assertEqual(holder[0], "gr-seat-a")
        # The holder's own release clears the pair; a
        # stranger's release changes nothing (already
        # proven standing above — here the holder acts).
        writes = self.writer.github_webhook(
            "issue_comment", self._comment_payload(
                "/release", author="gr-seat-a"))
        self.assertIn("claim.released", writes)
        self.assertEqual(
            self._one("SELECT claimed_by, claimed_at FROM issues"
                      " WHERE number = 1765"), (None, None))

    def test_marker_claim_takes_for_the_author(self):
        self._seed_issue()
        writes = self.writer.github_webhook(
            "issue_comment", self._comment_payload("/claim", author="seat-b"))
        self.assertIn("claim.taken", writes)
        holder = self._one(
            "SELECT w.name FROM issues i JOIN workers w"
            " ON w.id = i.claimed_by WHERE i.number = 1765")
        self.assertEqual(holder[0], "seat-b")

    def test_label_board_claim_names_no_holder(self):
        config = AdapterConfig(claim_boards={REPO: "label"})
        self.writer.github_webhook(
            "issues", _payload("opened", issue=_issue()), config=config)
        writes = self.writer.github_webhook(
            "issues",
            _payload("labeled", issue=_issue(labels=("claimed",)),
                     label={"name": "claimed"}),
            config=config)
        self.assertIn("claim.no_holder_named", writes)
        # The label lands; the claim columns do not move.
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE number = 1765"),
            (None,))
        labels = [r[0] for r in self.db.execute(
            "SELECT label FROM issue_labels").fetchall()]
        self.assertEqual(labels, ["claimed"])

    # -- the GitHub ingress: pull requests and checks --

    def _pr(self, number=1771, state="open", merged=False, sha="abc1234"):
        return {"number": number, "title": "the write side's PR",
                "state": state, "merged": merged,
                "merged_at": "2026-12-22T10:00:00Z" if merged else None,
                "merge_commit_sha": "def5678" if merged else None,
                "head": {"sha": sha}, "draft": False,
                "html_url": f"https://github.com/{REPO}/pull/{number}",
                "created_at": "2026-12-22T08:00:00Z",
                "updated_at": "2026-12-22T08:05:00Z"}

    def test_pull_request_upsert_and_merge_state(self):
        self.writer.github_webhook(
            "pull_request", _payload("opened", pull_request=self._pr()))
        row = self._one(
            "SELECT title, state, head FROM pull_requests WHERE number = 1771")
        self.assertEqual(row, ("the write side's PR", "open", "abc1234"))
        self.writer.github_webhook(
            "pull_request",
            _payload("closed", pull_request=self._pr(state="closed",
                                                     merged=True)))
        self.assertEqual(
            self._one("SELECT state FROM pull_requests WHERE number = 1771")[0],
            "merged")
        self.assertEqual(self._count("pull_requests"), 1)

    def test_check_run_fact_merges_onto_the_pr_row(self):
        self.writer.github_webhook(
            "pull_request", _payload("opened", pull_request=self._pr()))
        run = {"name": "prove", "status": "completed",
               "conclusion": "success", "head_sha": "abc1234",
               "started_at": "2026-12-22T08:10:00Z",
               "completed_at": "2026-12-22T08:20:00Z",
               "pull_requests": [{"number": 1771,
                                  "head": {"sha": "abc1234"}}]}
        payload = _payload("completed", check_run=run)
        writes = self.writer.github_webhook("check_run", payload)
        self.assertEqual(writes, ["pull_request.checks"])
        checks = self._one(
            "SELECT checks FROM pull_requests WHERE number = 1771")[0]
        self.assertEqual(checks, {"prove": {
            "state": "completed", "conclusion": "success",
            "updated_at": "2026-12-22T08:20:00Z",
            "head_sha": "abc1234"}})
        # Redelivery: the same fact in place, no error,
        # and a second run's fact merges beside the first.
        self.writer.github_webhook("check_run", payload)
        run2 = dict(run, name="floor", conclusion="failure")
        self.writer.github_webhook(
            "check_run", _payload("completed", check_run=run2))
        checks = self._one(
            "SELECT checks FROM pull_requests WHERE number = 1771")[0]
        self.assertEqual(sorted(checks), ["floor", "prove"])
        self.assertEqual(checks["floor"]["conclusion"], "failure")
        self.assertEqual(self._count("pull_requests"), 1)

    def test_check_run_fact_lands_by_head_after_the_merge(self):
        """GR #1852: the delivery's named association is
        computed against the PRs standing open, so it
        ends at the merge — the run's own head_sha is
        the fact that survives, and a delivery naming
        no target still lands its fact on the standing
        row whose head it carries, so the carriage
        follows the runs to their settlement past the
        merge instant (PR #1824's frozen row is the
        finding this cures)."""
        self.writer.github_webhook(
            "pull_request", _payload("opened", pull_request=self._pr()))
        self.writer.github_webhook(
            "pull_request",
            _payload("closed", pull_request=self._pr(state="closed",
                                                     merged=True)))
        run = {"name": "prove", "status": "completed",
               "conclusion": "success", "head_sha": "abc1234",
               "started_at": "2026-12-22T08:10:00Z",
               "completed_at": "2026-12-22T08:20:00Z",
               "pull_requests": []}
        writes = self.writer.github_webhook(
            "check_run", _payload("completed", check_run=run))
        self.assertEqual(writes, ["pull_request.checks"])
        checks = self._one(
            "SELECT checks FROM pull_requests WHERE number = 1771")[0]
        self.assertEqual(checks, {"prove": {
            "state": "completed", "conclusion": "success",
            "updated_at": "2026-12-22T08:20:00Z",
            "head_sha": "abc1234"}})
        # A delivery whose head no standing row carries,
        # naming no target, writes nothing.
        run2 = dict(run, name="floor", head_sha="0000ffff")
        writes = self.writer.github_webhook(
            "check_run", _payload("completed", check_run=run2))
        self.assertEqual(writes, [])
        checks = self._one(
            "SELECT checks FROM pull_requests WHERE number = 1771")[0]
        self.assertEqual(sorted(checks), ["prove"])

    def test_a_moved_head_turns_the_check_set_over(self):
        """GR #1899: the check set is one head's runs.
        A delivery moving the row's head turns the set
        over — the old head's facts leave the judged
        set, a fact already attributed to the new head
        (a run that landed early, by name) stays — and
        a delivery naming no head leaves the standing
        head, and its set, untouched."""
        self.writer.github_webhook(
            "pull_request", _payload("opened", pull_request=self._pr()))
        run = {"name": "prove", "status": "completed",
               "conclusion": "success", "head_sha": "abc1234",
               "started_at": "2026-12-22T08:10:00Z",
               "completed_at": "2026-12-22T08:20:00Z",
               "pull_requests": [{"number": 1771,
                                  "head": {"sha": "abc1234"}}]}
        self.writer.github_webhook(
            "check_run", _payload("completed", check_run=run))
        early = dict(run, name="floor", head_sha="bbbb2222")
        self.writer.github_webhook(
            "check_run", _payload("completed", check_run=early))
        checks = self._one(
            "SELECT checks FROM pull_requests WHERE number = 1771")[0]
        self.assertEqual(sorted(checks), ["floor", "prove"])
        # The head moves: only the new head's fact stays.
        self.writer.github_webhook(
            "pull_request",
            _payload("synchronize",
                     pull_request=self._pr(sha="bbbb2222")))
        row = self._one(
            "SELECT head, checks FROM pull_requests WHERE number = 1771")
        self.assertEqual(row[0], "bbbb2222")
        self.assertEqual(sorted(row[1]), ["floor"])
        # A delivery naming no head states nothing
        # about it: the standing head stands.
        headless = self._pr()
        headless["head"] = {}
        self.writer.github_webhook(
            "pull_request",
            _payload("edited", pull_request=headless))
        self.assertEqual(
            self._one("SELECT head FROM pull_requests"
                      " WHERE number = 1771")[0], "bbbb2222")

    # -- the GitHub ingress: relations as signals --

    def test_blocked_by_lands_from_its_event(self):
        payload = _payload(
            "blocked_by_added",
            blocked_issue=_issue(1765), blocking_issue=_issue(1700),
            blocked_issue_id=111, blocking_issue_id=222,
            blocking_issue_repo={"full_name": REPO})
        writes = self.writer.github_webhook("issue_dependencies", payload)
        self.assertEqual(writes, ["issue.blocked_by", "wake.blocker-card"])
        blocker = self._one(
            "SELECT b.number FROM issues i JOIN issues b"
            " ON b.id = i.blocked_by WHERE i.number = 1765")
        self.assertEqual(blocker[0], 1700)
        # Redelivery: the same relation, no error.
        self.writer.github_webhook("issue_dependencies", payload)
        self.assertEqual(self._count("issues"), 2)
        # The removal clears it where it names that blocker.
        writes = self.writer.github_webhook(
            "issue_dependencies",
            _payload("blocked_by_removed",
                     blocked_issue=_issue(1765),
                     blocking_issue=_issue(1700),
                     blocking_issue_repo={"full_name": REPO}))
        self.assertEqual(writes, ["issue.blocked_by_cleared"])
        self.assertEqual(
            self._one("SELECT blocked_by FROM issues WHERE number = 1765"),
            (None,))

    def test_parentage_lands_from_its_event(self):
        payload = _payload(
            "parent_issue_added",
            sub_issue=_issue(1765), parent_issue=_issue(1763),
            sub_issue_id=111, parent_issue_id=333,
            parent_issue_repo={"full_name": REPO})
        writes = self.writer.github_webhook("sub_issues", payload)
        self.assertEqual(writes, ["issue.parent"])
        row = self._one(
            "SELECT p.number, i.level FROM issues i JOIN issues p"
            " ON p.id = i.parent_id WHERE i.number = 1765")
        self.assertEqual(row, (1763, 1))
        writes = self.writer.github_webhook(
            "sub_issues",
            _payload("parent_issue_removed",
                     sub_issue=_issue(1765), parent_issue=_issue(1763),
                     parent_issue_repo={"full_name": REPO}))
        self.assertEqual(writes, ["issue.parent_cleared"])
        self.assertEqual(
            self._one("SELECT parent_id, level FROM issues WHERE number = 1765"),
            (None, 0))

    # -- the per-surface writers --

    def _worker_event(self, kind, at, **kw):
        return make_event(
            kind, occurred_at=at, observed_at=at, provenance="observed",
            source_key=f"test:{kind}:{at}", source_record={},
            ingress="surfacemonitor", **kw)

    def test_worker_lifecycle_writes_worker_and_job(self):
        self._seed_issue()
        started = self._worker_event(
            "worker.started", 1000.0, worker="gr-seat-a",
            sub_contact="GameRight", door="signal.ingress",
            refs={"issue_ref": f"{REPO}#1765", "parent": "GameRight desk"},
            label="the write side")
        writes = self.writer.worker_event(started)
        self.assertEqual(writes, ["worker.opened", "work_record.opened"])
        row = self._one(
            "SELECT standing, current_item FROM workers"
            " WHERE name = 'gr-seat-a'")
        self.assertEqual(row, ("open", f"{REPO}#1765"))
        # The parent joined by name, at its derived level.
        levels = dict(self.db.execute(
            "SELECT name, level FROM workers").fetchall())
        self.assertEqual(levels, {"GameRight desk": 0, "gr-seat-a": 1})
        # A redelivered start opens no second Job.
        self.writer.worker_event(started)
        self.assertEqual(self._count("work_records"), 1)
        finished = self._worker_event(
            "worker.finished", 2000.0, worker="gr-seat-a",
            sub_contact="GameRight", door="signal.ingress",
            refs={"issue_ref": f"{REPO}#1765", "proof_ref": "PR #1771",
                  "parent": "GameRight desk"})
        writes = self.writer.worker_event(finished)
        self.assertEqual(writes, ["worker.finished", "work_record.closed"])
        job = self._one(
            "SELECT outcome, proof, finished_at IS NOT NULL"
            " FROM work_records")
        self.assertEqual(job, ("finished", "PR #1771", True))
        self.assertEqual(
            self._one("SELECT standing FROM workers WHERE name = 'gr-seat-a'")[0],
            "finished")

    # -- the finish clears the worker's claims (GR #1823) --

    def _claim_for(self, worker, number):
        body = (f"Claimant: {worker}\n"
                "Expected next movement: the build lands\n"
                "By when: 2026-12-22 12:00 CST\n")
        return self.writer.github_webhook(
            "issue_comment", self._comment_payload(body, number=number))

    def _finish(self, worker="gr-seat-a", number=1765, at=2000.0):
        return self.writer.worker_event(self._worker_event(
            "worker.finished", at, worker=worker,
            sub_contact="GameRight", door="signal.ingress",
            refs={"issue_ref": f"{REPO}#{number}",
                  "proof_ref": "PR #1825"}))

    def test_finish_clears_the_workers_held_claims(self):
        for number in (1765, 1766, 1767):
            self.writer.github_webhook(
                "issues", _payload("opened", issue=_issue(number)))
        self.writer.worker_event(self._worker_event(
            "worker.started", 1000.0, worker="gr-seat-a",
            sub_contact="GameRight", door="signal.ingress",
            refs={"issue_ref": f"{REPO}#1765", "parent": ""}, label="x"))
        self._claim_for("gr-seat-a", 1765)
        self._claim_for("gr-seat-a", 1766)
        self.writer.github_webhook(
            "issue_comment",
            self._comment_payload("/claim", author="seat-b", number=1767))
        writes = self._finish()
        # The finish's own writes, then one release per
        # claim the finisher held — no more, no fewer.
        self.assertEqual(
            writes, ["worker.finished", "work_record.closed",
                     "claim.released", "claim.released"])
        for number in (1765, 1766):
            self.assertEqual(
                self._one("SELECT claimed_by, claimed_at FROM issues"
                          " WHERE number = %s", (number,)), (None, None))
        # Another worker's hold is not the finisher's to
        # clear: seat-b's claim on 1767 stands untouched.
        holder = self._one(
            "SELECT w.name FROM issues i JOIN workers w"
            " ON w.id = i.claimed_by WHERE i.number = 1767")
        self.assertEqual(holder[0], "seat-b")
        # The twin carries the clear: the claim-holding
        # period of 1765 stands closed in issues_history,
        # under the finisher's name.
        closed = self._one(
            "SELECT count(*) FROM issues_history h JOIN workers w"
            " ON w.id = h.claimed_by WHERE h.number = 1765"
            " AND w.name = 'gr-seat-a' AND upper(h.sys_period) IS NOT NULL")
        self.assertGreaterEqual(closed[0], 1)

    def test_finish_declaim_rides_the_claims_channel(self):
        import psycopg

        listener = psycopg.connect(self.dsn, autocommit=True)
        try:
            listener.execute("LISTEN gameright_claims")
            self._seed_issue()
            self._claim_for("gr-seat-a", 1765)
            self._finish()
            got = [notice.payload for notice in listener.notifies(timeout=5)]
            released = [p for p in got if '"action":"released"' in p]
            self.assertEqual(len(released), 1)
            self.assertIn('"worker":"gr-seat-a"', released[0])
            self.assertIn('"number":1765', released[0])
            self.assertIn(f'"repo":"{REPO}"', released[0])
        finally:
            listener.close()

    def test_finish_holding_no_claim_writes_nothing_extra(self):
        import psycopg

        listener = psycopg.connect(self.dsn, autocommit=True)
        try:
            listener.execute("LISTEN gameright_claims")
            listener.execute("LISTEN gameright_domain")
            self._seed_issue()
            self.writer.worker_event(self._worker_event(
                "worker.started", 1000.0, worker="gr-seat-a",
                sub_contact="GameRight", door="signal.ingress",
                refs={"issue_ref": f"{REPO}#1765", "parent": ""},
                label="x"))
            list(listener.notifies(timeout=1))  # the seed's
            # and the start's notices stand collected; the
            # finish's own are what the assertions read
            writes = self._finish()
            self.assertEqual(writes, ["worker.finished", "work_record.closed"])
            got = [(n.channel, n.payload)
                   for n in listener.notifies(timeout=1)]
            self.assertEqual([g for g in got if g[0] == "gameright_claims"],
                             [])
            self.assertEqual(
                [g for g in got if '"table":"issues"' in g[1]], [])
            # No issue row moved, so the twin stands empty.
            self.assertEqual(self._count("issues_history"), 0)
        finally:
            listener.close()

    def test_worker_start_naming_untracked_issue_opens_no_job(self):
        started = self._worker_event(
            "worker.started", 1000.0, worker="gr-seat-a",
            sub_contact="GameRight", door="signal.ingress",
            refs={"issue_ref": f"{REPO}#9999", "parent": ""}, label="x")
        writes = self.writer.worker_event(started)
        self.assertEqual(writes, ["worker.opened"])
        self.assertEqual(self._count("work_records"), 0)

    # -- the launcher's terminal write (GR #1822) --------

    def _start_and_claim(self):
        self._seed_issue()
        self.writer.worker_event(self._worker_event(
            "worker.started", 1000.0, worker="gr-seat-a",
            sub_contact="GameRight", door="signal.ingress",
            refs={"issue_ref": f"{REPO}#1765", "parent": ""}, label="x"))
        self._claim_for("gr-seat-a", 1765)

    def test_worker_exit_clean_writes_finished(self):
        self._start_and_claim()
        writes = self.writer.worker_exit("gr-seat-a", died=False, at=3000.0)
        self.assertEqual(
            writes, ["worker.finished", "work_record.closed",
                     "claim.released"])
        self.assertEqual(
            self._one("SELECT standing, exit_state FROM workers"
                      " WHERE name = 'gr-seat-a'"),
            ("finished", None))
        job = self._one(
            "SELECT outcome, finished_at IS NOT NULL FROM work_records")
        self.assertEqual(job, ("finished", True))
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE number = 1765"),
            (None,))

    def test_worker_exit_death_writes_died_with_exit_state(self):
        self._start_and_claim()
        writes = self.writer.worker_exit(
            "gr-seat-a", died=True, exit_state="exit code 3", at=3000.0)
        self.assertEqual(
            writes, ["worker.died_unexpectedly", "work_record.closed",
                     "wake.worker-stopped", "claim.released"])
        self.assertEqual(
            self._one("SELECT standing, exit_state FROM workers"
                      " WHERE name = 'gr-seat-a'"),
            ("died", "exit code 3"))
        # The Job closes under the death's own outcome,
        # the exit state standing as its proof.
        job = self._one(
            "SELECT outcome, proof, finished_at IS NOT NULL"
            " FROM work_records")
        self.assertEqual(job, ("died", "exit code 3", True))
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE number = 1765"),
            (None,))
        # The twin carries the death's closing of the
        # life before it: the worker's open version
        # stands in the history, its period closed by
        # the death write.
        twin = self._one(
            "SELECT count(*) FROM workers_history"
            " WHERE name = 'gr-seat-a' AND standing = 'open'"
            " AND upper(sys_period) IS NOT NULL")
        self.assertGreaterEqual(twin[0], 1)

    def test_worker_exit_death_without_exit_state_is_refused(self):
        self._start_and_claim()
        with self.assertRaises(ValueError):
            self.writer.worker_exit("gr-seat-a", died=True, at=3000.0)
        self.assertEqual(
            self._one("SELECT standing FROM workers"
                      " WHERE name = 'gr-seat-a'"),
            ("open",))

    # -- parentage: the flat form's derivation (GR #1817) --

    def _desk_root(self, desk="GameRight"):
        """A desk root standing in the workers table: the
        desk's own start, which joins nothing — a root is
        its own, and the derivation never joins a worker
        to itself."""
        self.writer.worker_event(self._worker_event(
            "worker.started", 900.0, worker=desk, sub_contact=desk,
            refs={"issue_ref": "", "parent": ""}))
        row = self._one(
            "SELECT id, parent_id FROM workers WHERE name = %s", (desk,))
        self.assertIsNone(row[1])
        return row[0]

    def test_flat_form_start_joins_desk_from_sub_contact(self):
        root = self._desk_root()
        self._seed_issue()
        # The flat emission form: no parent field stands in
        # its refs — the desk rides the envelope alone.
        started = self._worker_event(
            "worker.started", 1000.0, worker="gr-seat-flat",
            sub_contact="GameRight", door="signal.write",
            refs={"issue_ref": f"{REPO}#1765", "parent": ""},
            label="the flat form")
        writes = self.writer.worker_event(started)
        self.assertEqual(writes, ["worker.opened", "work_record.opened"])
        row = self._one(
            "SELECT parent_id, level FROM workers"
            " WHERE name = 'gr-seat-flat'")
        self.assertEqual(row, (root, 1))
        # And the seating act seats it whole: the desk's
        # assignments entry and a prepped tree stand, and
        # assign_next takes the claim, the tree, and opens
        # the Job — the staged form of GR #1769's proof,
        # run for the flat form.
        from gameright.signal import domainassign
        seat = self._one(
            "SELECT id FROM workers WHERE name = 'gr-seat-flat'")[0]
        repo_id = self._one(
            "SELECT id FROM repositories WHERE name = 'GameRight'")[0]
        issue_id = self._one(
            "SELECT id FROM issues WHERE number = 1765")[0]
        self.db.execute(
            "INSERT INTO assignments (root_worker_id, name, repository_id)"
            " VALUES (%s, 'GameRight', %s)", (root, repo_id))
        tree = self.db.execute(
            "INSERT INTO worktree_queue"
            " (name, path, repository_id, preparation)"
            " VALUES ('wt-flat', '/tmp/wt-flat', %s, 'clean tree')"
            " RETURNING id", (repo_id,)).fetchone()[0]
        self.db.commit()
        got = domainassign.assign_next(self.db, seat, door="signal.write")
        self.assertIsNotNone(got)
        self.assertEqual(got.issue_id, issue_id)
        self.assertEqual(got.worktree_queue_id, tree)
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (issue_id,))[0],
            seat)

    def test_explicit_parent_governs_over_the_derivation(self):
        root = self._desk_root()
        started = self._worker_event(
            "worker.started", 1000.0, worker="gr-seat-a",
            sub_contact="GameRight", door="signal.ingress",
            refs={"issue_ref": "", "parent": "GameRight desk"},
            label="the nested form")
        self.writer.worker_event(started)
        parent = self._one(
            "SELECT p.name FROM workers w JOIN workers p"
            " ON p.id = w.parent_id WHERE w.name = 'gr-seat-a'")
        self.assertEqual(parent[0], "GameRight desk")
        self.assertNotEqual(
            self._one("SELECT parent_id FROM workers"
                      " WHERE name = 'gr-seat-a'")[0], root)

    def test_underivable_desk_lands_parentless_and_mints_nothing(self):
        # A sub_contact naming no standing row derives
        # nothing: the worker lands as its own root, and no
        # row is minted for the name it carried.
        started = self._worker_event(
            "worker.started", 1000.0, worker="gr-seat-a",
            sub_contact="No Such Desk", door="signal.ingress",
            refs={"issue_ref": "", "parent": ""}, label="x")
        self.writer.worker_event(started)
        self.assertIsNone(self._one(
            "SELECT parent_id FROM workers WHERE name = 'gr-seat-a'")[0])
        self.assertEqual(self._count("workers"), 1)
        # And a start naming no desk at all the same.
        started = self._worker_event(
            "worker.started", 1100.0, worker="gr-seat-b",
            sub_contact="", door="signal.ingress",
            refs={"issue_ref": "", "parent": ""}, label="x")
        self.writer.worker_event(started)
        self.assertIsNone(self._one(
            "SELECT parent_id FROM workers WHERE name = 'gr-seat-b'")[0])

    def test_retired_desk_stamp_reads_as_the_standing_name(self):
        # The fold's canonicalization, in the writer: a
        # stamp in a retired name joins the standing root.
        root = self._desk_root("DepthDriver")
        started = self._worker_event(
            "worker.started", 1000.0, worker="dd-seat-a",
            sub_contact="DepthDriver HQ", door="signal.ingress",
            refs={"issue_ref": "", "parent": ""}, label="x")
        self.writer.worker_event(started)
        self.assertEqual(
            self._one("SELECT parent_id FROM workers"
                      " WHERE name = 'dd-seat-a'")[0], root)

    def test_parentless_seat_joins_its_desk_at_its_next_write(self):
        # A seat that landed parentless — its desk's root
        # stood nowhere when it started — joins the desk
        # when a later write carries the derivation: a
        # repeated start fills the standing NULL parent,
        # and a finish joins a seat that never re-started.
        started = self._worker_event(
            "worker.started", 1000.0, worker="gr-seat-late",
            sub_contact="GameRight", door="signal.write",
            refs={"issue_ref": "", "parent": ""}, label="x")
        self.writer.worker_event(started)
        self.assertIsNone(self._one(
            "SELECT parent_id FROM workers WHERE name = 'gr-seat-late'")[0])
        root = self._desk_root()
        self.writer.worker_event(self._worker_event(
            "worker.started", 1100.0, worker="gr-seat-late",
            sub_contact="GameRight", door="signal.write",
            refs={"issue_ref": "", "parent": ""}, label="x"))
        self.assertEqual(
            self._one("SELECT parent_id FROM workers"
                      " WHERE name = 'gr-seat-late'")[0], root)
        # The finish's road, for a seat that never re-started.
        self.writer.worker_event(self._worker_event(
            "worker.started", 1000.0, worker="gr-seat-quiet",
            sub_contact="DepthDriver", door="signal.write",
            refs={"issue_ref": "", "parent": ""}, label="x"))
        dd_root = self._desk_root("DepthDriver")
        self.writer.worker_event(self._worker_event(
            "worker.finished", 2000.0, worker="gr-seat-quiet",
            sub_contact="DepthDriver", door="signal.write",
            refs={"issue_ref": "", "parent": "", "proof_ref": "done"}))
        row = self._one(
            "SELECT parent_id, standing FROM workers"
            " WHERE name = 'gr-seat-quiet'")
        self.assertEqual(row, (dd_root, "finished"))

    def test_flag_stop_writes_and_clears(self):
        stopped = self._worker_event(
            "worker.flag_stopped", 1500.0, worker="gr-seat-a",
            sub_contact="GameRight",
            refs={"issue_ref": "", "parent": "", "species": "approval",
                  "act_blocked": "the push", "tree": "seat/tree"})
        writes = self.writer.worker_event(stopped)
        self.assertEqual(writes, ["flag_stop.written", "wake.worker-stopped"])
        self.writer.worker_event(stopped)  # redelivery: no second row
        self.assertEqual(self._count("flag_stops"), 1)
        self.assertEqual(self._count("wake_entries"), 1)
        cleared = self._worker_event(
            "worker.flag_cleared", 1600.0, worker="gr-seat-a",
            sub_contact="GameRight",
            refs={"issue_ref": "", "parent": "", "clearance": "author-word"})
        writes = self.writer.worker_event(cleared)
        self.assertEqual(writes, ["flag_stop.cleared"])
        self.assertIsNotNone(
            self._one("SELECT cleared_at FROM flag_stops")[0])

    # -- the Resource Monitor's writers --

    def _record(self, **kw):
        record = {"id": "job-1", "title": "the suite", "class": "suite",
                  "submitted_by": "main", "issue": f"{REPO}#1765",
                  "door": "signal.system", "status": "queued",
                  "submitted_at": "2026-12-22T08:00:00-06:00",
                  "started_at": None, "finished_at": None,
                  "exit_code": None}
        record.update(kw)
        return record

    def test_resource_transitions_progress_one_row(self):
        self._seed_issue()
        writes = self.writer.resource_transition(
            "heavy-cpu", self._record(), "queued")
        self.assertEqual(writes, ["resource.queued"])
        # A redelivered queued act stands the same row.
        self.writer.resource_transition("heavy-cpu", self._record(), "queued")
        self.assertEqual(self._count("resource_queue"), 1)
        writes = self.writer.resource_transition(
            "heavy-cpu",
            self._record(status="running",
                         started_at="2026-12-22T08:01:00-06:00"),
            "started")
        self.assertEqual(writes, ["resource.started"])
        writes = self.writer.resource_transition(
            "heavy-cpu",
            self._record(status="finished", exit_code=0,
                         finished_at="2026-12-22T08:09:00-06:00",
                         finished_at_epoch=1766400000.0),
            "finished")
        self.assertEqual(writes, ["resource.finished"])
        row = self._one(
            "SELECT queue, kind, state, started_at IS NOT NULL,"
            " finished_at IS NOT NULL FROM resource_queue")
        self.assertEqual(row, ("heavy-cpu", "suite", "finished", True, True))

    def test_resource_started_without_a_standing_row_writes_nothing(self):
        writes = self.writer.resource_transition(
            "gpu", self._record(**{"class": "gpu"}), "started")
        self.assertEqual(writes, ["resource.no_standing_row"])
        self.assertEqual(self._count("resource_queue"), 0)

    def test_resource_refusal_is_its_own_row(self):
        writes = self.writer.resource_transition(
            "gpu", self._record(**{"class": "gpu", "status": "refused"}),
            "refused", reason="the class is not declared")
        self.assertEqual(writes, ["resource.refused"])
        row = self._one("SELECT state, error FROM resource_queue")
        self.assertEqual(row, ("refused", "the class is not declared"))

    def test_worktree_movements_take_and_retire(self):
        self._seed_issue()
        started = self._worker_event(
            "worker.started", 1000.0, worker="gr-seat-a",
            sub_contact="GameRight", door="signal.system",
            refs={"issue_ref": f"{REPO}#1765", "parent": ""}, label="x")
        self.writer.worker_event(started)
        change = PoolChange(action="prepared", repo=REPO,
                            path="/trees/pool-1", base="a435ecfe", at=900.0)
        writes = self.writer.worktree_movement(change)
        self.assertEqual(writes, ["worktree.prepared"])
        self.writer.worktree_movement(change)  # redelivery: one entry
        self.assertEqual(self._count("worktree_queue"), 1)
        writes = self.writer.worktree_movement(PoolChange(
            action="assigned", repo=REPO, path="/trees/pool-1",
            worker="gr-seat-a", at=1000.0))
        self.assertEqual(writes, ["worktree.taken"])
        row = self._one(
            "SELECT state, job_id IS NOT NULL FROM worktree_queue")
        self.assertEqual(row, ("taken", True))
        writes = self.writer.worktree_movement(PoolChange(
            action="released", repo=REPO, path="/trees/pool-1", at=2000.0))
        self.assertEqual(writes, ["worktree.spent"])
        self.assertEqual(
            self._one("SELECT state FROM worktree_queue")[0], "spent")

    # -- NOTIFY at commit --

    def test_notices_fire_with_key_payloads(self):
        import psycopg

        listener = psycopg.connect(self.dsn, autocommit=True)
        try:
            listener.execute("LISTEN gameright_domain")
            listener.execute("LISTEN gameright_claims")
            self._seed_issue()
            self.writer.github_webhook(
                "issue_comment", self._comment_payload("/claim",
                                                       author="seat-b"))
            got = {}
            for notice in listener.notifies(timeout=5):
                got.setdefault(notice.channel, []).append(notice.payload)
            self.assertIn("gameright_domain", got)
            self.assertIn("gameright_claims", got)
            claim = got["gameright_claims"][0]
            self.assertIn('"action":"taken"', claim)
            self.assertIn('"worker":"seat-b"', claim)
            domain = " ".join(got["gameright_domain"])
            self.assertIn('"table":"issues"', domain)
            self.assertIn(f'"key":"{REPO}#1765"', domain)
        finally:
            listener.close()

    def test_no_holder_claim_fires_no_claim_notice(self):
        import psycopg

        config = AdapterConfig(claim_boards={REPO: "label"})
        listener = psycopg.connect(self.dsn, autocommit=True)
        try:
            listener.execute("LISTEN gameright_claims")
            self.writer.github_webhook(
                "issues", _payload("opened", issue=_issue()), config=config)
            self.writer.github_webhook(
                "issues",
                _payload("labeled", issue=_issue(labels=("claimed",)),
                         label={"name": "claimed"}),
                config=config)
            got = list(listener.notifies(timeout=1))
            self.assertEqual(got, [])
        finally:
            listener.close()


if __name__ == "__main__":
    unittest.main()

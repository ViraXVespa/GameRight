from __future__ import annotations
import json
import os
import unittest

import domainconsumekit  # noqa: F401  (path + shared names)
from domainscratchkit import create_scratch, drop_scratch, scratch_dsn
from gameright.signal import domainconsume, domainread, domainschema

DSN = os.environ.get("GAMERIGHT_TEST_POSTGRES_DSN", "")


def _checks(head):
    return {"prove": {"state": "completed",
                      "conclusion": "success",
                      "updated_at": "2026-12-28T10:00:00Z",
                      "head_sha": head}}


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class CompositionConsumerPostgresTests(unittest.TestCase):
    """DD #3095 slice 2's consumer specimens
    (GR #2511): the composition consumer cranks the
    composition act once per standing ground (head,
    tip, checks) for open DepthDriver rows, gates
    every other repo's rows away, and leaves an
    unanswered crank unmarked for the next cycle —
    against one scratch database, in the domain
    suites' form."""

    _scratch = "gr_consume_compose"

    @classmethod
    def setUpClass(cls):
        cls.dsn = scratch_dsn(DSN, cls._scratch)
        create_scratch(DSN, cls._scratch)

    @classmethod
    def tearDownClass(cls):
        drop_scratch(DSN, cls._scratch)

    def setUp(self):
        import psycopg

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        domainread.apply_read_layer(self.db)
        self.dd = self.db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'DepthDriver') RETURNING id"
        ).fetchone()[0]
        self.gr = self.db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'GameRight') RETURNING id"
        ).fetchone()[0]
        self.db.commit()
        self.cranks = []
        self.answer = (True, "watch compose: composed")
        self.tip = "tip-one"

        def execute(repo, number, checkout):
            self.cranks.append((repo, number))
            return self.answer

        def prepare(repo, number):
            return "/unused-checkout"

        def verdict(db, owner, name, number):
            return {"checks": ["prove:success"]}

        listener = psycopg.connect(self.dsn)
        self.consumer = domainconsume.CompositionConsumer(
            listener, self.db, checkout_root="/unused",
            execute=execute, prepare=prepare,
            tip=lambda repo: self.tip, verdict=verdict)
        self.addCleanup(listener.close)
        self.addCleanup(self.db.close)

    # -- seeding --

    def _pr(self, repo_id, number, *, state="open",
            head="abc123", armed=True, draft=False):
        # GR #2884's restatement: the seeds carry the
        # arming standing the consumer's gate now
        # reads — the standing specimens' subject is
        # the crank discipline over armed pull
        # requests, and an unseeded arming (NULL)
        # reads as no arming standing, which would
        # gate every one of them. The unarmed and
        # draft specimens below seed their standings
        # explicitly.
        row = self.db.execute(
            "INSERT INTO pull_requests (repository_id, number,"
            " title, state, head, checks, armed, draft) VALUES"
            " (%s, %s, %s, %s, %s, %s::jsonb, %s, %s)"
            " RETURNING id",
            (repo_id, number, f"PR {number}", state, head,
             json.dumps(_checks(head)), armed, draft),
        ).fetchone()[0]
        self.db.commit()
        return row

    def _cycle(self):
        return self.consumer._act([], [])

    # -- specimens --

    def test_an_open_depthdriver_pr_is_cranked_once(self):
        self._pr(self.dd, 3100)
        result = self._cycle()
        self.assertEqual(
            self.cranks, [("ViraXVespa/DepthDriver", 3100)])
        self.assertEqual(len(result.cranked), 1)
        result = self._cycle()
        self.assertEqual(len(self.cranks), 1)
        self.assertEqual(result.deduped, 1)

    def test_another_repos_pr_is_gated_away(self):
        self._pr(self.gr, 2511)
        result = self._cycle()
        self.assertEqual(self.cranks, [])
        self.assertEqual(result.gated, 1)

    def test_a_closed_pr_is_outside_the_ground(self):
        self._pr(self.dd, 3100, state="closed")
        result = self._cycle()
        self.assertEqual(self.cranks, [])

    def test_an_unanswered_crank_is_retried_next_cycle(self):
        self._pr(self.dd, 3100)
        self.answer = (False, "the act refused: board")
        result = self._cycle()
        self.assertEqual(len(result.refused), 1)
        self.answer = (True, "watch compose: composed")
        result = self._cycle()
        self.assertEqual(len(self.cranks), 2)
        self.assertEqual(len(result.cranked), 1)

    def test_a_moved_tip_is_a_new_ground(self):
        self._pr(self.dd, 3100)
        self._cycle()
        self.tip = "tip-two"
        result = self._cycle()
        self.assertEqual(len(self.cranks), 2)
        self.assertEqual(len(result.cranked), 1)

    def test_a_moved_head_is_a_new_ground(self):
        row = self._pr(self.dd, 3100)
        self._cycle()
        self.db.execute(
            "UPDATE pull_requests SET head = 'def456'"
            " WHERE id = %s", (row,))
        self.db.commit()
        result = self._cycle()
        self.assertEqual(len(self.cranks), 2)

    # -- GR #2884: the arming gate and its statements --

    def _consumer_with(self, **overrides):
        import psycopg

        seams = {
            "checkout_root": "/unused",
            "execute": lambda repo, number, checkout: (
                self.cranks.append((repo, number)),
                self.answer)[1],
            "prepare": lambda repo, number: "/unused-checkout",
            "tip": lambda repo: self.tip,
            "verdict": lambda db, owner, name, number: {
                "checks": ["prove:success"]},
        }
        seams.update(overrides)
        listener = psycopg.connect(self.dsn)
        self.addCleanup(listener.close)
        return domainconsume.CompositionConsumer(
            listener, self.db, **seams)

    def test_an_unarmed_settled_red_pr_is_stated_once(self):
        # The PR #3163 specimen: never armed, its
        # head settled red — the consumer states the
        # conjunction once, naming the owed act, and
        # never cranks or prepares a checkout.
        self._pr(self.dd, 3163, armed=False)
        consumer = self._consumer_with(
            verdict=lambda db, owner, name, number: {
                "state": "red", "checks": ["prove:failure"]})
        result = consumer._act([], [])
        self.assertEqual(self.cranks, [])
        self.assertEqual(len(result.stated), 1)
        subject, text = result.stated[0]
        self.assertEqual(subject, "ViraXVespa/DepthDriver#3163")
        self.assertIn("the owed act is the arming", text)
        self.assertIn("no fold was skipped", text)
        result = consumer._act([], [])
        self.assertEqual(self.cranks, [])
        self.assertEqual(result.stated, [])
        self.assertEqual(result.deduped, 1)

    def test_an_unarmed_green_pr_is_counted_not_stated(self):
        self._pr(self.dd, 3164, armed=None)
        consumer = self._consumer_with(
            verdict=lambda db, owner, name, number: {
                "state": "green", "checks": ["prove:success"]})
        result = consumer._act([], [])
        self.assertEqual(self.cranks, [])
        self.assertEqual(result.unarmed, 1)
        self.assertEqual(result.stated, [])

    def test_an_arming_landing_rejudges_the_ground(self):
        row = self._pr(self.dd, 3165, armed=False)
        consumer = self._consumer_with(
            verdict=lambda db, owner, name, number: {
                "state": "red", "checks": ["prove:failure"]})
        consumer._act([], [])
        self.assertEqual(self.cranks, [])
        self.db.execute(
            "UPDATE pull_requests SET armed = true"
            " WHERE id = %s", (row,))
        self.db.commit()
        result = consumer._act([], [])
        self.assertEqual(
            self.cranks, [("ViraXVespa/DepthDriver", 3165)])
        self.assertEqual(len(result.cranked), 1)

    def test_a_draft_is_gated_even_armed(self):
        self._pr(self.dd, 3166, armed=True, draft=True)
        result = self._cycle()
        self.assertEqual(self.cranks, [])
        self.assertEqual(result.gated, 1)

    def test_a_prep_refusal_is_stated_on_the_face_once(self):
        # The PR #3172 specimen: the preparation
        # refuses on the same ground across cycles —
        # the refusal stands on the pull request's
        # face once, and the second cycle counts it
        # stated instead of repeating it in the log.
        self._pr(self.dd, 3172)
        posted = []

        def prepare(repo, number):
            raise RuntimeError("the branch is held by "
                               "another checkout")

        def face_post(repo, number, text):
            posted.append(text)
            return True

        consumer = self._consumer_with(
            prepare=prepare, face_post=face_post,
            face_read=lambda repo, number: list(posted))
        result = consumer._act([], [])
        self.assertEqual(len(posted), 1)
        self.assertIn("Composition consumer (GR #2884)",
                      posted[0])
        self.assertIn("the branch is held", posted[0])
        self.assertEqual(len(result.stated), 1)
        self.assertEqual(result.refused, [])
        result = consumer._act([], [])
        self.assertEqual(len(posted), 1)
        self.assertEqual(result.refused, [])
        self.assertEqual(result.deduped, 1)

    def test_a_merged_prs_checkout_is_reaped(self):
        # The reap rides the landing's own movement:
        # the merged pull request's checkout goes in
        # the cycle its row stands merged; the open
        # one's and the rowless one's stand.
        import tempfile
        from pathlib import Path

        self._pr(self.dd, 3200, state="merged")
        self._pr(self.dd, 3201)
        root = Path(tempfile.mkdtemp())
        slug = "ViraXVespa-DepthDriver"
        for number in (3200, 3201, 3999):
            (root / f"{slug}-pr-{number}").mkdir()
        reaped = []
        consumer = self._consumer_with(
            checkout_root=str(root),
            reap=lambda work: reaped.append(work.name))
        result = consumer._act([], [])
        self.assertEqual(
            reaped, [f"{slug}-pr-3200"])
        self.assertEqual(
            [subject for subject, _ in result.reaped],
            ["ViraXVespa/DepthDriver#3200"])


if __name__ == "__main__":
    unittest.main()

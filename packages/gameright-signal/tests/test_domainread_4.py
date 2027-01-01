from __future__ import annotations
from domainreadkit import *  # noqa: F401,F403
from gameright.signal import domainread, domainschema, domainwrite  # noqa: E402


class DomainReadPostgres_part3:
    def test_the_conditions_stand_named_in_the_document(self):
        db = self.db
        aged = "tstzrange(now() - interval '3 hours', NULL, '[)')"
        # A seat gone in the world, its finish never in
        # the tables (the corrected audit's live form):
        # aged on every trace it leaves, holding a claim
        # and an open Job.
        lifeless = db.execute(
            "INSERT INTO workers (name, kind, parent_id, sys_period)"
            " VALUES ('gr-lifeless', 'seat', %s, " + aged + ")"
            " RETURNING id",
            (self.desk,),
        ).fetchone()[0]
        claimed = db.execute(
            "INSERT INTO issues (repository_id, number, title,"
            " claimed_by, claimed_at) VALUES (%s, 1901, 'Held', %s,"
            " now() - interval '3 hours') RETURNING id",
            (self.repo, lifeless),
        ).fetchone()[0]
        self.assertIsNotNone(claimed)
        db.execute(
            "INSERT INTO work_records (worker_id, issue_id, desk,"
            " started_at) VALUES (%s, %s, 'GameRight',"
            " now() - interval '3 hours')",
            (lifeless, self.issue),
        )
        # A holder standing finished in the tables, its
        # claim standing (the branch's pictured form),
        # and a started resource entry under it.
        holder = db.execute(
            "INSERT INTO workers (name, kind, parent_id, standing)"
            " VALUES ('gr-finished-holder', 'seat', %s, 'finished')"
            " RETURNING id",
            (self.desk,),
        ).fetchone()[0]
        db.execute(
            "INSERT INTO issues (repository_id, number, title,"
            " claimed_by, claimed_at) VALUES (%s, 1902, 'Held', %s,"
            " now() - interval '1 hour')",
            (self.repo, holder),
        )
        db.execute(
            "INSERT INTO resource_queue (queue, kind, state, worker_id,"
            " issue_id, started_at) VALUES ('gpu', 'render', 'started',"
            " %s, %s, now() - interval '1 hour')",
            (holder, self.issue),
        )
        # The launcher's death, standing as its own row.
        db.execute(
            "INSERT INTO workers (name, kind, parent_id, standing,"
            " exit_state) VALUES ('gr-died', 'seat', %s, 'died',"
            " 'exit code 3')",
            (self.desk,),
        )
        # A taken worktree entry whose Job stands
        # finished.
        done_job = db.execute(
            "INSERT INTO work_records (worker_id, issue_id, desk,"
            " started_at, finished_at, outcome) VALUES (%s, %s,"
            " 'GameRight', now() - interval '1 hour',"
            " now() - interval '30 minutes', 'finished') RETURNING id",
            (self.seat, self.issue),
        ).fetchone()[0]
        db.execute(
            "INSERT INTO worktree_queue (name, path, repository_id,"
            " state, job_id, taken_at) VALUES ('pool-taken',"
            " '/tmp/pool-taken', %s, 'taken', %s,"
            " now() - interval '30 minutes')",
            (self.repo, done_job),
        )
        # The two silences that are not deaths: a worker
        # stopped on a flag (its stop explains it), and a
        # root the assignments table names.
        stopped = db.execute(
            "INSERT INTO workers (name, kind, parent_id, sys_period)"
            " VALUES ('gr-stopped', 'seat', %s, " + aged + ")"
            " RETURNING id",
            (self.desk,),
        ).fetchone()[0]
        db.execute(
            "INSERT INTO flag_stops (worker_id, species, stopped_at)"
            " VALUES (%s, 'approval', now() - interval '3 hours')",
            (stopped,),
        )
        old_root = db.execute(
            "INSERT INTO workers (name, kind, sys_period)"
            " VALUES ('OldDesk', 'desk', " + aged + ") RETURNING id"
        ).fetchone()[0]
        db.execute(
            "INSERT INTO assignments (root_worker_id, name)"
            " VALUES (%s, 'OldDesk')",
            (old_root,),
        )
        # The silent root stands registered in the
        # record's own form (GR #3074): a desk the
        # enrolment records never name derives
        # nothing, so the specimen's desk stands its
        # link under the fixture's enrolled parent.
        db.execute(
            "INSERT INTO desk_parents"
            " (desk_name, parent_surface, standing, source,"
            " source_key)"
            " VALUES ('OldDesk', 'muse', 'stated', 'declaration',"
            " 'declaration:link:OldDesk')"
            " ON CONFLICT (source_key) DO NOTHING")
        # The reconciler's corrections, persisted.
        db.execute(
            "INSERT INTO reconciler_corrections"
            " (kind, table_name, row_id, ground, corrected_at)"
            " VALUES ('orphaned-job', 'work_records', 41,"
            " 'the worker stands finished; its open Job is"
            " closed as reconciled', now() - interval '1 minute'),"
            " ('stale-claim', 'issues', 42,"
            " 'the holder stands finished; the claim is"
            " released', now())"
        )
        db.commit()

        # GR #2617's arms in Step 6e's form: the
        # conditions stand on the movements and
        # current-set views, read live at the asking
        # — no refresh prepares a generation for the
        # branches to picture, and the panel carries
        # the instances as the page read below
        # carries them.
        conditions = [
            (row["condition"], row["table"], row["key"],
             row["ground"])
            for row in domainread.read_panel(db, "conditions")
        ]
        by_pair = {(c[0], c[2]): c for c in conditions}
        # The set is exhaustive by design: beside the
        # members this specimen seeds for itself, it
        # carries the kinds the fixture's standing
        # world draws under the branches that landed
        # after the set was first written — seat-held
        # (GR #2245) on the fixture seat's uncleared
        # stop and on gr-stopped's, pr-undated
        # (GR #2583) on the fixture's undated pull
        # request, open-course-silence (GR #2182) on
        # the lifeless seat's open course, and
        # trigger-never-succeeded (GR #2014) on the
        # fixture's failed-only trigger (GR #2551's
        # restatement) — and, since GR #2871 cured
        # the stale derivation's assignment-root
        # exemption, the silent root OldDesk's own
        # pair: a desk with no sign of life stands
        # named in the conditions as a seat does,
        # its silence stated, not exempted.
        self.assertEqual(
            set(by_pair),
            {
                ("stale-claim", "ViraXVespa/GameRight#1901"),
                ("stale-claim", "ViraXVespa/GameRight#1902"),
                ("orphaned-job", "gr-lifeless"),
                ("stranded-worktree", "pool-taken"),
                ("stranded-resource", "gpu"),
                ("died-unexpectedly", "gr-died"),
                ("died-unexpectedly", "gr-lifeless"),
                ("died-unexpectedly", "OldDesk"),
                ("quiet-seat-residue", "gr-lifeless"),
                ("quiet-seat-residue", "OldDesk"),
                ("seat-held", "gr-stopped"),
                ("seat-held", "gr-1767-read-seat"),
                ("pr-undated", "ViraXVespa/GameRight#1771"),
                ("open-course-silence", "gr-lifeless"),
                ("trigger-never-succeeded", "trigger size-sweep"),
            },
        )
        # Each ground states the form the instance
        # presents: the audit's unseen form named as
        # such, the branch's pictured form in its words,
        # the death with its exit state.
        self.assertIn("no sign of life",
                      by_pair[("stale-claim",
                               "ViraXVespa/GameRight#1901")][3])
        self.assertIn("stands finished",
                      by_pair[("stale-claim",
                               "ViraXVespa/GameRight#1902")][3])
        self.assertIn("exit code 3",
                      by_pair[("died-unexpectedly", "gr-died")][3])
        self.assertIn("bounded",
                      by_pair[("died-unexpectedly", "gr-lifeless")][3])
        # The later branches' members in their forms:
        # the hold in its words on the fixture seat
        # (whose stop carries its act and tree), the
        # undated record naming its missing opening.
        self.assertIn("stands held on a flag",
                      by_pair[("seat-held", "gr-1767-read-seat")][3])
        self.assertIn("no opened_at",
                      by_pair[("pr-undated",
                               "ViraXVespa/GameRight#1771")][3])

        # The aged standing stands on the worker rows:
        # the lifeless seat aged with its last movement,
        # the stopped unaged — and, since GR #2871, the
        # silent root aged as itself: its tree carries
        # no act newer than its creation, so the root
        # reads stale on its own row, where the old
        # form exempted the roots wholesale and called
        # the stamp fresh. The died row carries its
        # exit state.
        workers = {
            w[0]: w for w in db.execute(
                "SELECT name, stale, stale_since, exit_state"
                " FROM standing_workers").fetchall()
        }
        self.assertTrue(workers["gr-lifeless"][1])
        self.assertIsNotNone(workers["gr-lifeless"][2])
        self.assertFalse(workers["gr-stopped"][1])
        self.assertTrue(workers["OldDesk"][1])
        self.assertIsNotNone(workers["OldDesk"][2])
        self.assertEqual(workers["gr-died"][3], "exit code 3")

        # The page read carries both members, the
        # corrections newest first with their
        # grounds, and the census counts the
        # conditions by class — each read at the
        # asking, no cycle named between the writes
        # and the reads.
        drawn = domainread.read_page_state(self.db)
        self.assertEqual(
            {(c["condition"], c["key"])
             for c in drawn["state"]["conditions"]},
            set(by_pair),
        )
        corrections = drawn["state"]["corrections"]
        self.assertEqual([c["kind"] for c in corrections],
                         ["stale-claim", "orphaned-job"])
        self.assertIn("released", corrections[0]["ground"])
        panel = domainread.read_panel(self.db, "conditions")
        self.assertEqual(len(panel), len(conditions))
        census = domainread.read_census(self.db)
        self.assertEqual(census["reconciler"]["corrections"], 2)
        self.assertEqual(
            census["reconciler"]["conditions"],
            {"stale-claim": 2, "orphaned-job": 1,
             "stranded-worktree": 1, "stranded-resource": 1,
             "died-unexpectedly": 3, "quiet-seat-residue": 2,
             "seat-held": 2, "pr-undated": 1,
             "open-course-silence": 1,
             "trigger-never-succeeded": 1},
        )
        self.assertEqual(census["workers"]["died"], 1)

from __future__ import annotations
from domainreadkit import *  # noqa: F401,F403


class DomainReadFixtures:
    def _fixtures(self):
        db = self.db
        self.repo = db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'GameRight') RETURNING id"
        ).fetchone()[0]
        self.desk = db.execute(
            "INSERT INTO workers (name, kind) VALUES ('GameRight', 'desk')"
            " RETURNING id"
        ).fetchone()[0]
        # The desk stands enrolled in the record's own
        # form (GR #3074): registered under muse, muse
        # enrolled, its mode automatic — the derivation
        # the read layer's desk set reads, and a bare
        # workers row enrols nothing.
        db.execute(
            "INSERT INTO surface_enrolments"
            " (surface, standing, at, source, source_key)"
            " VALUES ('muse', 'enrolled', now(), 'registry',"
            " 'registry:muse:enrolled:read-test')"
            " ON CONFLICT (source_key) DO NOTHING")
        db.execute(
            "INSERT INTO desk_parents"
            " (desk_name, parent_surface, standing, source,"
            " source_key)"
            " VALUES ('GameRight', 'muse', 'stated', 'declaration',"
            " 'declaration:link:GameRight')"
            " ON CONFLICT (source_key) DO NOTHING")
        db.execute(
            "INSERT INTO desk_parent_modes"
            " (parent_surface, mode, source, source_key)"
            " VALUES ('muse', 'automatic', 'declaration',"
            " 'declaration:mode:muse')"
            " ON CONFLICT (source_key) DO NOTHING")
        self.seat = db.execute(
            "INSERT INTO workers (name, kind, parent_id)"
            " VALUES ('gr-1767-read-seat', 'seat', %s) RETURNING id",
            (self.desk,),
        ).fetchone()[0]
        db.execute(
            "INSERT INTO assignments (root_worker_id, name, repository_id,"
            " door, seat_cap) VALUES (%s, 'GameRight', %s, 'signal.page', 2)",
            (self.desk, self.repo),
        )
        self.issue = db.execute(
            "INSERT INTO issues (repository_id, number, title, milestone)"
            " VALUES (%s, 1767, 'The read layer', 'Signaling') RETURNING id",
            (self.repo,),
        ).fetchone()[0]
        db.execute(
            "INSERT INTO issue_labels (issue_id, label)"
            " VALUES (%s, 'task:signal'), (%s, 'priority:high')",
            (self.issue, self.issue),
        )
        # A grouping as the board authors it: an
        # umbrella and its member standing under it by
        # parentage — the derived grouping view carries
        # it, ready, its member counted.
        self.umbrella = db.execute(
            "INSERT INTO issues (repository_id, number, title, milestone)"
            " VALUES (%s, 1950, 'A prepared grouping', 'Signaling')"
            " RETURNING id",
            (self.repo,),
        ).fetchone()[0]
        db.execute(
            "INSERT INTO issues (repository_id, number, title, parent_id)"
            " VALUES (%s, 1951, 'Its member', %s)",
            (self.repo, self.umbrella),
        )
        self.pr = db.execute(
            "INSERT INTO pull_requests (repository_id, number, title, head,"
            " worker_id, checks) VALUES (%s, 1771, 'The read layer',"
            " 'abc123', %s, %s) RETURNING id",
            (
                self.repo,
                self.seat,
                '{"prove": {"state": "completed", "conclusion": "success",'
                ' "updated_at": "2026-12-22T10:00:00Z"}}',
            ),
        ).fetchone()[0]
        trigger = db.execute(
            "INSERT INTO triggers (name) VALUES ('size-sweep') RETURNING id"
        ).fetchone()[0]
        db.execute(
            "INSERT INTO trigger_fires (trigger_id, error)"
            " VALUES (%s, 'the judge refused')",
            (trigger,),
        )
        db.execute(
            "INSERT INTO flag_stops (worker_id, species, act, tree)"
            " VALUES (%s, 'approval', 'push', 'seat/1')",
            (self.seat,),
        )
        db.execute(
            "INSERT INTO resource_queue (queue, kind, worker_id, issue_id)"
            " VALUES ('gpu', 'render', %s, %s)",
            (self.seat, self.issue),
        )
        db.execute(
            "INSERT INTO worktree_queue (name, path, repository_id,"
            " preparation) VALUES ('pool-1', '/tmp/pool-1', %s, 'clean tree')",
            (self.repo,),
        )
        db.execute(
            "INSERT INTO sanitized_texts (source_ref, body, flags)"
            " VALUES ('e1', 'one', '{facepalm}'),"
            " ('e2', 'two', '{facepalm}'), ('e3', 'three', '{}')"
        )
        # The Jobs: one finished on the pull request, one
        # still open on the issue — the panel carries the
        # finished one alone.
        db.execute(
            "INSERT INTO work_records (worker_id, pull_request_id,"
            " desk, door, started_at, finished_at, outcome, proof)"
            " VALUES (%s, %s, 'GameRight', 'signal.page',"
            " '2026-12-22T08:00:00Z', '2026-12-22T09:00:00Z',"
            " 'finished', 'PR #1770')",
            (self.seat, self.pr),
        )
        db.execute(
            "INSERT INTO work_records (worker_id, issue_id, desk,"
            " door, started_at) VALUES (%s, %s, 'GameRight',"
            " 'signal.page', '2026-12-22T10:30:00Z')",
            (self.seat, self.issue),
        )
        db.commit()

from __future__ import annotations
from domainassignkit import *  # noqa: F401,F403
from gameright.signal import domainassign, domainread  # noqa: E402
from gameright.signal.domainassign.record import (  # noqa: E402
    AssignmentRecordError, carry_in, record_for,
)


class DomainAssignPostgres_part5:
    """The assignment record's carry-in (GR #2043): the
    act that stands the desks' roots and entries, over
    the same scratch Postgres as the draw's suite."""

    def _world(self):
        """Two populated repositories with one open issue
        each, and a third standing outside the record."""
        gr = self._repo("GameRight")
        dd = self._repo("DepthDriver")
        wdb = self._repo("WhatDwellsBelow")
        self._issue(gr, 2043)
        self._issue(dd, 2894)
        self._issue(wdb, 436)
        self.db.commit()
        return gr, dd, wdb

    def _can_claim(self, repo):
        return self.db.execute(
            "SELECT count(*) FROM issue_claim c"
            " JOIN issues i ON i.id = c.issue_id"
            " WHERE i.repository_id = %s AND c.can_claim",
            (repo,)).fetchone()[0]

    def test_the_record_stands_roots_entries_and_the_derivation(self):
        gr, dd, _wdb = self._world()
        domainread.apply_read_layer(self.db)
        manifest = carry_in(self.db, record_for(
            ["ViraXVespa/GameRight", "ViraXVespa/DepthDriver"],
            {"ViraXVespa/GameRight": 7}))
        self.db.commit()
        self.assertEqual(
            [e["act"] for e in manifest["entries"]], ["stood", "stood"])
        self.assertEqual(
            self.db.execute(
                "SELECT name, kind, standing FROM workers"
                " WHERE parent_id IS NULL AND kind = 'desk'"
                " ORDER BY name").fetchall(),
            [("DepthDriver", "desk", "open"),
             ("GameRight", "desk", "open")])
        self.assertEqual(
            self.db.execute(
                "SELECT root_name, repo_name, seat_cap"
                " FROM standing_relations ORDER BY repo_name").fetchall(),
            [("DepthDriver", "DepthDriver", None),
             ("GameRight", "GameRight", 7)])
        self.assertEqual(manifest["standing_relations"], 2)
        self.assertEqual(self._can_claim(gr), 1)
        self.assertEqual(self._can_claim(dd), 1)
        self.assertEqual(
            manifest["can_claim"],
            {"ViraXVespa/GameRight": 1, "ViraXVespa/DepthDriver": 1})

    def test_the_record_is_idempotent_and_a_moved_cap_updates(self):
        self._world()
        record = record_for(["ViraXVespa/GameRight"],
                            {"ViraXVespa/GameRight": 7})
        carry_in(self.db, record)
        self.db.commit()
        again = carry_in(self.db, record)
        self.db.commit()
        self.assertEqual(again["entries"][0]["act"], "already-standing")
        self.assertEqual(
            self.db.execute("SELECT count(*) FROM assignments").fetchone()[0],
            1)
        moved = carry_in(self.db, record_for(
            ["ViraXVespa/GameRight"], {"ViraXVespa/GameRight": 5}))
        self.db.commit()
        self.assertEqual(moved["entries"][0]["act"], "updated")
        self.assertEqual(
            self.db.execute(
                "SELECT seat_cap FROM assignments").fetchone()[0], 5)
        # The prior version stands in the history twin,
        # closed by the schema's own trigger.
        self.assertEqual(
            self.db.execute(
                "SELECT seat_cap FROM assignments_history").fetchall(),
            [(7,)])

    def test_an_unnamed_repository_stays_unclaimable(self):
        _gr, _dd, wdb = self._world()
        domainread.apply_read_layer(self.db)
        carry_in(self.db, record_for(["ViraXVespa/GameRight"]))
        self.db.commit()
        self.assertEqual(self._can_claim(wdb), 0)
        # The router's owning-desk join, in its own form:
        # the desk for a named repository, no desk for an
        # unnamed one (the refusal ground).
        self.assertEqual(
            self.db.execute(
                "SELECT root_name FROM standing_relations"
                " WHERE repository_id = %s OR repository_id IS NULL"
                " ORDER BY (repository_id IS NULL), id LIMIT 1",
                (wdb,)).fetchone(),
            None)

    def test_the_record_refuses_a_repository_that_does_not_stand(self):
        self._repo("GameRight")
        self.db.commit()
        with self.assertRaises(AssignmentRecordError):
            carry_in(self.db, record_for(["ViraXVespa/DepthDriver"]))
        self.db.rollback()
        self.assertEqual(
            self.db.execute("SELECT count(*) FROM assignments").fetchone()[0],
            0)
        self.assertEqual(
            self.db.execute(
                "SELECT count(*) FROM workers WHERE kind = 'desk'"
            ).fetchone()[0],
            0)

    def test_record_for_names_desks_by_their_repositories(self):
        record = record_for(
            ["ViraXVespa/GameRight", "ViraXVespa/DepthDriver"],
            {"ViraXVespa/DepthDriver": 6})
        self.assertEqual(
            [(e.desk, e.repo, e.door, e.seat_cap) for e in record],
            [("GameRight", "ViraXVespa/GameRight", None, None),
             ("DepthDriver", "ViraXVespa/DepthDriver", None, 6)])
        with self.assertRaises(AssignmentRecordError):
            record_for(["GameRight"])

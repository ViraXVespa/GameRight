from __future__ import annotations
from domainassignkit import *  # noqa: F401,F403
from gameright.signal import domainread  # noqa: E402
from gameright.signal.domainassign.record import (  # noqa: E402
    AssignmentRecordError, carry_in, desks_for, reconcile_in,
    record_for,
)


class DomainAssignPostgres_part6:
    """The assignment record's desk form (GR #2808): the
    desks are the Author's side chats — a desk stands
    unbound where it owns no repository, renames in
    place where its repository's binding carries
    another name, and retires where a stated set does
    not name it — over the same scratch Postgres as the
    record's suite."""

    def _desk_world(self):
        gr = self._repo("GameRight")
        isk = self._repo("isekai-time")
        theo = self._repo("theoviralogy")
        self._issue(gr, 2808)
        self._issue(isk, 41)
        self.db.commit()
        return gr, isk, theo

    def test_an_unbound_desk_stands_without_a_repository(self):
        gr, _isk, _theo = self._desk_world()
        domainread.apply_read_layer(self.db)
        manifest = reconcile_in(self.db, desks_for([
            {"name": "GameRight", "repo": "ViraXVespa/GameRight"},
            {"name": "Marketing"},
        ]))
        self.db.commit()
        self.assertEqual(
            [e["act"] for e in manifest["entries"]],
            ["stood", "stood"])
        self.assertEqual(
            self.db.execute(
                "SELECT name, repository_id FROM assignments"
                " ORDER BY name").fetchall(),
            [("GameRight", gr), ("Marketing", None)])
        # The unbound entry reads in the relations view
        # with no repository beside it — the schema's own
        # stated form — and names no can_claim count.
        self.assertEqual(
            self.db.execute(
                "SELECT root_name, repo_name FROM standing_relations"
                " ORDER BY root_name").fetchall(),
            [("GameRight", "GameRight"), ("Marketing", None)])
        self.assertEqual(
            manifest["can_claim"], {"ViraXVespa/GameRight": 1})

    def test_a_stated_desk_renames_the_root_its_repository_binds(self):
        self._desk_world()
        domainread.apply_read_layer(self.db)
        carry_in(self.db, record_for(["ViraXVespa/isekai-time"]))
        self.db.commit()
        root = self.db.execute(
            "SELECT id FROM workers WHERE name = 'isekai-time'"
        ).fetchone()[0]
        manifest = reconcile_in(self.db, desks_for([
            {"name": "Isekai", "repo": "ViraXVespa/isekai-time"},
        ]))
        self.db.commit()
        entry = manifest["entries"][0]
        self.assertEqual(entry["act"], "renamed")
        self.assertEqual(entry["renamed_from"], "isekai-time")
        self.assertEqual(entry["root_worker_id"], root)
        self.assertEqual(
            self.db.execute(
                "SELECT name FROM workers WHERE id = %s",
                (root,)).fetchone(),
            ("Isekai",))
        self.assertEqual(
            self.db.execute(
                "SELECT name FROM assignments"
                " WHERE root_worker_id = %s", (root,)).fetchone(),
            ("Isekai",))
        # The prior form stands in the history twins,
        # carried by the schema's closing triggers.
        self.assertEqual(
            self.db.execute(
                "SELECT name FROM workers_history WHERE id = %s",
                (root,)).fetchall(),
            [("isekai-time",)])
        self.assertEqual(
            self.db.execute(
                "SELECT name FROM assignments_history"
                " WHERE root_worker_id = %s", (root,)).fetchall(),
            [("isekai-time",)])

    def test_reconcile_retires_a_desk_the_statement_does_not_name(self):
        self._desk_world()
        domainread.apply_read_layer(self.db)
        carry_in(self.db, record_for(
            ["ViraXVespa/GameRight", "ViraXVespa/theoviralogy"]))
        self.db.commit()
        theo_root = self.db.execute(
            "SELECT id FROM workers WHERE name = 'theoviralogy'"
        ).fetchone()[0]
        manifest = reconcile_in(self.db, desks_for([
            {"name": "GameRight", "repo": "ViraXVespa/GameRight"},
        ]))
        self.db.commit()
        self.assertEqual(
            [(r["desk"], r["act"], r["entries_removed"])
             for r in manifest["retired"]],
            [("theoviralogy", "retired", 1)])
        self.assertEqual(
            self.db.execute(
                "SELECT standing FROM workers WHERE id = %s",
                (theo_root,)).fetchone(),
            ("finished",))
        self.assertEqual(
            self.db.execute(
                "SELECT count(*) FROM assignments"
                " WHERE root_worker_id = %s",
                (theo_root,)).fetchone()[0],
            0)
        # The record stands in the twins: the removed
        # entry, and the root's open form.
        self.assertEqual(
            self.db.execute(
                "SELECT name FROM assignments_history"
                " WHERE root_worker_id = %s",
                (theo_root,)).fetchall(),
            [("theoviralogy",)])
        self.assertEqual(
            self.db.execute(
                "SELECT standing FROM workers_history"
                " WHERE id = %s", (theo_root,)).fetchall(),
            [("open",)])
        self.assertEqual(manifest["standing_relations"], 1)

    def test_the_repo_derived_carry_in_never_restands_or_renames(self):
        self._desk_world()
        domainread.apply_read_layer(self.db)
        carry_in(self.db, record_for(
            ["ViraXVespa/theoviralogy", "ViraXVespa/isekai-time"]))
        self.db.commit()
        reconcile_in(self.db, desks_for([
            {"name": "Isekai", "repo": "ViraXVespa/isekai-time"},
        ]))
        self.db.commit()
        # The retirement stands against the derivation:
        # a later repo-derived carry-in names the retired
        # desk's standing and stands nothing for it.
        refused = carry_in(self.db, record_for(
            ["ViraXVespa/theoviralogy"]))
        self.db.commit()
        self.assertEqual(refused["entries"][0]["act"],
                         "retired-standing")
        self.assertEqual(refused["entries"][0]["assignment_id"],
                         None)
        self.assertEqual(
            self.db.execute(
                "SELECT standing FROM workers"
                " WHERE name = 'theoviralogy'").fetchone(),
            ("finished",))
        self.assertEqual(
            self.db.execute(
                "SELECT count(*) FROM assignments").fetchone()[0],
            1)
        # And the rename stands against it: the
        # derivation names the binding's standing name
        # and does not rename the root back.
        bound = carry_in(self.db, record_for(
            ["ViraXVespa/isekai-time"]))
        self.db.commit()
        self.assertEqual(bound["entries"][0]["act"],
                         "bound-to-another-name")
        self.assertEqual(bound["entries"][0]["bound_name"],
                         "Isekai")
        self.assertEqual(
            self.db.execute(
                "SELECT count(*) FROM workers"
                " WHERE name = 'isekai-time'").fetchone()[0],
            0)

    def test_reconcile_restands_a_retired_desk_the_declaration_names(self):
        self._desk_world()
        domainread.apply_read_layer(self.db)
        carry_in(self.db, record_for(["ViraXVespa/theoviralogy"]))
        self.db.commit()
        reconcile_in(self.db, desks_for([
            {"name": "GameRight", "repo": "ViraXVespa/GameRight"},
        ]))
        self.db.commit()
        self.assertEqual(
            self.db.execute(
                "SELECT standing FROM workers"
                " WHERE name = 'theoviralogy'").fetchone(),
            ("finished",))
        manifest = reconcile_in(self.db, desks_for([
            {"name": "GameRight", "repo": "ViraXVespa/GameRight"},
            {"name": "theoviralogy",
             "repo": "ViraXVespa/theoviralogy"},
        ]))
        self.db.commit()
        self.assertEqual(
            [e["act"] for e in manifest["entries"]],
            ["already-standing", "stood"])
        self.assertEqual(
            self.db.execute(
                "SELECT standing FROM workers"
                " WHERE name = 'theoviralogy'").fetchone(),
            ("open",))

    def test_desks_for_states_the_declaration_plainly(self):
        record = desks_for([
            {"name": "DepthDriver",
             "repo": "ViraXVespa/DepthDriver", "seat_cap": 5},
            {"name": "Cutter"},
        ])
        self.assertEqual(
            [(e.desk, e.repo, e.door, e.seat_cap) for e in record],
            [("DepthDriver", "ViraXVespa/DepthDriver", None, 5),
             ("Cutter", None, None, None)])
        with self.assertRaises(AssignmentRecordError):
            desks_for([{"repo": "ViraXVespa/GameRight"}])
        with self.assertRaises(AssignmentRecordError):
            desks_for([{"name": "Isekai", "repo": "isekai-time"}])
        with self.assertRaises(AssignmentRecordError):
            desks_for(["GameRight"])

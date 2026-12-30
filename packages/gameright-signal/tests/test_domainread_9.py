from __future__ import annotations
from domainreadkit import *  # noqa: F401,F403
from gameright.signal import domainread  # noqa: E402


class DomainReadPostgres_part8:
    # -- the observed current set (GR #2177) -------------
    #
    # The current set's observation member stands on
    # the prepared observations panel (GR #2551, the
    # workers leg): an observation written to the base
    # table stands outside the set's picture until a
    # refresh prepares it. Each specimen below drives
    # its observations through that refresh — the
    # refresher the kit carries — before it reads, and
    # judges the pictured set (GR #2623).

    def _observe(self, worker, kind, minutes_ago, summary="",
                 label="", desk="", issue_ref=""):
        self.db.execute(
            "INSERT INTO surface_observations (worker, kind,"
            " summary, label, desk, issue_ref, source_key,"
            " occurred_at) VALUES (%s, %s, %s, %s, %s, %s, %s,"
            " clock_timestamp() - (%s * interval '1 minute'))",
            (worker, kind, summary, label, desk, issue_ref,
             f"specimen:2177:{worker}:{kind}:{minutes_ago}",
             minutes_ago),
        )

    def _current_row(self, name):
        return self.db.execute(
            "SELECT id, name, kind, standing, current_item,"
            " parent_id, desk_id, desk_name, observed,"
            " surface_state, current_act"
            " FROM standing_current_workers WHERE name = %s",
            (name,),
        ).fetchone()

    def test_observed_seat_stands_on_observation_alone(self):
        # GR #2177: a seat that starts and emits nothing
        # stands in the current set from its observed
        # start alone — no workers row names it anywhere.
        agent = "2177aaaa-0000-4000-8000-000000000001"
        refresher = self._refresher()
        self._observe(agent, "started", 30, desk="GameRight",
                      label="GameRight #2177 — the worker view",
                      issue_ref="GameRight#2177")
        self._observe(agent, "screen", 5,
                      summary="muse.exec: reading the read layer")
        self.db.commit()
        self.assertIsNone(self.db.execute(
            "SELECT id FROM workers WHERE name = %s",
            (agent,)).fetchone())
        # The refresh prepares the observations'
        # generation; the reads below judge the
        # pictured set.
        self._await_refresh(refresher)
        row = self._current_row(agent)
        self.assertIsNotNone(row)
        (row_id, _name, _kind, standing, current_item,
         parent_id, desk_id, desk_name, observed,
         surface_state, current_act) = row
        self.assertIsNone(row_id)  # no reported row stands
        self.assertEqual(standing, "open")
        self.assertIsNone(parent_id)
        self.assertEqual(current_item, "GameRight#2177")
        self.assertEqual((desk_id, desk_name),
                         (self.desk, "GameRight"))
        self.assertTrue(observed)
        self.assertEqual(surface_state, "standing")
        self.assertEqual(current_act,
                         "muse.exec: reading the read layer")

        # The page's own read, on the same generation:
        # the composed document and the prepared panel
        # carry the seat alike.
        drawn = domainread.read_state(self.db)
        by_name = {w["name"]: w
                   for w in drawn["state"]["workers"]}
        self.assertIn(agent, by_name)
        self.assertTrue(by_name[agent]["observed"])
        self.assertEqual(by_name[agent]["surface_state"],
                         "standing")
        panel = domainread.read_panel(self.db, "workers")
        self.assertIn(agent, {w["name"] for w in panel})

    def test_movements_without_a_lifecycle_row_stand_observed(self):
        # A worker the feed states only in motion — no
        # started, no finished — stands as observed in
        # the observations member, its current act the
        # newest movement's. Its desk stands nowhere:
        # no movement states one, so under the desk
        # resolution (GR #2825) it stands in no worker
        # set — the current set carries no root
        # population — and stands pictured in the
        # conditions as worker-desk-unresolved, the
        # named derivation defect, until a record
        # assigns it a desk.
        agent = "2177aaaa-0000-4000-8000-000000000002"
        refresher = self._refresher()
        self._observe(agent, "activity", 20,
                      summary="muse.exec: an earlier act")
        self._observe(agent, "activity", 2,
                      summary="muse.read: the newest act")
        self.db.commit()
        self._await_refresh(refresher)
        observed = self.db.execute(
            "SELECT state, current_act, issue_ref"
            " FROM standing_surface_observations"
            " WHERE worker = %s", (agent,)).fetchone()
        self.assertIsNotNone(observed)
        self.assertEqual(observed[0], "observed")
        self.assertEqual(observed[1], "muse.read: the newest act")
        self.assertIsNone(observed[2])  # no started row, no item
        self.assertIsNone(self._current_row(agent))
        pictured = self.db.execute(
            "SELECT \"table\" FROM standing_conditions"
            " WHERE condition = 'worker-desk-unresolved'"
            " AND key = %s", (agent,)).fetchone()
        self.assertEqual(pictured, ("surface_observations",))

    def test_the_emission_row_enriches_and_never_duplicates(self):
        # The fixture seat stands on a reported row; an
        # observation of the same name enriches that one
        # row — the join is by name, and the seat stands
        # once, its own fields (its id, its parent, its
        # desk) whole.
        refresher = self._refresher()
        self._observe("gr-1767-read-seat", "started", 40,
                      desk="GameRight")
        self._observe("gr-1767-read-seat", "screen", 3,
                      summary="muse.exec: the seat at work")
        self.db.commit()
        self._await_refresh(refresher)
        rows = self.db.execute(
            "SELECT id, parent_id, desk_name, observed,"
            " surface_state, current_act"
            " FROM standing_current_workers"
            " WHERE name = 'gr-1767-read-seat'").fetchall()
        self.assertEqual(len(rows), 1)
        (row_id, parent_id, desk_name, observed,
         surface_state, current_act) = rows[0]
        self.assertEqual(row_id, self.seat)
        self.assertEqual(parent_id, self.desk)
        self.assertEqual(desk_name, "GameRight")
        self.assertTrue(observed)
        self.assertEqual(surface_state, "standing")
        self.assertEqual(current_act, "muse.exec: the seat at work")

    def test_a_finished_observation_dissolves_out_of_the_set(self):
        # The finish dissolves on its own key, as a
        # finished row does (GR #1843): an observed seat
        # whose newest lifecycle row is a finish stands
        # nowhere in the current set.
        agent = "2177aaaa-0000-4000-8000-000000000003"
        refresher = self._refresher()
        self._observe(agent, "started", 90, desk="GameRight")
        self._observe(agent, "activity", 80,
                      summary="muse.exec: its last act")
        self._observe(agent, "finished", 70)
        self.db.commit()
        # The refresh prepares the finish's generation,
        # so the absence below judges the pictured set:
        # the derivation reads the finish as the seat's
        # lifecycle state, and the set excludes it.
        self._await_refresh(refresher)
        self.assertIsNone(self._current_row(agent))

    def test_a_finished_row_with_an_unfinished_observation(self):
        # Observation is primary for existence: a name
        # whose reported row finished while its
        # observation stands unfinished surfaces on the
        # observed branch — the row's finish is the
        # reported path's claim.
        refresher = self._refresher()
        worker = self._seat_worker("gr-2177-returned-seat")
        self.db.execute(
            "UPDATE workers SET standing = 'finished'"
            " WHERE id = %s", (worker,))
        self._observe("gr-2177-returned-seat", "started", 25,
                      desk="GameRight")
        self._observe("gr-2177-returned-seat", "activity", 1,
                      summary="muse.exec: writing again")
        self.db.commit()
        self._await_refresh(refresher)
        row = self._current_row("gr-2177-returned-seat")
        self.assertIsNotNone(row)
        self.assertIsNone(row[0])  # the observed branch's row
        self.assertTrue(row[8])
        self.assertEqual(row[9], "standing")

from signalingdemokit import *  # noqa: F401,F403
from signalingdemokit import SignalingPageFixture

class SignalingDemoTriggersTests(SignalingPageFixture):
    def test_the_triggers_view_states_are_three_visible_states(self):
        # A firing, a silence, and a failure are three
        # different visible states (§6.6): a cyclic row
        # stands, goes stale past its trace span, and a
        # refused or failed outcome stands as the row's
        # state until a later firing clears it; a trigger
        # with no firing yet reads as never fired, not as
        # absent. The view authors nothing — it folds the
        # feed as served into the slot, last among the
        # panel's sections.
        page = self._page()
        self.assertIn('state: "never fired"', page)
        self.assertIn('"no firing recorded"', page)
        self.assertIn('state: "stale"', page)
        self.assertIn('state: "standing"', page)
        self.assertIn('f.outcome === "refused"', page)
        self.assertIn('f.outcome === "failed"', page)
        self.assertIn("row.staleAfter * 1000", page)
        self.assertIn('"last firing " + ago(f.at, now)', page)
        self.assertIn('el("div", "trigtitle", "Triggers")', page)
        self.assertIn(".triggers { display: grid;", page)
        self.assertIn(".tstate.refused, .tstate.failed", page)
        # The slot is filled by the render, never emptied
        # into a placeholder: the stub form stands nowhere.
        self.assertNotIn(
            'getElementById("triggerslot").replaceChildren();\n}',
            page)

    def test_the_triggers_stand_as_points_in_the_graph(self):
        # The triggers integrated into the main area (GR
        # #1233; the Author's form, 2026-12-18: "Like...
        # More points in the graph."): the graph carries
        # the triggers in the GPU lane's form — one point
        # per trigger row — built from the one row source
        # both surfaces read through triggerRows(): the
        # served document's standing triggers table in the
        # domain life, the census in the journal lives (GR
        # #1860) — its states folded by the one state
        # function both surfaces share, and its forms
        # spoken in the scene's language.
        # Batch B (#1270) placed them by function as two
        # family branches; GR #1343 scattered them through
        # the flow on the Author's correction: the branches
        # dissolved, each point standing at the place its
        # function belongs — in its desk, in the lane, in
        # a chain off the root, or at the root alone
        # (TRIG_CHAINS states the homes). The panel's
        # section stands untouched as the detail view: the
        # slot and its render stand as they stood.
        page = self._page()
        self.assertIn("function triggerChains(", page)
        self.assertIn("function deskTriggerPoints(", page)
        self.assertIn("function rootTriggerPoints(", page)
        self.assertIn("function laneTriggerPoints(", page)
        self.assertIn("function triggerSceneState(", page)
        self.assertIn("function triggerState(", page)
        # The fired evidence is the served triggers
        # member's own rows (GR #2894: the page folds no
        # events; stateEvidence hands triggerFiring the
        # layer's fired rows as served).
        self.assertIn("fired: (trig && trig.fired) || []", page)
        # One fold under both surfaces.
        self.assertIn("const { state, cls } = triggerState(",
                      page)
        self.assertIn("const { state } = triggerState(", page)
        # The points stand in the tree's build at their
        # homes, placed by function; no branch head stands
        # anywhere.
        self.assertNotIn('kind: "triggers"', page)
        self.assertNotIn("const TRIG_GROUPS = [", page)
        self.assertIn('kind: "trigger"', page)
        self.assertIn("const TRIG_CHAINS = [", page)
        self.assertIn("const TRIG_DESK_KEYS = {", page)
        self.assertIn("for (const row of triggerRows())", page)
        self.assertIn('"trigger:" + row.key', page)
        # The scene's state forms, in its own colours.
        self.assertIn('form: "firing"', page)
        self.assertIn('form: "quiet"', page)
        self.assertIn('form: "stale"', page)
        self.assertIn('form: "failed"', page)
        self.assertIn('form: "never"', page)
        self.assertIn('fill: "#43b581"', page)
        self.assertIn('fill: "#e0524d"', page)
        self.assertIn('stroke: "#e0a52e"', page)
        self.assertIn('stroke: "#7a8191"', page)
        # The panel's detail view stands as it stood.
        self.assertIn('id="triggerslot"', page)
        self.assertIn("function renderTriggers(", page)

    def test_the_prepared_life_binds_the_read_layer(self):
        # GR #1732: the Work panel and the Board bind the
        # read layer's prepared presentation state — the
        # page reads the prepared document by its shape,
        # holds it whole, and renders the two panels from
        # its rows with no fold of the page's between the
        # record and those panels. The delegation stands in
        # the two renders the panels already live in, the
        # widgets' counts bind the prepared extents, and
        # the Board stands in the Author's GR #1733 form:
        # tabs for open issues and recently completed work,
        # filtering by repo and milestone, sortable column
        # headers — the completed tab reading the layer's
        # work_records member, and stating its absence in
        # plain words until GR #1786 lands that panel.
        page = self._page()
        self.assertIn("function preparedShapeOk(", page)
        self.assertIn("function gatherPrepared(", page)
        self.assertIn("function preparedCounts(", page)
        self.assertIn("function renderWorkPrepared(", page)
        self.assertIn("function renderBoardPrepared(", page)
        self.assertIn(
            "if (preparedRecord) { renderWorkPrepared(now); return; }",
            page)
        self.assertIn(
            "if (preparedRecord) { renderBoardPrepared(now); return; }",
            page)
        self.assertIn("count = prep ? prep.workers : values.workers;",
                      page)
        # GR #2680 restates the board bind: the served
        # figure stands between the prepared count and
        # the fold's views.
        self.assertIn("count = prep ? prep.open\n"
                      "        : (typeof values.board === \"number\"",
                      page)
        self.assertIn('"Open issues"', page)
        self.assertIn('"Recently completed"', page)
        self.assertIn("GR #1786", page)
        self.assertIn("s.work_records", page)
        # The prepared poll stands on its own cadence and
        # feeds no other part of the page.
        self.assertIn("gatherPrepared();", page)
        self.assertIn("setInterval(gatherPrepared, 15000);", page)

    def test_the_work_panel_stands_in_two_areas(self):
        # GR #2817, the Author's amendment: the Work
        # panel's prepared render carries two areas,
        # kept separate — In progress, the standing
        # workers with the claims standing; Completed,
        # the finished work bound from the same
        # work_records member the Board's tab reads,
        # in the panel's row grammar, its absence and
        # its empty window stated in plain words. The
        # areas stand in the page's tense order, the
        # present before what has landed, and the
        # noticing and the flow keep their places
        # below them.
        page = self._page()
        work = page.split("function renderWorkPrepared(now)", 1)[1]
        work = work.split("\n}\n", 1)[0]
        self.assertIn('"In progress"', work)
        self.assertIn('"Completed"', work)
        self.assertLess(work.index('"In progress"'),
                        work.index('"Completed"'))
        self.assertLess(work.index('"Completed"'),
                        work.index('"The noticing"'))
        self.assertIn("s.work_records", work)
        self.assertIn("r.worker_name", work)
        self.assertIn("r.finished_at", work)
        self.assertIn("The read layer does not carry "
                      "the completed", work)

    def test_the_prepared_members_stand_in_the_read_layer(self):
        # The contract the prepared life binds, read off
        # the layer itself: every member the page's
        # prepared code reads stands among the composed
        # state's panels as domainread states them — the
        # one exception named, the work_records member the
        # completed tab binds, which GR #1786 carries.
        # The public leg's members are the read layer's
        # bindings (GR #2776): the queue stands at the
        # state's top as its own member — the resources
        # member the composed document carried stands
        # retired with it.
        import sys
        src = ROOT / "packages" / "gameright-signal" / "src"
        if str(src) not in sys.path:
            sys.path.insert(0, str(src))
        from gameright.signal import domainread
        panels = set(domainread.PANEL_NAMES)
        for member in ("workers", "issues", "pull_requests",
                       "triggers", "flag_stops", "figures",
                       "relations"):
            self.assertIn(member, panels)
        # The resources member is composed from its two
        # entry panels.
        self.assertIn("resource_entries", panels)
        self.assertIn("worktree_entries", panels)
        page = self._page()
        section = page[page.index("let preparedRecord"):
                       page.index("// The flyout's dismissals")]
        for member in ("workers", "issues", "pull_requests",
                       "flag_stops", "queue", "work_records"):
            self.assertIn("." + member, section)
        self.assertNotIn(".resources", section)

if __name__ == "__main__":
    unittest.main()

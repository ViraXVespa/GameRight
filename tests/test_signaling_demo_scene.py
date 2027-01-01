from signalingdemokit import *  # noqa: F401,F403
from signalingdemokit import SignalingPageFixture

class SignalingDemoSceneTests(SignalingPageFixture):
    def test_the_current_work_stands_in_the_scene_and_its_flyouts(self):
        # Her direction (#1081, 2026-12-17 16:09 CST):
        # "There's no way to view what's currently being
        # worked on. That should fit in those panels as
        # well..." — in the re-derived form (§6.3, #1207)
        # the current work stands in the scene itself: the
        # open set as nodes, each worker's work read in its
        # flyout — the worker's own viewer line, its desk,
        # its phase named with the kind of read it is, its
        # door where one was stated — and a finished worker
        # stands nowhere: dissolved into its work, in no
        # list and on no node.
        page = self._page()
        self.assertNotIn('id="working-wrap"', page)
        self.assertNotIn("function workLineFor", page)
        self.assertIn("function workerPanelBody", page)
        self.assertIn("d.workers.filter(w => w.open)", page)
        self.assertIn('const past = linePastLabel(n.label, face.line);',
                      page)
        self.assertIn('if (past) box.appendChild('
                      'el("span", "vline", past));', page)
        self.assertIn('"Phase: " + PHASE_WORDS[ph.phase]', page)
        self.assertIn('" — stated by the worker"', page)
        self.assertIn('"Door: " + door', page)
        self.assertIn('"Now: " + face.activity', page)

    def test_the_movement_figures_read_the_journal_only(self):
        # Her direction (#1081): "issues per hour/prs per
        # hour. Things like that." The figures stand housed
        # in the monitor panel under the monitors (§6.2,
        # #1207 — #1165's housing carried into the
        # derivation), and they are rates the journal states
        # from its own events — the counted kinds stated in
        # the page, the window stated (the last hour; the
        # last day for the whole row when the hour holds no
        # counted movement), every figure's label naming
        # its window, and an empty journal stating no
        # figures at all.
        page = self._page()
        self.assertIn('id="figstrip"', page)
        self.assertIn("function movementFigures", page)
        self.assertIn("movementFigures(events, now)", page)
        self.assertIn("FIG_HOUR_MS = 60 * 60 * 1000", page)
        self.assertIn("FIG_DAY_MS = 24 * FIG_HOUR_MS", page)
        for label in ("Issues per hour", "PRs per hour",
                      "Landings per hour", "Started per hour",
                      "Finished per hour"):
            self.assertIn('label: "' + label + '"', page)
        for kind in ('"issue opened"', '"pr opened"',
                     '"pr merged"', '"worker started"',
                     '"worker finished"'):
            self.assertIn(kind, page)
        self.assertIn('" · last hour"', page)
        self.assertIn('" · last day"', page)
        self.assertIn("if (!events.length) return [];", page)
        self.assertIn("figstrip.hidden = figures.length === 0", page)
        panel = page.split('<div id="monitorpanel" hidden>', 1)[1].split(
            '<div class="legend"', 1)[0]
        self.assertLess(panel.index('id="monitorsrow"'),
                        panel.index('id="figstrip"'))

    def test_the_stacking_law_arranges_the_whole_sequence(self):
        # Her rendering (#1177, 2026-12-18: "Here's a vague
        # rendering of how the workers should stack
        # depending on their count"): a desk's whole banded
        # sequence — every worker under the desk, in the
        # composition's order, door first then phase —
        # arranges in its place by the drawing's rows for
        # its whole count, each row centered on the desk's
        # axis. The composition decides the order the
        # sequence stands in; the law arranges the whole
        # count there, and neither overrides the other.
        # Every entry carries the sequence's own cell — one
        # cell per sequence, never a band's — so the pitch
        # walk reads rows within the sequence alone. The
        # drawn table stands in the page: the taper at 10,
        # the taper with its last row doubled at 11, the
        # pair at 2, balanced rows between.
        page = self._page()
        self.assertIn("function stackRowsFor", page)
        self.assertIn("if (count === 10) return [4, 3, 2, 1];", page)
        self.assertIn("if (count === 11) return [4, 3, 2, 2];", page)
        self.assertIn("if (count === 2) return [1, 1];", page)
        self.assertIn("stackRowsFor(entries.length)", page)
        self.assertIn('entries[k].stackCell = "seq:" +', page)
        self.assertIn("nd.stackCell = en.stackCell;", page)
        self.assertIn("(c - (width - 1) / 2) * STACK_STEP", page)
        self.assertIn("p.stackCell === c.stackCell &&", page)

    def test_the_flyout_anchors_under_the_fit(self):
        # The flyout's anchor under the fit (#951): the
        # node's screen place is computed from its layout
        # place under the current fit — the tree box's rect,
        # the fit's translation, the place scaled by the
        # fit's scale — so the panel opens at the node as
        # drawn, at any depth of fit, still clamped inside
        # the viewport.
        page = self._page()
        self.assertIn("function anchorPanel", page)
        self.assertIn("getBoundingClientRect()", page)
        self.assertIn("f.tx + n.x * f.s", page)
        self.assertIn("f.ty + n.y * f.s", page)

    def test_desks_stand_by_existence(self):
        # Her ruling (GR #1436, superseding #951's
        # work-in-hand presence): a desk stands because it
        # exists — the fold carries the house's declared
        # population (HOUSE_DESKS, the desks with chats in
        # the house) and no other, each standing drawn
        # while the house runs, working or not; a desk
        # whose last worker finishes stands drawn, empty.
        # The Desks monitor counts the population (§6.2,
        # #1207) — the count and the drawing read the same
        # set. A desk's in-hand work shows on its face in
        # the tree, in the item's own short form — not
        # only in its flyout.
        page = self._page()
        self.assertIn("const HOUSE_DESKS", page)
        # The domain life's empty picture deals the
        # record's own declared set (GR #3018): the
        # desks the folded record carries, with the
        # page's declaration standing only for a
        # record that carries none — the population
        # is the layer's to state, not the page's.
        self.assertIn("for (const name of names || HOUSE_DESKS)",
                      page)
        self.assertIn("function deskStands", page)
        self.assertIn("function deskStands(d, ownItems) {\n"
                      "  return true;\n}", page)
        self.assertIn("function itemOpen", page)
        self.assertIn("if (!deskStands(d, ownItems) && !vw.length)",
                      page)
        self.assertIn("openItems: ownItems.filter(itemOpen)", page)
        self.assertIn("function itemShortForm", page)
        self.assertIn('"tlabel deskitem"', page)
        # GR #2680 restates the counts literal: the board
        # figure rides it into the monitors.
        self.assertIn("{ desks: standingDesks, workers: workerTotal,\n"
                      "      board: servedCounts &&",
                      page)
        self.assertIn("desks: counts.desks", page)

    def test_a_worker_carries_its_declared_assignment(self):
        # The Author's commission (GR #3026, 2026-12-31):
        # the steps a worker is supposed to be doing —
        # A C G U I P D and their combos — notated in
        # the db and shown on the worker, so she can
        # see what the workers are actually supposed to
        # be doing. The page's side of the form: the
        # scene fold carries the layer's two fields off
        # the worker's row, the flyout states the
        # assignment beside the phase and the door, and
        # the Work panel's rows carry it beside the
        # item in hand.
        page = self._page()
        self.assertIn(
            "assignmentSteps: w.assignment_steps || \"\"", page)
        self.assertIn(
            "assignmentRouting: w.assignment_routing || \"\"",
            page)
        self.assertIn("function workerAssignment(w)", page)
        self.assertIn(
            '"Assignment: " + assignment +', page)
        self.assertIn('"pwassign"', page)
        self.assertIn("w.assignment_steps + (w.assignment_routing",
                      page)

    def test_every_notify_stands_readable_in_the_triggers_panel(self):
        # The Author's commission (GR #3027, 2026-12-31):
        # "every single NOTIFY on the db has to be
        # readable on the signal page." The page's side
        # of the form: the served document's notices
        # member is read through its one accessor, and
        # the Triggers panel carries the readout beside
        # the producers — each notice's channel, its
        # payload rendered as the fields it names
        # (never a raw JSON dump), and its moment.
        page = self._page()
        self.assertIn("function noticeRows()", page)
        self.assertIn("function noticesSection(now)", page)
        self.assertIn("function noticePayloadText(payload)",
                      page)
        self.assertIn("wrap.appendChild(noticesSection(now));",
                      page)
        self.assertIn('"Notices"', page)
        self.assertIn("n.channel", page)
        self.assertIn("ago(n.fired_at, now)", page)

    def test_the_scene_is_rooted_at_the_author(self):
        # Her correction (GR #3022, 2026-12-31): "both
        # me and everything else is attached to Muse
        # instead of Muse and other surfaces being
        # attached to me." The scene's root is the
        # Author — her figure, her login, from the
        # presence binding; the active surfaces stand
        # beneath her as places of their own, their
        # personas beneath them, and the desks hang
        # from the house's own surface. A surface with
        # no standing activity does not stand. The
        # boot's answer is the prepared document: the
        # frame facts stand in it from the first
        # render, not from the prepared poll's later
        # landing — before that cure, a viewing could
        # stand indefinitely on a scene dealt before
        # the facts arrived.
        page = self._page()
        self.assertIn("root.author = true;", page)
        self.assertIn('kind: "surface", label: s.row.surface',
                      page)
        self.assertIn("deskParent.children.push(n);", page)
        self.assertIn("now - lastAct.get(r.surface) <= QUIET_MS",
                      page)
        self.assertIn('n.kind === "surface" || n.kind === "persona"',
                      page)
        self.assertIn("if (preparedShapeOk(data)) {\n"
                      "    preparedRecord = data;", page)
        # The default picture is the active picture
        # (her word, 2026-12-29, restored by #3022):
        # the inactive desks stand down until the
        # switch reveals them.
        self.assertIn("let showInactiveDesks = false;", page)

    def test_workers_carry_a_number_tag(self):
        # Her direction (#951, 2026-12-17: "can we get little
        # #NNNN labels (we don't need repo labels since that's
        # color coded) by the workers"): every worker carries
        # a small standing tag with its issue number only —
        # no repo prefix, the desk's colour carrying the repo.
        # A worker whose record carries no reference stands
        # with an empty tag — the gap shown as a gap, never a
        # label or a title fragment in the tag's place (her
        # word, #1179: labels are "just being #NNNN labels");
        # the tag never invents a number.
        page = self._page()
        self.assertIn("function workerTag", page)
        self.assertIn('return m ? "#" + m[1] : "";', page)
        self.assertIn('"tlabel tag"', page)
        self.assertIn(".tlabel.tag {", page)
        self.assertIn("tagText: tag,", page)
        self.assertNotIn("tagText: tag || face.name", page)

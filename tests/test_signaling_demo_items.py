from signalingdemokit import *  # noqa: F401,F403
from signalingdemokit import SignalingPageFixture

class SignalingDemoItemsTests(SignalingPageFixture):
    def test_an_item_with_no_number_is_labelled_by_its_title(self):
        # #1425's stated form: an item's label derives from
        # its number where the record carries one, and from
        # its own title where it carries none — a queue job
        # by nature — naming its kind plainly where no title
        # stands either. The work-in-hand list composes its
        # reference through that derivation, never from the
        # bare number, so no "#null" can render.
        page = self._page()
        self.assertIn("function itemLabel(item)", page)
        self.assertIn("item.title || kindName(item.kind)", page)
        self.assertIn("item ? itemLabel(item) : n.w.name", page)

    def test_popup_text_is_the_messages_own_content(self):
        # Her direction (#951, 2026-12-17): the pop-ups should
        # "say something relevant about the message being sent
        # instead of just repeating the issue #" — the text is
        # the update's own content: the authored line, else
        # the screen text where it stands fresh (the activity
        # poller's supply, #1169), else the work label, else
        # the current activity, else the movement's own
        # summary. The bare reference never
        # stands as the text (it is the standing tag's job),
        # and a movement whose richest content is the
        # reference alone shows nothing rather than repeating
        # the number.
        page = self._page()
        self.assertIn("function popupTextFor", page)
        self.assertIn(
            "face.line || face.screen || face.label ||", page)
        self.assertNotIn(
            "face.line || face.label || face.ref", page)
        self.assertIn("text === face.ref", page)

    def test_the_guip_phase_step_stands_on_the_page(self):
        # Her direction (#1079, 2026-12-17): "we should have
        # them signal their GUIP state and we can give them
        # different working animations." The page states
        # the four steps in the loop's own order, a stated
        # phase stands from the lifecycle movements that
        # carry one (a movement stating none displaces
        # nothing), and a standing worker's phase reads as
        # one of two kinds — stated or derived — named apart
        # wherever the read stands. The stated phase stood
        # in the page's fold while the page read events; in
        # the standing form (GR #2894) the layer's record
        # carries it on the worker row, judged against the
        # four steps there, and the page reads the row's
        # statement as served.
        page = self._page()
        self.assertIn(
            'const PHASES = ["gather", "understand", "implement", "prove"]',
            page)
        self.assertIn("function workerPhase(w, items)", page)
        self.assertIn('source: "stated"', page)
        self.assertIn('source: "derived"', page)
        self.assertIn('statedPhase: r.statedPhase || ""', page)
        self.assertIn(
            'if (w.statedPhase) return { phase: w.statedPhase, source: "stated" };',
            page)
        self.assertIn('"Phase: " + PHASE_WORDS[ph.phase]', page)
        self.assertIn('" — stated by the worker"', page)
        self.assertIn('" — the page\'s read of its standing work"', page)

    def test_the_derivation_never_names_understand(self):
        # The derivation's limit (#1079): Understand is the
        # worker's alone to state — a board that derived it
        # would be claiming a step it cannot see. The derived
        # returns inside workerPhase name prove, implement,
        # and gather only.
        page = self._page()
        start = page.index("function workerPhase(w, items)")
        end = page.index("\n}\n", start)
        body = page[start:end]
        self.assertNotIn('"understand"', body)
        self.assertIn('phase: "prove", source: "derived"', body)
        self.assertIn('phase: "implement", source: "derived"', body)
        self.assertIn('phase: "gather", source: "derived"', body)

    def test_phase_reads_as_distance_and_per_phase_motion(self):
        # Distance and motion (#1079): a worker's distance
        # down its desk's column reads its phase — the
        # layout's slot walk stands its entries banded by
        # phase, the slots ordering within a band — and the
        # working breathe carries a per-phase character,
        # quickening and deepening down the loop, which the
        # fit's thinning takes past its band like the other
        # prose-like detail while the motion itself stands.
        page = self._page()
        self.assertIn("entries.sort((a, b) => a.band - b.band);", page)
        self.assertIn("bandOfNode", page)
        self.assertIn(".tnode.working.phase-gather .workhalo", page)
        self.assertIn(".tnode.working.phase-understand .workhalo", page)
        self.assertIn(".tnode.working.phase-prove .workhalo", page)
        self.assertIn("@keyframes workpulse-gather", page)
        self.assertIn("@keyframes workpulse-understand", page)
        self.assertIn("@keyframes workpulse-prove", page)
        self.assertIn("phaseMotion: s >= 0.45", page)
        self.assertIn('setAttribute("data-phase", n.phase)', page)
        self.assertIn('setAttribute("data-phase-source", n.phaseSource || "")', page)

    def test_the_door_groupings_stand_on_the_page(self):
        # The grouping build (#1162), the step #1080's
        # landing record named once the supply stood
        # (#1157): a worker's standing door is the newest
        # statement on its open lifecycle, in the phase
        # field's own form — a statement of none displaces
        # nothing — and there is no derived door: the read
        # returns the dispatcher's statement or nothing.
        # The statement stood in the page's fold while the
        # page read events; in the standing form (GR #2894)
        # the layer's record carries it on the worker row,
        # and both of the page's record builders read it
        # from the row as served.
        page = self._page()
        self.assertIn("function workerDoor(w)", page)
        self.assertIn('statedDoor: r.statedDoor || ""', page)
        self.assertIn('statedDoor: w.door || ""', page)
        self.assertIn("return w.open ? (w.statedDoor || \"\") : \"\"",
                      page)
        self.assertIn('setAttribute("data-door", n.door)', page)
        self.assertIn('"Door: " + door', page)
        self.assertIn('" — stated by the dispatching desk"', page)

    def test_the_grouping_composes_door_first_then_phase(self):
        # The composition (#1162, named in
        # design/signal.md): door is the dispatch structure,
        # phase is the work's step — the layout's band is
        # the door's rank dealt over the phase band, so a
        # door's whole band stands together and the phases
        # order inside it; the band's first standing worker
        # carries its label in layout room of its own, and
        # the labels thin with the desk face lines in the
        # fit's order while the banding stands.
        page = self._page()
        self.assertIn("(nd.doorRank || 0) * 8 +", page)
        self.assertIn("en.node.doorHead = true", page)
        self.assertIn("if (c.doorHead) drop += DOOR_LABEL_DROP;", page)
        self.assertIn('"tlabel doorlabel"', page)
        self.assertIn("doorLabels: s >= 0.62", page)
        self.assertIn("fitDetail.doorLabels", page)

"""The signaling demo suite (its notes stand in tests/signalingdemonotes_a.py and tests/signalingdemonotes_b.py)."""
from signalingdemokit import *  # noqa: F401,F403
from signalingdemokit import SignalingPageFixture


class SignalingDemoReplayTests(SignalingPageFixture):
    def test_the_scrub_stands_on_the_page(self):
        # Replay (GR #3216): the window pick, the
        # track, the step and play controls and the
        # speed choice stand in the page's own form —
        # a range over the window's change moments,
        # speeds from half to eight times, and the
        # banner that names the mode.
        page = self._page()
        self.assertIn('id="replaybar"', page)
        self.assertIn('id="replayfrom"', page)
        self.assertIn('id="replayto"', page)
        self.assertIn('id="replayload"', page)
        self.assertIn('id="replaytrack"', page)
        self.assertIn('type="range"', page)
        self.assertIn('id="replayprev"', page)
        self.assertIn('id="replayplay"', page)
        self.assertIn('id="replaynext"', page)
        self.assertIn('id="replaybanner"', page)
        self.assertIn("REPLAY", page)
        self.assertIn("Back to the live house", page)
        speed = page.split('id="replayspeed"')[1].split("</select>")[0]
        for value in ('"0.5"', '"1"', '"2"', '"4"', '"8"'):
            self.assertIn('value=' + value, speed)

    def test_the_reads_are_the_serves_two_bounded_reads(self):
        # The page asks the serve's replay route in
        # its two forms — the window's index and the
        # frame at a moment — and derives its sibling
        # URL from the state URL as every sibling
        # does. No other fetch stands in the replay
        # machinery, and nothing is stored: no page
        # storage stands anywhere in it.
        page = self._page()
        self.assertIn(
            'const REPLAY_URL = STATE_URL.replace('
            '/\\/state$/, "/replay");', page)
        machinery = page.rsplit(
            "/* ------------------------------------------------ replay */", 1)[1] \
            .split("/* ------------------------------------------------ the floor */")[0]
        self.assertIn('REPLAY_URL + "?from="', machinery)
        self.assertIn('REPLAY_URL + "?at="', machinery)
        self.assertNotIn("localStorage", machinery)
        self.assertNotIn("sessionStorage", machinery)

    def test_salience_follows_the_rendered_moment(self):
        # The composition with GR #3215's form: the
        # salience derivation reads the rendered
        # moment — live, the reader's clock; in a
        # replay, the scrubbed moment — never the
        # wall clock directly, so a movement inside
        # the bound at the frame's moment carries
        # its emphasis in the frame and ages out as
        # the scrub passes it.
        page = self._page()
        self.assertIn("function renderedNow()", page)
        until = page.split("function salientUntil(iso)")[1] \
            .split("function salientTag")[0]
        self.assertIn("renderedNow() < until", until)
        self.assertNotIn("Date.now()", until)
        aging = page.split("function ageSalience()")[1] \
            .split("function sceneData")[0]
        self.assertIn("const now = renderedNow();", aging)

    def test_the_live_gather_pauses_while_a_replay_stands(self):
        # Entering a replay pauses the live read:
        # gather stands down while a replay stands,
        # an in-flight live answer never applies over
        # a frame, and leaving the replay re-reads
        # live (the generation cleared, so the live
        # document applies whole).
        page = self._page()
        gather = page.split("function gather()")[1] \
            .split("let gathering")[0] \
            if "let gathering" in page.split("function gather()")[1] \
            else page.split("function gather()")[1].split("/*")[0]
        self.assertIn("if (gathering || replay) return;", page)
        self.assertIn("if (replay) return;", gather)
        exit_block = page.split("function exitReplay()")[1] \
            .split("/* ------------------------------------------------ the floor */")[0]
        self.assertIn("replay = null;", exit_block)
        self.assertIn("generation = null;", exit_block)
        self.assertIn("gather();", exit_block)

    def test_the_frame_states_its_limits_in_plain_words(self):
        # The frame's statements stand in the page:
        # the reach against the record and the fold,
        # the direction supply gated on the periods
        # record (inside replays, outside excluded —
        # stated, never silently omitted), the
        # track's bound, and the absences the serve
        # names, printed as they stand.
        page = self._page()
        lines = page.split("function replayFrameLines(frame)")[1] \
            .split("function loadReplayFrame")[0]
        self.assertIn("window_before_record", lines)
        self.assertIn("ninety-day", lines)
        self.assertIn("No livestream period stands in this", lines)
        self.assertIn("A livestream period stands in this", lines)
        self.assertIn("Direction recorded inside a period", lines)
        self.assertIn("track_bounded", lines)
        self.assertIn("Not in any replay frame: ", lines)
        self.assertIn("a.why", lines)

    def test_no_livestream_control_stands_in_the_replay(self):
        # Statement 118's standing discipline, held
        # in the new surface: the replay reads the
        # periods record and never writes it — no
        # control, parameter, or storage in the
        # replay machinery sets any mode, and the
        # word the retired forms carried stands
        # nowhere in it.
        page = self._page()
        machinery = page.rsplit(
            "/* ------------------------------------------------ replay */", 1)[1] \
            .split("/* ------------------------------------------------ the floor */")[0]
        self.assertNotIn("livestream=on", machinery)
        self.assertNotIn("signal-livestream", machinery)
        self.assertNotIn('method: "POST"', machinery)
        self.assertNotIn("method: 'POST'", machinery)

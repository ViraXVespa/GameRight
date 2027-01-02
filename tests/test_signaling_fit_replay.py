"""The signaling fit suite: replay, rendered — the
time-scrub over the record (GR #3216; its notes
stand in tests/signalingfitnotes_a.py). The page is
opened at the Author's phone target, 720x1600."""
import time

from signalingfitkit import SignalingFitFixture
import signalingfitdocs as docs


def _tree_text(page) -> str:
    return page.evaluate(
        "() => document.getElementById('tree').textContent")


def _visible(page, selector: str) -> bool:
    return page.evaluate(
        "(sel) => { const el = document.querySelector(sel);"
        " return !!el && !el.hidden; }", selector)


class SignalingFitReplayTests(SignalingFitFixture):
    def _holder(self):
        now = time.time()
        index, frames = docs.replay_world(now)
        return {"document": docs.house_document(now),
                "replay_index": index,
                "replay_frames": frames}

    def test_a_replay_stands_in_the_scene_and_steps(self):
        holder = self._holder()
        page = self._open(holder, width=720, height=1600)
        try:
            self.assertIn("gr-100-page", _tree_text(page))
            page.click("#replayload")
            page.wait_for_function(
                "() => !document.getElementById('replaybanner')"
                ".hidden", timeout=10000)
            page.wait_for_function(
                "() => document.getElementById('tree')"
                ".textContent.includes('gr-90-replayed')",
                timeout=10000)
            # The frame is not the live house: the
            # banner stands, the as-of line names the
            # mode, the live-only worker stands
            # nowhere in the scene, and the frame's
            # statements stand in plain words.
            self.assertTrue(_visible(page, "#replaybanner"))
            asof = page.evaluate(
                "() => document.getElementById('asof')"
                ".textContent")
            self.assertTrue(asof.startswith("REPLAY"), asof)
            self.assertNotIn("dd-50-art", _tree_text(page))
            frame = page.evaluate(
                "() => document.getElementById('replayframe')"
                ".textContent")
            self.assertIn(
                "No livestream period stands in this window",
                frame)
            self.assertIn("Not in any replay frame:", frame)
            # A step forward: the item has turned.
            page.click("#replaynext")
            page.wait_for_function(
                "() => document.getElementById('tree')"
                ".textContent.includes('GameRight#91')",
                timeout=10000)
            pos = page.evaluate(
                "() => document.getElementById('replaypos')"
                ".textContent")
            self.assertEqual(pos.strip(), "2 / 2")
        finally:
            page.close()

    def test_salience_follows_the_rendered_moment(self):
        # The blocker wake stands five minutes
        # before the frame's moment — inside the
        # bound there — and forty-five minutes
        # before the wall clock, where the live
        # derivation would leave it plain. In the
        # frame it stands emphasized: the derivation
        # reads the rendered moment.
        holder = self._holder()
        page = self._open(holder, width=720, height=1600)
        try:
            page.click("#replayload")
            page.wait_for_function(
                "() => document.getElementById('tree')"
                ".textContent.includes('gr-90-replayed')",
                timeout=10000)
            self._open_panel(page, "work")
            row = page.evaluate("""() => {
              const rows = [...document.querySelectorAll(
                '.panel .rows li')];
              const hit = rows.find((li) =>
                li.textContent.includes('GameRight#200 entered'));
              if (!hit) return {found: false};
              return {found: true,
                salient: hit.classList.contains('salient'),
                tagged: hit.textContent.includes('just moved')};
            }""")
            self.assertTrue(row["found"])
            self.assertTrue(row["salient"])
            self.assertTrue(row["tagged"])
        finally:
            page.close()

    def test_leaving_the_replay_returns_to_the_live_house(self):
        holder = self._holder()
        page = self._open(holder, width=720, height=1600)
        try:
            page.click("#replayload")
            page.wait_for_function(
                "() => document.getElementById('tree')"
                ".textContent.includes('gr-90-replayed')",
                timeout=10000)
            page.click("#replayexit")
            page.wait_for_function(
                "() => document.getElementById('replaybanner')"
                ".hidden", timeout=10000)
            page.wait_for_function(
                "() => document.getElementById('tree')"
                ".textContent.includes('gr-100-page')",
                timeout=10000)
            asof = page.evaluate(
                "() => document.getElementById('asof')"
                ".textContent")
            self.assertFalse(asof.startswith("REPLAY"), asof)
        finally:
            page.close()

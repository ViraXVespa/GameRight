from __future__ import annotations
from mediakit import *  # noqa: F401,F403
import hashlib
import unittest
from gameright.media import audiocheck_corr, clip, compose, promo, seqframes, sfx, track  # noqa: E402
from mediakit import SPEC


class TestSfxSynth(unittest.TestCase):
    def test_golden_mix_graph(self):
        data = sfx.wav_bytes(sfx.render(SPEC["cues"][0]["graph"]), 32000)
        self.assertEqual(
            hashlib.sha256(data).hexdigest(),
            "c2d679df6dbfcc33634a9454ec9ca563f3d3b658488f5498197d5eb0268fa23b",
        )

    def test_golden_cat_graph(self):
        data = sfx.wav_bytes(sfx.render(SPEC["cues"][1]["graph"]), 16000)
        self.assertEqual(
            hashlib.sha256(data).hexdigest(),
            "2247716db4b1a3f4e80cf4f0bfff3adfc3307ca2ca1d9407a9ed24bf713e26b6",
        )

    def test_render_lengths_and_unknown_node(self):
        self.assertEqual(len(sfx.sine(440, 0.1)), 2205)
        self.assertEqual(len(sfx.noise(0.1, seed=0.0)), 2205)
        with self.assertRaises(ValueError):
            sfx.render(["bogus", 1])

    def test_render_refuses_nonpositive_duration(self):
        # A zero/negative duration renders a 0-frame wav that --check
        # then verifies as matching: a sign typo must refuse instead.
        for graph in (
            ["sine", 440, 0, 0.3, True, 1.0],
            ["sine", 440, -1.0, 0.3, True, 1.0],
            ["noise", -0.5, 0.2, 0.0],
            ["mix", ["sine", 440, 0.05, 0.3, True, 1.0], ["noise", 0, 0.2, 0.0]],
        ):
            with self.assertRaises(ValueError, msg=repr(graph)):
                sfx.render(graph)

    def test_split_and_select(self):
        self.assertEqual(sfx.split_names("a, b  c"), ["a", "b", "c"])
        self.assertEqual(sfx.split_names(None), [])
        cues = sfx.select_cues(SPEC["cues"], [], "p1_")
        self.assertEqual([c["name"] for c in cues], ["p1_blip", "p1_thud"])
        cues = sfx.select_cues(SPEC["cues"], ["p2_chime"], "")
        self.assertEqual([c["name"] for c in cues], ["p2_chime"])

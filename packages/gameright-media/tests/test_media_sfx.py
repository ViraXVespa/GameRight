from __future__ import annotations
from mediakit import *  # noqa: F401,F403
from mediakit import SfxCommandCase  # noqa: E402
import json
import tempfile
import unittest
from pathlib import Path
from gameright.media import audiocheck_corr, clip, compose, promo, seqframes, sfx, track  # noqa: E402
from mediakit import SPEC, run_cli


class TestSfxCommand(SfxCommandCase):
    def test_write_then_check_passes(self):
        found = self.build()
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["written"], 3)
        for cue in SPEC["cues"]:
            self.assertTrue((self.root / "assets" / "audio" / f"{cue['name']}.wav").is_file())

    def test_sfx_dispatches_through_the_cli(self):
        # Issue #310: the command itself, not only build_sfx — the
        # media package guard's id list was the only test naming
        # `media sfx`.
        code, out = run_cli(["media", "sfx", "--root", str(self.root)], self.root / "logs")
        self.assertEqual(code, 0, out)
        self.assertIn("RESULT PASS", out)
        for cue in SPEC["cues"]:
            self.assertTrue((self.root / "assets" / "audio" / f"{cue['name']}.wav").is_file())
        checked = self.build(check=True)
        self.assertEqual(checked.status, "PASS")
        self.assertEqual(checked.fields["differ"], 0)

    def test_check_detects_a_changed_wav(self):
        self.build()
        wav = self.root / "assets" / "audio" / "p1_blip.wav"
        data = bytearray(wav.read_bytes())
        data[-1] ^= 0xFF
        wav.write_bytes(bytes(data))
        checked = self.build(check=True)
        self.assertEqual(checked.status, "FAIL")
        self.assertEqual(checked.fields["differ"], 1)
        self.assertIn("differs p1_blip.wav", checked.lines)

    def test_check_missing_wavs_differ(self):
        checked = self.build(check=True)
        self.assertEqual(checked.status, "FAIL")
        self.assertEqual(checked.fields["differ"], 3)

    def test_list_only_prefix(self):
        found = self.build(list_only=True, prefix="p1_")
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.lines, ["p1_blip", "p1_thud"])

    def test_dry_run_writes_nothing(self):
        found = self.build(dry_run=True)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["written"], 0)
        self.assertFalse((self.root / "assets").exists())

    def test_unknown_cue_fails_plainly(self):
        found = self.build(only="nope")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("Unknown cue(s): nope.", found.lines[0])

    def test_missing_spec_fails_plainly(self):
        found = sfx.build_sfx(self.root, spec="tools/data/absent.json")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("no cue spec at", found.lines[0])

    def test_malformed_spec_fails_plainly(self):
        (self.root / "tools" / "data" / "bad.json").write_text("{nope", encoding="utf-8")
        found = sfx.build_sfx(self.root, spec="tools/data/bad.json")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("not valid JSON", found.lines[0])

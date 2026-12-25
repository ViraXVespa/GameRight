from __future__ import annotations
from shot2kit import *  # noqa: F401,F403
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from unittest import mock
from gameright.godot_shot import images, imgops, parse, pngimg, protocol, record
from gameright.godot_shot import flows as shot_flows
from shot2kit import solid, write_png




class GapsMalformedInputTests(unittest.TestCase):
    """states.json and flow files that cannot be read, or whose
    "sources" is the wrong shape, refuse in plain words instead of
    escaping as a traceback. Round-13 audit F12: the states file
    itself being unreadable is FAIL found=1 unreadable=1 (it used to
    claim found=0, as if absent); unreadable FLOW files stay
    per-file problems inside a survey that still runs."""

    def _root(self, td: str, states: bytes) -> Path:
        root = Path(td)
        flows = root / "tools" / "data" / "shot-flows"
        flows.mkdir(parents=True)
        (flows / "states.json").write_bytes(states)
        return root

    def test_non_utf8_states_refuses_plainly(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._root(td, b'\xff\xfe{"sources": []}')
            found = shot_flows.build_gaps(root)
            self.assertEqual(found.status, "FAIL")
            self.assertEqual(found.fields["found"], 1)
            self.assertEqual(found.fields["unreadable"], 1)
            self.assertTrue(any("not readable JSON" in ln for ln in found.lines))

    def test_non_utf8_flow_is_a_problem_not_a_crash(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._root(td, json.dumps({"sources": []}).encode())
            (root / "tools" / "data" / "shot-flows" / "camp.json").write_bytes(
                b'\xff\xfe{"steps": []}')
            found = shot_flows.build_gaps(root)
            self.assertTrue(any("camp: unreadable JSON" in ln for ln in found.lines))
            survey = shot_flows.build_flows(root)
            self.assertTrue(any("(unreadable JSON)" in ln for ln in survey.lines))

    def test_non_list_covers_is_flagged_not_counted(self):
        for covers in (5, "ab"):
            with tempfile.TemporaryDirectory() as td:
                root = self._root(td, json.dumps({"sources": []}).encode())
                (root / "tools" / "data" / "shot-flows" / "camp.json").write_text(
                    json.dumps({"steps": [], "covers": covers}), encoding="utf-8")
                survey = shot_flows.build_flows(root)
                self.assertEqual(survey.status, "INFO", covers)
                self.assertEqual(survey.fields["unreadable"], 1, covers)
                self.assertTrue(
                    any('camp: ("covers" is not a list)' in ln
                        for ln in survey.lines), (covers, survey.lines))
                found = shot_flows.build_gaps(root)
                self.assertTrue(
                    any('camp: "covers" is not a list' in ln
                        for ln in found.lines), (covers, found.lines))

    def test_sources_wrong_shapes_refuse_plainly(self):
        for bad in ("abc", {"a": 1}, [5], ["x"]):
            with tempfile.TemporaryDirectory() as td:
                root = self._root(td, json.dumps({"sources": bad}).encode())
                found = shot_flows.build_gaps(root)
                # Round-13 audit F12: present-but-bad state is
                # found=1 unreadable=1 FAIL, not found=0.
                self.assertEqual(found.status, "FAIL", bad)
                self.assertEqual(found.fields["found"], 1, bad)
                self.assertEqual(found.fields["unreadable"], 1, bad)
                self.assertTrue(
                    any('"sources"' in ln and "list of objects" in ln
                        for ln in found.lines), (bad, found.lines))

    def test_missing_sources_key_refuses_plainly(self):
        # Round-19 audit F3: a states file with no "sources" key
        # at all — coverage data under a misspelled or renamed
        # key — read as the sanctioned empty list and PASSed
        # having examined nothing. Missing key is a problem;
        # only a present, empty list is the empty case.
        for states in (b"{}", b'{"states": []}'):
            with tempfile.TemporaryDirectory() as td:
                root = self._root(td, states)
                found = shot_flows.build_gaps(root)
                self.assertEqual(found.status, "FAIL", states)
                self.assertEqual(found.fields["found"], 1, states)
                self.assertEqual(found.fields["problems"], 1, states)
                self.assertTrue(
                    any('has no "sources"' in ln for ln in found.lines),
                    (states, found.lines))

    def test_empty_sources_list_still_passes(self):
        # Control: the sanctioned empty case is untouched.
        with tempfile.TemporaryDirectory() as td:
            root = self._root(td, b'{"sources": []}')
            found = shot_flows.build_gaps(root)
            self.assertEqual(found.status, "PASS")
            self.assertEqual(found.fields["states"], 0)

    def test_folder_at_states_path_is_unreadable_not_absent(self):
        # Round-19 audit F3 (companion): a directory at the
        # states.json path was reported with the absent message —
        # factually wrong about a path that exists.
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            flows = root / "tools" / "data" / "shot-flows"
            flows.mkdir(parents=True)
            (flows / "states.json").mkdir()
            found = shot_flows.build_gaps(root)
            self.assertEqual(found.status, "FAIL")
            self.assertEqual(found.fields["found"], 1)
            self.assertEqual(found.fields["unreadable"], 1)
            self.assertTrue(
                any("is a folder" in ln for ln in found.lines), found.lines)
            self.assertFalse(
                any("No tools/data" in ln for ln in found.lines), found.lines)

    def test_sources_well_formed_still_scans(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._root(td, json.dumps({"sources": [
                {"glob": "scripts/*.gd", "regex": "ui_mode\\(\"(\\w+)\"\\)",
                 "prefix": "ui:"}]}).encode())
            src = root / "scripts"
            src.mkdir()
            (src / "ui.gd").write_text('ui_mode("camp")\n', encoding="utf-8")
            found = shot_flows.build_gaps(root)
            self.assertEqual(found.fields["states"], 1)
            self.assertEqual(found.fields["gaps"], 1)

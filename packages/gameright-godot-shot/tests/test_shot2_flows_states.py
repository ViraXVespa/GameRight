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
class FlowHeaderTests(unittest.TestCase):
    def test_int_helper(self):
        self.assertEqual(parse._int("720", 0), (720, ""))
        self.assertEqual(parse._int(7.9, 0), (7, ""))
        self.assertEqual(parse._int("", 5), (5, ""))
        self.assertEqual(parse._int(None, 5), (5, ""))
        for bad in ("720p", "first", [2], {"a": 1}, True):
            _value, err = parse._int(bad, 0)
            self.assertIn("not a whole number", err, bad)

    def test_header_error_accepts_numbers_and_numeric_strings(self):
        self.assertEqual(shot_flows.flow_header_error({}), "")
        self.assertEqual(shot_flows.flow_header_error(
            {"seed": 7, "width": "720", "floor": 2.0}), "")

    def test_header_error_names_the_bad_key(self):
        for data, needle in (
            ({"width": "720p"}, "\"width\" is '720p'"),
            ({"seed": "first"}, "\"seed\" is 'first'"),
            ({"floor": [2]}, "\"floor\" is [2]"),
            ({"settle_ms": None}, "\"settle_ms\" is None"),
            ({"fixed_fps": True}, "\"fixed_fps\" is True"),
            ({"height": {"a": 1}}, "\"height\" is {'a': 1}"),
        ):
            err = shot_flows.flow_header_error(data)
            self.assertIn(needle, err, data)
            self.assertIn("not a whole number", err, data)

    def test_cfg_from_flow_coerces_numeric_strings(self):
        cfg = shot_flows._cfg_from_flow(
            {"width": "720", "seed": "42", "scene": "hub"})
        self.assertEqual((cfg.width, cfg.seed, cfg.scene), (720, 42, "hub"))

    def test_steps_error_accepts_runnable_flows(self):
        self.assertEqual(shot_flows.flow_steps_error(
            {"steps": [{"op": "shot", "name": "s1"}]}), "")
        self.assertEqual(shot_flows.flow_steps_error(
            {"steps": [{"op": "group",
                        "steps": [{"op": "shot", "name": "s1"}]}]}), "")

    def test_steps_error_names_the_bad_shape(self):
        for data, needle in (
            ({}, '"steps" is missing'),
            ({"steps": "notalist"}, "\"steps\" is 'notalist', not a list of steps"),
            ({"steps": []}, '"steps" is an empty list'),
            ({"steps": [42]}, "step 0 is 42, not a step object"),
            ({"steps": [{"op": "group", "steps": "x"}]},
             "step 0's \"steps\" is 'x', not a list of steps"),
        ):
            err = shot_flows.flow_steps_error(data)
            self.assertIn(needle, err, data)


class OpCountsTests(unittest.TestCase):
    """_op_counts: the surveys' one-walk counter must agree with
    the per-op _count_ops walks it replaces (three walks per flow
    in build_flows/build_gaps), nesting included."""

    STEPS = [
        {"op": "shot", "name": "a"},
        {"op": "repeat", "steps": [
            {"op": "shot", "name": "b"},
            {"op": "assert", "target": "x"},
            {"op": "group", "steps": [{"op": "assert_texts", "target": "y"}]},
        ]},
        {"op": "assert", "target": "z"},
        "not-a-step",
        {"steps": [{"op": "shot", "name": "c"}]},
    ]

    def test_counts_agree_with_count_ops(self):
        counts = shot_flows._op_counts(self.STEPS)
        for op in ("shot", "assert", "assert_texts", "repeat", "group"):
            self.assertEqual(
                counts.get(op, 0), shot_flows._count_ops(self.STEPS, op), op)
        self.assertEqual(counts.get("shot", 0), 3)

    def test_non_list_steps_count_nothing(self):
        self.assertEqual(shot_flows._op_counts("nope"), {})
        self.assertEqual(shot_flows._op_counts(None), {})


class GlobReTests(unittest.TestCase):
    """_glob_re: the states-glob translator. "*", "?" and "**/"
    keep their path meaning; "[...]" classes and "{a,b}"
    alternation — silently literal before the GR-04 fix, so a
    source using them examined no files — now translate."""

    def assertMatch(self, pat, name):
        self.assertIsNotNone(shot_flows._glob_re(pat).match(name), (pat, name))

    def assertNoMatch(self, pat, name):
        self.assertIsNone(shot_flows._glob_re(pat).match(name), (pat, name))

    def test_star_and_question_stay_in_segment(self):
        self.assertMatch("scripts/*.gd", "scripts/ui.gd")
        self.assertNoMatch("scripts/*.gd", "scripts/sub/ui.gd")
        self.assertMatch("scripts/?.gd", "scripts/a.gd")
        self.assertNoMatch("scripts/?.gd", "scripts/ab.gd")

    def test_double_star_spans_directories(self):
        self.assertMatch("**/*.gd", "ui.gd")
        self.assertMatch("**/*.gd", "scripts/sub/ui.gd")
        self.assertMatch("scripts/**/ui.gd", "scripts/ui.gd")
        self.assertMatch("scripts/**/ui.gd", "scripts/a/b/ui.gd")

    def test_character_classes(self):
        self.assertMatch("src/[a-c]*.gd", "src/boss.gd")
        self.assertNoMatch("src/[a-c]*.gd", "src/dog.gd")
        self.assertMatch("src/[!a]*.gd", "src/boss.gd")
        self.assertNoMatch("src/[!a]*.gd", "src/ape.gd")
        self.assertMatch("src/[]a]*.gd", "src/].gd")
        self.assertMatch("src/[]a]*.gd", "src/ape.gd")
        self.assertNoMatch("src/[]a]*.gd", "src/boss.gd")

    def test_unterminated_class_is_literal(self):
        self.assertMatch("src/[abc", "src/[abc")
        self.assertNoMatch("src/[abc", "src/a")

    def test_brace_alternation(self):
        self.assertMatch("*.{gd,tscn}", "ui.gd")
        self.assertMatch("*.{gd,tscn}", "ui.tscn")
        self.assertNoMatch("*.{gd,tscn}", "ui.txt")
        self.assertMatch("{ui,menus}/*.gd", "menus/main.gd")
        self.assertMatch("src/{a[0-9],b}*.gd", "src/a3x.gd")
        self.assertMatch("src/{a[0-9],b}*.gd", "src/bx.gd")
        self.assertNoMatch("src/{a[0-9],b}*.gd", "src/ax.gd")

    def test_unterminated_brace_is_literal(self):
        self.assertMatch("src/{abc", "src/{abc")
        self.assertNoMatch("src/{abc", "src/abc")


@unittest.skipUnless(shutil.which("git"), "git not installed")
class FindStatesAtRefTests(unittest.TestCase):
    """find_states_at_ref reads the object store in bulk: one
    ls-tree + one cat-file --batch for the whole read, however
    many files the sources match — it used to spawn a git show
    per matched file per source (the GR-04 flows cluster)."""

    CFG = {"sources": [
        {"glob": "scripts/*.gd", "regex": "ui_mode\\(\"(\\w+)\"\\)", "prefix": "ui:"},
        {"glob": "scripts/*.gd", "regex": "hud_mode\\(\"(\\w+)\"\\)", "prefix": "hud:"},
    ]}

    def _repo(self, td) -> Path:
        root = Path(td)
        src = root / "scripts"
        src.mkdir(parents=True)
        (src / "ui.gd").write_text(
            'ui_mode("camp")\nui_mode("pause")\n', encoding="utf-8")
        (src / "hud.gd").write_text(
            'ui_mode("hud")\nhud_mode("top")\n', encoding="utf-8")
        env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t",
                   GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
        subprocess.run(["git", "init", "-q", str(root)], check=True, env=env)
        subprocess.run(["git", "-C", str(root), "add", "-A"], check=True, env=env)
        subprocess.run(["git", "-C", str(root), "commit", "-qm", "one"],
                       check=True, env=env)
        return root

    def test_states_from_overlapping_sources(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._repo(td)
            states, ok = shot_flows.find_states_at_ref(root, self.CFG, "HEAD")
            self.assertTrue(ok)
            self.assertEqual(states.get("ui:camp"), "scripts/ui.gd")
            self.assertEqual(states.get("ui:pause"), "scripts/ui.gd")
            self.assertEqual(states.get("hud:top"), "scripts/hud.gd")

    def test_one_batch_for_all_files(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._repo(td)
            real_run = subprocess.run
            calls = []

            def counting(*a, **kw):
                calls.append(a[0])
                return real_run(*a, **kw)

            with mock.patch.object(shot_flows.subprocess, "run",
                                   side_effect=counting):
                states, ok = shot_flows.find_states_at_ref(root, self.CFG, "HEAD")
            self.assertTrue(ok)
            self.assertEqual(states.get("hud:top"), "scripts/hud.gd")
            verbs = [cmd[3] for cmd in calls]
            self.assertEqual(verbs, ["ls-tree", "cat-file"])

    def test_class_and_brace_globs_match_at_ref(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._repo(td)
            cfg = {"sources": [
                {"glob": "scripts/{ui,hud}.gd",
                 "regex": "ui_mode\\(\"(\\w+)\"\\)", "prefix": "ui:"},
                {"glob": "scripts/[h]*.gd",
                 "regex": "hud_mode\\(\"(\\w+)\"\\)", "prefix": "hud:"},
            ]}
            states, ok = shot_flows.find_states_at_ref(root, cfg, "HEAD")
            self.assertTrue(ok)
            self.assertEqual(states.get("ui:pause"), "scripts/ui.gd")
            self.assertEqual(states.get("hud:top"), "scripts/hud.gd")

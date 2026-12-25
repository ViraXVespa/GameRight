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


class GapsPublishChangedTests(unittest.TestCase):
    def _root(self, td: str, publish=None) -> Path:
        root = Path(td)
        flows = root / "tools" / "data" / "shot-flows"
        flows.mkdir(parents=True)
        (flows / "states.json").write_text(json.dumps({"sources": []}), encoding="utf-8")
        flow = {"steps": [{"op": "shot", "name": "a"}, {"op": "assert", "target": "x"}]}
        if publish:
            flow["publish"] = publish
        (flows / "pub.json").write_text(json.dumps(flow), encoding="utf-8")
        return root

    def test_publish_manifest_missing_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._root(td, {"dir": "docs/shots", "prefix": ""})
            found = shot_flows.build_gaps(root)
            self.assertEqual(found.status, "FAIL")
            self.assertTrue(any("publish manifest" in ln for ln in found.lines))

    def test_publish_manifest_sha_checked(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._root(td, {"dir": "docs/shots", "prefix": ""})
            shots_dir = root / "docs" / "shots"
            shots_dir.mkdir(parents=True)
            frame = shots_dir / "a.png"
            write_png(frame, solid(4, 4))
            digest = hashlib.sha256(frame.read_bytes()).hexdigest()
            (shots_dir / "shots.json").write_text(json.dumps(
                {"frames": [{"file": "a.png", "sha256": digest}]}), encoding="utf-8")
            found = shot_flows.build_gaps(root)
            self.assertEqual(found.fields["problems"], 0)
            write_png(frame, solid(4, 4, (1, 2, 3, 255)))
            found = shot_flows.build_gaps(root)
            self.assertTrue(any("sha mismatch" in ln for ln in found.lines))

    def test_publish_under_assets_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._root(td, {"dir": "assets/shots", "prefix": ""})
            found = shot_flows.build_gaps(root)
            self.assertTrue(any("under assets/" in ln for ln in found.lines))

    @unittest.skipUnless(shutil.which("git"), "git not installed")
    def test_changed_flags_new_uncovered_state(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            flows = root / "tools" / "data" / "shot-flows"
            flows.mkdir(parents=True)
            (flows / "states.json").write_text(json.dumps({"sources": [
                {"glob": "scripts/*.gd", "regex": "ui_mode\\(\"(\\w+)\"\\)", "prefix": "ui:"},
            ]}), encoding="utf-8")
            (flows / "camp.json").write_text(json.dumps({
                "covers": ["ui:camp"],
                "steps": [{"op": "shot", "name": "a"}, {"op": "assert", "target": "x"}],
            }), encoding="utf-8")
            src = root / "scripts"
            src.mkdir()
            ui = src / "ui.gd"
            ui.write_text('ui_mode("camp")\n', encoding="utf-8")
            env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t",
                       GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
            subprocess.run(["git", "init", "-q", str(root)], check=True, env=env)
            subprocess.run(["git", "-C", str(root), "add", "-A"], check=True, env=env)
            subprocess.run(["git", "-C", str(root), "commit", "-qm", "one"], check=True, env=env)
            ui.write_text('ui_mode("camp")\nui_mode("pause")\n', encoding="utf-8")
            found = shot_flows.build_gaps(root, changed="HEAD")
            self.assertEqual(found.fields["new_gaps"], 1)
            self.assertEqual(found.status, "FAIL")
            soft = shot_flows.build_gaps(root, changed="HEAD", advisory=True)
            self.assertEqual(soft.status, "INFO")
            bogus = shot_flows.build_gaps(root, changed="no-such-ref")
            self.assertTrue(any("not a readable git ref" in ln for ln in bogus.lines))

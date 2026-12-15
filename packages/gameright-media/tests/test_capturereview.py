"""Tests for ``gameright media capture-review-media``
(issue #641): the standing visual-review capture.

The engine is behind a seam (the builder's ``shoot``), so the
suite drives the whole command — pages, widths, the head
stamp, the staged set swap — with a fake engine that writes
real PNGs, and never needs a browser. The engine's own
absence is tested as the refusal it is. One test runs a real
git fixture through the head verification.
"""
from __future__ import annotations

import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core import cli  # noqa: E402
from gameright.media import capturereview, captureshoot  # noqa: E402

try:
    import PIL  # noqa: F401

    HAVE_PIL = True
except ImportError:
    HAVE_PIL = False


def fake_shoot(root, jobs, wait_ms):
    """The engine's shape without a browser: a real PNG per
    job, at a tenth of the viewport (the stamp step reopens
    each file, so the bytes must be a true PNG)."""
    from PIL import Image

    notes = {}
    for job in jobs:
        Image.new("RGB", (job["width"] // 10, job["height"] // 10),
                  (32, 64, 96)).save(job["dest"])
        notes[job["key"]] = ""
    return notes


def make_tree(base: Path) -> Path:
    root = base / "site"
    (root / "graph").mkdir(parents=True)
    (root / "_logs").mkdir()
    (root / "index.html").write_text("<html><body>home</body></html>")
    (root / "graph" / "index.html").write_text(
        "<html><body>graph</body></html>")
    (root / "_logs" / "skip.html").write_text("<html>skip</html>")
    (root / "notes.txt").write_text("not a page")
    return root


@unittest.skipUnless(HAVE_PIL, "Pillow is not installed")
class CaptureReviewMediaTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="gr641-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.root = make_tree(self.tmp)
        self.out = self.tmp / "review"

    def build(self, build="state-1", widths="both", shoot=fake_shoot,
              root=None, out=None):
        return capturereview.build_capture_review_media(
            root if root is not None else self.root, build, widths,
            out if out is not None else self.out, 0, shoot=shoot)

    def test_pages_enumerated_and_pruned(self):
        pages = [capturereview._rel(self.root, p)
                 for p in capturereview.find_pages(self.root)]
        self.assertEqual(pages, ["graph/index.html", "index.html"])
        self.assertEqual(
            capturereview.page_slug(self.root, self.root / "graph" / "index.html"),
            "graph__index")
        self.assertEqual(
            capturereview.page_slug(self.root, self.root / "index.html"),
            "index")

    def test_width_selection(self):
        self.assertEqual(
            [n for n, _ in capturereview.selected_widths("both")],
            ["wide", "narrow"])
        self.assertEqual(
            capturereview.selected_widths("narrow"),
            [("narrow", (390, 844))])
        self.assertIsNone(capturereview.selected_widths("huge"))
        found = self.build(widths="huge")
        self.assertEqual(found.status, "FAIL")
        self.assertFalse(self.out.exists())

    def test_end_to_end_set_and_stamp(self):
        found = self.build()
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["count"], 4)
        self.assertEqual(found.fields["head_source"], "caller")
        dest = self.out / "state-1"
        names = sorted(p.name for p in dest.iterdir())
        self.assertEqual(names, [
            "graph__index--narrow.png", "graph__index--wide.png",
            "index--narrow.png", "index--wide.png", "manifest.json"])
        manifest = json.loads((dest / "manifest.json").read_text())
        self.assertEqual(manifest["build"], "state-1")
        self.assertEqual(manifest["head_source"], "caller")
        self.assertEqual(manifest["widths"],
                         {"wide": [1440, 900], "narrow": [390, 844]})
        self.assertEqual(len(manifest["captures"]), 4)
        from PIL import Image
        with Image.open(dest / "index--wide.png") as image:
            self.assertEqual(image.text["BuildHead"], "state-1")
            self.assertEqual(image.text["Page"], "index.html")
            self.assertEqual(image.text["Width"], "wide 1440x900")

    def test_rerun_gives_a_fresh_set(self):
        self.assertEqual(self.build().status, "PASS")
        stale = self.out / "state-1" / "stale--wide.png"
        stale.write_bytes(b"old")
        self.assertEqual(self.build().status, "PASS")
        self.assertFalse(stale.exists())
        self.assertTrue((self.out / "state-1" / "manifest.json").exists())

    def test_failed_run_keeps_the_last_good_set(self):
        self.assertEqual(self.build().status, "PASS")
        def broken(root, jobs, wait_ms):
            raise captureshoot.ShootError("the engine broke")
        found = self.build(shoot=broken)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue((self.out / "state-1" / "manifest.json").exists())
        self.assertFalse((self.out / ".state-1.part").exists())

    def test_missing_engine_refuses_and_writes_nothing(self):
        with mock.patch.object(captureshoot, "playwright_ready",
                               return_value=False):
            found = self.build(shoot=None)
        self.assertEqual(found.status, "FAIL")
        self.assertIn("playwright is not installed", found.lines[0])
        self.assertFalse(self.out.exists())

    def test_no_pages_refuses(self):
        empty = self.tmp / "empty"
        empty.mkdir()
        found = self.build(root=empty)
        self.assertEqual(found.status, "FAIL")
        self.assertIn("No pages", found.lines[0])

    def test_cli_dispatch_refuses_a_missing_tree(self):
        stream = io.StringIO()
        code = cli.main(
            ["media", "capture-review-media", "--build", "x",
             "--root", str(self.tmp / "no-such-tree")],
            stream=stream, log_root=self.tmp / "logs")
        self.assertNotEqual(code, 0)
        self.assertIn("Build tree not found", stream.getvalue())

    def test_default_out_lands_under_root_logs(self):
        found = capturereview.build_capture_review_media(
            self.root, "state-1", "wide", None, 0, shoot=fake_shoot)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue(
            (self.root / "_logs" / "capture-review-media"
             / "state-1" / "manifest.json").exists())


@unittest.skipUnless(shutil.which("git"), "git is not on PATH")
class CaptureReviewHeadTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="gr641-git-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.root = make_tree(self.tmp)
        def git(*argv):
            subprocess.run(["git", "-C", str(self.root), *argv],
                           check=True, capture_output=True, text=True)
        git("init", "-q")
        git("config", "user.email", "test@example.invalid")
        git("config", "user.name", "Fixture")
        git("add", "-A")
        git("commit", "-q", "-m", "fixture")
        self.sha = subprocess.run(
            ["git", "-C", str(self.root), "rev-parse", "HEAD"],
            check=True, capture_output=True, text=True).stdout.strip()

    def build(self, build):
        return capturereview.build_capture_review_media(
            self.root, build, "wide", self.tmp / "review", 0,
            shoot=fake_shoot)

    @unittest.skipUnless(HAVE_PIL, "Pillow is not installed")
    def test_sha_prefix_verifies_against_the_tree(self):
        found = self.build(self.sha[:7])
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["head_source"], "tree")
        self.assertEqual(found.fields["tree_head"], self.sha)

    def test_sha_mismatch_refuses_and_writes_nothing(self):
        other = "0" * 40 if self.sha[0] != "0" else "1" * 40
        found = self.build(other[:8])
        self.assertEqual(found.status, "FAIL")
        self.assertIn("does not bear that stamp", found.lines[0])
        self.assertFalse((self.tmp / "review").exists())


if __name__ == "__main__":
    unittest.main()

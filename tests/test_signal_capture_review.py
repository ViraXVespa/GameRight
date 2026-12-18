"""``gameright signal capture-review`` (issue #1238): the
signaling page's standing review capture.

The engine is injected in every test here but one refusal
path — the set discipline is what these specimens judge:
the set staged and swapped in whole, every capture
stamped with the build it is of, the manifest naming
what the set holds, a failed run leaving the last good
set untouched, and the plain-words refusals. The live
engine's own proof is the desk's run against the
published page, recorded on the issue's face.
"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for pkg in (ROOT / "packages").glob("gameright-*/src"):
    if str(pkg) not in sys.path:
        sys.path.insert(0, str(pkg))

from gameright.signal import capturereview as cr  # noqa: E402


def _png(path: Path) -> None:
    from PIL import Image
    Image.new("RGB", (8, 8), (16, 16, 16)).save(path)


def _fake_shoot(rows_spec):
    def shoot(url, serve_root, staging, css, dsf, settle_ms):
        rows = []
        for view in rows_spec:
            dest = staging / f"{view}.png"
            _png(dest)
            rows.append({"view": view, "file": dest.name,
                         "bytes": dest.stat().st_size,
                         "note": ""})
        return {"rows": rows, "feed_served_at": 1797500000}
    return shoot


VIEWS = ["scene-depth3", "scene-depth2", "scene-depth1",
         "worker-flyout", "panel-standing",
         "trigger-01-queue-poller", "panel-expanded"]


class CaptureReviewSet(unittest.TestCase):
    def _build(self, out: Path, **kw):
        args = dict(set_name="proof-set", build="abc1234",
                    url=cr.PUBLISHED_URL, root=None, out=out,
                    target=(720, 1600), dpr=2, settle_ms=0,
                    shoot_fn=_fake_shoot(VIEWS))
        args.update(kw)
        return cr.build_signal_capture_review(**args)

    def test_a_set_lands_whole_stamped_and_manifested(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td)
            found = self._build(out)
            self.assertEqual(found.status, "PASS")
            dest = out / "proof-set"
            self.assertTrue(dest.is_dir())
            self.assertFalse((out / ".proof-set.part").exists())
            manifest = json.loads(
                (dest / "manifest.json").read_text())
            self.assertEqual(manifest["set"], "proof-set")
            self.assertEqual(manifest["build"], "abc1234")
            self.assertEqual(manifest["head_source"], "caller")
            self.assertEqual(manifest["target"]["device_px"],
                             [720, 1600])
            self.assertEqual(manifest["feed_served_at"],
                             1797500000)
            self.assertEqual(
                [c["view"] for c in manifest["captures"]],
                VIEWS)
            from PIL import Image
            for row in manifest["captures"]:
                png = dest / row["file"]
                self.assertTrue(png.is_file(), row["file"])
                with Image.open(png) as image:
                    self.assertEqual(
                        image.text["BuildHead"], "abc1234")
                    self.assertEqual(
                        image.text["View"], row["view"])

    def test_a_failed_run_leaves_the_last_good_set(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td)
            self.assertEqual(self._build(out).status, "PASS")
            marker = (out / "proof-set" / "manifest.json")

            def boom(url, serve_root, staging, css, dsf,
                     settle_ms):
                _png(staging / "scene-depth3.png")
                raise cr.ShootError("the page stood without "
                                    "its scene")
            found = self._build(out, shoot_fn=boom)
            self.assertEqual(found.status, "FAIL")
            self.assertIn("the page stood without its scene",
                          found.lines[0])
            self.assertTrue(marker.is_file())
            self.assertFalse((out / ".proof-set.part").exists())

    def test_the_refusals_name_themselves(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td)
            for kw, text in (
                (dict(set_name=""), "names no set"),
                (dict(build=""), "names no build head"),
                (dict(target=(721, 1600)), "does not divide"),
                (dict(root=Path(td) / "absent"),
                 "Build tree not found"),
            ):
                found = self._build(out, **kw)
                self.assertEqual(found.status, "FAIL", kw)
                self.assertIn(text, found.lines[0], kw)

    def test_a_root_without_the_page_refuses(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td)
            found = self._build(out, root=Path(td))
            self.assertEqual(found.status, "FAIL")
            self.assertIn("no signaling page stands",
                          found.lines[0])

    def test_a_missing_engine_refuses_in_plain_words(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td)
            ready, cr._engine_ready = cr._engine_ready, (
                lambda: "playwright is not installed, so no "
                        "browser can be driven.")
            try:
                found = cr.build_signal_capture_review(
                    "s", "b", cr.PUBLISHED_URL, None, out,
                    (720, 1600), 2, 0)
            finally:
                cr._engine_ready = ready
            self.assertEqual(found.status, "FAIL")
            self.assertIn("playwright is not installed",
                          found.lines[0])


class CaptureReviewForms(unittest.TestCase):
    def test_slugify_folds_a_card_name(self):
        self.assertEqual(
            cr.slugify("GitHub webhook — GameRight"),
            "github-webhook-gameright")
        self.assertEqual(cr.slugify("Queue poller"),
                         "queue-poller")

    def test_parse_target(self):
        self.assertEqual(cr.parse_target("720x1600"),
                         (720, 1600))
        self.assertIsNone(cr.parse_target("wide"))
        self.assertIsNone(cr.parse_target(""))

    def test_the_command_stands_registered(self):
        from gameright.core.registry import Registry
        from gameright.signal import definitions
        registry = Registry()
        definitions.register(registry)
        ids = [c.id for c in registry.commands()]
        self.assertIn("signal capture-review", ids)


if __name__ == "__main__":
    unittest.main()

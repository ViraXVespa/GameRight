from __future__ import annotations
from showcasekit import *  # noqa: F401,F403
import unittest
from pathlib import Path
from showcasekit import ROOT, _load_generator


class ShowcaseFreshnessTests(unittest.TestCase):
    """Issue #736: the committed site's freshness is no longer
    adjudicated here — derived content pays no gate tax, and the
    landing regeneration (the auto-render on push, the Pages
    deploy's regenerate-and-verify) owns it. These tests pin the
    property that regeneration stands on: a generation is clean,
    deterministic, and settled on disk."""

    def test_generation_is_clean_and_deterministic(self):
        showcase = _load_generator()
        files, problems = showcase.build(ROOT)
        self.assertEqual(problems, [])
        self.assertTrue(files, "the generator produced no files")
        again, again_problems = showcase.build(ROOT)
        self.assertEqual(again_problems, [])
        self.assertEqual(
            files,
            again,
            "two generations from the same inputs differ — the "
            "landing regeneration could never settle",
        )

    def test_generation_settles_on_disk(self):
        # The landing verification, in miniature: generate into a
        # scratch tree, generate again over what the first pass
        # wrote, and the second pass must change nothing — then
        # the generator's own --check reads the settled tree as
        # current. The scratch tree carries copies of the real
        # inputs, so the generation under test is the real one.
        import shutil
        import tempfile

        showcase = _load_generator()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "generated").mkdir()
            shutil.copy(ROOT / "pyproject.toml", root / "pyproject.toml")
            # The catalog stands unversioned (GR #2027): the
            # scratch tree's copy is a materialization the
            # test renders from the registry on demand, in
            # the build's own form.
            (root / "generated" / "catalog.md").write_text(
                showcase._catalog_text(ROOT), encoding="utf-8"
            )
            shutil.copytree(ROOT / "tools" / "showcase", root / "tools" / "showcase")
            # The framing links docs pages, and the generator
            # validates the links against the tree — the scratch
            # tree carries the docs so the validation stands.
            shutil.copytree(ROOT / "design", root / "design")
            shutil.copytree(ROOT / "docs", root / "docs")
            shutil.copytree(ROOT / "protocol", root / "protocol")
            self.assertEqual(showcase.main(["--root", str(root)]), 0)
            first = {
                rel: (root / "site" / rel).read_bytes()
                for rel in showcase.build(root)[0]
            }
            self.assertTrue(first, "the generator produced no files")
            self.assertEqual(showcase.main(["--root", str(root)]), 0)
            second = {
                rel: (root / "site" / rel).read_bytes() for rel in first
            }
            self.assertEqual(
                first,
                second,
                "a second generation over the first pass's output "
                "moved files — the regeneration is not idempotent",
            )
            self.assertEqual(showcase.main(["--root", str(root), "--check"]), 0)


class ShowcaseStampTests(unittest.TestCase):
    """R4: every page carries the producer stamp of the catalog it
    was generated from, so a floor regenerated from a stale or
    truncated catalog is detectable from the pages themselves."""

    def _catalog_stamp(self, showcase):
        text = showcase._catalog_text(ROOT)
        stamp = showcase.catalog_stamp(text)
        self.assertIsNotNone(stamp, "generated/catalog.md carries no producer stamp")
        return stamp


    def test_fresh_generation_pages_carry_the_stamp(self):
        showcase = _load_generator()
        stamp = self._catalog_stamp(showcase)
        files, problems = showcase.build(ROOT)
        self.assertEqual(problems, [])
        for rel, content in files.items():
            if rel.endswith(".html"):
                self.assertEqual(
                    showcase.catalog_stamp(content),
                    stamp,
                    f"a fresh site/{rel} does not carry the catalog's stamp",
                )

    def test_stamp_round_trips_and_unstamped_text_has_none(self):
        showcase = _load_generator()
        stamp = {
            "gameright": "0.2.0",
            "commands": 80,
            "registry_sha256": "a" * 64,
        }
        text = f"<!-- producer: {showcase.stamp_text(stamp)} -->\n<html></html>\n"
        self.assertEqual(showcase.catalog_stamp(text), stamp)
        self.assertIsNone(showcase.catalog_stamp("<html>no stamp here</html>"))


class ShowcaseHeaderTests(unittest.TestCase):
    """The index header and every footer name the version and the
    command count the generator derives — the version from
    pyproject.toml, the count from the catalog it parsed (issue
    #251) — never hand-carried text. This test pins the rendered
    line to those derived values and to the catalog's producer
    stamp, so a future edit that hand-carries a version or a
    count into the template fails here when the values move,
    instead of quietly leaving the floor naming a superseded
    release or registry."""

    def test_header_and_footer_carry_the_derived_version_and_count(self):
        showcase = _load_generator()
        groups, _framing, _examples, version = showcase.load_inputs(ROOT)
        total = sum(len(g["commands"]) for g in groups)
        stamp = showcase.catalog_stamp(showcase._catalog_text(ROOT))
        self.assertIsNotNone(stamp, "generated/catalog.md carries no producer stamp")
        self.assertEqual(version, stamp["gameright"])
        self.assertEqual(total, stamp["commands"])
        files, problems = showcase.build(ROOT)
        self.assertEqual(problems, [])
        index = files["index.html"]
        self.assertIn(
            f"Version {version} · {total} commands in "
            f"{len(groups)} departments",
            index,
        )
        self.assertIn(f"GameRight {version} ·", index)

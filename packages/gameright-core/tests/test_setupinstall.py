"""``setup install-check`` (issue #782): the install route's
read-back, fixture-proved against planted installs.

The judge is pure over two reads — the installed
distributions and the expected version — so the fixtures
plant both: a stale install is refused in plain words
naming the installed and the expected version and the
upgrade command that remedies it; a current install
passes; an ahead install is stated, not failed; absent
distributions are stated facts; an unreadable expected
version renders INFO with the distance stated as unknown;
and an empty universe fails rather than passing vacuously.
The live half at the end runs the read-back over the
environment this suite itself runs in, against the
checkout at the repo root.
"""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import setupinstall

ROOT = Path(__file__).resolve().parents[3]


def _planted(**versions):
    """A planted install: every suite distribution absent
    except the ones the fixture names."""
    planted = {dist: None for dist in setupinstall.suite_dists()}
    planted.update(versions)
    return planted


class JudgeTests(unittest.TestCase):
    def test_stale_install_is_refused_naming_both_versions(self):
        found = setupinstall.judge(
            _planted(**{"gameright": "0.2.1", "gameright-core": "0.2.1"}),
            "0.3.2",
        )
        self.assertEqual(found.status, "FAIL")
        text = "\n".join(found.lines)
        self.assertIn("gameright-core: installed 0.2.1", text)
        self.assertIn("expected 0.3.2", text)
        self.assertIn("pip install --upgrade gameright-core", text)
        self.assertEqual(found.fields["behind"], 2)

    def test_current_install_passes(self):
        found = setupinstall.judge(
            _planted(**{"gameright-core": "0.3.2"}), "0.3.2"
        )
        self.assertEqual(found.status, "PASS")
        self.assertIn("gameright-core: installed 0.3.2 — current.",
                      "\n".join(found.lines))
        self.assertEqual(found.fields["behind"], 0)

    def test_ahead_install_is_stated_not_failed(self):
        found = setupinstall.judge(
            _planted(**{"gameright-core": "0.4.0"}), "0.3.2"
        )
        self.assertEqual(found.status, "PASS")
        self.assertIn("ahead of the expected 0.3.2",
                      "\n".join(found.lines))
        self.assertEqual(found.fields["ahead"], 1)

    def test_absent_distributions_are_facts_not_failures(self):
        found = setupinstall.judge(
            _planted(**{"gameright-core": "0.3.2"}), "0.3.2"
        )
        self.assertEqual(found.status, "PASS")
        self.assertIn("gameright-doc: not installed.",
                      "\n".join(found.lines))
        self.assertEqual(found.fields["absent"],
                         len(setupinstall.suite_dists()) - 1)

    def test_unknown_expected_renders_info_not_a_pass(self):
        found = setupinstall.judge(
            _planted(**{"gameright-core": "0.2.1"}), None
        )
        self.assertEqual(found.status, "INFO")
        self.assertIn("no distance is claimed", "\n".join(found.lines))

    def test_empty_universe_fails(self):
        found = setupinstall.judge(_planted(), "0.3.2")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("No GameRight distribution is installed",
                      "\n".join(found.lines))

    def test_unorderable_installed_version_is_refused(self):
        found = setupinstall.judge(
            _planted(**{"gameright-core": "0.3.x"}), "0.3.2"
        )
        self.assertEqual(found.status, "FAIL")
        self.assertIn("cannot order", "\n".join(found.lines))


class ExpectedVersionTests(unittest.TestCase):
    def test_expect_wins_over_checkout_and_published(self):
        with mock.patch.object(
            setupinstall, "_checkout_version", return_value="0.3.2"
        ), mock.patch.object(
            setupinstall, "_published_latest", return_value="0.3.1"
        ):
            version, source = setupinstall.expected_version(
                Path("/nonexistent"), "9.9.9"
            )
        self.assertEqual((version, source), ("9.9.9", "named by --expect"))

    def test_checkout_version_read_from_a_planted_tree(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            init = (
                Path(tmp)
                / "packages/gameright-core/src/gameright/core/__init__.py"
            )
            init.parent.mkdir(parents=True)
            init.write_text('__version__ = "1.2.3"\n', encoding="utf-8")
            self.assertEqual(
                setupinstall._checkout_version(Path(tmp)), "1.2.3"
            )
            version, source = setupinstall.expected_version(
                Path(tmp), None
            )
        self.assertEqual((version, source), ("1.2.3", "the checkout at --root"))

    def test_published_is_the_fallback_and_silence_is_unknown(self):
        with mock.patch.object(
            setupinstall, "_published_latest", return_value="0.3.2"
        ):
            version, source = setupinstall.expected_version(
                Path("/nonexistent"), None
            )
        self.assertEqual(
            (version, source), ("0.3.2", "the latest published release")
        )
        with mock.patch.object(
            setupinstall, "_published_latest", return_value=None
        ):
            version, source = setupinstall.expected_version(
                Path("/nonexistent"), None
            )
        self.assertEqual((version, source), (None, "no source"))


class RouteSurfaceTests(unittest.TestCase):
    """The route's surfaces state the same commands the
    machinery enforces: every PyPI name install the route
    prescribes carries the upgrade semantics, so following
    the route over a stale install cannot silently no-op."""

    SURFACES = (
        "docs/install.md",
        "docs/adopting.md",
        "docs/non-godot.md",
        "README.md",
        "packages/gameright-core/src/gameright/core/data/skills/"
        "install-and-adopt.md",
    )

    def test_prescribed_name_installs_carry_upgrade(self):
        import re

        bare = re.compile(r"pip install (?!-)([a-z])")
        offenders = []
        for rel in self.SURFACES:
            text = (ROOT / rel).read_text(encoding="utf-8")
            for line in text.splitlines():
                if "pip install" not in line:
                    continue
                if "./" in line or "pip install ." in line:
                    continue  # direct references reinstall by pip's own semantics
                for match in bare.finditer(line):
                    offenders.append(f"{rel}: {line.strip()}")
        self.assertEqual(offenders, [])


class LiveReadBackTests(unittest.TestCase):
    def test_this_environment_reads_back_current_against_the_tree(self):
        from gameright.core import __version__

        found = setupinstall.build_install_check(ROOT, expect=__version__)
        self.assertEqual(found.status, "PASS", "\n".join(found.lines))
        self.assertEqual(found.fields["behind"], 0)

    def test_the_checkout_at_the_repo_root_denominates_expected(self):
        from gameright.core import __version__

        version, _source = setupinstall.expected_version(ROOT, None)
        self.assertEqual(version, __version__)


if __name__ == "__main__":
    unittest.main()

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
import tempfile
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
            _planted(**{"gameright-core": "0.5.0"}), "0.3.2"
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


class RegistryLegTests(unittest.TestCase):
    """The registry leg (GR #2882): the census and the load
    exercise, planted. A distribution standing in two trees
    is refused naming both roots; one root — however many
    metadata forms stand on it — reads as one place; a load
    refusing the duplicate fails the leg in the raise's own
    words; a load unexercised for another reason is stated,
    not judged; the clean form passes with its count."""

    def test_doubled_census_is_refused_naming_both_roots(self):
        census = {
            "gameright-prove": [
                Path("/status/packages/gameright-prove"),
                Path("/coupled/packages/gameright-prove"),
            ]
        }
        found = setupinstall.judge_registry(census, (269, None))
        self.assertEqual(found.status, "FAIL")
        text = "\n".join(found.lines)
        self.assertIn("/status/packages/gameright-prove", text)
        self.assertIn("/coupled/packages/gameright-prove", text)
        self.assertEqual(found.fields["doubled"], 1)
        self.assertEqual(found.fields["load"], "doubled")

    def test_a_wheel_record_is_an_artifact_stated_not_refused(self):
        census = {
            "gameright-core": [
                Path("/tree/packages/gameright-core"),
                Path("/wheelhouse/gameright_core-0.3.9-"
                     "py3-none-any.whl"),
            ]
        }
        found = setupinstall.judge_registry(census, (269, None))
        self.assertEqual(found.status, "PASS")
        text = "\n".join(found.lines)
        self.assertIn("an artifact record stands at", text)
        self.assertIn("standing in one place.", text)
        self.assertEqual(found.fields["doubled"], 0)
        self.assertEqual(found.fields["artifacts"], 1)

    def test_one_root_reads_as_one_place(self):
        census = {"gameright-prove": [Path("/tree/packages/gameright-prove")]}
        found = setupinstall.judge_registry(census, (269, None))
        self.assertEqual(found.status, "PASS")
        self.assertIn(
            "gameright-prove: standing in one place.",
            "\n".join(found.lines),
        )
        self.assertEqual(found.fields["doubled"], 0)

    def test_a_load_refusing_the_duplicate_fails_the_leg(self):
        census = {"gameright-prove": [Path("/tree/packages/gameright-prove")]}
        found = setupinstall.judge_registry(
            census,
            (None, "ValueError: duplicate command definition: "
                   "prove baselines"),
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["load"], "refused-duplicate")
        self.assertIn(
            "duplicate command definition: prove baselines",
            "\n".join(found.lines),
        )

    def test_an_unexercised_load_is_stated_not_failed(self):
        census = {"gameright-prove": [Path("/tree/packages/gameright-prove")]}
        found = setupinstall.judge_registry(
            census, (None, "ModuleNotFoundError: No module named 'cv2'")
        )
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["load"], "unexercised")
        self.assertIn("stated, not", "\n".join(found.lines))

    def test_clean_census_and_load_pass_with_the_count(self):
        census = {
            dist: [Path(f"/tree/packages/{dist}")]
            for dist in setupinstall.suite_dists()
        }
        found = setupinstall.judge_registry(census, (269, None))
        self.assertEqual(found.status, "PASS")
        self.assertIn("269 commands", "\n".join(found.lines))
        self.assertEqual(found.fields["commands"], 269)

    def test_a_registry_fail_fails_the_whole_read_back(self):
        with mock.patch.object(
            setupinstall, "_installed_versions",
            return_value=_planted(**{"gameright-core": "0.3.2"}),
        ), mock.patch.object(
            setupinstall, "_installed_locations",
            return_value={
                "gameright-prove": [Path("/a"), Path("/b")]
            },
        ), mock.patch.object(
            setupinstall, "_load_exercise", return_value=(269, None)
        ):
            found = setupinstall.build_install_check(
                Path("/nonexistent"), expect="0.3.2"
            )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["registry_doubled"], 1)


class RecordRootTests(unittest.TestCase):
    """A record's root, read from its own provenance: the
    direct_url's source, the egg-info's package directory,
    or the record's own place."""

    class _Dist:
        def __init__(self, path, place, direct=None):
            self._path = path
            self._place = place
            self._direct = direct

        def read_text(self, name):
            if name == "direct_url.json" and self._direct:
                return self._direct
            raise FileNotFoundError(name)

        def locate_file(self, name):
            return self._place

    def test_direct_url_names_the_source(self):
        dist = self._Dist(
            Path("/venv/gameright_prove-0.3.9.dist-info"),
            Path("/venv"),
            direct='{"url": "file:///tree/packages/gameright-prove"}',
        )
        self.assertEqual(
            setupinstall._record_root(dist),
            Path("/tree/packages/gameright-prove"),
        )

    def test_egg_info_roots_at_its_package_directory(self):
        dist = self._Dist(
            Path("/tree/packages/gameright-prove/src/"
                 "gameright_prove.egg-info"),
            Path("/tree/packages/gameright-prove/src"),
        )
        self.assertEqual(
            setupinstall._record_root(dist),
            Path("/tree/packages/gameright-prove"),
        )

    def test_a_plain_record_roots_at_its_place(self):
        dist = self._Dist(
            Path("/venv/gameright_prove-0.3.9.dist-info"),
            Path("/venv"),
        )
        self.assertEqual(
            setupinstall._record_root(dist), Path("/venv")
        )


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

    def test_the_checkout_at_the_repo_root_states_expected(self):
        from gameright.core import __version__

        version, _source = setupinstall.expected_version(ROOT, None)
        self.assertEqual(version, __version__)


class PathFormCheckTests(unittest.TestCase):
    """GR #2924: where no distribution is installed and a
    coupled tree stands, the check's subject is the path
    form — the tree's declared version and a registry leg
    over the path-composed load. The absent-install FAIL
    stands only where neither form stands."""

    def setUp(self):
        self._versions = setupinstall._installed_versions
        self._locations = setupinstall._installed_locations
        self._tree = setupinstall._coupled_tree
        self._head = setupinstall._tree_head
        self._exercise = setupinstall._load_exercise
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "tree"
        (self.root / "packages").mkdir(parents=True)
        (self.root / "pyproject.toml").write_text(
            '[project]\nname = "gameright"\nversion = "9.9.9"\n'
            'dependencies = ["gameright-core"]\n',
            encoding="utf-8",
        )
        core = self.root / "packages" / "gameright-core"
        core.mkdir()
        (core / "pyproject.toml").write_text(
            '[project]\nname = "gameright-core"\nversion = "9.9.9"\n',
            encoding="utf-8",
        )
        # The version leg's read: the checkout's core __init__.
        init = core / "src" / "gameright" / "core" / "__init__.py"
        init.parent.mkdir(parents=True)
        init.write_text('__version__ = "9.9.9"\n', encoding="utf-8")
        setupinstall._installed_versions = lambda: {
            name: None for name in setupinstall.suite_dists()
        }
        # The path form's premise: no distribution stands
        # installed, so the census plants empty — the registry
        # leg then judges the load alone.
        setupinstall._installed_locations = lambda: {}

    def tearDown(self):
        setupinstall._installed_versions = self._versions
        setupinstall._installed_locations = self._locations
        setupinstall._coupled_tree = self._tree
        setupinstall._tree_head = self._head
        setupinstall._load_exercise = self._exercise
        self.tmp.cleanup()

    def test_the_path_form_is_the_subject_where_a_tree_stands(self):
        setupinstall._coupled_tree = lambda: self.root
        setupinstall._tree_head = lambda root: "a" * 40
        setupinstall._load_exercise = lambda: (270, None)
        found = setupinstall.build_install_check(Path("."))
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["form"], "path")
        self.assertEqual(found.fields["expected"], "9.9.9")
        self.assertEqual(found.fields["head"], "a" * 40)
        text = "\n".join(found.lines)
        self.assertIn("path form", text)
        self.assertIn(str(self.root), text)

    def test_a_registry_refusal_still_refuses_the_path_form(self):
        setupinstall._coupled_tree = lambda: self.root
        setupinstall._tree_head = lambda root: "a" * 40
        setupinstall._load_exercise = lambda: (
            0,
            "duplicate command definition: fake.thing",
        )
        found = setupinstall.build_install_check(Path("."))
        self.assertEqual(found.status, "FAIL")

    def test_no_install_and_no_tree_is_the_absent_fail(self):
        setupinstall._coupled_tree = lambda: None
        found = setupinstall.build_install_check(Path("."))
        self.assertEqual(found.status, "FAIL")
        self.assertNotIn("form", found.fields)


if __name__ == "__main__":
    unittest.main()

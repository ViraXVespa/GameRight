"""Prove conditional-deps tests (issue #2121): the declared
conditional dependency sets — the declaration read, the
attribution, the static judgement (every conditional import
carries a declared dep), and the derivations the exercise
stands on (components under a set, suites gated on a set).

The command this coverage stands for is "prove conditional-deps";
its handler adapts argv to the check and the exercise tested
here and in test_conddeps_exercise.py.
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.prove.conddeps import conditional_deps_check
from gameright.prove.conddeps.declarations import (
    Attribution,
    dep_key,
    read_distributions,
)
from gameright.prove.conddeps.scan import (
    components_under,
    declared_sets,
    gated_suites,
    import_targets,
    scan_distribution,
)


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def pyproject(name: str, deps: str = "", extras: str = "") -> str:
    text = f'[project]\nname = "{name}"\nversion = "0.1"\n'
    if deps:
        text += f"dependencies = [{deps}]\n"
    if extras:
        text += f"[project.optional-dependencies]\n{extras}\n"
    return text


def make_tree(root: Path) -> Path:
    """alpha declares two sets: a third-party extra (wobble)
    and a repo extra (fixture-beta); beta declares none."""
    write(root, "pyproject.toml", pyproject("fixture-meta"))
    write(
        root,
        "packages/alpha/pyproject.toml",
        pyproject(
            "fixture-alpha",
            extras='heavy = ["wobble>=1"]\nfriend = ["fixture-beta"]',
        ),
    )
    write(root, "packages/alpha/src/alpha/__init__.py", "")
    write(
        root,
        "packages/alpha/src/alpha/engine.py",
        "def load():\n    import wobble\n    return wobble\n",
    )
    write(
        root,
        "packages/alpha/src/alpha/uses_beta.py",
        "import beta\n\n\ndef go():\n    return beta\n",
    )
    write(root, "packages/beta/pyproject.toml", pyproject("fixture-beta"))
    write(root, "packages/beta/src/beta/__init__.py", "")
    return root


class DepKeyTests(unittest.TestCase):
    def test_spec_heads_normalize(self):
        self.assertEqual(dep_key("psycopg[binary]>=3.1"), "psycopg")
        self.assertEqual(dep_key("Pillow>=10"), "pillow")
        self.assertEqual(
            dep_key("opencv-python-headless>=4.8"), "opencv-python-headless"
        )
        self.assertEqual(dep_key("tzdata; sys_platform == 'win32'"), "tzdata")
        self.assertEqual(dep_key("gameright-media"), "gameright-media")
        self.assertEqual(dep_key("zope.interface"), "zope-interface")


class CheckTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_tree(Path(self._tmp.name))

    def tearDown(self):
        self._tmp.cleanup()

    def test_declared_sets_pass_and_stand_enumerated(self):
        found = conditional_deps_check(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        text = "\n".join(found.lines)
        self.assertIn("fixture-alpha[heavy]", text)
        self.assertIn("fixture-alpha[friend]", text)

    def test_undeclared_import_fails_by_name(self):
        write(
            self.root,
            "packages/alpha/src/alpha/sneaky.py",
            "import splunge\n",
        )
        found = conditional_deps_check(self.root)
        self.assertEqual(found.status, "FAIL")
        text = "\n".join(found.lines)
        self.assertIn("splunge", text)
        self.assertIn("sneaky.py", text)

    def test_another_packages_extra_does_not_carry(self):
        write(self.root, "packages/beta/src/beta/__init__.py", "import wobble\n")
        found = conditional_deps_check(self.root)
        self.assertEqual(found.status, "FAIL")
        text = "\n".join(found.lines)
        self.assertIn("fixture-beta imports wobble", text)
        self.assertIn("does not declare", text)

    def test_base_declared_import_is_not_conditional(self):
        write(
            self.root,
            "packages/beta/pyproject.toml",
            pyproject("fixture-beta", deps='"wobble>=1"'),
        )
        write(self.root, "packages/beta/src/beta/__init__.py", "import wobble\n")
        found = conditional_deps_check(self.root)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_manifest_module_name_attributes(self):
        # A dep whose import name is not its distribution name
        # is attributed through the tree's deps.toml manifest
        # (issue #96's declarations), not a guess.
        write(
            self.root,
            "packages/alpha/pyproject.toml",
            pyproject(
                "fixture-alpha",
                extras=(
                    'heavy = ["wobble>=1"]\n'
                    'friend = ["fixture-beta"]\n'
                    'pic = ["Zebra>=1"]'
                ),
            ),
        )
        write(
            self.root,
            "packages/alpha/src/alpha/data/deps.toml",
            '[Zebra]\nkind = "python-module"\nmodule = "zbr"\n',
        )
        write(self.root, "packages/alpha/src/alpha/pic.py", "import zbr\n")
        found = conditional_deps_check(self.root)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_federation_internal_import_is_not_judged(self):
        write(
            self.root,
            "packages/alpha/src/alpha/reach.py",
            "from gameright.elsewhere import thing\n",
        )
        found = conditional_deps_check(self.root)
        self.assertEqual(found.status, "PASS", found.lines)


class DerivationTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_tree(Path(self._tmp.name))
        self.dists = read_distributions(self.root)
        self.attribution = Attribution(self.root, self.dists)
        self.sets = {cset.extra: cset for cset in declared_sets(self.dists)}

    def tearDown(self):
        self._tmp.cleanup()

    def test_components_under_each_set(self):
        heavy = components_under(self.root, self.sets["heavy"], self.attribution)
        self.assertEqual(heavy, ["alpha.engine"])
        friend = components_under(self.root, self.sets["friend"], self.attribution)
        self.assertEqual(friend, ["alpha.uses_beta"])

    def test_import_targets(self):
        self.assertEqual(
            import_targets(self.sets["heavy"], self.attribution), ["wobble"]
        )
        self.assertEqual(
            import_targets(self.sets["friend"], self.attribution), ["beta"]
        )

    def test_gated_suites_derive_from_imports(self):
        write(
            self.root,
            "packages/alpha/tests/test_engine.py",
            "import wobble\n",
        )
        write(
            self.root,
            "packages/alpha/tests/test_uses_beta.py",
            "from alpha import uses_beta\n",
        )
        write(
            self.root,
            "packages/alpha/tests/test_plain.py",
            "import unittest\n",
        )
        heavy = gated_suites(self.root, self.sets["heavy"], self.attribution)
        self.assertEqual([p.name for p in heavy], ["test_engine.py"])
        friend = gated_suites(self.root, self.sets["friend"], self.attribution)
        self.assertEqual([p.name for p in friend], ["test_uses_beta.py"])

    def test_import_names_prefers_the_stated_module(self):
        # A dep whose module the manifest states is loaded by
        # that name alone — the normalized distribution name
        # is a fallback guess, never loaded beside the real
        # name (Pillow's module is PIL, not "pillow").
        write(
            self.root,
            "packages/alpha/pyproject.toml",
            pyproject(
                "fixture-alpha",
                extras=(
                    'heavy = ["wobble>=1"]\n'
                    'friend = ["fixture-beta"]\n'
                    'pic = ["Zebra>=1"]'
                ),
            ),
        )
        write(
            self.root,
            "packages/alpha/src/alpha/data/deps.toml",
            '[Zebra]\nkind = "python-module"\nmodule = "zbr"\n',
        )
        dists = read_distributions(self.root)
        attribution = Attribution(self.root, dists)
        sets = {cset.extra: cset for cset in declared_sets(dists)}
        self.assertEqual(import_targets(sets["pic"], attribution), ["zbr"])

    def test_install_residue_is_no_prefix(self):
        # An egg-info folder an install leaves in a src tree
        # ships no module and stands as no prefix.
        write(
            self.root,
            "packages/beta/src/gameright_beta.egg-info/PKG-INFO",
            "Metadata-Version: 2.1\n",
        )
        dists = read_distributions(self.root)
        attribution = Attribution(self.root, dists)
        self.assertFalse(
            any("egg-info" in dotted for dotted in attribution.prefixes),
            attribution.prefixes,
        )

    def test_scan_counts_the_conditional_form(self):
        alpha = next(d for d in self.dists if d.name == "fixture-alpha")
        scan = scan_distribution(self.root, alpha, self.attribution)
        carried = {(use.module, extras) for use, _p, extras in scan.conditional}
        self.assertIn(("wobble", ("heavy",)), carried)
        self.assertEqual(scan.undeclared, [])


if __name__ == "__main__":
    unittest.main()

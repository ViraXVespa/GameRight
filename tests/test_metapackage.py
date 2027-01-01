"""The root `gameright` distribution as metapackage (step 7).

The root dist's dependency list is the umbrella contract: exact
``==`` pins on every toolset distribution at the unified version, so
`pip install gameright` reproduces one tested combination and matched
versions are the supported configuration for partial installs. These
checks are stdlib-only and always run: every pinned name must be a
real `packages/*/` distribution in this tree (and every distribution
in the tree must be pinned — a toolset the metapackage forgets is a
silent gap in the umbrella), and every pin must sit on the root's own
version, which is the unified line the lockstep test in
gameright-core's suite polices across all version files. A pin
carries the ``postgres`` extra exactly where the distribution
itself declares one (GR #3076): the complete install carries each
database-facing toolset's driver, the extra staying owned by the
distribution's own declaration.
"""
from __future__ import annotations

import re
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PIN_RE = re.compile(
    r"^(gameright(?:-[a-z0-9]+)*)(\[postgres\])?==(\d+\.\d+\.\d+)$")


def _project(path: Path) -> dict:
    return tomllib.loads(path.read_text(encoding="utf-8"))["project"]


class MetapackageTests(unittest.TestCase):
    def test_root_is_named_gameright_and_carries_no_scripts(self):
        project = _project(ROOT / "pyproject.toml")
        self.assertEqual(project["name"], "gameright")
        # The console scripts live in gameright-core; a metapackage
        # that also ships entry points stops being a pure metapackage.
        self.assertNotIn("scripts", project)

    def test_every_dependency_is_an_exact_pin_on_a_real_package(self):
        project = _project(ROOT / "pyproject.toml")
        version = project["version"]
        pinned = {}
        extras = {}
        for dep in project["dependencies"]:
            match = PIN_RE.match(dep)
            self.assertIsNotNone(match, f"not an exact pin: {dep}")
            pinned[match.group(1)] = match.group(3)
            extras[match.group(1)] = match.group(2) or ""
            self.assertEqual(match.group(3), version, dep)
        on_disk = {
            _project(pyproject)["name"]
            for pyproject in sorted((ROOT / "packages").glob("*/pyproject.toml"))
        }
        self.assertEqual(set(pinned), on_disk)
        # The pin's postgres extra and the distribution's own
        # declaration agree, in both directions (GR #3076): a
        # toolset declaring the extra is pinned with it, and a
        # pin carrying it names a toolset that declares it —
        # a distribution gaining or losing the extra moves
        # its pin in the same act, or fails here.
        for pyproject in sorted((ROOT / "packages").glob("*/pyproject.toml")):
            dist = _project(pyproject)
            declares = "postgres" in dist.get(
                "optional-dependencies", {})
            self.assertEqual(
                extras[dist["name"]] == "[postgres]", declares,
                f"{dist['name']}: the pin's postgres extra and "
                "the distribution's own declaration disagree")

    def test_every_dist_description_fits_pypis_summary_limit(self):
        # PyPI rejects an upload whose `summary` (the pyproject
        # `description`) exceeds 512 characters, with an HTTP 400 at
        # upload time — a rule `twine check` does not enforce. The
        # root metapackage's first live publish failed on exactly
        # this (its description ran ~850 characters), so the limit
        # is policed here, over every dist enumerated from the tree.
        pyprojects = [ROOT / "pyproject.toml"] + sorted(
            (ROOT / "packages").glob("*/pyproject.toml")
        )
        for pyproject in pyprojects:
            project = _project(pyproject)
            self.assertLessEqual(
                len(project["description"]),
                512,
                f"{project['name']}: description is "
                f"{len(project['description'])} characters; "
                "PyPI's summary limit is 512",
            )

    def test_every_dist_declares_the_apache_license_spdx_style(self):
        pyprojects = [ROOT / "pyproject.toml"] + sorted(
            (ROOT / "packages").glob("*/pyproject.toml")
        )
        for pyproject in pyprojects:
            project = _project(pyproject)
            # PEP 639: the SPDX string form, not the legacy table.
            self.assertEqual(project["license"], "Apache-2.0", str(pyproject))
            self.assertEqual(
                project["license-files"], ["LICENSE"], str(pyproject)
            )
            # The declared license file must exist in the dist's own
            # tree, or the built sdist/wheel silently ships without it.
            self.assertTrue(
                (pyproject.parent / "LICENSE").is_file(), str(pyproject)
            )


if __name__ == "__main__":
    unittest.main()

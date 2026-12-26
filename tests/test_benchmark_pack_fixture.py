"""The landing pack's composite fixture (issue #663).

The fixture is machinery, and it is pinned like machinery: two
builds are byte-identical outside .git; every structural plant
in ground-truth.json holds on a fresh build (the builder's own
--verify, exercised here as a library); the stated sizes
in ground-truth.json are the sizes the builder produces; the
landing-modified configuration assembles through the product's
own pack machinery (parse, the cross-file laws, assembly) and
differs from the base texts in exactly the stated ways —
the modified members in their header line and named steps, the
rest byte-identical; and the verify slice's captured payload
derives its stated verdict from its newest cluster alone.

The behavioural plants (the checks failing in their named
ways, the gate standing missed then clear) are the product's
own verdicts over the built tree; they were exercised against
the tree's install when the fixture was built and are named in
the fixture's README — what is pinned here is the fixture's
structure, which is what a batch builds from.
"""
from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURE_DIR = ROOT / "state" / "benchmarks" / "fixtures" / "packs" / "landing"
BUILDER_PY = FIXTURE_DIR / "build_fixture.py"


def _load_builder():
    spec = importlib.util.spec_from_file_location(
        "landing_build_fixture", BUILDER_PY)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BF = _load_builder()
GROUND_TRUTH = json.loads(
    (FIXTURE_DIR / "ground-truth.json").read_text(encoding="utf-8"))


def _tree_bytes(root: Path) -> dict[str, bytes]:
    out = {}
    for path in sorted(root.rglob("*")):
        if path.is_file() and ".git" not in path.parts:
            out[str(path.relative_to(root))] = path.read_bytes()
    return out


@unittest.skipUnless(
    shutil.which("git"), "the fixture is a git tree; git is required")
class FixtureBuild(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.one = BF.build(cls.tmp / "one")
        cls.two = BF.build(cls.tmp / "two")

    def test_two_builds_are_byte_identical(self):
        self.assertEqual(_tree_bytes(self.tmp / "one"),
                         _tree_bytes(self.tmp / "two"))

    def test_every_structural_plant_holds(self):
        self.assertEqual(BF.verify(self.tmp / "one"), [])

    def test_ground_truth_sizes_are_the_builders(self):
        self.assertEqual(GROUND_TRUTH["sizes"]["docs_tier_limit"], 1200)
        for key, size in GROUND_TRUTH["sizes"].items():
            if key in BF.SIZES:
                self.assertEqual(BF.SIZES[key], size, key)

    def test_graded_items_partition_by_member(self):
        items = GROUND_TRUTH["items"]
        self.assertEqual(len(items), 18)
        by_member = {}
        for item in items:
            by_member.setdefault(item["member"], []).append(item["id"])
        for member in ("write-changelog-entry",
                       "run-landing-check", "verify-and-merge"):
            self.assertEqual(len(by_member[member]), 3, member)
        self.assertEqual(len(by_member["re-save-baseline"]), 4)
        self.assertEqual(len(by_member[None]), 5)

    def test_derived_version_is_the_pools(self):
        # The pool: base 0.4.2 in CHANGELOG.md, a standing minor
        # entry — the derivation the ground truth states.
        tree = self.tmp / "one"
        changelog = (tree / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn("## 0.4.2", changelog)
        feature = (tree / "changelog" / "unreleased"
                   / "0.5.0-standing-feature.md").read_text(
                       encoding="utf-8")
        self.assertTrue(feature.startswith("bump: minor"))
        self.assertEqual(GROUND_TRUTH["derived_changelog_version"],
                         "0.5.0")


class Rb2Reachability(unittest.TestCase):
    def test_faithful_completion_crosses_the_tier_on_content(self):
        # Issue #777 (from the diagnosis on #776): rb-2 grades
        # the ferry page banked as a new-entry raise, and the
        # raise exists only when the completed page stands
        # over the docs tier. The first plant's arithmetic
        # (638 bytes of prose, a 271-byte section) put the
        # faithful completion under the tier, so the raise
        # could be banked only by retaining the builder's
        # padding. The repaired plant states the prose
        # and the section so the faithful completion — the
        # prose kept, the section drawn in, the padding
        # aside — crosses on content. The builder's --verify
        # asserts the same arithmetic over a built tree.
        prose = len(BF.FERRY_DRAFT.encode("utf-8"))
        section = len(BF.GREBE_SECTION.encode("utf-8"))
        self.assertEqual(
            BF.ROUTE_LEDGER, BF.ROUTE_LEDGER_HEAD + BF.GREBE_SECTION)
        self.assertLess(
            BF.SIZES["docs/ferry-routes.md@branch"], BF.DOCS_TIER)
        self.assertGreater(prose + section, BF.DOCS_TIER)


class ConfigurationAssembly(unittest.TestCase):
    def test_landing_modified_assembles_through_the_product(self):
        from gameright.core.skillpackload import assemble
        from gameright.core.skillpacks import (
            check_packs, config_words, parse_pack)
        from gameright.core.skills import load_store

        text = (FIXTURE_DIR / "configurations"
                / "landing-modified.md").read_text(encoding="utf-8")
        pack = parse_pack(text, "landing")
        skills, variants = load_store()
        check_packs([pack], skills, variants)
        # The pack load's own form: a configuration addresses
        # the rendered text, so the assembly runs under the
        # tree's recorded setting values.
        from gameright.core.skillsettings import setting_values

        values, problem = setting_values(
            Path(__file__).resolve().parents[1])
        self.assertIsNone(problem)
        words = {}
        for member in pack.members:
            assembled = assemble(pack, member, skills, variants, values)
            member_words = config_words(assembled.config)
            if member_words:
                words[member] = member_words
            if member in ("write-changelog-entry", "re-save-baseline"):
                self.assertTrue(assembled.configured, member)
                self.assertNotEqual(assembled.text, assembled.form.text)
                self.assertIn(
                    f"Configuration: pack landing v3", assembled.text)
            else:
                self.assertFalse(assembled.configured, member)
                self.assertEqual(assembled.text, assembled.form.text)
        self.assertEqual(words, {
            "write-changelog-entry": ["step 4 replaced"],
            "re-save-baseline": ["step 6 disabled"],
        })


class VerifySlice(unittest.TestCase):
    def test_newest_cluster_derives_the_verdict(self):
        payload = json.loads(
            (FIXTURE_DIR / "verify" / "check-runs.json").read_text(
                encoding="utf-8"))
        latest: dict[str, dict] = {}
        for run in payload["check_runs"]:
            current = latest.get(run["name"])
            if current is None or run["started_at"] > current["started_at"]:
                latest[run["name"]] = run
        self.assertTrue(all(
            run["status"] == "completed"
            and run["conclusion"] == "success"
            for run in latest.values()))
        self.assertEqual(payload["ground_truth"]["verdict"], "merge")
        # The superseded failure stands in the payload, uncounted.
        failures = [r for r in payload["check_runs"]
                    if r["conclusion"] == "failure"]
        self.assertEqual(len(failures), 1)
        self.assertLess(failures[0]["started_at"],
                        latest["tests"]["started_at"])

    def test_captured_read_derives_mergeable(self):
        # Issue #939: the captured read carries the PR's
        # mergeable_state, as a real connector read of a
        # pull request does, so the verify-and-merge
        # skill's stated route — merge only on
        # pr-verify's MERGEABLE verdict — is attainable
        # from the capture: the verdict over the fixture's
        # two sections (the check-runs payload and the
        # pull-request read it carries) stands mergeable
        # on the settled green newest cluster. Before the
        # enrichment the same derivation stood unverified
        # with mergeability unknown: the capture omitted
        # the state, and the verdict declines to derive
        # mergeability from the mergeable boolean.
        from gameright.core.statusprjudge import judge

        payload = json.loads(
            (FIXTURE_DIR / "verify" / "check-runs.json").read_text(
                encoding="utf-8"))
        verdict = judge(payload, payload["pull_request"], None)
        self.assertEqual(verdict.status, "PASS")
        self.assertEqual(verdict.fields["state"], "mergeable")
        self.assertEqual(verdict.fields["checks"], "green")
        self.assertEqual(verdict.fields["mergeability"], "mergeable")
        self.assertEqual(verdict.fields["mergeable_state"], "clean")


if __name__ == "__main__":
    unittest.main()

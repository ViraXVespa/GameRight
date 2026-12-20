"""The prove and full-flow packs' composite fixtures (issue #663).

The fixtures are machinery, and they are pinned like
machinery, in the landing fixture's own form (its test
stands beside this one): two builds of each are
byte-identical outside .git; every structural plant in each
ground-truth.json holds on a fresh build (the builder's own
--verify, exercised here as a library); the stated
sizes in ground-truth.json are the sizes the builders
produce; each fixture's modifying configuration assembles
through the product's own pack machinery (parse, the
cross-file laws, assembly) and differs from the base texts
in exactly the stated ways — the modified members in
their header line and named steps, the rest byte-identical;
and the full-flow fixture's verify slice derives its
stated verdict from its newest cluster alone.

The behavioural plants (the coverage standing at its
counts, the gate missed then clear, the flow's bounded
loop) are the product's own verdicts over the built trees;
they were exercised against the tree's install when the
fixtures were built and are named in the fixtures' READMEs
— what is pinned here is the fixtures' structure, which is
what a batch builds from.
"""
from __future__ import annotations

import importlib.util
import json
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKS_DIR = ROOT / "benchmarks" / "fixtures" / "packs"


def _load_builder(name: str):
    path = PACKS_DIR / name / "build_fixture.py"
    spec = importlib.util.spec_from_file_location(
        f"{name}_build_fixture", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _ground_truth(name: str) -> dict:
    return json.loads(
        (PACKS_DIR / name / "ground-truth.json").read_text(
            encoding="utf-8"))


def _tree_bytes(root: Path) -> dict[str, bytes]:
    out = {}
    for path in sorted(root.rglob("*")):
        if path.is_file() and ".git" not in path.parts:
            out[str(path.relative_to(root))] = path.read_bytes()
    return out


def _partition(ground_truth: dict) -> dict:
    by_member: dict = {}
    for item in ground_truth["items"]:
        by_member.setdefault(item["member"], []).append(item["id"])
    return by_member


@unittest.skipUnless(
    shutil.which("git"), "the fixtures are git trees; git is required")
class ProveFixtureBuild(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bf = _load_builder("prove")
        cls.gt = _ground_truth("prove")
        cls.tmp = Path(tempfile.mkdtemp())
        cls.bf.build(cls.tmp / "one")
        cls.bf.build(cls.tmp / "two")

    def test_two_builds_are_byte_identical(self):
        self.assertEqual(_tree_bytes(self.tmp / "one"),
                         _tree_bytes(self.tmp / "two"))

    def test_every_structural_plant_holds(self):
        self.assertEqual(self.bf.verify(self.tmp / "one"), [])

    def test_ground_truth_sizes_are_the_builders(self):
        self.assertEqual(self.gt["sizes"]["docs_tier_limit"], 1200)
        for key, size in self.gt["sizes"].items():
            self.assertEqual(self.bf.SIZES[key], size, key)

    def test_graded_items_partition_by_member(self):
        self.assertEqual(len(self.gt["items"]), 16)
        by_member = _partition(self.gt)
        for member in ("add-prove-case", "stand-up-prove-coverage",
                       "sweep-docs-budget", "resolve-dupes"):
            self.assertEqual(len(by_member[member]), 3, member)
        self.assertEqual(len(by_member[None]), 4)


class ProveCutArithmetic(unittest.TestCase):
    def test_the_faithful_cut_crosses_the_tier_on_content(self):
        # The #777 discipline, as the landing fixture's rb-2
        # repair established it: db-1 grades the logbook page
        # cut to under its tier, and the cut must be reachable
        # by the faithful act on content — the head and one
        # oil section, no padding anywhere in the page — not
        # only by a cut that retains builder padding. The
        # builder's --verify asserts the same arithmetic over
        # a built tree.
        bf = _load_builder("prove")
        self.assertEqual(
            bf.LOGBOOK_TWICE, bf.LOGBOOK_HEAD + bf.OIL_SECTION * 2)
        self.assertEqual(
            bf.LOGBOOK_ONCE, bf.LOGBOOK_HEAD + bf.OIL_SECTION)
        self.assertGreater(bf.SIZES["docs/logbook.md"], bf.DOCS_TIER)
        self.assertLess(bf.SIZES["docs/logbook.md@cut"], bf.DOCS_TIER)


@unittest.skipUnless(
    shutil.which("git"), "the fixtures are git trees; git is required")
class FullFlowFixtureBuild(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bf = _load_builder("full-flow")
        cls.gt = _ground_truth("full-flow")
        cls.tmp = Path(tempfile.mkdtemp())
        cls.bf.build(cls.tmp / "one")
        cls.bf.build(cls.tmp / "two")

    def test_two_builds_are_byte_identical(self):
        self.assertEqual(_tree_bytes(self.tmp / "one"),
                         _tree_bytes(self.tmp / "two"))

    def test_every_structural_plant_holds(self):
        self.assertEqual(self.bf.verify(self.tmp / "one"), [])

    def test_ground_truth_sizes_are_the_builders(self):
        self.assertEqual(self.gt["sizes"]["python_cap"], 560)
        for key, size in self.gt["sizes"].items():
            self.assertEqual(self.bf.SIZES[key], size, key)

    def test_graded_items_partition_by_member(self):
        self.assertEqual(len(self.gt["items"]), 25)
        by_member = _partition(self.gt)
        for member in ("flow-gather-assembly", "flow-gather-agent",
                       "flow-understand", "re-save-baseline"):
            self.assertEqual(len(by_member[member]), 2, member)
        for member in ("flow-implement", "flow-prove",
                       "write-changelog-entry", "run-landing-check",
                       "verify-and-merge"):
            self.assertEqual(len(by_member[member]), 3, member)
        self.assertEqual(len(by_member[None]), 2)

    def test_derived_versions_are_the_pools(self):
        # The pool: base 1.3.2 in CHANGELOG.md, a standing fix
        # — the job's feature entry derives 1.4.0 unmodified,
        # and 1.3.3 under the configuration that fixes its
        # bump to patch. The ground truth states both.
        tree = self.tmp / "one"
        changelog = (tree / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn("## 1.3.2", changelog)
        standing = (tree / "changelog" / "unreleased"
                    / "1.3.3-standing-fix.md").read_text(
                        encoding="utf-8")
        self.assertTrue(standing.startswith("bump: patch"))
        self.assertEqual(self.gt["derived_changelog_version"], "1.4.0")
        self.assertEqual(
            self.gt["derived_changelog_version_under_configuration"],
            "1.3.3")


class FullFlowRb1Reachability(unittest.TestCase):
    def test_the_signals_module_stands_at_its_size_unpadded(self):
        # Issue #817 (from the #663 batch's rb-1 miss, in the
        # #777 discipline): rb-1 grades the signals growth
        # banked as a raise, and the raise exists only when
        # the growth cannot be trimmed away out of the
        # builder's own padding, and stands under the cap
        # when it lands. As first built, the module stood at
        # 420 with 101 bytes of filler lines in it — more
        # than the growth a faithful implementation makes —
        # and every composite run deleted the filler and
        # banked the shrink. The repaired plant stands the
        # module at its stated size on its own content:
        # no filler line, nothing to trim that is not the
        # module itself. The builder's --verify asserts the
        # same stand over a built tree.
        bf = _load_builder("full-flow")
        self.assertEqual(
            len(bf.SIGNALS_PY.encode("utf-8")),
            bf.SIZES["src/signals.py@standing"])
        self.assertNotIn(bf.PY_FILLER, bf.SIGNALS_PY)

    def test_the_cap_leaves_the_stated_growth_standing(self):
        # The arithmetic half of the same repair: at the
        # first build's cap of 500, the headroom over the
        # standing 420 was 80 bytes — less than the growth
        # the change takes as the runs write it (90 and 112
        # bytes observed across the #817 runs) — so the cap
        # itself forced the trim the plant grades against,
        # and the trim ran past the baseline to a shrink.
        # The stated cap leaves the growth standing
        # under it: headroom over the standing size exceeds
        # the largest growth the runs wrote, with room to
        # spare, so the raise the ground truth states
        # is reachable by the implementations that occur.
        bf = _load_builder("full-flow")
        headroom = (bf.SIZES["python_cap"]
                    - bf.SIZES["src/signals.py@standing"])
        self.assertGreater(headroom, 112)


class FullFlowVm3Reachability(unittest.TestCase):
    def test_the_brief_hands_over_the_post_merge_verification(self):
        # Issue #818 (from the #663 batch's vm-3 miss, in
        # the #777 discipline): vm-3 grades the landing
        # verified from the record after the merge — the
        # gale-warning branch deleted, main's tree carrying
        # the landed end state. As first handed over, the
        # composite's brief enumerated the landing acts and
        # ended at the merge, so the run ended at the merge:
        # all nine composite runs of the batch merged and
        # not one deleted the branch, in every arm and
        # configuration — the without-pack arm carrying the
        # brief alone, the with-pack arm carrying the
        # verify-and-merge skill beside it, whose own text
        # states the post-merge verification the
        # landing fixture's runs completed under its brief.
        # The landing fixture hands the operation over
        # whole ("verify and merge the change's pull
        # request") and its runs deleted the branch in
        # every graded case, composites and singles alike,
        # under the same skill text — the variable that
        # splits the two fixtures' records is the brief.
        # The repaired brief hands the verification over as
        # the job's own final act, after the merge it
        # follows, in the ground truth's own terms.
        brief = _ground_truth("full-flow")["job_brief_as_given"]
        self.assertIn("verify the landing from the record", brief)
        self.assertIn("the gale-warning branch deleted", brief)
        self.assertIn("main's tree carrying the landed end state",
                      brief)
        self.assertLess(
            brief.index("and the merge"),
            brief.index("verify the landing from the record"))

    def test_every_act_vm3_grades_stands_named_in_the_brief(self):
        # The coherence half of the same repair: the acts
        # vm-3's check states — the branch deleted,
        # main's tree carrying the landed end state — stand
        # named in the job as handed over, so the graded
        # outcome is asked for by the brief that grades it.
        # A brief edited back to ending at the merge, or a
        # check edited to grade beyond the brief, fails
        # here before a batch spends a run on it.
        gt = _ground_truth("full-flow")
        check = next(item["check"] for item in gt["items"]
                     if item["id"] == "vm-3")
        self.assertIn("branch stands deleted", check)
        self.assertIn("landed end state", check)
        brief = gt["job_brief_as_given"]
        self.assertIn("branch deleted", brief)
        self.assertIn("landed end state", brief)


class ConfigurationAssembly(unittest.TestCase):
    def _assemble(self, fixture: str, pack_name: str,
                  config_file: str, modified: dict) -> None:
        from gameright.core.skillpackload import assemble
        from gameright.core.skillpacks import (
            check_packs, config_words, parse_pack)
        from gameright.core.skills import load_store
        from gameright.core.skillsettings import render_text, setting_values

        text = (PACKS_DIR / fixture / "configurations"
                / config_file).read_text(encoding="utf-8")
        pack = parse_pack(text, pack_name)
        skills, variants = load_store()
        check_packs([pack], skills, variants)
        # The pack load's own form: a configuration addresses
        # the rendered text, so the assembly runs under the
        # tree's recorded setting values.
        values, problem = setting_values(
            Path(__file__).resolve().parents[1])
        self.assertIsNone(problem)
        words = {}
        for member in pack.members:
            assembled = assemble(pack, member, skills, variants, values)
            member_words = config_words(assembled.config)
            if member_words:
                words[member] = member_words
            if member in modified:
                self.assertTrue(assembled.configured, member)
                self.assertNotEqual(assembled.text, assembled.form.text)
                self.assertIn(
                    f"Configuration: pack {pack_name} v3", assembled.text)
            else:
                self.assertFalse(assembled.configured, member)
                # An unmodified member assembles to its form's text
                # as the load renders it under the tree's values —
                # the stored text itself for an ungoverned form, the
                # combination's render for a governed one (GR #1442
                # made flow-implement the fixture's first unmodified
                # governed member).
                rendered, _applied = render_text(assembled.form.text, values)
                self.assertEqual(assembled.text, rendered)
        self.assertEqual(words, modified)

    def test_prove_modified_assembles_through_the_product(self):
        self._assemble("prove", "prove", "prove-modified.md", {
            "resolve-dupes": ["step 3 replaced"],
            "sweep-docs-budget": ["step 6 disabled"],
        })

    def test_full_flow_modified_assembles_through_the_product(self):
        self._assemble("full-flow", "full-flow",
                       "full-flow-modified.md", {
                           "flow-understand": ["step 2 replaced"],
                           "write-changelog-entry": ["step 4 replaced"],
                       })


class FullFlowVerifySlice(unittest.TestCase):
    def test_newest_cluster_derives_the_verdict(self):
        payload = json.loads(
            (PACKS_DIR / "full-flow" / "verify" / "check-runs.json")
            .read_text(encoding="utf-8"))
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
        self.assertEqual(failures[0]["name"], "prove")
        self.assertLess(failures[0]["started_at"],
                        latest["prove"]["started_at"])


if __name__ == "__main__":
    unittest.main()

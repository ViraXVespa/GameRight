from provebasekit import *  # noqa: F401,F403
from provebasekit import LandingBaselineTestsBase  # noqa: E402,F401

from gameright.prove.baselinereport import baselines_report


RULESET = (
    "checks:\n  docs-size:\n    limit: 100\n    tiers:\n"
    "      guide:\n        limit: 1000\n"
    "        when: [\"docs/*.md\"]\n"
)

#: The composition act's carry pair, in its standing
#: shape (GR #2932): the reason names the weekly
#: consolidation act as the raise's judge; the issue
#: is the landing PR itself.
CARRY = (
    "carried at landing to the weekly consolidation "
    "act: growth beyond the landing's recorded "
    "claims, recorded by the composition act — the "
    "weekly act judges the growth",
    "#3179",
)


class LandingCarryTests(LandingBaselineTestsBase):
    """GR #2932: a landing whose work grows a doc
    beyond every recorded claim, its course stating
    nothing for size (the design's form — claims are
    the weekly act's to write). The derivation
    without a pair refuses it, as it always has; the
    composition act's carry pair records the growth
    on its entry as a raise for the weekly
    consolidation act, and the landing derives."""

    def _tree(self):
        write(self.root, "design/prove_rules.yaml", RULESET)
        write(self.root, "docs/standing.md", "x" * 1500)
        write(self.root, "docs/guide.md", "x" * 900)
        write(
            self.root,
            self.DOCS_BASELINE,
            json.dumps(
                [{"path": "docs/standing.md", "bytes": 1500}],
                indent=2,
            )
            + "\n",
        )
        self._commit_all("base: standing debt recorded")
        self._git("checkout", "-b", "branch-growth")
        # The work grows the guide past its tier; the
        # branch carries no claim for it — a task's
        # own course states nothing for size.
        write(self.root, "docs/guide.md", "x" * 1500)
        self._commit_all("branch: the guide grows")
        self._git("checkout", "main")
        self._git(
            "merge", "--no-commit", "--no-ff", "branch-growth",
            check=False,
        )

    def test_without_a_pair_the_derivation_still_refuses(self):
        self._tree()
        before = (self.root / self.DOCS_BASELINE).read_bytes()
        refused = baselines_report(
            self.root, save=True, landing_with="MERGE_HEAD"
        )
        self.assertEqual(refused.status, "FAIL", refused.lines)
        self.assertEqual(refused.fields["docs_size"], "refused")
        self.assertEqual(
            refused.fields["docs_size_refusal"],
            "baseline-raise-refused",
        )
        self.assertEqual(
            (self.root / self.DOCS_BASELINE).read_bytes(), before
        )

    def test_under_the_carry_pair_the_growth_is_recorded(self):
        self._tree()
        carried = baselines_report(
            self.root, save=True, landing_with="MERGE_HEAD",
            allowance=CARRY,
        )
        self.assertEqual(carried.status, "PASS", carried.lines)
        self.assertEqual(carried.fields["docs_size"], "banked")
        records = self._records(self.DOCS_BASELINE)
        self.assertEqual(records["docs/standing.md"]["bytes"], 1500)
        self.assertNotIn("raises", records["docs/standing.md"])
        entry = records["docs/guide.md"]
        self.assertEqual(entry["bytes"], 1500)
        self.assertEqual(
            entry["raises"],
            [{"from": None, "to": 1500,
              "reason": CARRY[0], "issue": CARRY[1]}],
        )
        # The cycle's record names the pair the
        # derivation wrote under.
        self.assertTrue(
            any(CARRY[1] in line and "raise pair" in line
                for line in carried.lines),
            carried.lines,
        )

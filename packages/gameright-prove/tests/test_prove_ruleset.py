from provekit import *  # noqa: F401,F403
from provekit import ProveRulesetTestsBase  # noqa: E402,F401

class ProveRulesetTests(ProveRulesetTestsBase):
    def test_no_ruleset_is_the_default_verdict(self):
        found = prove_diff(self.root, timeout=60)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertIn("check catalogs: FAIL", found.lines)
        self.assertFalse(
            any("(drift" in line or "(claim" in line or "(stale" in line
                for line in found.lines),
            found.lines,
        )
        self.assertNotIn("ruleset", found.fields)
        self.assertTrue(
            any(line.startswith("check selftests:") for line in found.lines),
            found.lines,
        )

    def test_ruleset_disables_a_check(self):
        self._rules("checks:\n  selftests:\n    enabled: false\n")
        found = prove_diff(self.root, timeout=60)
        self.assertFalse(
            any(line.startswith("check selftests:") for line in found.lines),
            found.lines,
        )
        # 11, not the 5 of the pre-#546 selection: the change set
        # also selects the three diff-semantic checks and, since
        # #843, floor-check on the .py trigger — and, since
        # #1900, word-ban on any non-empty change set — and,
        # since #2121, conditional-deps on the .py trigger —
        # none of which the one override touches.
        self.assertEqual(found.fields["checks"], 11)
        self.assertEqual(found.fields["ruleset"], PROVE_RULES_FILE)
        # The rest of the selection is untouched by the one override.
        self.assertIn("check catalogs: FAIL (drift)", found.lines)

    def test_ruleset_reclasses_a_failure(self):
        self._rules("checks:\n  catalogs:\n    classes: [claim]\n")
        found = prove_diff(self.root, timeout=60)
        self.assertIn("check catalogs: FAIL (claim)", found.lines)
        self.assertEqual(found.fields["failed_classes"], ["claim"])
        self.assertTrue(
            any(line.startswith("ruleset: ") for line in found.lines),
            found.lines,
        )

    def test_when_patterns_replace_the_trigger(self):
        self._rules('checks:\n  selftests:\n    when: ["*.toml"]\n')
        found = prove_diff(self.root, timeout=60)
        self.assertFalse(
            any(line.startswith("check selftests:") for line in found.lines),
            found.lines,
        )
        write(self.root, "data.toml", "x = 1\n")
        found = prove_diff(self.root, timeout=60)
        self.assertTrue(
            any(line.startswith("check selftests:") for line in found.lines),
            found.lines,
        )

    def test_gd_load_stays_behind_the_gates_flag(self):
        # A ruleset can widen gd-load's path trigger, but --gates is
        # the operator's switch for a runtime gate: patterns alone
        # never switch it on.
        self._rules('checks:\n  gd-load:\n    when: ["*"]\n')
        write(self.root, "scripts/base.gd", "extends Node\n")
        found = prove_diff(self.root, timeout=60)
        self.assertFalse(
            any(line.startswith("check gd-load:") for line in found.lines),
            found.lines,
        )

    def test_no_matching_trigger_explains_the_ruleset_drove_it(self):
        text = "checks:\n" + "".join(
            f"  {name}:\n    enabled: false\n" for name in PROVE_CHECK_NAMES
        )
        self._rules(text)
        found = prove_diff(self.root, timeout=60)
        self.assertEqual(found.fields["checks"], 0)
        self.assertEqual(found.fields["ruleset"], PROVE_RULES_FILE)
        self.assertTrue(
            any("drove the selection" in line for line in found.lines),
            found.lines,
        )

    def test_ruleset_merges_over_the_defaults(self):
        self._rules("checks:\n  docs-size:\n    limit: 100\n")
        rules, problem = prove_ruleset(self.root)
        self.assertEqual(problem, "")
        self.assertIsNotNone(rules)
        self.assertEqual(set(rules), set(PROVE_CHECK_NAMES))
        self.assertEqual(rules["docs-size"]["limit"], 100)
        self.assertEqual(rules["catalogs"]["classes"], ("drift",))
        self.assertEqual(rules["load-graph"]["classes"], ("claim", "drift"))
        self.assertTrue(rules["selftests"]["enabled"])
        self.assertIsNone(rules["selftests"]["when"])

    def test_absent_ruleset_reads_as_none(self):
        rules, problem = prove_ruleset(self.root)
        self.assertIsNone(rules)
        self.assertEqual(problem, "")

    def test_tiers_parse_in_declaration_order_beside_the_limit(self):
        # Issue #279: docs-size's tiers live in the ruleset beside
        # its limit — the limit stays the default tier's budget,
        # and the tiers land as (name, limit, patterns) in the
        # order the tree declared them (first match wins, so the
        # order is part of the meaning).
        self._rules(
            "checks:\n"
            "  docs-size:\n"
            "    limit: 7000\n"
            "    tiers:\n"
            "      manual:\n"
            "        limit: 20000\n"
            '        when: ["docs/manual.md"]\n'
            "      guide:\n"
            "        limit: 12000\n"
            '        when: ["docs/*.md"]\n'
        )
        rules, problem = prove_ruleset(self.root)
        self.assertEqual(problem, "")
        self.assertIsNotNone(rules)
        self.assertEqual(rules["docs-size"]["limit"], 7000)
        self.assertEqual(
            rules["docs-size"]["tiers"],
            (
                ("manual", 20000, ("docs/manual.md",)),
                ("guide", 12000, ("docs/*.md",)),
            ),
        )
        # A check with no tiers keeps the empty default.
        self.assertEqual(rules["catalogs"]["tiers"], ())

    def test_tiered_docs_size_fails_the_umbrella(self):
        # The umbrella runs docs-size under the tree's tiers: the
        # changed README is judged under its door tier, and the
        # budget failure is the umbrella's failure too.
        self._rules(
            "checks:\n"
            "  docs-size:\n"
            "    tiers:\n"
            "      door:\n"
            "        limit: 10\n"
            '        when: ["README.md"]\n'
        )
        found = prove_diff(self.root, timeout=60)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertIn("check docs-size: FAIL", found.lines)
        self.assertTrue(
            any("(tier door, budget 10)" in line for line in found.lines),
            found.lines,
        )

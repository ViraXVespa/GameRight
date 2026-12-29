from provekit import *  # noqa: F401,F403
from provekit import ProveRulesetTestsBase  # noqa: E402,F401

class ProveRulesetTests(ProveRulesetTestsBase):
    def test_measured_not_blocking_stands_a_refusal_down(self):
        # A refusal is the instrument never judging: the
        # gate stands down size verdicts, not the
        # instrument, so an errored found stays a FAIL.
        found = Found(
            lines=["nothing was judged"],
            status="FAIL",
            fields={"error": "change-base-without-tiers"},
        )
        self.assertIs(measured_not_blocking(found, "docs-size", self.root), found)
        passing = Found(lines=["fine"], status="PASS", fields={})
        self.assertIs(measured_not_blocking(passing, "docs-size", self.root), passing)

    def test_gate_off_umbrella_carries_the_failure_apart(self):
        # Issue #1751 under the umbrella: docs-size fails
        # its door tier, its gate stands down by
        # configuration, and the run's verdict carries the
        # failure apart — measured, not blocking — while
        # the one standing failure (catalogs, its gate on)
        # still fails the run and keeps its class.
        self._rules(
            "checks:\n"
            "  docs-size:\n"
            "    gate: off\n"
            "    tiers:\n"
            "      door:\n"
            "        limit: 10\n"
            '        when: ["README.md"]\n'
        )
        found = prove_diff(self.root, timeout=60)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertIn(
            "check docs-size: FAIL (gate off by configuration"
            " — measured, not blocking)",
            found.lines,
        )
        self.assertEqual(found.fields["gate_off"], "docs-size")
        self.assertEqual(found.fields["failed"], 1)
        self.assertIn("check catalogs: FAIL (drift)", found.lines)
        self.assertTrue(
            any(
                line.startswith("gate off by configuration: docs-size")
                for line in found.lines
            ),
            found.lines,
        )

    def test_gate_off_umbrella_green_when_nothing_standing_fails(self):
        # The same tree with the one standing failure
        # disabled: the gate-off failure alone leaves the
        # run green, its measurement printed in full.
        self._rules(
            "checks:\n"
            "  catalogs:\n"
            "    enabled: false\n"
            "  docs-size:\n"
            "    gate: off\n"
            "    tiers:\n"
            "      door:\n"
            "        limit: 10\n"
            '        when: ["README.md"]\n'
        )
        found = prove_diff(self.root, timeout=60)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["failed"], 0)
        self.assertEqual(found.fields["gate_off"], "docs-size")
        self.assertTrue(
            any("(tier door, budget 10)" in line for line in found.lines),
            found.lines,
        )

    def test_umbrella_carries_declared_baseline_base(self):
        # The declared ref reaches the selected check: this
        # tree stands no file-cap baseline, so a baseline-base
        # judgement fails in the check's own words (the ref
        # resolves to nothing) — the umbrella carried the
        # flag, it did not drop it.
        self._rules(
            "checks:\n"
            "  file-cap:\n"
            '    baseline-base: "no-such-ref"\n'
        )
        found = prove_diff(self.root, timeout=60)
        self.assertIn("check file-cap: FAIL", found.lines)
        self.assertTrue(
            any("baseline base" in line for line in found.lines), found.lines
        )

    def test_malformed_rulesets_refuse_in_plain_words(self):
        cases = {
            "unknown check": (
                "checks:\n  scritp-cap:\n    enabled: false\n",
                "not a prove check",
            ),
            "unknown class": (
                "checks:\n  catalogs:\n    classes: [bogus]\n",
                "not one of the classes",
            ),
            "unknown setting": (
                "checks:\n  catalogs:\n    bogus: true\n",
                "not a prove-rules setting",
            ),
            "limit on a check without one": (
                "checks:\n  file-cap:\n    limit: 5\n",
                "docs-size is the only check with a limit",
            ),
            "limit not a number": (
                "checks:\n  docs-size:\n    limit: many\n",
                "whole number of bytes",
            ),
            "tiers on a check without them": (
                "checks:\n  file-cap:\n    tiers:\n      door:\n"
                "        limit: 4000\n        when: [\"*.md\"]\n",
                "docs-size is the only check with tiered budgets",
            ),
            "tiers not a mapping": (
                "checks:\n  docs-size:\n    tiers: [door]\n",
                "no tiers key at all",
            ),
            "tier not a mapping": (
                "checks:\n  docs-size:\n    tiers:\n      door: 4000\n",
                "not a mapping of settings",
            ),
            "tier unknown setting": (
                "checks:\n  docs-size:\n    tiers:\n      door:\n"
                "        limit: 4000\n        when: [\"*.md\"]\n"
                "        bogus: 1\n",
                "not a tier setting",
            ),
            "tier without a limit": (
                "checks:\n  docs-size:\n    tiers:\n      door:\n"
                "        when: [\"*.md\"]\n",
                "sets no limit",
            ),
            "tier limit not a number": (
                "checks:\n  docs-size:\n    tiers:\n      door:\n"
                "        limit: many\n        when: [\"*.md\"]\n",
                "whole number of bytes",
            ),
            "tier without patterns": (
                "checks:\n  docs-size:\n    tiers:\n      door:\n"
                "        limit: 4000\n",
                "claims no docs",
            ),
            "tier named default": (
                "checks:\n  docs-size:\n    tiers:\n      default:\n"
                "        limit: 4000\n        when: [\"*.md\"]\n",
                "that name is taken",
            ),
            "when not a list": (
                'checks:\n  selftests:\n    when: "*.py"\n',
                "list of path patterns",
            ),
            "enabled not a boolean": (
                "checks:\n  selftests:\n    enabled: maybe\n",
                "write true or false",
            ),
            "entry not a mapping": (
                "checks:\n  catalogs: yes\n",
                "not a mapping of settings",
            ),
            "checks not a mapping": (
                "checks: [a, b]\n",
                "not a mapping of check names",
            ),
            "unknown top-level key": (
                "bogus:\n  x: 1\nchecks:\n  catalogs:\n",
                "the only top-level key is 'checks'",
            ),
            "no checks mapping": (
                "other: 1\n",
                "the only top-level key is 'checks'",
            ),
            "unreadable line": (
                "this is not an entry at all\n",
                "not a prove-rules entry",
            ),
        }
        for name, (text, needle) in cases.items():
            with self.subTest(case=name):
                self._rules(text)
                rules, problem = prove_ruleset(self.root)
                self.assertIsNone(rules)
                self.assertIn(PROVE_RULES_FILE, problem)
                self.assertIn(needle, problem)

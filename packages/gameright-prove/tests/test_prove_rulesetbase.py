from provekit import *  # noqa: F401,F403
from provekit import ProveRulesetTestsBase  # noqa: E402,F401

class ProveRulesetTests(ProveRulesetTestsBase):
    def test_tiered_docs_size_within_budget_passes_the_umbrella(self):
        self._rules(
            "checks:\n"
            "  docs-size:\n"
            "    tiers:\n"
            "      door:\n"
            "        limit: 100000\n"
            '        when: ["README.md"]\n'
        )
        found = prove_diff(self.root, timeout=60)
        self.assertIn("check docs-size: PASS", found.lines)

    def test_baseline_base_declared_per_baseline_check(self):
        # Issue #828: the declaration surface — a per-check
        # baseline-base ref beside limit/tiers, on exactly the
        # checks that take the flag.
        self._rules(
            "checks:\n"
            "  file-cap:\n"
            '    baseline-base: "origin/main"\n'
            "  docs-size:\n"
            '    baseline-base: "origin/main"\n'
            "  script-cap:\n"
            '    baseline-base: "HEAD~1"\n'
        )
        rules, problem = prove_ruleset(self.root)
        self.assertEqual(problem, "")
        self.assertEqual(rules["file-cap"]["baseline_base"], "origin/main")
        self.assertEqual(rules["docs-size"]["baseline_base"], "origin/main")
        self.assertEqual(rules["script-cap"]["baseline_base"], "HEAD~1")
        self.assertIsNone(rules["contracts"]["baseline_base"])

    def test_baseline_base_refused_where_no_check_takes_it(self):
        for text, needle in (
            (
                "checks:\n  contracts:\n    baseline-base: \"origin/main\"\n",
                "only docs-size, file-cap and script-cap take --baseline-base",
            ),
            (
                "checks:\n  file-cap:\n    baseline-base: \"two refs\"\n",
                "write one git ref",
            ),
        ):
            with self.subTest(needle=needle):
                self._rules(text)
                rules, problem = prove_ruleset(self.root)
                self.assertIsNone(rules)
                self.assertIn(needle, problem)

    def test_change_base_declared_per_baseline_check(self):
        # Issue #873: the change judgement's declaration
        # surface — a per-check change-base ref on exactly
        # the checks that take the flag, read beside
        # baseline-base's.
        self._rules(
            "checks:\n"
            "  file-cap:\n"
            '    change-base: "origin/main"\n'
            "  docs-size:\n"
            '    change-base: "origin/main"\n'
            "  script-cap:\n"
            '    change-base: "HEAD~1"\n'
        )
        rules, problem = prove_ruleset(self.root)
        self.assertEqual(problem, "")
        self.assertEqual(rules["file-cap"]["change_base"], "origin/main")
        self.assertEqual(rules["docs-size"]["change_base"], "origin/main")
        self.assertEqual(rules["script-cap"]["change_base"], "HEAD~1")
        self.assertIsNone(rules["contracts"]["change_base"])

    def test_change_base_refused_where_no_check_takes_it(self):
        for text, needle in (
            (
                "checks:\n  contracts:\n    change-base: \"origin/main\"\n",
                "only docs-size, file-cap and script-cap take --change-base",
            ),
            (
                "checks:\n  file-cap:\n    change-base: \"two refs\"\n",
                "write one git ref",
            ),
        ):
            with self.subTest(needle=needle):
                self._rules(text)
                rules, problem = prove_ruleset(self.root)
                self.assertIsNone(rules)
                self.assertIn(needle, problem)

    def test_gate_declared_per_size_check(self):
        # Issue #1751: the gate state — a per-check `gate`
        # on exactly the size checks, standing at "on"
        # unless a size check declares it off.
        self._rules(
            "checks:\n"
            "  file-cap:\n"
            "    gate: off\n"
            "  docs-size:\n"
            "    gate: off\n"
        )
        rules, problem = prove_ruleset(self.root)
        self.assertEqual(problem, "")
        self.assertEqual(rules["file-cap"]["gate"], "off")
        self.assertEqual(rules["docs-size"]["gate"], "off")
        self.assertEqual(rules["script-cap"]["gate"], "on")
        self.assertEqual(rules["contracts"]["gate"], "on")

    def test_gate_refused_where_no_check_takes_it(self):
        for text, needle in (
            (
                "checks:\n  contracts:\n    gate: off\n",
                "only docs-size, file-cap and script-cap carry a gate",
            ),
            (
                "checks:\n  file-cap:\n    gate: maybe\n",
                "write on or off",
            ),
        ):
            with self.subTest(needle=needle):
                self._rules(text)
                rules, problem = prove_ruleset(self.root)
                self.assertIsNone(rules)
                self.assertIn(needle, problem)

    def test_gate_off_reads_the_declaration(self):
        self.assertFalse(gate_off(self.root, "file-cap"))
        self.assertIsNone(gate_off_by(self.root, "file-cap"))
        self._rules("checks:\n  file-cap:\n    gate: off\n")
        self.assertTrue(gate_off(self.root, "file-cap"))
        self.assertEqual(gate_off_by(self.root, "file-cap"), "ruleset")
        self.assertFalse(gate_off(self.root, "docs-size"))
        self.assertIsNone(gate_off_by(self.root, "docs-size"))

    def test_gate_off_reads_an_enabled_false_stand_down(self):
        # GR #2967: a size check the tree disables stands
        # down at every surface that consults the gate read,
        # not only in the umbrella's selection — the
        # selection is one.
        self._rules("checks:\n  file-cap:\n    enabled: false\n")
        self.assertTrue(gate_off(self.root, "file-cap"))
        self.assertEqual(gate_off_by(self.root, "file-cap"), "ruleset")
        self.assertFalse(gate_off(self.root, "docs-size"))
        self.assertIsNone(gate_off_by(self.root, "docs-size"))

    def test_measured_not_blocking_wraps_a_measured_failure(self):
        found = Found(
            lines=["OVER\tsrc/big.py\t200 over the cap"],
            status="FAIL",
            fields={"checked": 3},
        )
        wrapped = measured_not_blocking(found, "file-cap", self.root)
        self.assertEqual(wrapped.status, "PASS")
        self.assertEqual(wrapped.fields["gate"], "off")
        self.assertEqual(wrapped.fields["measured_status"], "FAIL")
        self.assertEqual(wrapped.fields["checked"], 3)
        self.assertEqual(wrapped.lines[0], found.lines[0])
        self.assertIn("measured, not blocking", wrapped.lines[-1])
        self.assertIn("off by configuration", wrapped.lines[-1])

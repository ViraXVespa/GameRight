from provekit import *  # noqa: F401,F403
from provekit import ProveRulesetTestsBase  # noqa: E402,F401

class ProveRulesetTests(ProveRulesetTestsBase):
    def test_unusable_ruleset_refuses_the_umbrella_run(self):
        self._rules("checks:\n  scritp-cap:\n    enabled: false\n")
        found = prove_diff(self.root, timeout=60)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "prove-rules-unusable")
        self.assertEqual(found.fields["checks"], 0)
        self.assertFalse(
            any(line.startswith("check ") for line in found.lines),
            found.lines,
        )
        self.assertTrue(
            any("no checks were run" in line for line in found.lines),
            found.lines,
        )

    def test_this_trees_own_ruleset_validates(self):
        # The dogfood ruleset (issue #277): this repo's own
        # design/prove_rules.yaml parses, validates, and declares
        # the default class mapping it runs under.
        root = Path(__file__).resolve().parents[3]
        self.assertTrue((root / PROVE_RULES_FILE).is_file())
        rules, problem = prove_ruleset(root)
        self.assertEqual(problem, "")
        self.assertIsNotNone(rules)
        self.assertEqual(set(rules), set(PROVE_CHECK_NAMES))
        self.assertEqual(rules["catalogs"]["classes"], ("drift",))
        self.assertEqual(rules["load-graph"]["classes"], ("claim", "drift"))
        self.assertEqual(rules["docs-size"]["limit"], 8000)
        # The dogfood tiers (issue #279): this repo budgets its
        # docs by kind, in first-match order.
        self.assertEqual(
            [name for name, _limit, _when in rules["docs-size"]["tiers"]],
            ["front", "index", "page", "code-map", "subpage"],
        )

    def test_starter_ruleset_declares_exactly_the_defaults(self):
        # Issue #274: the starter lays design/prove_rules.yaml
        # down with the default selection written out in full.
        # That text lives in gameright-core's starter; this
        # package owns the defaults it claims to declare. The
        # two are held to the same selection here: a default
        # that moves on either side fails this test until the
        # other side moves with it.
        from gameright.core.starter import _prove_rules_text

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, PROVE_RULES_FILE, _prove_rules_text())
            rules, problem = prove_ruleset(root)
        self.assertEqual(problem, "")
        self.assertIsNotNone(rules)
        self.assertEqual(set(rules), set(PROVE_CHECK_NAMES))
        for name in PROVE_CHECK_NAMES:
            entry = rules[name]
            default = DEFAULT_PROVE_RULES[name]
            self.assertTrue(entry["enabled"], name)
            self.assertIsNone(entry["when"], name)
            self.assertEqual(
                entry["classes"], tuple(default.get("classes", ())), name
            )
            self.assertEqual(entry["limit"], default.get("limit"), name)
            self.assertEqual(
                entry["tiers"], tuple(default.get("tiers", ())), name
            )

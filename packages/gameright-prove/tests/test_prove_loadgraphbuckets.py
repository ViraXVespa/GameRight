from provekit import *  # noqa: F401,F403
from provebasekit import LoadGraphBucketTestsBase  # noqa: E402,F401

class LoadGraphBucketTests(LoadGraphBucketTestsBase):
    def test_boot_containment_fails_on_an_outside_citation(self):
        write(self.root, "protocol/work-cycle.md", "Read design/ui.md too.\n")
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("outside its boot_max set: design/ui.md" in line for line in self._fails(found)))

    def test_boot_containment_ignores_negated_lines(self):
        # A line that forbids a read is not an instruction to read.
        write(self.root, "protocol/work-cycle.md", "Do not read design/ui.md for this.\n")
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_boot_containment_allows_gate_citations(self):
        # Gates stand outside any one boot read (the demo's allowed
        # set): citing the tunables gate's doc is not an escape.
        write(self.root, "protocol/work-cycle.md", "Numbers live in design/tunables.md.\n")
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_no_budgets_declared_means_no_budget_verdict(self):
        routes = BUCKET_ROUTES.replace(
            "boot_budgets:\n  files:\n    AGENTS.md: 100\n"
            "    protocol/work-cycle.md: 500\n    design/constraints.md: 500\n",
            "",
        )
        self._lay(routes)
        write(self.root, "AGENTS.md", "x" * 5000)
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["buckets"], 3)

    def test_budget_over_file_cap_fails(self):
        write(self.root, "AGENTS.md", "x" * 150)
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("boot file over its byte budget: AGENTS.md is 150 bytes, budget 100" in line for line in self._fails(found)))

    def test_budget_missing_for_a_boot_file_fails(self):
        routes = BUCKET_ROUTES.replace("    protocol/work-cycle.md: 500\n", "")
        self._lay(routes)
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("no byte budget declared for boot file protocol/work-cycle.md" in line for line in self._fails(found)))

    def test_budget_unbudgeted_exempts_a_boot_file(self):
        routes = BUCKET_ROUTES.replace("    protocol/work-cycle.md: 500\n", "").replace(
            "fetch_ban:", "  unbudgeted:\n    - protocol/work-cycle.md\nfetch_ban:"
        )
        self._lay(routes)
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_budget_set_over_cap_fails(self):
        routes = BUCKET_ROUTES.replace(
            "fetch_ban:",
            "  sets:\n    default_boot:\n      bytes: 60\n"
            "      files: [AGENTS.md, protocol/work-cycle.md]\nfetch_ban:",
        )
        self._lay(routes)
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("boot read set over its byte budget: default_boot" in line for line in self._fails(found)))

    def test_budget_set_within_cap_passes(self):
        routes = BUCKET_ROUTES.replace(
            "fetch_ban:",
            "  sets:\n    default_boot:\n      bytes: 10000\n"
            "      files: [AGENTS.md, protocol/work-cycle.md]\nfetch_ban:",
        )
        self._lay(routes)
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_fetch_ban_phrase_fails_case_insensitively(self):
        write(self.root, "design/combat.md", "Never REOPEN THE AGENTS FILE here.\n")
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("fetch_ban: design/combat.md contains the banned phrase" in line for line in self._fails(found)))

    def test_fetch_ban_missing_root_doc_fails(self):
        routes = BUCKET_ROUTES.replace("  design/combat.md:\n    - reopen the agents file\n", "  BOT.md:\n    - reopen the agents file\n")
        self._lay(routes)
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("fetch_ban: BOT.md is not in the tree" in line for line in self._fails(found)))

    def test_malformed_bucket_fails_plainly(self):
        self._lay(BUCKET_ROUTES.replace("conflicts_with:\n  combat:\n    - ui\n", "conflicts_with: combat\n"))
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("conflicts_with must be a mapping" in line for line in self._fails(found)))

    def test_malformed_budget_fails_plainly(self):
        self._lay(BUCKET_ROUTES.replace("    AGENTS.md: 100\n", "    AGENTS.md: plenty\n"))
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("boot_budgets" in line and "whole number of bytes" in line for line in self._fails(found)))

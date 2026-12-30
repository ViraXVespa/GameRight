from provekit import *  # noqa: F401,F403
from provebasekit import LoadGraphStatusTruthTestsBase  # noqa: E402,F401

class LoadGraphStatusTruthTests(LoadGraphStatusTruthTestsBase):
    def test_starter_placeholder_does_not_flag(self):
        write(self.root, "protocol/README.md", TRUTH_PROTOCOL_INDEX)
        write(self.root, "protocol/work-cycle.md", TRUTH_PROTOCOL_PLACEHOLDER)
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["untruthful"], 0)

    def test_protocol_status_line_open_over_ruling_fails(self):
        write(self.root, "protocol/README.md", TRUTH_PROTOCOL_INDEX)
        write(
            self.root,
            "protocol/work-cycle.md",
            TRUTH_PROTOCOL_PLACEHOLDER.replace(
                "- <YYYY-MM-DD> — <the decision this doc rests on, and who "
                "made it. Delete this section if the doc rests on no dated "
                "owner decision.>\n",
                TRUTH_RULING,
            ),
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["untruthful"], 1)
        line = self._truth_fails(found)[0]
        self.assertIn("protocol/work-cycle.md", line)
        self.assertIn("open", line)
        self.assertIn("2026-12-09", line)

    def test_protocol_index_row_alone_flags(self):
        # The Status line says settled; the index row still says
        # open. Either declaration standing over a ruling is the
        # contradiction — the row is a declaration too.
        write(self.root, "protocol/README.md", TRUTH_PROTOCOL_INDEX)
        write(
            self.root,
            "protocol/work-cycle.md",
            TRUTH_PROTOCOL_PLACEHOLDER.replace(
                "Status: open", "Status: settled"
            ).replace(
                "- <YYYY-MM-DD> — <the decision this doc rests on, and who "
                "made it. Delete this section if the doc rests on no dated "
                "owner decision.>\n",
                TRUTH_RULING,
            ),
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("index row" in line for line in self._truth_fails(found)))

    def test_design_index_row_open_over_ruling_fails(self):
        write(
            self.root,
            "design/combat.md",
            "# Combat\n\nStatus: current plan\n\nThe design.\n\n## Decided\n\n"
            "- 2026-12-08 — Melee is simultaneous, not turn-based. Ruled by the owner.\n",
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["untruthful"], 1)
        self.assertIn("design/combat.md", self._truth_fails(found)[0])

    def test_settled_doc_with_ruling_passes(self):
        write(
            self.root,
            "design/README.md",
            TRUTH_DESIGN_INDEX.replace("| open |", "| settled |"),
        )
        write(
            self.root,
            "design/combat.md",
            "# Combat\n\nStatus: current plan\n\n## Decided\n\n"
            "- 2026-12-08 — Melee is simultaneous. Ruled by the owner.\n",
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_in_build_doc_with_ruling_passes(self):
        # Decided, being built: rulings are its honest contents.
        write(
            self.root,
            "design/README.md",
            TRUTH_DESIGN_INDEX.replace("| open |", "| in build |"),
        )
        write(
            self.root,
            "design/combat.md",
            "# Combat\n\nStatus: current plan\n\n## Decided\n\n"
            "- 2026-12-08 — Melee is simultaneous. Ruled by the owner.\n",
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_open_doc_discussing_options_does_not_flag(self):
        # Options discussed, questions open, no Decided record at
        # all — and an undated, placeholder-free Decided entry is
        # not the template's filled-in shape either.
        write(
            self.root,
            "design/combat.md",
            "# Combat\n\nStatus: current plan\n\n## Open questions\n\n"
            "- Simultaneous or turn-based? The owner has not ruled.\n"
            "- We could also consider phased initiative.\n\n"
            "## Decided\n\n"
            "- Nothing yet — the owner is still weighing the options above.\n",
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_open_doc_with_empty_decided_section_does_not_flag(self):
        write(
            self.root,
            "design/combat.md",
            "# Combat\n\nStatus: current plan\n\nA stub naming the questions.\n\n## Decided\n",
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)

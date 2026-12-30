from provekit import *  # noqa: F401,F403
from provebasekit import LoadGraphStatusTruthTestsBase  # noqa: E402,F401

class LoadGraphStatusTruthTests(LoadGraphStatusTruthTestsBase):
    def test_dated_but_placeholder_entry_does_not_flag(self):
        # A real date beside a still-bracketed decision is the
        # template half-filled, not a ruling: the bracket is the
        # placeholder signal and the bar is deliberately high.
        write(
            self.root,
            "design/combat.md",
            "# Combat\n\nStatus: current plan\n\n## Decided\n\n"
            "- 2026-12-08 — <the melee ruling, to be written up>\n",
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_no_index_declares_nothing(self):
        # No indexes at all: no vocabulary, no judgement — the
        # same tree that fails above passes silently here.
        (self.root / "design/README.md").unlink()
        write(
            self.root,
            "design/routes.yaml",
            TRUTH_ROUTES.replace("indexes:\n  design: design/README.md\n", ""),
        )
        write(
            self.root,
            "design/combat.md",
            "# Combat\n\nStatus: open\n\n## Decided\n\n"
            "- 2026-12-08 — Melee is simultaneous. Ruled by the owner.\n",
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["untruthful"], 0)

    def test_vocabulary_without_not_started_word_judges_nothing(self):
        # The tree's declared vocabulary contains no not-started
        # word at all, so nothing is judged — the check never
        # invents a default vocabulary. (The row carries `in build`,
        # a declared word: under the vocabulary check (issue #178)
        # a row naming an undeclared word — `open` here, once the
        # key stops declaring it — is a failure of its own, so the
        # undeclared-`open` shape cannot stand as this test's tree.)
        write(
            self.root,
            "design/README.md",
            TRUTH_DESIGN_INDEX.replace(
                "`settled` (decided and in force), `in build` (decided, being\n"
                "built), `open` (questions still the owner's to answer).",
                "`settled` (decided and in force), `in build` (decided, being\n"
                "built).",
            ).replace("| open |", "| in build |"),
        )
        write(
            self.root,
            "design/combat.md",
            "# Combat\n\nStatus: current plan\n\n## Decided\n\n"
            "- 2026-12-08 — Melee is simultaneous. Ruled by the owner.\n",
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["untruthful"], 0)

    def test_tree_chosen_not_started_word_is_honoured(self):
        # The vocabulary is the tree's own: a tree whose key calls
        # its earliest state `not started` (the demo era's word)
        # is judged by that word, in its index row and Status line.
        write(
            self.root,
            "design/README.md",
            TRUTH_DESIGN_INDEX.replace(
                "`settled` (decided and in force), `in build` (decided, being\n"
                "built), `open` (questions still the owner's to answer).",
                "`settled` (decided and in force), `not started`\n"
                "(queued — a stub naming the questions).",
            ).replace("| open |", "| not started |"),
        )
        write(
            self.root,
            "design/combat.md",
            "# Combat\n\nStatus: current plan\n\n## Decided\n\n"
            "- 2026-12-08 — Melee is simultaneous. Ruled by the owner.\n",
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertIn("not started", self._truth_fails(found)[0])

    def test_design_status_line_is_kind_not_lifecycle(self):
        # A design doc's Status line carries its KIND (docs/doc.md:
        # the axes stay separate). `record` is a kind word, never a
        # lifecycle judgement — and a design doc is judged only by
        # its index row, which here says settled.
        write(
            self.root,
            "design/README.md",
            TRUTH_DESIGN_INDEX.replace("| open |", "| settled |"),
        )
        write(
            self.root,
            "design/combat.md",
            "# Combat\n\nStatus: record\n\n## Decided\n\n"
            "- 2026-12-08 — Melee is simultaneous. Ruled by the owner.\n",
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)

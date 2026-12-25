from provekit import *  # noqa: F401,F403
from provekit import DocsSizeTestsBase  # noqa: E402,F401

class DocsSizeTests(DocsSizeTestsBase):
    def test_over_limit_docs_are_listed(self):
        write(self.root, "design/big.md", "x" * 9_000)
        write(self.root, "design/small.md", "tiny\n")
        found = docs_size(self.root)
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["over"], 1)
        self.assertEqual(found.fields["files"], 2)
        self.assertTrue(any("OVER design/big.md" in line for line in found.lines))
        self.assertFalse(any("small.md" in line for line in found.lines))

    def test_changelog_docs_are_skipped(self):
        write(self.root, "design/changelog/2026.md", "x" * 9_000)
        found = docs_size(self.root)
        self.assertEqual(found.fields["files"], 0)

    def test_all_lists_small_docs_too(self):
        write(self.root, "design/small.md", "tiny\n")
        found = docs_size(self.root, list_all=True)
        self.assertTrue(any("design/small.md" in line for line in found.lines))

    def test_missing_root_degrades_to_info(self):
        self.assertEqual(docs_size(self.root / "gone").status, "INFO")

    def test_negative_limit_refused(self):
        # Round-14 audit F1: --limit -1 was accepted and echoed —
        # every doc is at or over a negative limit, so the sweep
        # reported the whole tree as over. It refuses plainly now,
        # in the shape of the other negative numeric options.
        write(self.root, "design/big.md", "x" * 9_000)
        found = docs_size(self.root, limit=-1)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "negative-limit")
        self.assertIn("--limit must be 0 or more", found.lines[0])
        # Control: the same tree sweeps normally at a sane limit.
        self.assertEqual(docs_size(self.root, limit=8000).fields["over"], 1)

    def test_no_tiers_output_is_the_longstanding_sweep(self):
        # Back-compat pin (issue #279): with no tiers declared
        # the check is the flat sweep exactly as it has always
        # read — same lines, same INFO, same fields.
        write(self.root, "design/big.md", "x" * 9_000)
        write(self.root, "design/small.md", "tiny\n")
        found = docs_size(self.root)
        self.assertEqual(found.status, "INFO")
        self.assertEqual(
            found.lines,
            [
                "docs-size: 2 docs, 1 at or over 8000 bytes",
                "OVER design/big.md bytes=9000",
            ],
        )
        self.assertEqual(found.fields, {"files": 2, "over": 1, "limit": 8000})

    def test_tiered_budget_fails_and_names_each_tier(self):
        # Issue #279: with tiers declared the sweep is a budget.
        # The manual is claimed by its own tier before the broad
        # guide tier can judge it; the design doc no tier claims
        # falls to the default tier (the flat limit).
        write(self.root, "docs/guide.md", "x" * 13_000)
        write(self.root, "docs/manual.md", "x" * 9_000)
        write(self.root, "design/notes.md", "x" * 9_000)
        write(self.root, "docs/small.md", "tiny\n")
        tiers = (
            ("manual", 20_000, ("docs/manual.md",)),
            ("guide", 12_000, ("docs/*.md",)),
        )
        found = docs_size(self.root, tiers=tiers)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["over"], 2)
        self.assertEqual(found.fields["files"], 4)
        self.assertEqual(
            found.fields["over_by_tier"], {"guide": 1, "default": 1}
        )
        self.assertIn(
            "OVER docs/guide.md bytes=13000 (tier guide, budget 12000)",
            found.lines,
        )
        self.assertIn(
            "OVER design/notes.md bytes=9000 (tier default, budget 8000)",
            found.lines,
        )
        # The manual stands within its own tier's budget, so the
        # budget does not list it (and never judges it at 12000).
        self.assertFalse(any("manual.md" in line for line in found.lines))

    def test_first_declared_tier_wins(self):
        # Declaration order is the semantics: the same doc is
        # over or within depending on which matching tier the
        # tree declared first.
        write(self.root, "docs/manual.md", "x" * 9_000)
        broad_first = (
            ("broad", 4_000, ("docs/*.md",)),
            ("specific", 20_000, ("docs/manual.md",)),
        )
        found = docs_size(self.root, tiers=broad_first)
        self.assertEqual(found.status, "FAIL")
        self.assertIn(
            "OVER docs/manual.md bytes=9000 (tier broad, budget 4000)",
            found.lines,
        )
        specific_first = (
            ("specific", 20_000, ("docs/manual.md",)),
            ("broad", 4_000, ("docs/*.md",)),
        )
        found = docs_size(self.root, tiers=specific_first)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["over"], 0)

    def test_tiered_all_within_budget_passes(self):
        write(self.root, "docs/guide.md", "x" * 9_000)
        tiers = (("guide", 12_000, ("docs/*.md",)),)
        found = docs_size(self.root, tiers=tiers)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.lines[-1], "no docs over budget")
        self.assertEqual(found.fields["tiers"], ["guide"])

    def test_tiered_list_all_annotates_every_row(self):
        write(self.root, "docs/guide.md", "x" * 9_000)
        write(self.root, "docs/small.md", "tiny\n")
        tiers = (("guide", 12_000, ("docs/*.md",)),)
        found = docs_size(self.root, tiers=tiers, list_all=True)
        self.assertIn(
            "docs/small.md bytes=5 (tier guide, budget 12000)", found.lines
        )
        self.assertIn(
            "docs/guide.md bytes=9000 (tier guide, budget 12000)", found.lines
        )

    def test_negative_tier_limit_refused(self):
        write(self.root, "docs/guide.md", "x" * 100)
        found = docs_size(
            self.root, tiers=(("guide", -1, ("docs/*.md",)),)
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "negative-tier-limit")
        self.assertEqual(found.fields["tier"], "guide")

    # -- the size baseline over the tier judgement (issue #283) --



    def test_saved_baseline_acquits_standing_over_budget_docs(self):
        write(self.root, "docs/guide.md", "x" * 13_000)
        self._save_docs_baseline()
        found = docs_size(self.root, tiers=self.TIERS)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["over"], 1)
        self.assertEqual(found.fields["baselined"], 1)
        self.assertEqual(found.fields["unbaselined"], 0)
        self.assertTrue(
            any("OVER docs/guide.md" in line for line in found.lines),
            found.lines,
        )

    def test_new_and_grown_docs_fail_against_the_baseline(self):
        write(self.root, "docs/guide.md", "x" * 13_000)
        self._save_docs_baseline()
        write(self.root, "docs/guide.md", "x" * 14_000)
        write(self.root, "docs/other.md", "x" * 13_000)
        found = docs_size(self.root, tiers=self.TIERS)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["unbaselined"], 2)
        self.assertTrue(
            any(line.startswith("GREW\t") for line in found.lines),
            found.lines,
        )
        self.assertTrue(
            any(line.startswith("NEW\t") for line in found.lines),
            found.lines,
        )

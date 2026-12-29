from __future__ import annotations
from diffsemanticskit import *  # noqa: F401,F403
from gameright.prove.diffsemantics import diff_claim, diff_drift, diff_stale
from diffsemanticskit import DiffRepoTests, git, write


class DiffClaimTests(DiffRepoTests):
    def _two_modules(self) -> None:
        write(self.root, "claim_alpha.py", "VALUE = 1\n")
        write(self.root, "claim_beta.py", "VALUE = 2\n")
        self.commit()

    def test_new_comment_naming_untouched_module_fails(self):
        self._two_modules()
        write(
            self.root,
            "claim_alpha.py",
            "# see claim_beta for the other half\nVALUE = 1\n",
        )
        found = diff_claim(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any(
                line.startswith("CLAIM") and "claim_beta" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_new_comment_naming_a_touched_module_passes(self):
        self._two_modules()
        write(
            self.root,
            "claim_alpha.py",
            "# see claim_beta for the other half\nVALUE = 1\n",
        )
        write(self.root, "claim_beta.py", "VALUE = 3\n")
        self.assertEqual(diff_claim(self.root).status, "PASS")

    def test_moved_comment_lines_during_a_split_pass(self):
        # Issue #2018's specimen: a split moves the road
        # half — comments and all — out of split_source.py
        # into a new file. The moved comments name an
        # untouched module, but they are not new lines: the
        # same diff removed them from the source file.
        write(self.root, "claim_target.py", "VALUE = 9\n")
        write(
            self.root,
            "split_source.py",
            "# The road half coordinates with claim_target "
            "for the crossing.\n"
            "# It keeps the ledger warm while it waits.\n"
            "def road_half():\n    return 1\n\n\n"
            "def keep_half():\n    return 2\n",
        )
        self.commit()
        write(
            self.root,
            "split_source.py",
            "def keep_half():\n    return 2\n",
        )
        write(
            self.root,
            "split_road.py",
            "# The road half coordinates with claim_target "
            "for the crossing.\n"
            "# It keeps the ledger warm while it waits.\n"
            "def road_half():\n    return 1\n",
        )
        found = diff_claim(self.root)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_a_copy_beyond_the_removed_count_still_fails(self):
        # The excuse is counted: the comment was removed
        # once, so one moved copy is excused — a second
        # identical addition is new prose and still claims.
        write(self.root, "claim_target.py", "VALUE = 9\n")
        write(
            self.root,
            "split_source.py",
            "# The road half coordinates with claim_target "
            "for the crossing.\n"
            "def road_half():\n    return 1\n",
        )
        self.commit()
        write(self.root, "split_source.py", "VALUE = 0\n")
        write(
            self.root,
            "split_road.py",
            "# The road half coordinates with claim_target "
            "for the crossing.\n"
            "def road_half():\n    return 1\n",
        )
        write(
            self.root,
            "split_lane.py",
            "# The road half coordinates with claim_target "
            "for the crossing.\n"
            "def lane_half():\n    return 3\n",
        )
        found = diff_claim(self.root)
        self.assertEqual(found.status, "FAIL")
        claims = [line for line in found.lines if line.startswith("CLAIM")]
        self.assertEqual(len(claims), 1, found.lines)

    def test_new_code_line_naming_a_module_passes(self):
        self._two_modules()
        write(
            self.root,
            "claim_alpha.py",
            "import claim_beta\n\nVALUE = claim_beta.VALUE\n",
        )
        self.assertEqual(diff_claim(self.root).status, "PASS")


class DiffStaleTests(DiffRepoTests):
    def _tool_and_doc(self) -> None:
        write(
            self.root,
            "stale_tool.py",
            '"""Does the thing."""\n\nVALUE = 1\n',
        )
        write(
            self.root,
            "guide.md",
            "stale_tool.py does the thing.\n"
            "It keeps zeta_token handling for the road.\n",
        )
        self.commit()

    def test_untouched_dependent_repeating_new_token_fails(self):
        self._tool_and_doc()
        write(
            self.root,
            "stale_tool.py",
            '"""Does the thing with zeta_token handling."""\n\nVALUE = 1\n',
        )
        found = diff_stale(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any(
                line.startswith("STALE") and "guide.md" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_dependent_without_the_token_passes(self):
        self._tool_and_doc()
        write(
            self.root,
            "guide.md",
            "stale_tool.py does the thing.\nIt keeps the road swept.\n",
        )
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "doc")
        write(
            self.root,
            "stale_tool.py",
            '"""Does the thing with zeta_token handling."""\n\nVALUE = 1\n',
        )
        self.assertEqual(diff_stale(self.root).status, "PASS")

    def test_touched_dependent_is_not_reported(self):
        self._tool_and_doc()
        write(
            self.root,
            "stale_tool.py",
            '"""Does the thing with zeta_token handling."""\n\nVALUE = 1\n',
        )
        write(
            self.root,
            "guide.md",
            "stale_tool.py does the thing.\n"
            "It keeps zeta_token handling for the road, updated.\n",
        )
        self.assertEqual(diff_stale(self.root).status, "PASS")

    def test_a_baseline_record_quoting_the_token_is_not_a_dependent(self):
        # Issue #1873's specimen, in GR #1802's shape: the
        # owner's docstring gains a token; a standing
        # baseline resolve record quotes that token in its
        # raise reason — the ratchet's own record, not
        # prose standing for a reader. The leg runs clean.
        write(
            self.root,
            "domainwrite.py",
            '"""Writes the domain rows."""\n\nVALUE = 1\n',
        )
        write(
            self.root,
            "state/baseline-records/docs-baseline/"
            "domainwrite.py--aaaa.json",
            '{\n  "baseline": "design/docs-baseline.json",\n'
            '  "kind": "resolve",\n'
            '  "entry": {"path": "domainwrite.py", "raises": '
            '[{"reason": "the row_stamp stamp column"}]}\n}\n',
        )
        self.commit()
        write(
            self.root,
            "domainwrite.py",
            '"""Writes the domain rows, row_stamp stamped."""\n'
            "\nVALUE = 1\n",
        )
        found = diff_stale(self.root)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_a_prose_dependent_repeating_the_token_still_fails(self):
        # The boundary exempts the machinery record, not
        # prose: a guide repeating the token the owner's
        # docstring gained still fires (issue #1873's
        # second acceptance leg).
        write(
            self.root,
            "domainwrite.py",
            '"""Writes the domain rows."""\n\nVALUE = 1\n',
        )
        write(
            self.root,
            "state/baseline-records/docs-baseline/"
            "domainwrite.py--aaaa.json",
            '{\n  "baseline": "design/docs-baseline.json",\n'
            '  "kind": "resolve",\n'
            '  "entry": {"path": "domainwrite.py", "raises": '
            '[{"reason": "the row_stamp stamp column"}]}\n}\n',
        )
        write(
            self.root,
            "guide.md",
            "domainwrite.py writes the rows.\n"
            "Its row_stamp stamp is carried on every row.\n",
        )
        self.commit()
        write(
            self.root,
            "domainwrite.py",
            '"""Writes the domain rows, row_stamp stamped."""\n'
            "\nVALUE = 1\n",
        )
        found = diff_stale(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any(
                line.startswith("STALE") and "guide.md" in line
                for line in found.lines
            ),
            found.lines,
        )
        self.assertFalse(
            any("baseline-records" in line for line in found.lines),
            found.lines,
        )

    def test_a_growth_record_quoting_the_token_is_not_a_dependent(self):
        # Issue #2098's specimen, in DD #2925's shape: the
        # owner's docstring gains a token; the tree's
        # baselines record stands in the ledger form — a
        # growth record under design/baseline-growth.d/
        # quoting the token in its raise reason, and the
        # rendered ledger at design/baseline-growth.json
        # quoting it too. The record is the machinery's
        # own, in the homes the baselines judge itself
        # reads; the leg runs clean.
        write(
            self.root,
            "stale_tool.py",
            '"""Does the thing."""\n\nVALUE = 1\n',
        )
        write(
            self.root,
            "design/baseline-growth.d/stale_tool.py--aaaa.json",
            '{\n  "baseline": "design/file-cap-baseline.json",\n'
            '  "path": "stale_tool.py",\n'
            '  "raises": [{"reason": "the zeta_token handling '
            'in stale_tool, its registry names"}]\n}\n',
        )
        write(
            self.root,
            "design/baseline-growth.json",
            '[{"path": "stale_tool.py", "raises": '
            '[{"reason": "the zeta_token handling in stale_tool"}]}]\n',
        )
        self.commit()
        write(
            self.root,
            "stale_tool.py",
            '"""Does the thing with zeta_token handling."""\n\nVALUE = 1\n',
        )
        found = diff_stale(self.root)
        self.assertEqual(found.status, "PASS", found.lines)

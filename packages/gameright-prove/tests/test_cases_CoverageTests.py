from caseskit import *  # noqa: F401,F403
import unittest
from gameright.prove.prove import cases_listing, prove_cases, prove_coverage
from caseskit import make_tree, write


class CoverageTests(unittest.TestCase):
    def test_cm_codemap_vocabulary_is_read(self):
        # Issue #1473: a tree carrying its map in the CM-
        # grammar (design/codemap.md, no design/code-map.md)
        # reads its coverage vocabulary from the CM table's
        # row IDs — the areas a case can stand for.
        cm_map = """# Codemap

| ID | Area | Design doc | Code | Status |
|---|---|---|---|---|
| CM-systems | systems | design/systems/ | — | planned |
| CM-systems-progression | systems | design/systems/progression.md | game/services/progression.gd | active |
"""
        text = """cases:
  progression-covered:
    covers: [cm-systems-progression]
    when: ["*"]
    run: catalogs
    judge: exit
"""
        root = make_tree(case_text=text, code_map=None)
        write(root, "design/codemap.md", cm_map)
        found = prove_coverage(root)
        body = "\n".join(found.lines)
        self.assertIn("cm-systems-progression: 1 live", body)
        self.assertIn("cm-systems: 0 live", body)
        self.assertEqual(found.fields["areas"], 2)

    def test_covers_unknown_area_refused(self):
        text = """cases:
  x:
    covers: [dungeon]
    when: ["*"]
    run: catalogs
    judge: exit
"""
        found = prove_coverage(make_tree(case_text=text))
        self.assertEqual(found.status, "FAIL")
        body = "\n".join(found.lines)
        self.assertIn("dungeon", body)
        self.assertIn("does not declare", body)

    def test_full_declaration_covers_every_area(self):
        found = prove_coverage(make_tree())
        body = "\n".join(found.lines)
        self.assertIn("ui: 1 live", body)  # stale-refs covers ui
        self.assertIn("combat: 2 live", body)  # guard + stale-refs
        self.assertEqual(found.fields["uncovered"], 0)

    def test_uncovered_area_named_when_missing(self):
        text = """cases:
  only-combat:
    covers: [combat]
    when: ["src/combat/*"]
    run: catalogs
    judge: exit
"""
        found = prove_coverage(make_tree(case_text=text))
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["uncovered"], 2)
        body = "\n".join(found.lines)
        self.assertIn("boot: 0 live", body)
        self.assertIn("UNCOVERED", body)
        self.assertIn("uncovered areas: boot, ui", body)

    def test_skipped_case_counts_as_skipped_not_covered(self):
        text = """cases:
  boot-later:
    covers: [boot]
    when: ["*"]
    run: catalogs
    judge: exit
    skip: "the boot fixture is not built yet"
"""
        found = prove_coverage(make_tree(case_text=text))
        self.assertEqual(found.fields["skipped"], 1)
        self.assertEqual(found.fields["live"], 0)
        body = "\n".join(found.lines)
        self.assertIn("boot: 0 live, 1 skipped", body)
        self.assertIn("the boot fixture is not built yet", body)
        # boot's only case is skipped, so boot counts uncovered —
        # as do combat and ui, which no case names at all.
        self.assertEqual(found.fields["uncovered"], 3)
        self.assertIn("uncovered areas: combat, boot, ui", body)

    def test_unrouted_case_named(self):
        text = """cases:
  ghost:
    covers: [combat]
    when: ["src/nowhere/*"]
    run: catalogs
    judge: exit
"""
        found = prove_coverage(make_tree(case_text=text))
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["unrouted"], 1)
        self.assertIn("ghost", "\n".join(found.lines))

    def test_case_with_no_route_is_unrouted(self):
        text = """cases:
  routeless:
    covers: [combat]
    run: catalogs
    judge: result
"""
        found = prove_coverage(make_tree(case_text=text))
        self.assertEqual(found.fields["unrouted"], 1)

    def test_status_trigger_case_is_routed(self):
        text = """cases:
  stale-refs:
    covers: [combat]
    when_status: [D]
    run: catalogs
    judge: exit
"""
        found = prove_coverage(make_tree(case_text=text))
        self.assertEqual(found.fields["unrouted"], 0)

    def test_no_declaration_is_info_unverified(self):
        found = prove_coverage(make_tree(case_text=None))
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["unverified"], "no-declaration")
        self.assertIn("unverified", "\n".join(found.lines))

    def test_no_code_map_is_info_unverified(self):
        found = prove_coverage(make_tree(code_map=None))
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["unverified"], "no-code-map")

    def test_unproved_counts_every_live_case_without_a_ledger(self):
        # S2: the unproved zero is counted from the verdict
        # ledger; a tree that never recorded a run has every
        # live case unproved (never run), named with its
        # reason. S3: the shot-state zero is counted too —
        # this fixture declares no shot cases and no shot
        # states, so the count stands at zero declared, said
        # on the face, not rendered as not-counted.
        found = prove_coverage(make_tree())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["uncovered"], 0)
        self.assertEqual(found.fields["unrouted"], 0)
        self.assertEqual(found.fields["unproved"], 3)
        self.assertEqual(found.fields["shot_states"], 0)
        self.assertEqual(found.fields["shot_unreached"], 0)
        body = "\n".join(found.lines)
        self.assertIn("unproved cases: 3", body)
        self.assertIn("guard-action-lands (never run)", body)
        self.assertIn("shot states: none declared", body)
        self.assertNotIn("not counted", body)
        self.assertNotIn("not-counted", body)

    def test_disabled_case_is_not_live(self):
        text = """cases:
  off:
    covers: [combat]
    when: ["*"]
    run: catalogs
    judge: exit
    enabled: false
"""
        found = prove_coverage(make_tree(case_text=text))
        self.assertEqual(found.fields["live"], 0)
        self.assertEqual(found.fields["disabled"], 1)
        self.assertIn("combat: 0 live, 0 skipped, 1 disabled", "\n".join(found.lines))

    def test_all_exit_judges_named_as_no_evidence_grade(self):
        text = """cases:
  a:
    covers: [combat]
    when: ["*"]
    run: catalogs
    judge: exit
  b:
    covers: [boot]
    when: ["*"]
    run: catalogs
    judge: exit
  c:
    covers: [ui]
    when: ["*"]
    run: catalogs
    judge: exit
"""
        found = prove_coverage(make_tree(case_text=text))
        self.assertIn(
            "no evidence-grade judging", "\n".join(found.lines)
        )
        # The three cases never ran, so the read fails on the
        # unproved zero — the evidence-grade line is a report,
        # not the verdict.
        self.assertEqual(found.fields["unproved"], 3)
        self.assertEqual(found.status, "FAIL")

    def test_malformed_declaration_refuses_coverage(self):
        found = prove_coverage(make_tree(case_text="cases:\n  x: soon\n"))
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "prove-cases-unusable")

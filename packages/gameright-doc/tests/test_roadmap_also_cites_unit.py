import unittest
from gameright.doc import roadmap as roadmap_mod
from gameright.doc.roadmap import (
    badge_text,
    build_roadmap,
    milestone_state,
    parse_roadmap,
    readme_block,
    roadmap_doc,
    roadmap_problems,
    Item,
    _Refused,
)


class AlsoCitesUnitTests(unittest.TestCase):
    def parse_one(self, **fields):
        fields.setdefault("title", "A")
        lines = ["milestones:\n  M1: X\n\nitems:\n  - id: a\n"
                 "    milestone: M1\n"]
        for key, value in fields.items():
            lines.append(f"    {key}: {value}\n")
        return parse_roadmap("".join(lines)).item_by_id("a")

    def test_also_cites_collect_from_want(self):
        it = self.parse_one(
            issue="772",
            want="Issue #772; also cites #728. Template-only.",
        )
        self.assertEqual(it.issues, [772])
        self.assertEqual(it.also_cites, [728])
        self.assertEqual(it.cited_issues, [772, 728])

    def test_also_cites_multi_number_separators_and_case(self):
        it = self.parse_one(
            issue="1",
            want="Also cites #729 and #730; also cites #731, #732 & #733.",
        )
        self.assertEqual(it.also_cites, [729, 730, 731, 732, 733])
        self.assertEqual(
            it.cited_issues, [1, 729, 730, 731, 732, 733]
        )

    def test_also_cites_in_title_collect_too(self):
        it = self.parse_one(issue="9", title="A — also cites #10")
        self.assertEqual(it.also_cites, [10])

    def test_also_cites_dedup_against_field_and_repeats(self):
        it = self.parse_one(
            issue="728",
            want="also cites #728 and #729; also cites #729.",
        )
        self.assertEqual(it.also_cites, [728, 729])
        self.assertEqual(it.cited_issues, [728, 729])

    def test_mentions_are_not_citations(self):
        it = self.parse_one(
            issue="772",
            want=(
                "Carries #731 (employs), the #727 repair and the "
                "widened related, under #728's own design thread; "
                "the extension slices (#838-#841) ride along, and "
                "#728 stands open past this item."
            ),
        )
        self.assertEqual(it.also_cites, [])
        self.assertEqual(roadmap_mod.prose_citation_problems(it), [])

    def test_garbled_clauses_are_named(self):
        for want in (
            "also cites #729 and #abc — the design thread.",
            "also cites 728.",
            "also cites the design thread.",
            "also cites #",
        ):
            it = self.parse_one(issue="772", want=want)
            problems = roadmap_mod.prose_citation_problems(it)
            self.assertEqual(len(problems), 1, (want, problems))
            self.assertIn("item a", problems[0])
            self.assertIn("`want:`", problems[0])
            self.assertIn(
                "names issue(s) in a shape this tool cannot read",
                problems[0],
            )
            self.assertIn("also cites", problems[0])

    def test_prose_only_citation_counts_as_citing(self):
        rm = parse_roadmap(
            "milestones:\n  M1: X\n\nitems:\n  - id: a\n"
            "    title: A\n    milestone: M1\n"
            "    want: Carried by the thread — also cites #42.\n"
        )
        self.assertEqual(rm.item_by_id("a").cited_issues, [42])
        self.assertEqual(roadmap_mod.citation_problems(rm), [])

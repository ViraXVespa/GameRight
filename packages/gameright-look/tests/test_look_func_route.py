from lookkit import *  # noqa: F401,F403
from gameright.core.found import parse_routes
from gameright.look.look import (
    changed_list,
    decl_span,
    func_lookup,
    route_card,
    stat_paths,
    xref_search,
)
from lookkit import GD_FILE, PY_FILE, TreeCase


class FuncTests(TreeCase):
    def test_gd_span_excludes_the_next_funcs_doc_comment(self):
        lines = GD_FILE.splitlines()
        self.assertEqual(decl_span(lines, "strike", python=False), (4, 8))

    def test_python_span_survives_a_dedented_docstring(self):
        lines = PY_FILE.splitlines()
        self.assertEqual(decl_span(lines, "helper", python=True), (0, 6))

    def test_lookup_by_name_searches_the_tree(self):
        found = func_lookup(self.root, "strike")
        self.assertEqual(found.status, "PASS")
        joined = "\n".join(found.lines)
        self.assertIn("var dmg := 3", joined)
        self.assertNotIn("func other", joined)

    def test_lookup_in_a_named_file_and_missing_name(self):
        found = func_lookup(self.root, "helper", path="tools/util.py")
        self.assertEqual(found.status, "PASS")
        self.assertIn("return x + y", "\n".join(found.lines))
        missing = func_lookup(self.root, "nope")
        self.assertEqual(missing.status, "FAIL")
        self.assertIn('No declaration named "nope"', "\n".join(missing.lines))
        no_file = func_lookup(self.root, "strike", path="scripts/gone.gd")
        self.assertEqual(no_file.status, "FAIL")


class RouteTests(TreeCase):
    def test_parse_routes_reads_the_doors_subset(self):
        data = parse_routes((self.root / "design" / "routes.yaml").read_text())
        self.assertEqual(data["doors"]["combat"]["jobs"]["melee"], "design/combat-melee.md")
        self.assertEqual(data["smokes"]["combat"], "2,4")

    def test_door_list_and_cards(self):
        listing = route_card(self.root)
        self.assertIn("door\tcombat", "\n".join(listing.lines))
        card = route_card(self.root, door="combat")
        joined = "\n".join(card.lines)
        self.assertEqual(card.status, "PASS")
        self.assertIn("job\tcombat.melee\tdesign/combat-melee.md", joined)
        self.assertIn("smokes\t2,4", joined)
        self.assertIn("gates\t1 gate docs", joined)
        gated = route_card(self.root, door="combat", gates=True)
        self.assertIn("tunables=numbers_change", "\n".join(gated.lines))

    def test_job_card_and_digest(self):
        card = route_card(self.root, job="ui.pause")
        joined = "\n".join(card.lines)
        self.assertIn("job\tui.pause\tdesign/ui-pause.md", joined)
        self.assertIn("ui.hud", joined)  # siblings named on the card
        digest = route_card(self.root, job="combat.melee", digest=True)
        self.assertIn("## Rolls", "\n".join(digest.lines))

    def _routes_with_jobs(self, jobs_block: str) -> None:
        (self.root / "design" / "routes.yaml").write_text(
            "doors:\n"
            "  ui:\n"
            "    file: design/ui.md\n"
            + jobs_block,
            encoding="utf-8",
        )

    def test_list_jobs_refuse_plainly_on_door_and_job_cards(self):
        # A list-shaped jobs used to iterate per character in the
        # known-jobs list (ui.[, ui.p, ...) and vanish on the door
        # card; both cards now refuse the shape in plain words.
        self._routes_with_jobs("    jobs: [pause, settings]\n")
        for kwargs in ({"door": "ui"}, {"job": "ui.pause"}):
            found = route_card(self.root, **kwargs)
            self.assertEqual(found.status, "FAIL", found.lines)
            self.assertIn('"jobs" must be a mapping', "\n".join(found.lines))

    def test_block_list_jobs_refuse_plainly(self):
        self._routes_with_jobs("    jobs:\n      - pause\n")
        found = route_card(self.root, door="ui")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertIn('"jobs" must be a mapping', "\n".join(found.lines))

    def test_unknown_door_and_job_refuse_with_fail(self):
        for kwargs in ({"door": "nope"}, {"job": "ui.nope"}):
            found = route_card(self.root, **kwargs)
            self.assertEqual(found.status, "FAIL")
            self.assertEqual(found.fields["found"], 0)
            joined = "\n".join(found.lines)
            self.assertIn("never guess", joined)
            self.assertNotIn("Known jobs:", joined)

    def test_unreadable_routes_fail_not_info(self):
        # Round-13 audit F1 (look half): a routes.yaml that does not
        # parse is a broken file to fix, not an absent one — FAIL,
        # where an absent file (above) stays INFO.
        (self.root / "design" / "routes.yaml").write_text(
            "doors: [a, b\n", encoding="utf-8")
        found = route_card(self.root)
        self.assertEqual(found.status, "FAIL", found.lines)

    def test_routes_directory_fails_not_info(self):
        routes = self.root / "design" / "routes.yaml"
        routes.unlink()
        routes.mkdir()
        found = route_card(self.root)
        self.assertEqual(found.status, "FAIL", found.lines)

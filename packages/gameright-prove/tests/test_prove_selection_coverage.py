from proveselectionkit import *  # noqa: F401,F403

class CoverageReadTests(unittest.TestCase):
    MAP = """# Code map

| System | Live files |
| --- | --- |
| combat — the fighting | `src/combat/` |
| boot — the startup | `src/boot/main.gd`, `helper.gd` |
| loose — the unanchored | `notes.txt`, `src/loose/` |
| mixed — both forms | `pkg/mod.py` + `pkg/other.py` |
"""

    def _root(self, text: str | None) -> Path:
        root = Path(tempfile.mkdtemp())
        if text is not None:
            write(root, "design/code-map.md", text)
        return root

    def test_absent_map_reads_none_and_not_present(self):
        coverage, present = code_map_coverage(self._root(None))
        self.assertIsNone(coverage)
        self.assertFalse(present)

    def test_map_without_a_table_reads_none_but_present(self):
        coverage, present = code_map_coverage(self._root("# Just prose\n"))
        self.assertIsNone(coverage)
        self.assertTrue(present)

    def test_folder_file_and_inherited_ticks_claim_their_paths(self):
        coverage, present = code_map_coverage(self._root(self.MAP))
        assert coverage is not None and present
        self.assertEqual(list(coverage), ["combat", "boot", "loose", "mixed"])
        # combat: a folder tick claims everything under it, no files.
        files, folders = coverage["combat"]
        self.assertEqual(files, frozenset())
        self.assertEqual(folders, ("src/combat/",))
        # boot: the full tick, and the bare tick inheriting its folder.
        files, folders = coverage["boot"]
        self.assertEqual(
            files, frozenset({"src/boot/main.gd", "src/boot/helper.gd"})
        )
        self.assertEqual(folders, ())
        # mixed: two full ticks in one cell, joined with prose.
        files, _folders = coverage["mixed"]
        self.assertEqual(files, frozenset({"pkg/mod.py", "pkg/other.py"}))

    def test_a_tick_with_no_checkable_suffix_claims_no_file(self):
        coverage, _present = code_map_coverage(self._root(self.MAP))
        assert coverage is not None
        files, folders = coverage["loose"]
        # notes.txt carries no suffix the map's coverage
        # claims files by; the folder tick still stands.
        self.assertEqual(files, frozenset())
        self.assertEqual(folders, ("src/loose/",))

    def test_reached_areas_by_listed_path_and_by_folder(self):
        coverage, _present = code_map_coverage(self._root(self.MAP))
        assert coverage is not None
        self.assertEqual(
            reached_areas(coverage, ["src/boot/helper.gd"]), ["boot"]
        )
        self.assertEqual(
            reached_areas(coverage, ["src/combat/deep/x.gd"]), ["combat"]
        )
        self.assertEqual(reached_areas(coverage, ["elsewhere/y.py"]), [])
        # A path that exists nowhere still names its area:
        # coverage is by path, so a deletion reaches its
        # area exactly as an edit does.
        self.assertEqual(
            reached_areas(coverage, ["src/loose/gone.py"]), ["loose"]
        )


REACH_DECL = """cases:
  guard:
    covers: [combat]
    when: ["elsewhere/*"]
    run: catalogs
    judge: exit
  boot:
    covers: [boot]
    when: ["src/boot/*"]
    run: catalogs
    judge: exit
  later:
    covers: [boot]
    when: ["elsewhere/*"]
    run: catalogs
    judge: exit
    skip: "the boot fixture is not built yet"
"""


class ReachedSelectionTests(unittest.TestCase):
    def test_a_case_covering_a_touched_area_is_reached(self):
        root = make_tree(REACH_DECL)
        cases = list(parse(root).values())
        coverage, _present = code_map_coverage(root)
        assert coverage is not None
        reached, areas = reached_cases(cases, coverage, ["src/combat/guard.gd"])
        self.assertEqual([case.id for case in reached], ["guard"])
        self.assertEqual(areas, ["combat"])

    def test_plan_selects_the_reached_beside_the_routed(self):
        root = make_tree(REACH_DECL)
        cases = list(parse(root).values())
        coverage, _present = code_map_coverage(root)
        assert coverage is not None
        reached, _areas = reached_cases(cases, coverage, ["src/combat/guard.gd"])
        to_run, to_record = plan_cases(
            cases, ["src/combat/guard.gd"], set(),
            reached={case.id for case in reached},
        )
        # guard's own route (elsewhere/*) does not fire;
        # the map reaches it. Nothing else is selected.
        self.assertEqual([case.id for case in to_run], ["guard"])
        self.assertEqual(to_record, [])

    def test_a_reached_skipped_case_is_recorded_not_run(self):
        root = make_tree(REACH_DECL)
        cases = list(parse(root).values())
        coverage, _present = code_map_coverage(root)
        assert coverage is not None
        reached, _areas = reached_cases(cases, coverage, ["src/boot/main.gd"])
        to_run, to_record = plan_cases(
            cases, ["src/boot/main.gd"], set(),
            reached={case.id for case in reached},
        )
        self.assertEqual([case.id for case in to_run], ["boot"])
        self.assertEqual([case.id for case in to_record], ["later"])

    def test_the_always_class_fires_on_an_empty_change_set(self):
        root = make_tree(
            "cases:\n  standing:\n    covers: [combat]\n"
            '    when: ["*"]\n    run: catalogs\n    judge: exit\n'
        )
        cases = list(parse(root).values())
        to_run, to_record = plan_cases(cases, [], set())
        self.assertEqual([case.id for case in to_run], ["standing"])
        self.assertEqual(to_record, [])


class RulesetAlwaysTests(unittest.TestCase):
    def _rules(self, root: Path, text: str) -> None:
        write(root, "design/prove_rules.yaml", text)

    def test_always_parses_and_defaults_false(self):
        root = Path(tempfile.mkdtemp())
        self._rules(root, "checks:\n  file-cap:\n    always: true\n")
        rules, problem = prove_ruleset(root)
        self.assertEqual(problem, "")
        assert rules is not None
        self.assertTrue(rules["file-cap"]["always"])
        self.assertFalse(rules["catalogs"]["always"])

    def test_always_refuses_a_non_boolean_in_words(self):
        root = Path(tempfile.mkdtemp())
        self._rules(root, "checks:\n  file-cap:\n    always: sometimes\n")
        rules, problem = prove_ruleset(root)
        self.assertIsNone(rules)
        self.assertIn("sets always to 'sometimes'", problem)
        self.assertIn("write true or false", problem)

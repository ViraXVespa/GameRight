import tempfile
import unittest
from pathlib import Path
from gameright.core.found import (
    _routes_problem,
    _subset_holds_entries,
    check_fragments_beside,
    compose_check_fragments,
    compose_door_fragments,
    parse_routes,
    read_routes,
)
from gameright.prove.botstatus import read_job_table
from gameright.prove.prove import _prove_rules_problem, prove_ruleset
from test_parser_equivalence_ScanWordingPinsTests import REPO_ROOT


class ConsumerAgreementTests(unittest.TestCase):
    """The consumers read the fields they claim from one parse."""

    def test_ruleset_fields_agree_with_the_parse(self):
        text = (
            "checks:\n"
            "  catalogs:\n"
            "    classes: [drift, stale]\n"
            "  docs-size:\n"
            "    limit: 12000\n"
            "  selftests:\n"
            "    enabled: false\n"
        )
        parsed = parse_routes(text)
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "design").mkdir()
            (root / "design" / "prove_rules.yaml").write_text(text, encoding="utf-8")
            ruleset, problem = prove_ruleset(root)
        self.assertEqual("", problem)
        self.assertIsNotNone(ruleset)
        assert ruleset is not None
        # the fields prove claims to read, as the parse read them
        self.assertEqual(
            tuple(parsed["checks"]["catalogs"]["classes"]),
            ruleset["catalogs"]["classes"],
        )
        self.assertEqual(
            int(parsed["checks"]["docs-size"]["limit"]),
            ruleset["docs-size"]["limit"],
        )
        self.assertFalse(ruleset["selftests"]["enabled"])

    def test_job_table_fields_agree_with_the_parse(self):
        block = (
            "jobs:\n"
            "  size-sweep:\n"
            "    goal: Every file stands under the floor.\n"
            "    tools: [prove file-cap, prove script-cap]\n"
        )
        parsed = parse_routes(block)
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "protocol").mkdir()
            (root / "protocol" / "maintenance.md").write_text(
                "# Constitution\n\n```yaml\n" + block + "```\n", encoding="utf-8"
            )
            jobs, problem = read_job_table(root)
        self.assertEqual("", problem)
        self.assertEqual(1, len(jobs))
        job_id, goal, tools = jobs[0]
        self.assertEqual("size-sweep", job_id)
        self.assertEqual(parsed["jobs"]["size-sweep"]["goal"], goal)
        self.assertEqual(tuple(parsed["jobs"]["size-sweep"]["tools"]), tools)


class RealFixtureAgreementTests(unittest.TestCase):
    """This tree's own subset files, through every reader of them."""

    @unittest.skipUnless(
        (REPO_ROOT / "design" / "routes.yaml").is_file(),
        "the source tree itself is absent (wheel install)",
    )
    def test_this_trees_routes_reads_the_same_everywhere(self):
        text = (REPO_ROOT / "design" / "routes.yaml").read_text(encoding="utf-8-sig")
        self.assertEqual("", _routes_problem(text))
        data, problem = read_routes(REPO_ROOT / "design" / "routes.yaml")
        self.assertEqual("", problem)
        # The agreement's unit is the composed read (GR #2474):
        # the file's parse with the routes.d door fragments
        # composed in — what every routes reader reads.
        folder = REPO_ROOT / "design" / "routes.d"
        fragments = [
            (fragment.stem, fragment.read_text(encoding="utf-8-sig"))
            for fragment in sorted(folder.glob("*.yaml"))
        ] if folder.is_dir() else []
        composed, problem = compose_door_fragments(parse_routes(text), fragments)
        self.assertEqual("", problem)
        self.assertEqual(composed, data)

    @unittest.skipUnless(
        (REPO_ROOT / "design" / "prove_rules.yaml").is_file(),
        "the source tree itself is absent (wheel install)",
    )
    def test_this_trees_ruleset_reads_clean(self):
        text = (REPO_ROOT / "design" / "prove_rules.yaml").read_text(
            encoding="utf-8-sig"
        )
        # The ruleset's entries stand as per-check fragments
        # (GR #2474): each fragment reads clean under the
        # prove-rules scan, and the composed ruleset — the
        # file's header composed with its fragments — reads
        # clean through the one loader.
        fragments, problem = check_fragments_beside(
            REPO_ROOT / "design" / "prove_rules.yaml"
        )
        self.assertEqual("", problem)
        for _name, fragment_text in fragments:
            if _subset_holds_entries(fragment_text):
                self.assertEqual("", _prove_rules_problem(fragment_text))
        composed, problem = compose_check_fragments(parse_routes(text), fragments)
        self.assertEqual("", problem)
        self.assertTrue(composed["checks"])
        ruleset, problem = prove_ruleset(REPO_ROOT)
        self.assertEqual("", problem)
        self.assertIsNotNone(ruleset)

    @unittest.skipUnless(
        (REPO_ROOT / "examples" / "sample-project" / "design" / "routes.yaml").is_file(),
        "the source tree itself is absent (wheel install)",
    )
    def test_sample_project_routes_reads_clean(self):
        path = REPO_ROOT / "examples" / "sample-project" / "design" / "routes.yaml"
        text = path.read_text(encoding="utf-8-sig")
        self.assertEqual("", _routes_problem(text))
        data, problem = read_routes(path)
        self.assertEqual("", problem)
        self.assertEqual(parse_routes(text), data)


if __name__ == "__main__":
    unittest.main()

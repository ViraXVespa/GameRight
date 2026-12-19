"""``gameright.core.statusdoors`` tests (issue #1228): the
status packet's door axis — the map read in core's own
hand, the two derivation witnesses (an issue's record, a
PR's files), the partition the counts stand in, and the
summary clause. Pure: every fixture is text in this file,
no network, no gh."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import statusdoors
from gameright.core.found import parse_routes

ROUTES = """\
version: 1
doors:
  core:
    file: docs/core.md
    read_when: the core system
    systems: [acme-core]
    jobs:
      changelog: docs/core.md
  status:
    file: docs/status.md
    read_when: status work
    jobs:
      packet: docs/status.md
      report: docs/status.md
doorless_systems: [root suite]
"""

CODEMAP = """\
# Code map

| System | Live files |
| --- | --- |
| acme-core — the core system | `packages/core/src/` + `packages/core/tests/` |
| root suite | `tests/` |
"""


def make_map(routes=ROUTES, codemap=CODEMAP):
    rows = statusdoors.parse_codemap(codemap) if codemap is not None else None
    return statusdoors.DoorMap(parse_routes(routes), rows)


class RecordTests(unittest.TestCase):
    def test_predicted_row_record(self):
        self.assertEqual(
            statusdoors.parse_record("prose\n\nRow (predicted): acme-core\n"),
            ("row", "acme-core"),
        )

    def test_door_record(self):
        self.assertEqual(
            statusdoors.parse_record("Row: none — door:status\n"),
            ("none", "door:status"),
        )

    def test_hyphen_door_record(self):
        self.assertEqual(
            statusdoors.parse_record("Row: none - door:status\n"),
            ("none", "door:status"),
        )

    def test_first_record_wins(self):
        text = "Row: none — programme\nRow (predicted): acme-core\n"
        self.assertEqual(statusdoors.parse_record(text), ("none", "programme"))

    def test_no_record(self):
        self.assertIsNone(statusdoors.parse_record("just prose\n"))
        self.assertIsNone(statusdoors.parse_record(""))


class CodemapTests(unittest.TestCase):
    def test_rows_and_folder_coverage(self):
        rows = statusdoors.parse_codemap(CODEMAP)
        by_slug = {r.slug: r for r in rows}
        self.assertEqual(set(by_slug), {"acme-core", "root-suite"})
        self.assertTrue(
            by_slug["acme-core"].owns("packages/core/src/mod.py")
        )
        self.assertTrue(by_slug["root-suite"].owns("tests/test_x.py"))
        self.assertFalse(by_slug["acme-core"].owns("docs/core.md"))

    def test_bare_basename_inherits_folder(self):
        text = (
            "| System | Live files |\n| --- | --- |\n"
            "| acme-core | `packages/core/src/main.py`, `helper.py` |\n"
        )
        (row,) = statusdoors.parse_codemap(text)
        self.assertTrue(row.owns("packages/core/src/helper.py"))
        self.assertFalse(row.owns("packages/core/helper.py"))


class IssueBucketTests(unittest.TestCase):
    def setUp(self):
        self.map = make_map()

    def test_row_record_joins_to_door(self):
        self.assertEqual(
            statusdoors.issue_bucket("Row (predicted): acme-core\n", self.map),
            ("door", "core", None),
        )

    def test_door_record(self):
        self.assertEqual(
            statusdoors.issue_bucket("Row: none — door:status\n", self.map),
            ("door", "status", None),
        )

    def test_undeclared_door_is_a_miss(self):
        self.assertEqual(
            statusdoors.issue_bucket("Row: none — door:page\n", self.map),
            ("unaddressed", "", ("door", "page")),
        )

    def test_undeclared_row_is_a_miss(self):
        self.assertEqual(
            statusdoors.issue_bucket(
                "Row (predicted): acme-nope\n", self.map
            ),
            ("unaddressed", "", ("row", "acme-nope")),
        )

    def test_exception_class_stands_as_area(self):
        self.assertEqual(
            statusdoors.issue_bucket("Row: none — programme\n", self.map),
            ("exception", "programme", None),
        )

    def test_no_record_unaddressed(self):
        self.assertEqual(
            statusdoors.issue_bucket("nothing recorded\n", self.map),
            ("unaddressed", "", None),
        )

    def test_no_codemap_row_record_unaddressed_not_miss(self):
        door_map = make_map(codemap=None)
        self.assertEqual(
            statusdoors.issue_bucket(
                "Row (predicted): acme-core\n", door_map
            ),
            ("unaddressed", "", None),
        )
        # The door witness needs no code-map.
        self.assertEqual(
            statusdoors.issue_bucket(
                "Row: none — door:status\n", door_map
            ),
            ("door", "status", None),
        )


class PrBucketTests(unittest.TestCase):
    def setUp(self):
        self.map = make_map()

    def test_files_vote_their_row(self):
        self.assertEqual(
            statusdoors.pr_bucket(
                ["packages/core/src/mod.py", "packages/core/tests/t.py"],
                self.map,
            ),
            ("door", "core"),
        )

    def test_majority_wins_over_doc_file(self):
        self.assertEqual(
            statusdoors.pr_bucket(
                ["packages/core/src/a.py", "packages/core/src/b.py",
                 "docs/status.md"],
                self.map,
            ),
            ("door", "core"),
        )

    def test_doc_file_names_its_door(self):
        self.assertEqual(
            statusdoors.pr_bucket(["docs/status.md"], self.map),
            ("door", "status"),
        )

    def test_doorless_row_counts_as_its_class(self):
        self.assertEqual(
            statusdoors.pr_bucket(["tests/test_x.py"], self.map),
            ("exception", "doorless"),
        )

    def test_unmapped_files_unaddressed(self):
        self.assertEqual(
            statusdoors.pr_bucket(["README.md"], self.map),
            ("unaddressed", ""),
        )
        self.assertEqual(statusdoors.pr_bucket([], self.map),
                         ("unaddressed", ""))


def issue(number, state="OPEN", body=""):
    return {"number": number, "state": state, "body": body}


def pr(number, files=()):
    return {
        "number": number,
        "files": [{"path": p} for p in files],
    }


def section(new=(), closed=(), merged=(), open_prs=()):
    def briefs(numbers):
        return [{"number": n, "title": f"#{n}"} for n in numbers]

    return {
        "issues": {
            "new": briefs(new), "closed": briefs(closed),
        },
        "prs": {
            "merged": briefs(merged), "open": briefs(open_prs),
        },
    }


class BuildAxisTests(unittest.TestCase):
    def setUp(self):
        self.map = make_map()

    def test_partition_sums_and_stamps(self):
        issues = [
            issue(1, body=""),                                     # unaddr open
            issue(2, body="Row (predicted): acme-core\n"),         # core new+open
            issue(3, state="CLOSED", body="Row: none — door:status\n"),
            issue(5, body="Row: none — programme\n"),              # exception open
            issue(6, body="Row: none — door:page\n"),              # miss open
        ]
        prs = [
            pr(10, ["packages/core/src/mod.py"]),
            pr(11, ["docs/status.md"]),
            pr(13, ["README.md"]),
        ]
        sect = section(new=(2,), closed=(3,), merged=(10,), open_prs=(11, 13))
        axis, issue_addr, pr_addr = statusdoors.build_axis(
            self.map, {"source": "github"}, issues, prs, sect
        )
        self.assertEqual(axis["counts"]["core"]["new_issues"], 1)
        self.assertEqual(axis["counts"]["core"]["open_issues"], 1)
        self.assertEqual(axis["counts"]["core"]["merged_prs"], 1)
        self.assertEqual(axis["counts"]["status"]["closed_issues"], 1)
        self.assertEqual(axis["counts"]["status"]["open_prs"], 1)
        self.assertEqual(axis["exceptions"]["programme"]["open_issues"], 1)
        self.assertEqual(axis["unaddressed"]["open_issues"], 2)
        self.assertEqual(axis["unaddressed"]["open_prs"], 1)
        self.assertEqual(
            axis["misses"], [{"issue": 6, "kind": "door", "names": "page"}]
        )
        total_open = (
            sum(c["open_issues"] for c in axis["counts"].values())
            + sum(c["open_issues"] for c in axis["exceptions"].values())
            + axis["unaddressed"]["open_issues"]
        )
        self.assertEqual(total_open, 4)
        self.assertEqual(issue_addr[2], "core")
        self.assertEqual(issue_addr[3], "status")
        self.assertEqual(issue_addr[5], "")
        self.assertEqual(pr_addr[10], "core")
        self.assertEqual(pr_addr[11], "status")
        self.assertEqual(pr_addr[13], "")

    def test_clause_names_buckets_in_order(self):
        issues = [issue(2, body="Row (predicted): acme-core\n")]
        sect = section(new=(2,))
        axis, _ia, _pa = statusdoors.build_axis(
            self.map, {"source": "github"}, issues, [], sect
        )
        self.assertEqual(
            statusdoors.axis_clause(axis),
            "by door: core (1 new, 1 open)",
        )

    def test_clause_empty_when_nothing_counted(self):
        axis, _ia, _pa = statusdoors.build_axis(
            self.map, {"source": "github"}, [], [], section()
        )
        self.assertEqual(statusdoors.axis_clause(axis), "")


if __name__ == "__main__":
    unittest.main()

from provekit import *  # noqa: F401,F403

VOCAB_ROUTES = (
    "version: 1\n"
    "indexes:\n"
    "  topics: design/README.md\n"
    "  protocol: protocol/README.md\n"
    "boot:\n"
    "  paths:\n"
    "    default: protocol/work-cycle.md\n"
    "doors:\n"
    "  overview:\n"
    "    file: design/overview.md\n"
)

DESIGN_INDEX = (
    "# Design index\n"
    "\n"
    "Status: index\n"
    "\n"
    "## Status key\n"
    "\n"
    "Kinds (the `Status:` header in a design doc): `current plan`\n"
    "(a design the project is building to), `index` (a front door\n"
    "like this one), `record` (a measured record).\n"
    "\n"
    "Lifecycle (the Status column in this index's tables):\n"
    "`settled` (decided and in force), `in build` (decided, being\n"
    "built), `open` (questions still the owner's to answer).\n"
    "\n"
    "## Topics\n"
    "\n"
    "| Doc | Covers | Status |\n"
    "|---|---|---|\n"
    "| design/overview.md | purpose and scope | settled |\n"
)

PROTOCOL_INDEX = (
    "# Agent protocol\n"
    "\n"
    "## Status key\n"
    "\n"
    "A protocol doc's Status line carries its *lifecycle*, one of\n"
    "a closed set: `settled` (decided and in force), `in build`\n"
    "(decided, being built), `open` (questions still the owner's\n"
    "to answer). A doc's *kind* is a separate axis, stated in its\n"
    "Covers line here. The vocabulary is declared here and in\n"
    "`design/README.md` and nowhere else.\n"
    "\n"
    "| Doc | Covers | Status |\n"
    "|---|---|---|\n"
    "| protocol/work-cycle.md | the work cycle | open |\n"
)


class LoadGraphVocabularyTests(unittest.TestCase):
    """Issue #178: the Status headers and index lifecycle values
    against the vocabularies the folder indexes declare."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        write(self.root, "design/routes.yaml", VOCAB_ROUTES)
        write(self.root, "design/README.md", DESIGN_INDEX)
        write(self.root, "design/overview.md", "# Overview\n\nStatus: current plan\n")
        write(self.root, "protocol/README.md", PROTOCOL_INDEX)
        write(
            self.root,
            "protocol/work-cycle.md",
            "# Work cycle\n\nStatus: open — decided by the owner, 2026-01-01\n",
        )

    def test_declared_vocabularies_pass(self):
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["problems"], 0)

    def test_drifted_kind_fails(self):
        write(self.root, "design/overview.md", "# Overview\n\nStatus: final-ish\n")
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any(
                "design/overview.md" in line and "final-ish" in line
                and "current plan" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_missing_status_header_fails(self):
        write(self.root, "design/overview.md", "# Overview\n\nNo header here.\n")
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any(
                "design/overview.md" in line and "no Status header" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_index_lifecycle_drift_fails(self):
        write(
            self.root,
            "design/README.md",
            DESIGN_INDEX.replace("| settled |", "| done-ish |"),
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any(
                "design/README.md" in line and "done-ish" in line
                and "design/overview.md" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_empty_index_status_cell_fails(self):
        write(
            self.root,
            "design/README.md",
            DESIGN_INDEX.replace("| settled |", "|  |"),
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any("names no lifecycle status" in line for line in found.lines),
            found.lines,
        )

    def test_protocol_status_line_drift_fails(self):
        write(
            self.root,
            "protocol/work-cycle.md",
            "# Work cycle\n\nStatus: final-ish — decided by the owner, 2026-01-01\n",
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any(
                "protocol/work-cycle.md" in line and "final-ish" in line
                # The declared list is exactly the key's list: the
                # closing sentence's `design/README.md` cross-
                # reference is not a fourth lifecycle word.
                and "settled, in build, open)" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_protocol_missing_status_line_fails(self):
        write(self.root, "protocol/work-cycle.md", "# Work cycle\n\nNo line.\n")
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any(
                "protocol/work-cycle.md" in line and "no Status line" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_protocol_index_row_drift_fails(self):
        write(
            self.root,
            "protocol/README.md",
            PROTOCOL_INDEX.replace("| open |", "| done-ish |"),
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any(
                "protocol/README.md" in line and "done-ish" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_axes_stay_separate(self):
        # A lifecycle word in a design doc's kind slot is not a
        # kind, and a kind word in an index's Status column is not
        # a lifecycle: each surface is judged on its own axis.
        write(self.root, "design/overview.md", "# Overview\n\nStatus: settled\n")
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any("names kind 'settled'" in line for line in found.lines),
            found.lines,
        )
        write(self.root, "design/overview.md", "# Overview\n\nStatus: current plan\n")
        write(
            self.root,
            "design/README.md",
            DESIGN_INDEX.replace("| settled |", "| record |"),
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any("carries lifecycle status 'record'" in line for line in found.lines),
            found.lines,
        )

    def test_tree_is_judged_by_its_own_declared_words(self):
        # Nothing is hardcoded: a tree declaring different words is
        # judged by them, and the starter's words fail there.
        write(
            self.root,
            "design/README.md",
            DESIGN_INDEX.replace("`current plan`", "`draft`")
            .replace("`settled`", "`alive`")
            .replace("| settled |", "| alive |"),
        )
        write(self.root, "design/overview.md", "# Overview\n\nStatus: draft\n")
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        write(self.root, "design/overview.md", "# Overview\n\nStatus: current plan\n")
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any("names kind 'current plan'" in line for line in found.lines),
            found.lines,
        )

    def test_undeclared_vocabulary_degrades_to_a_note(self):
        # No indexes at all: the surfaces exist (a design doc with
        # a free-text header, a routed protocol doc) but nothing
        # declares the words, so nothing is judged — and the check
        # says so instead of passing silently.
        bare = self.root / "bare"
        write(
            bare,
            "design/routes.yaml",
            "version: 1\n"
            "boot:\n"
            "  paths:\n"
            "    default: protocol/work-cycle.md\n"
            "doors:\n"
            "  overview:\n"
            "    file: design/overview.md\n",
        )
        write(bare, "design/overview.md", "# Overview\n\nStatus: anything goes\n")
        write(bare, "protocol/work-cycle.md", "# Cycle\n\nStatus: whatever\n")
        found = load_graph(bare)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue(
            any("Status headers are not judged" in line for line in found.lines),
            found.lines,
        )
        self.assertTrue(
            any("Status lines are not judged" in line for line in found.lines),
            found.lines,
        )

    def test_missing_protocol_index_degrades_its_axis_only(self):
        # With the protocol index gone, its axis degrades to a note
        # (the routed protocol doc's Status line is not judged),
        # while the design axes — declared by the design index,
        # which is still there — keep judging. The FAIL here is
        # the pre-existing existence failure: the routes name the
        # missing index file.
        (self.root / "protocol/README.md").unlink()
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")  # routes names the missing index
        self.assertTrue(
            any("Status lines are not judged" in line for line in found.lines),
            found.lines,
        )

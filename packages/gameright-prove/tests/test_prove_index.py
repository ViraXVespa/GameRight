from provekit import *  # noqa: F401,F403






INDEX_ROUTES = (
    "doors:\n"
    "  index:\n"
    "    file: design/README.md\n"
    "  overview:\n"
    "    file: design/overview.md\n"
    "  combat:\n"
    "    file: design/combat.md\n"
)

AGREEMENT_DESIGN_INDEX = (
    "# Design index\n\n"
    "| Doc | What it is |\n"
    "|---|---|\n"
    "| design/overview.md | The project's purpose |\n"
    "| design/combat.md | The combat design |\n\n"
    "| When the work is about\u2026 | File |\n"
    "|---|---|\n"
    "| strikes | design/combat.md |\n"
)

AGREEMENT_PROTOCOL_INDEX = (
    "# Agent protocol\n\n"
    "| Doc | Covers | Status |\n"
    "|---|---|---|\n"
    "| AGENTS.md | The root router | open |\n"
    "| protocol/work-cycle.md | The work cycle | open |\n"
)


class IndexAgreementTests(unittest.TestCase):
    """Issue #179: load-graph's index half — the design/protocol
    index tables against the filesystem."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        write(self.root, "design/routes.yaml", INDEX_ROUTES)
        write(self.root, "design/README.md", AGREEMENT_DESIGN_INDEX)
        write(self.root, "design/overview.md", "# Overview\n")
        write(self.root, "design/combat.md", "# Combat\n")
        write(self.root, "AGENTS.md", "# Router\n")
        write(self.root, "protocol/README.md", AGREEMENT_PROTOCOL_INDEX)
        write(self.root, "protocol/work-cycle.md", "# Cycle\n")

    def test_indexes_in_agreement_pass(self):
        # combat is named by both the foundation table and the
        # topic lookup: the prescribed shape, not a duplicate.
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["indexes"], 2)
        self.assertEqual(found.fields["index_rows"], 5)

    def test_index_row_naming_a_missing_doc_fails(self):
        write(
            self.root,
            "design/README.md",
            AGREEMENT_DESIGN_INDEX.replace(
                "| design/combat.md | The combat design |",
                "| design/combat.md | The combat design |\n"
                "| design/gone.md | Deleted last week |",
            ),
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("gone.md" in line for line in found.lines))

    def test_unrowed_doc_fails(self):
        write(self.root, "design/orphan.md", "# Orphan\n")
        # Route the orphan so the routes half stays green and the
        # failure is the index half's alone.
        write(
            self.root,
            "design/routes.yaml",
            INDEX_ROUTES + "  orphan:\n    file: design/orphan.md\n",
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any("carries no row" in line and "orphan" in line for line in found.lines),
            found.lines,
        )

    def test_duplicate_row_in_one_table_fails(self):
        write(
            self.root,
            "design/README.md",
            AGREEMENT_DESIGN_INDEX.replace(
                "| design/combat.md | The combat design |",
                "| design/combat.md | The combat design |\n"
                "| design/combat.md | The same doc, claimed twice |",
            ),
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("one row per doc" in line for line in found.lines))

    def test_no_index_degrades_to_a_plain_line_not_a_failure(self):
        (self.root / "design/README.md").unlink()
        (self.root / "protocol/README.md").unlink()
        write(
            self.root,
            "design/routes.yaml",
            INDEX_ROUTES.replace(
                "  index:\n    file: design/README.md\n", ""
            ),
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["indexes"], 0)
        self.assertTrue(any("not present" in line for line in found.lines))

    def test_exempt_buckets_and_subfolder_indexes_are_not_docs(self):
        # Tasks, refs and changelog files are exempt buckets (the
        # routes rule's list, not a second one), and a subfolder's
        # README is an index itself: none of them needs a row.
        write(self.root, "design/tasks/a-task.md", "# Task\n")
        write(self.root, "design/refs/shot.md", "# Ref\n")
        write(self.root, "design/changelog/a-note.md", "# Note\n")
        write(self.root, "design/benchmarks/README.md", "# Benchmarks\n")
        write(
            self.root,
            "design/routes.yaml",
            INDEX_ROUTES.replace(
                "  combat:\n    file: design/combat.md\n",
                "  combat:\n    file: design/combat.md\n"
                "  benchmarks:\n    file: design/benchmarks/README.md\n",
            ),
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_protocol_row_naming_a_missing_doc_fails(self):
        (self.root / "protocol/work-cycle.md").unlink()
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("work-cycle" in line for line in found.lines))

    def test_unrowed_protocol_doc_fails(self):
        write(self.root, "protocol/extra-law.md", "# Extra law\n")
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any("carries no row" in line and "extra-law" in line for line in found.lines),
            found.lines,
        )

    def test_index_as_directory_fails(self):
        (self.root / "design/README.md").unlink()
        (self.root / "design/README.md").mkdir()
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("is a directory" in line for line in found.lines))







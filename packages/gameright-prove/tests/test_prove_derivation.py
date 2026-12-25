from provekit import *  # noqa: F401,F403

class LandingDerivationPayloadTests(unittest.TestCase):
    """Issue #735: the derivation's idempotence property, at
    the payload level the writers verify before writing — a
    derived baseline, taken as its own claims, derives to
    itself, records and all."""

    def test_cap_payload_is_a_fixed_point_under_its_own_claims(self):
        from gameright.prove.baselines import (
            _claims_from_payload,
            _landing_cap_payload,
        )

        claims = _claims_from_payload([
            {
                "path": "src/big.py",
                "bytes": 150,
                "raises": [
                    {"from": 100, "to": 150, "reason": "earlier",
                     "issue": "#9"}
                ],
            }
        ])
        payload, refused, defect = _landing_cap_payload(
            "design/file-cap-baseline.json", claims,
            {"src/big.py": 260}, {},
            allowance=("deliberate growth", "#735"),
        )
        self.assertIsNotNone(payload, refused + defect)
        self.assertEqual(refused, [])
        self.assertEqual(defect, [])
        again, refused, defect = _landing_cap_payload(
            "design/file-cap-baseline.json",
            _claims_from_payload(payload), {"src/big.py": 260}, {},
        )
        self.assertEqual(refused, [])
        self.assertEqual(defect, [])
        self.assertEqual(again, payload)

    def test_size_payload_is_a_fixed_point_under_its_own_claims(self):
        from gameright.prove.baselines import (
            _claims_from_payload,
            _landing_size_payload,
        )

        claims = _claims_from_payload(
            [{"path": "docs/a.md", "bytes": 1200}]
        )
        payload, refused, defect = _landing_size_payload(
            "design/docs-baseline.json", claims, {"docs/a.md": 1500},
            allowance=("deliberate growth", "#735"),
        )
        self.assertIsNotNone(payload, refused + defect)
        again, refused, defect = _landing_size_payload(
            "design/docs-baseline.json",
            _claims_from_payload(payload), {"docs/a.md": 1500},
        )
        self.assertEqual(refused, [])
        self.assertEqual(defect, [])
        self.assertEqual(again, payload)

    def test_idempotence_defect_names_the_differing_entry(self):
        from gameright.prove.baselines import _landing_idempotence_defect

        self.assertEqual(
            _landing_idempotence_defect(
                "design/file-cap-baseline.json",
                [{"path": "a.py", "bytes": 5}],
                [{"path": "a.py", "bytes": 5}],
            ),
            [],
        )
        defect = _landing_idempotence_defect(
            "design/file-cap-baseline.json",
            [{"path": "a.py", "bytes": 5}],
            [{"path": "a.py", "bytes": 6}],
        )
        self.assertTrue(defect)
        self.assertIn("a.py", defect[0])





class LoadGraphTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        write(self.root, "design/routes.yaml", ROUTES)
        for rel in ROUTED_DOCS:
            write(self.root, rel, "# Doc\n")

    def test_consistent_routes_pass(self):
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["doors"], 2)
        self.assertEqual(found.fields["jobs"], 2)

    def test_missing_routed_doc_fails(self):
        (self.root / "design/combat-melee.md").unlink()
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("combat-melee" in line for line in found.lines))

    def test_unrouted_doc_fails(self):
        write(self.root, "design/orphan.md", "# Orphan\n")
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("orphan" in line for line in found.lines))

    def test_duplicate_door_file_fails(self):
        write(
            self.root,
            "design/routes.yaml",
            ROUTES.replace("file: design/ui.md", "file: design/combat.md"),
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("duplicate door file" in line for line in found.lines))

    def test_no_routes_degrades_to_info(self):
        bare = self.root / "bare"
        bare.mkdir()
        self.assertEqual(load_graph(bare).status, "INFO")

    def test_protocol_doc_named_by_routes_is_existence_checked(self):
        # The two-folder split (issue #95): routes name protocol
        # docs in boot/requires/gates/indexes, and a named file is
        # existence-checked like a design one (the starter's
        # skeleton, issue #139, routes protocol docs from birth).
        write(self.root, "protocol/work-cycle.md", "# Cycle\n")
        write(
            self.root,
            "design/routes.yaml",
            ROUTES + "\nboot:\n  paths:\n    default: protocol/work-cycle.md\n",
        )
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        (self.root / "protocol/work-cycle.md").unlink()
        found = load_graph(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("work-cycle" in line for line in found.lines))

    def test_unrouted_protocol_doc_is_not_a_problem(self):
        # Protocol docs are reached through the protocol index,
        # not the routes (docs/doc.md): an unrouted one is fine,
        # where an unrouted design doc fails (test_unrouted_doc_fails).
        write(self.root, "protocol/extra-law.md", "# Extra\n")
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_broken_routes_in_a_docless_tree_fail(self):
        # Round-13 audit F1: a routes.yaml that does not parse was
        # read as an empty mapping, so a tree with no docs at all
        # passed problems=0 over a file that was never read.
        bare = self.root / "docless"
        (bare / "design").mkdir(parents=True)
        (bare / "design" / "routes.yaml").write_text(
            "doors: [a, b\n", encoding="utf-8")
        found = load_graph(bare)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["problems"], 1)
        self.assertTrue(any("routes.yaml" in line for line in found.lines))

    def test_binary_routes_fail(self):
        bare = self.root / "binary"
        (bare / "design").mkdir(parents=True)
        (bare / "design" / "routes.yaml").write_bytes(b"\xff\xfe\x00\x01")
        found = load_graph(bare)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["problems"], 1)

    def test_routes_directory_fails_not_info(self):
        # Round-13 audit F12 (load-graph half): a routes.yaml that
        # is a directory is present but unreadable, not absent.
        bare = self.root / "dirfile"
        (bare / "design" / "routes.yaml").mkdir(parents=True)
        found = load_graph(bare)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["problems"], 1)

    def _routes_with_jobs(self, jobs_block: str) -> Path:
        # A minimal tree (one door, one doc) so the jobs shape is the
        # only thing that can move the verdict.
        root = Path(self._tmp.name) / "minimal"
        write(root, "design/ui.md", "# UI\n")
        write(
            root,
            "design/routes.yaml",
            "doors:\n"
            "  ui:\n"
            "    file: design/ui.md\n"
            + jobs_block,
        )
        return root

    def test_flow_list_jobs_fail_instead_of_counting_characters(self):
        # jobs: [pause, settings] read as a mapping is the string
        # "[pause, settings]" iterated per character — 17 phantom
        # jobs and a green verdict whose docs were never checked.
        found = load_graph(self._routes_with_jobs("    jobs: [pause, settings]\n"))
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["jobs"], 0)
        self.assertTrue(any('"jobs" must be a mapping' in line for line in found.lines))

    def test_block_list_jobs_fail_instead_of_vanishing(self):
        found = load_graph(self._routes_with_jobs("    jobs:\n      - pause\n"))
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any('"jobs" must be a mapping' in line for line in found.lines))

    def test_scalar_jobs_fail(self):
        found = load_graph(self._routes_with_jobs("    jobs: pause\n"))
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any('"jobs" must be a mapping' in line for line in found.lines))

    def test_empty_list_jobs_pass_as_no_jobs(self):
        found = load_graph(self._routes_with_jobs("    jobs: []\n"))
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["jobs"], 0)

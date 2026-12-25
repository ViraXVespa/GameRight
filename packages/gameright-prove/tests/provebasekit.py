from provekit import *  # noqa: F401,F403


class LandingBaselineTestsBase(unittest.TestCase):
    """Issue #661: a baseline re-derived at landing, not carried
    as branch content. Two branches bank growth on the same
    baseline from the same base; the second landing recomputes
    the baseline on the merged tree through the check's own
    save, judged against the union of the two landings' claims,
    so the sibling landing is an ordinary event — and growth
    beyond every claim is refused in the standing words."""
    TIERS = (("guide", 12_000, ("docs/*.md",)),)
    DOCS_BASELINE = "design/docs-baseline.json"
    CAP_BASELINE = "design/file-cap-baseline.json"
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name) / "tree"
        self.root.mkdir()
        self._git("init", "-b", "main")
        self._git("config", "user.name", "Landing Test")
        self._git("config", "user.email", "landing@example.invalid")
    def _git(self, *args, check=True):
        result = subprocess.run(
            ["git", "-C", str(self.root), *args],
            capture_output=True,
            text=True,
        )
        if check:
            self.assertEqual(result.returncode, 0, result.stderr)
        return result
    def _commit_all(self, message):
        self._git("add", "-A")
        self._git("commit", "-m", message)
    def _records(self, rel):
        data = json.loads((self.root / rel).read_text(encoding="utf-8"))
        return {
            record.get("path") or record.get("dupe"): record
            for record in data
        }
    def _docs_save(self, **kwargs):
        return docs_size(
            self.root,
            tiers=self.TIERS,
            save_baseline=self.DOCS_BASELINE,
            **kwargs,
        )
    def _two_branch_docs_tree(self):
        write(self.root, "docs/shared.md", "x" * 12_500)
        write(self.root, "docs/alpha.md", "x" * 5_000)
        write(self.root, "docs/beta.md", "x" * 5_000)
        write(
            self.root,
            self.DOCS_BASELINE,
            json.dumps(
                [
                    {
                        "path": "docs/shared.md",
                        "bytes": 12_500,
                        "note": "standing debt",
                    }
                ],
                indent=2,
            )
            + "\n",
        )
        self._commit_all("base")
        self._git("checkout", "-b", "branch-a")
        write(self.root, "docs/alpha.md", "x" * 13_000)
        found = self._docs_save(
            allow_raise=("alpha grew for branch A", "#111")
        )
        self.assertEqual(found.status, "PASS", found.lines)
        self._commit_all("branch A: alpha grows")
        self._git("checkout", "main")
        self._git("checkout", "-b", "branch-b")
        write(self.root, "docs/beta.md", "x" * 14_000)
        found = self._docs_save(
            allow_raise=("beta grew for branch B", "#222")
        )
        self.assertEqual(found.status, "PASS", found.lines)
        self._commit_all("branch B: beta grows")
        self._git("checkout", "main")
    def _land_docs_branch(self, first, second):
        self._git("merge", "--no-ff", "-m", f"land {first}", first)
        self._git("checkout", second)
        self._git("merge", "--no-commit", "--no-ff", "main", check=False)
        found = self._docs_save(landing_with="MERGE_HEAD")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["landing_with"], "MERGE_HEAD")
        self.assertTrue(
            any("re-derived at landing" in line for line in found.lines),
            found.lines,
        )
        self._commit_all(f"land {second}")
        self._git("checkout", "main")
        self._git("merge", "--no-ff", "-m", f"take {second}", second)
    def _expected_docs_records(self):
        return {
            "docs/shared.md": {
                "path": "docs/shared.md",
                "bytes": 12_500,
                "note": "standing debt",
            },
            "docs/alpha.md": {
                "path": "docs/alpha.md",
                "bytes": 13_000,
                "raises": [
                    {
                        "from": None,
                        "to": 13_000,
                        "reason": "alpha grew for branch A",
                        "issue": "#111",
                    }
                ],
            },
            "docs/beta.md": {
                "path": "docs/beta.md",
                "bytes": 14_000,
                "raises": [
                    {
                        "from": None,
                        "to": 14_000,
                        "reason": "beta grew for branch B",
                        "issue": "#222",
                    }
                ],
            },
        }


class SelftestsTestsBase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = make_git_repo(Path(self._tmp.name))


class LoadGraphBucketTestsBase(unittest.TestCase):
    """Issue #187: the routes buckets the starter declares —
    conflicts_with, boot_max, fetch_ban, and the boot_budgets
    section — are enforced by load-graph, restoring the demo
    checker's parity. An undeclared bucket judges nothing."""
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self._lay(BUCKET_ROUTES)
    def _lay(self, routes: str):
        write(self.root, "design/routes.yaml", routes)
        write(self.root, "AGENTS.md", "x" * 50)
        write(
            self.root,
            "protocol/work-cycle.md",
            "Read design/constraints.md and AGENTS.md first.\n",
        )
        for rel in BUCKET_DOCS:
            write(self.root, rel, "# Doc\n")
    def _fails(self, found) -> list[str]:
        return [line for line in found.lines if line.startswith("FAIL")]
    def _plain_tree(self, routes: str) -> Path:
        # A fresh tree carrying only the LoadGraphTests fixture, so
        # the bucket declarations are the only variable.
        root = self.root / "plain"
        write(root, "design/routes.yaml", routes)
        for rel in ROUTED_DOCS:
            write(root, rel, "# Doc\n")
        return root


class LoadGraphStatusTruthTestsBase(unittest.TestCase):
    """Issue #181: status truthfulness — a doc declared with the
    vocabulary's not-started word (an index row, or a protocol
    doc's own Status line) whose body carries a filled-in Decided
    record (a dated, placeholder-free ruling) is a contradiction
    load-graph fails. The starter's unfilled template, a doc
    merely discussing options, and trees with no declared
    not-started word are never flagged."""
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        write(self.root, "design/routes.yaml", TRUTH_ROUTES)
        write(self.root, "design/README.md", TRUTH_DESIGN_INDEX)
        write(self.root, "design/combat.md", "# Combat\n\nStatus: current plan\n\nThe settled design.\n")
    def _fails(self, found) -> list[str]:
        return [line for line in found.lines if line.startswith("FAIL")]
    def _truth_fails(self, found) -> list[str]:
        return [line for line in self._fails(found) if "status truthfulness" in line]

"""Triage integration test (issue #728): the corpus
fixture's two species, planted in a real tree — a file-cap
baseline gone stale on a shrunk baselined file, and a doc
reference to a retired command — speciated over the
umbrella's own run, the way `gameright prove triage`
composes it. (The second species was a hand-edited
generated catalog until issue #732 denominated the
surfaces' freshness as a regeneration note: a stale
surface is no longer a failure for triage to speciate,
so the catalogs species planted here is its remaining
failure, the authored defect.)
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core import generate
from gameright.core.registry import load_registry
from gameright.prove.prove import prove_diff
from gameright.prove.triage import surface_commands
from gameright.prove.triagereport import triage_report


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def git(root: Path, *argv: str) -> None:
    subprocess.run(
        ["git", "-C", str(root), *argv], check=True, capture_output=True, text=True
    )


class TriageIntegrationTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        git(self.root, "init", "-q")
        git(self.root, "config", "user.email", "test@example.com")
        git(self.root, "config", "user.name", "Test")
        write(self.root, ".gitignore", "__pycache__/\n")
        write(self.root, "design/routes.yaml", "code_roots: [scripts]\n")
        checks = ["script-cap", "gd-load", "load-graph", "docs-size",
                  "contracts", "diff-drift", "diff-claim", "diff-stale",
                  "selftests"]
        rules = "checks:\n" + "".join(
            f"  {name}:\n    enabled: false\n" for name in checks
        )
        write(self.root, "design/prove_rules.yaml", rules)
        # A baselined file; the change shrinks it — still over
        # the cap, under its record: the ratchet's STALE row.
        write(self.root, "scripts/big.py", "# pad\n" + "x = 1\n" * 2000)
        big = self.root / "scripts" / "big.py"
        recorded = big.stat().st_size
        self.assertGreater(recorded, 10000)
        baseline = [{"path": "scripts/big.py", "bytes": recorded}]
        write(
            self.root, "design/file-cap-baseline.json",
            json.dumps(baseline, indent=2) + "\n",
        )
        # The generated surfaces, current at commit time.
        registry = load_registry()
        for name, text in generate.render_all(registry).items():
            write(self.root, f"generated/{name}", text)
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "fixture base")
        # The change set: shrink the baselined file, and add
        # a doc whose command reference names a retired
        # command — catalogs' authored defect.
        text = big.read_text(encoding="utf-8")
        big.write_text(text[:11000], encoding="utf-8")
        write(
            self.root, "guide.md",
            "Run `gameright prove nosuchcheck` to see it.\n",
        )

    def test_both_planted_species_are_named(self):
        umbrella = prove_diff(self.root, timeout=60)
        self.assertEqual(umbrella.status, "FAIL", umbrella.lines)
        running = {(c.group, c.name) for c in load_registry().commands()}
        found = triage_report(
            umbrella, surface_commands(self.root), running
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["banking"], 1, found.lines)
        self.assertEqual(found.fields["real_defect"], 1, found.lines)
        text = "\n".join(found.lines)
        self.assertIn("check file-cap: baseline banking", text)
        self.assertIn("check catalogs: real defect", text)


if __name__ == "__main__":
    unittest.main()

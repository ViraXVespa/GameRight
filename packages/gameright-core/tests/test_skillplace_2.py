from skillplacekit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.core.found import parse_routes
from gameright.core.routedecl import Profile, SkillsPlacement, declared_routes
from gameright.core.routedrift import check_route_drift
from gameright.core.skills import load_skills, load_store, load_variants
from gameright.core.starter import build_starter
from skillplacekit import DOC_AVAILABLE


@unittest.skipUnless(DOC_AVAILABLE, "the starter needs the doc toolset")
class LayDownTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_claude_profile_lays_its_skills_down(self):
        found = build_starter(self.root, agents=["claude"])
        self.assertEqual(found.status, "PASS", found.lines)
        skills_dir = self.root / ".claude/skills"
        placed = {p.name for p in skills_dir.iterdir()}
        self.assertEqual(placed, {s.name for s in load_skills()})
        for name in placed:
            self.assertTrue((skills_dir / name / "SKILL.md").is_file())
        # The profile's incorporation frame stands too, and its
        # setup doc names the placements.
        self.assertTrue((self.root / "CLAUDE.md").is_file())
        setup = (
            self.root / "documentation/protocol/agent-claude-setup.md"
        ).read_text(encoding="utf-8")
        self.assertIn("## Placed skills", setup)
        self.assertIn("`.claude/skills/`", setup)
        # The tree's own declaration carries the placement.
        _routes, profiles = declared_routes(
            parse_routes(
                (self.root / "documentation/design/routes.yaml").read_text(encoding="utf-8")
            )
        )
        claude = next(p for p in profiles if p.name == "claude")
        self.assertEqual(claude.skills.dir, ".claude/skills")

    def test_placement_rerun_is_idempotent(self):
        build_starter(self.root, agents=["claude"])
        found = build_starter(self.root, agents=["claude"])
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["written"], 0)

    def test_edited_placement_refuses_then_force_relays(self):
        build_starter(self.root, agents=["claude"])
        placed = self.root / ".claude/skills/resolve-dupes/SKILL.md"
        placed.write_text(
            placed.read_text(encoding="utf-8") + "\nA hand edit.\n",
            encoding="utf-8",
        )
        found = build_starter(self.root, agents=["claude"])
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["error"], "files-differ")
        self.assertIn(
            ".claude/skills/resolve-dupes/SKILL.md",
            "\n".join(found.lines),
        )
        found = build_starter(self.root, agents=["claude"], force=True)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertNotIn("A hand edit.", placed.read_text(encoding="utf-8"))

    def test_no_profile_no_placements(self):
        found = build_starter(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertFalse((self.root / ".claude").exists())
        self.assertFalse((self.root / ".grok").exists())
        drift = check_route_drift(self.root)
        self.assertEqual(drift.status, "INFO", drift.lines)

    def test_deleted_placement_is_missing_to_the_drift_check(self):
        build_starter(self.root, agents=["grok-build"])
        (self.root / ".grok/skills/resolve-dupes/SKILL.md").unlink()
        found = check_route_drift(self.root)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["missing"], 1)
        self.assertIn(
            "the grok-build profile's placed skill resolve-dupes",
            "\n".join(found.lines),
        )


if __name__ == "__main__":
    unittest.main()

from posturekit import *  # noqa: F401,F403
import tempfile
import unittest
from gameright.core import cli, scenarioprofile, skills
from gameright.core.found import _git
from gameright.core.statuspacket import build_packet
from posturekit import make_tree, notes, run_cli


class StandDownTests(unittest.TestCase):
    def setUp(self):
        self._logs = tempfile.TemporaryDirectory()
        self.addCleanup(self._logs.cleanup)

    def tree(self, posture, extra=None):
        files = {
            "SETUP_NOTES.md": notes(posture),
            # A documentation/design/ folder is the project marker the
            # root resolution reads the tree by.
            "documentation/design/status.yaml": "requesters: {}\n",
        }
        files.update(extra or {})
        tmp, root = make_tree(files)
        self.addCleanup(tmp.cleanup)
        return root

    def test_claims_sweep_stands_down_under_local_git(self):
        root = self.tree(
            scenarioprofile.Posture("local-git", False),
            {"documentation/design/status.yaml": "requesters: {}\n"},
        )
        _code, lines = run_cli(
            ["status", "claims-sweep", "--repo", "acme/widgets"],
            root, self._logs.name,
        )
        text = "\n".join(lines)
        self.assertIn("stands down", text)
        self.assertIn("local-git", text)
        self.assertIn("RESULT INFO", text)

    def test_setup_ci_stands_down_by_name_under_local_git(self):
        root = self.tree(scenarioprofile.Posture("local-git", False))
        _code, lines = run_cli(["setup", "ci", "--check"], root, self._logs.name)
        text = "\n".join(lines)
        self.assertIn("stands down", text)
        self.assertIn("GitHub Actions", text)
        self.assertIn("RESULT INFO", text)

    def test_changelog_land_stands_down_under_none(self):
        root = self.tree(scenarioprofile.Posture("none", False))
        _code, lines = run_cli(
            ["doc", "changelog", "land", "--base-ref", "origin/main"],
            root, self._logs.name,
        )
        text = "\n".join(lines)
        self.assertIn("stands down", text)
        self.assertIn("source control is off", text)

    def test_surface_sweep_stands_down_under_none(self):
        root = self.tree(scenarioprofile.Posture("none", False))
        _code, lines = run_cli(
            ["sweep", "surface", "--repo", "acme/widgets",
             "--patterns", "patterns.txt"],
            root, self._logs.name,
        )
        self.assertIn("stands down", "\n".join(lines))

    def test_the_git_seam_degrades_under_none(self):
        root = self.tree(scenarioprofile.Posture("none", False))
        code, _out, err = _git(root, "status")
        self.assertEqual(code, 1)
        self.assertIn("posture (none", err)

    def test_read_only_claim_stands_down(self):
        root = self.tree(
            scenarioprofile.Posture("github", True),
            {"documentation/design/status.yaml": "requesters: {}\n"},
        )
        _code, lines = run_cli(
            ["status", "claim", "--repo", "acme/widgets",
             "--issue", "1", "--agent", "witness"],
            root, self._logs.name,
        )
        text = "\n".join(lines)
        self.assertIn("stands down", text)
        self.assertIn("read-only", text)


class PacketPostureTests(unittest.TestCase):
    CONFIG = (
        "repos:\n  - acme/widgets\n  - ../other-tree\n"
        "requesters:\n  hub:\n    repos:\n"
        "      - acme/widgets\n      - ../other-tree\n"
    )

    def tree(self, posture):
        tmp, root = make_tree({
            "SETUP_NOTES.md": notes(posture),
            "documentation/design/status.yaml": self.CONFIG,
        })
        self.addCleanup(tmp.cleanup)
        return root

    def test_pool_accepts_a_path_only_entry(self):
        from gameright.core.statuspacket import load_config

        root = self.tree(scenarioprofile.DEFAULT_POSTURE)
        config, problems = load_config(root)
        self.assertEqual(problems, [])
        self.assertIn("../other-tree", config.repos)

    def test_local_git_degrades_every_board_section(self):
        root = self.tree(scenarioprofile.Posture("local-git", False))
        found, packet = build_packet(root, requester="hub", dry_run=True)
        self.assertIsNotNone(packet)
        self.assertEqual(packet["posture"]["source_control"], "local-git")
        for section in packet["repos"]:
            self.assertEqual(section["read"], "posture")
        self.assertTrue(
            any("posture: source control local-git" in line
                for line in found.lines)
        )

    def test_a_path_entry_degrades_under_github_too(self):
        root = self.tree(scenarioprofile.DEFAULT_POSTURE)
        _found, packet = build_packet(root, requester="hub", dry_run=True)
        self.assertIsNotNone(packet)
        by_repo = {s["repo"]: s for s in packet["repos"]}
        self.assertEqual(by_repo["../other-tree"]["read"], "posture")
        self.assertIn(
            "names a path", by_repo["../other-tree"]["problem"])

    def test_read_only_makes_the_packet_a_dry_run(self):
        root = self.tree(scenarioprofile.Posture("github", True))
        found, packet = build_packet(root, requester="hub")
        self.assertIsNotNone(packet)
        self.assertEqual(found.fields["packet"], "")
        self.assertEqual(found.fields["advanced"], 0)
        self.assertTrue(
            any("read-only posture is on" in line
                for line in found.lines)
        )
        self.assertFalse((root / "status-packet.json").exists())


class InstructionPostureTests(unittest.TestCase):
    def tree(self, posture):
        tmp, root = make_tree({"SETUP_NOTES.md": notes(posture)})
        self.addCleanup(tmp.cleanup)
        return root

    def test_github_skills_headed_under_local_git_and_none(self):
        for state in ("local-git", "none"):
            root = self.tree(scenarioprofile.Posture(state, False))
            heading = skills.posture_heading("verify-and-merge", root)
            self.assertTrue(heading, state)
            self.assertIn(state, heading[0])
            heading = skills.posture_heading("scope-work-item", root)
            self.assertTrue(heading, state)

    def test_no_heading_under_github(self):
        root = self.tree(scenarioprofile.DEFAULT_POSTURE)
        self.assertEqual(
            skills.posture_heading("verify-and-merge", root), [])

    def test_the_git_skill_is_headed_only_under_none(self):
        local = self.tree(scenarioprofile.Posture("local-git", False))
        self.assertEqual(
            skills.posture_heading("write-changelog-entry", local), [])
        none = self.tree(scenarioprofile.Posture("none", False))
        self.assertTrue(
            skills.posture_heading("write-changelog-entry", none))

    def test_an_ungoverned_skill_is_never_headed(self):
        root = self.tree(scenarioprofile.Posture("none", False))
        self.assertEqual(skills.posture_heading("write-tests", root), [])

"""The source-control posture witnesses (issue #944).

The pins, from the census on the issue: fixture trees in
each state (github / local-git / none, and read-only);
governed handlers run against them assert the stand-down
lines; local surfaces keep working; the packet degrades
per repo and accepts path-only pool entries; the
instruction serving surface heads a governed skill with
its stand-down notice under the states that disable it
and not under github; and the end-to-end witness — a
`none` tree laid down by the starter runs its local
surfaces while every governed surface stands down by
name.
"""
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import cli, scenarioprofile, skills
from gameright.core.found import _git
from gameright.core.registry import GROUP_NAMES, load_registry
from gameright.core.starter import build_starter
from gameright.core.statuspacket import build_packet


def _full_surface() -> bool:
    """Every built-in toolset installed (the full-install CI
    job): the starter itself refuses without the doc
    toolset, so the end-to-end witness stands only there —
    the step-7 independence legs run each package's suite
    alone (the full-surface guard's stated convention)."""
    groups = {c.group for c in load_registry().commands()}
    return set(GROUP_NAMES) <= groups


requires_full_surface = unittest.skipUnless(
    _full_surface(), "needs every toolset installed (full-install job)"
)


def make_tree(files):
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp, root


def notes(posture):
    return (
        "# Setup notes\n\n## Scenario\n\n"
        + scenarioprofile.render_block("shared", "2026-12-17", posture)
        + "\n"
    )


def run_cli(argv, cwd, log_root):
    stream = io.StringIO()
    old = os.getcwd()
    os.chdir(cwd)
    try:
        code = cli.main(argv, stream=stream, log_root=Path(log_root))
    finally:
        os.chdir(old)
    return code, stream.getvalue().splitlines()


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


@requires_full_surface
class NoneTreeEndToEndTests(unittest.TestCase):
    """The issue's named witness: a tree with the toggle
    off runs its local surfaces end to end with every
    governed surface stood down by name."""

    def setUp(self):
        self._logs = tempfile.TemporaryDirectory()
        self.addCleanup(self._logs.cleanup)
        tmp, root = make_tree({})
        self.addCleanup(tmp.cleanup)
        self.root = root
        found = build_starter(root, source_control="none")
        self.assertEqual(found.status, "PASS")

    def test_the_laydown_rendered_no_ci_workflows(self):
        # Issue #1124: the generation phase stands down
        # with the rest — a none tree laid down by the
        # starter carries no GitHub-shaped workflow files.
        for rel in (
            ".github/workflows/gameright.yml",
            ".github/workflows/gameright-autorender.yml",
        ):
            self.assertFalse((self.root / rel).exists(), rel)

    def test_local_surfaces_run(self):
        _code, lines = run_cli(
            ["doc", "changelog", "check"], self.root, self._logs.name)
        self.assertIn("RESULT", "\n".join(lines))
        self.assertNotIn("stands down", "\n".join(lines))
        _code, lines = run_cli(
            ["doc", "skills"], self.root, self._logs.name)
        self.assertIn("Bundled agent skills", "\n".join(lines))

    def test_governed_surfaces_stand_down_by_name(self):
        for argv in (
            ["setup", "ci", "--check"],
            ["doc", "changelog", "land", "--base-ref", "origin/main"],
            ["look", "changed"],
        ):
            _code, lines = run_cli(argv, self.root, self._logs.name)
            self.assertIn("stands down", "\n".join(lines), argv)

    def test_no_shipped_instruction_directs_a_stood_down_act(self):
        _code, lines = run_cli(
            ["doc", "skills", "verify-and-merge"],
            self.root, self._logs.name,
        )
        self.assertIn("posture notice", "\n".join(lines))
        self.assertIn("does not run", "\n".join(lines))


if __name__ == "__main__":
    unittest.main()

from ciprovisionkit import *  # noqa: F401,F403
import unittest
from pathlib import Path
from gameright.core import platformfact
from gameright.core.ciprovision import (
    EMPTY_PROVISIONING,
    GODOT_VERSION,
    Provisioning,
    provisioning_field,
    provisioning_head,
    provisioning_note,
    provisioning_steps,
    read_provisioning,
)
from gameright.core.cisetup import (
    WORKFLOW_REL,
    build_ci,
    regenerate_workflows,
    render_workflow,
)
from test_cisetup import ALL_SURFACES, make_tree
from ciprovisionkit import SPEC, bundled, manifest


class DerivationTests(unittest.TestCase):
    def test_the_home_trees_aggregate_derives_the_reference_set(self):
        # The standing tree's own shape, trimmed to the
        # programs: media's ffmpeg/ffprobe, godot-shot's
        # tesseract and viewer, the godot toolsets' godot
        # and xvfb-run, media's fc-match — the derivation
        # reads the apt set the provisioned tests job
        # installs, the Godot pin, and viewer unprovisioned.
        files = {
            "deps.toml": manifest(
                ("git", "program", True, '"git"'),
                ("godot", "program", False, '"godot"'),
            ),
            **bundled(
                "packages/gameright-media/src/gameright/media",
                ("ffmpeg", "program", True, '"ffmpeg"'),
                ("ffprobe", "program", True, '"ffprobe"'),
                ("fc-match", "program", False, '"fc-match"'),
                ("pillow", "python-module", False, ""),
            ),
            **bundled(
                "packages/gameright-godot-shot/src/gameright/godot_shot",
                ("godot", "program", True, '"godot"'),
                ("tesseract", "program", True, '"tesseract"'),
                ("xvfb-run", "program", False, '"xvfb-run"'),
                ("viewer", "program", False, '"xdg-open", "open"'),
            ),
        }
        with make_tree(files) as root:
            spec, problems = read_provisioning(Path(root))
        self.assertEqual(problems, [])
        self.assertEqual(spec, SPEC)

    def test_a_tree_declaring_nothing_provisions_nothing(self):
        with make_tree({}) as root:
            spec, problems = read_provisioning(Path(root))
        self.assertEqual(problems, [])
        self.assertEqual(spec, EMPTY_PROVISIONING)
        self.assertFalse(spec.steps_stand)

    def test_stock_and_module_deps_earn_no_steps(self):
        files = {
            "deps.toml": manifest(
                ("git", "program", True, '"git"'),
                ("gh", "program", False, '"gh"'),
                ("pillow", "python-module", False, ""),
            )
        }
        with make_tree(files) as root:
            spec, problems = read_provisioning(Path(root))
        self.assertEqual(problems, [])
        self.assertEqual(spec, EMPTY_PROVISIONING)

    def test_a_tree_carrying_requirements_derives_their_install(self):
        # Issue #1435: the requirements file's standing
        # at the root is the declaration — a tree with
        # no deps manifest at all still derives the
        # install, because the gap is the file's, not
        # the aggregate's.
        with make_tree({"requirements.txt": "PyYAML>=6\n"}) as root:
            spec, problems = read_provisioning(Path(root))
        self.assertEqual(problems, [])
        self.assertEqual(spec.requirements, "requirements.txt")
        self.assertTrue(spec.steps_stand)
        self.assertEqual(spec.apt_packages, ())
        self.assertIsNone(spec.godot_version)

    def test_requirements_derive_beside_the_aggregate(self):
        files = {
            "deps.toml": manifest(
                ("ffmpeg", "program", True, '"ffmpeg"'),
            ),
            "requirements.txt": "PyYAML>=6\nPillow>=10\n",
        }
        with make_tree(files) as root:
            spec, problems = read_provisioning(Path(root))
        self.assertEqual(problems, [])
        self.assertEqual(spec.apt_packages, ("ffmpeg",))
        self.assertEqual(spec.requirements, "requirements.txt")

    def test_a_required_program_without_a_recipe_refuses(self):
        files = {
            "deps.toml": manifest(
                ("frobnicate", "program", True, '"frobnicate"'),
            )
        }
        with make_tree(files) as root:
            spec, problems = read_provisioning(Path(root))
        self.assertIsNone(spec)
        self.assertEqual(len(problems), 1)
        self.assertIn("frobnicate", problems[0])
        self.assertIn("no provisioning recipe", problems[0])

    def test_a_disagreeing_aggregate_refuses_in_plain_words(self):
        files = {
            "deps.toml": manifest(
                ("git", "program", True, '"git"'),
            ),
            **bundled(
                "packages/gameright-x/src/gameright/x",
                ("git", "program", True, '"git", "git-alias"'),
            ),
        }
        with make_tree(files) as root:
            spec, problems = read_provisioning(Path(root))
        self.assertIsNone(spec)
        self.assertEqual(len(problems), 1)
        self.assertIn("git", problems[0])

    def test_an_unreadable_manifest_is_a_problem(self):
        with make_tree({"deps.toml": "not [valid toml"}) as root:
            spec, problems = read_provisioning(Path(root))
        self.assertIsNone(spec)
        self.assertEqual(len(problems), 1)

    def test_the_derivation_carries_the_trees_recorded_platform(self):
        # Issue #946: the provisioning's platform is the
        # tree's recorded fact — a tree whose SETUP_NOTES
        # carries a windows platform block derives a
        # windows provisioning; no block, the linux form.
        files = {
            "deps.toml": manifest(
                ("ffmpeg", "program", True, '"ffmpeg"'),
            ),
        }
        with make_tree(files) as root:
            spec, problems = read_provisioning(Path(root))
            self.assertEqual(problems, [])
            self.assertEqual(spec.platform, "linux")
            platformfact.write_block(
                Path(root) / "SETUP_NOTES.md", "windows", "2026-12-17")
            spec, problems = read_provisioning(Path(root))
            self.assertEqual(problems, [])
            self.assertEqual(spec.platform, "windows")


class PlatformGenerationTests(unittest.TestCase):
    """Issue #946: generation follows the tree's recorded
    platform — a windows tree's workflow stands its jobs
    on the windows runner with the bash stated form, and
    a platform with no stated runner form refuses
    generation in plain words, writing nothing."""

    def test_a_windows_tree_generates_the_windows_form(self):
        with make_tree({"CHANGELOG.md": "# Changelog\n"}) as root:
            platformfact.write_block(
                Path(root) / "SETUP_NOTES.md", "windows", "2026-12-17")
            found = build_ci(Path(root))
            self.assertEqual(found.status, "PASS", found.lines)
            text = (Path(root) / WORKFLOW_REL).read_text(encoding="utf-8")
        self.assertIn("runs-on: windows-latest", text)
        self.assertNotIn("ubuntu-latest", text)
        self.assertIn("shell: bash", text)

    def test_a_macos_tree_generates_the_macos_form(self):
        with make_tree({"CHANGELOG.md": "# Changelog\n"}) as root:
            platformfact.write_block(
                Path(root) / "SETUP_NOTES.md", "macos", "2026-12-17")
            found = build_ci(Path(root))
            self.assertEqual(found.status, "PASS", found.lines)
            text = (Path(root) / WORKFLOW_REL).read_text(encoding="utf-8")
        self.assertIn("runs-on: macos-latest", text)
        self.assertNotIn("ubuntu-latest", text)
        self.assertNotIn("windows-latest", text)
        self.assertNotIn("shell: bash", text)
        self.assertNotIn("sha512sum", text)

    def test_an_unnamed_platform_refuses_generation(self):
        with make_tree({}) as root:
            platformfact.write_block(
                Path(root) / "SETUP_NOTES.md", "freebsd13", "2026-12-17")
            found = build_ci(Path(root))
            self.assertEqual(found.status, "FAIL")
            self.assertIn("freebsd13", "\n".join(found.lines))
            self.assertFalse((Path(root) / WORKFLOW_REL).exists())

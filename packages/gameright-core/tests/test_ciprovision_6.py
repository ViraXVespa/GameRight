from ciprovisionkit import *  # noqa: F401,F403
import unittest
from pathlib import Path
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
from gameright.core.cideviations import DECLARATIONS_REL
from gameright.core.cisetup import (
    WORKFLOW_REL,
    build_ci,
    regenerate_workflows,
    render_workflow,
)
from test_cisetup import ALL_SURFACES, make_tree
from ciprovisionkit import manifest


class BuildCiTests(unittest.TestCase):
    def test_build_ci_wires_the_provisioning_and_names_it(self):
        files = {
            "CHANGELOG.md": "# Changelog\n",
            "changelog/unreleased/.gitkeep": "",
            "tests/test_sample.py": "import unittest\n",
            "deps.toml": manifest(
                ("ffmpeg", "program", True, '"ffmpeg"'),
                ("godot", "program", True, '"godot"'),
                ("viewer", "program", False, '"xdg-open", "open"'),
            ),
        }
        with make_tree(files) as root:
            found = build_ci(Path(root))
            text = (Path(root) / WORKFLOW_REL).read_text(
                encoding="utf-8"
            )
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(
            found.fields["provisioning"],
            f"apt=ffmpeg;godot={GODOT_VERSION};unprovisioned=viewer",
        )
        self.assertIn("apt-get install", text)
        self.assertIn("godotengine/godot/releases", text)
        self.assertTrue(
            any(
                "affected-tests: the job provisions" in line
                for line in found.lines
            ),
            found.lines,
        )

    # Issue #1435's consumer shape, DepthDriver's: a
    # suite that imports its declared requirements, the
    # requirements file at the root, and no deps
    # manifest at all — the tree the generated job
    # could not run at the adoption (DD #2478).
    CONSUMER_FILES = {
        "CHANGELOG.md": "# Changelog\n",
        "changelog/unreleased/.gitkeep": "",
        "design/roadmap.yaml": "milestones: []\n",
        "design/code-map.md": "# Code map\n",
        "tests/test_sample.py": "import unittest\n",
        "requirements.txt": "PyYAML>=6\nPillow>=10\n",
    }

    # The declaration DepthDriver carries under GR
    # #846, in its shape: the job removed, its reason
    # the missing requirements install.
    CONSUMER_DECLARATION = (
        "[[deviation]]\n"
        'job = "affected-tests"\n'
        'action = "removed"\n'
        'reason = "the generated job runs the tree\'s affected '
        "unit tests but never installs the tree's declared "
        'Python requirements (requirements.txt)"\n'
    )

    def test_build_ci_installs_a_consumers_declared_requirements(self):
        with make_tree(self.CONSUMER_FILES) as root:
            found = build_ci(Path(root))
            text = (Path(root) / WORKFLOW_REL).read_text(
                encoding="utf-8"
            )
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(
            found.fields["provisioning"], "requirements=requirements.txt"
        )
        self.assertIn(
            "Install the tree's declared Python requirements "
            "(requirements.txt)",
            text,
        )
        self.assertIn("python3 -m pip install -r requirements.txt", text)
        self.assertTrue(
            any(
                "requirements.txt" in line
                and "affected-tests: the job provisions" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_the_cured_job_reads_clean_under_the_check(self):
        # The check judges the result: the generated
        # file carrying the step is what the tree and
        # the generator agree on.
        with make_tree(self.CONSUMER_FILES) as root:
            self.assertEqual(build_ci(Path(root)).status, "PASS")
            found = build_ci(Path(root), check=True)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_a_standing_removal_over_the_cured_job_reads_stale(self):
        # The acceptance's retirement: the consumer
        # takes the cured job back — it stands in the
        # installed file, carrying the requirements
        # install — and the declaration that removed it
        # reads as the stale declaration it then is, in
        # the mechanism's own named form (GR #846).
        files = {
            **self.CONSUMER_FILES,
            DECLARATIONS_REL: self.CONSUMER_DECLARATION,
        }
        with make_tree(files) as root:
            self.assertEqual(build_ci(Path(root)).status, "PASS")
            found = build_ci(Path(root), check=True)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields.get("error"), "deviation-stale")
        self.assertTrue(
            any(
                "not in effect" in line and "affected-tests" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_the_same_declaration_with_the_job_removed_reads_clean(self):
        # The state before the retirement: the job
        # stands removed under its declaration — the
        # regeneration's deviated render (issue #1412)
        # is the act that removes it — and the read
        # names the declaration in effect: the cure
        # does not break a standing consumer's read
        # before they retire the declaration.
        with make_tree(self.CONSUMER_FILES) as root:
            self.assertEqual(build_ci(Path(root)).status, "PASS")
            (Path(root) / DECLARATIONS_REL).write_text(
                self.CONSUMER_DECLARATION, encoding="utf-8"
            )
            self.assertEqual(
                regenerate_workflows(Path(root)).status, "PASS"
            )
            text = (Path(root) / WORKFLOW_REL).read_text(
                encoding="utf-8"
            )
            self.assertNotIn("\n  affected-tests:", text)
            found = build_ci(Path(root), check=True)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue(
            any("declared:" in line for line in found.lines),
            found.lines,
        )


if __name__ == "__main__":
    unittest.main()

from ciformkit import *  # noqa: F401,F403
import unittest
from pathlib import Path
from gameright.core import __version__
from gameright.core.cisetup import (
    WORKFLOW_REL,
    build_ci,
    job_surfaces,
    regenerate_workflows,
    render_workflow,
)
from test_cisetup import ALL_SURFACES, FULL_TREE_FILES, job_names, make_tree, run_values
from ciformkit import COUPLED_FILES, FORM, GUARDS, ROOT_FIRST_FILES


class BuildFormTests(unittest.TestCase):
    def test_build_writes_the_coupled_gated_render(self):
        with make_tree(COUPLED_FILES) as root:
            found = build_ci(Path(root))
            written = (Path(root) / WORKFLOW_REL).read_text(encoding="utf-8")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["form"], "coupled")
        self.assertEqual(found.fields["gated"], "roadmap,code-map,file-cap")
        self.assertEqual(
            written,
            render_workflow(
                ALL_SURFACES + ["workflows"], __version__, FORM, GUARDS,
                verify=True,
            ),
        )
        report = "\n".join(found.lines)
        self.assertIn("coupled form:", report)
        self.assertIn("guard gate:", report)

    def test_check_reads_the_written_form_as_no_drift(self):
        with make_tree(COUPLED_FILES) as root:
            self.assertEqual(build_ci(Path(root)).status, "PASS")
            checked = build_ci(Path(root), check=True)
        self.assertEqual(checked.status, "PASS")

    def test_published_render_standing_in_a_coupled_tree_is_drift(self):
        with make_tree(COUPLED_FILES) as root:
            standing = render_workflow(ALL_SURFACES, __version__)
            target = Path(root) / WORKFLOW_REL
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(standing, encoding="utf-8")
            checked = build_ci(Path(root), check=True)
        self.assertEqual(checked.status, "FAIL")
        self.assertEqual(checked.fields["error"], "workflow-stale")

    def test_broken_declaration_blocks_the_build(self):
        files = {k: v for k, v in COUPLED_FILES.items() if k != "tools/coupling.py"}
        with make_tree(files) as root:
            found = build_ci(Path(root))
            self.assertFalse((Path(root) / WORKFLOW_REL).exists())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "surfaces-unreadable")

    def test_regeneration_keeps_the_root_first_form(self):
        # Issue #849: the drift surfaces judge the root-first
        # render clean — a regeneration of the tree that
        # declares "." first stands byte-for-byte.
        with make_tree(ROOT_FIRST_FILES) as root:
            self.assertEqual(build_ci(Path(root)).status, "PASS")
            found = regenerate_workflows(Path(root))
            written = (Path(root) / WORKFLOW_REL).read_text(
                encoding="utf-8"
            )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["changed"], 0)
        self.assertEqual(found.fields["form"], "coupled")
        self.assertIn("pip show gameright |", written)
        self.assertNotIn("pip show .", written)

    def test_regeneration_keeps_the_form(self):
        with make_tree(COUPLED_FILES) as root:
            self.assertEqual(build_ci(Path(root)).status, "PASS")
            found = regenerate_workflows(Path(root))
            written = (Path(root) / WORKFLOW_REL).read_text(encoding="utf-8")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["changed"], 0)
        self.assertEqual(found.fields["form"], "coupled")
        self.assertEqual(
            written,
            render_workflow(
                ALL_SURFACES + ["workflows"], __version__, FORM, GUARDS,
                verify=True,
            ),
        )
        self.assertIn("Install gameright (coupled tree)", written)
        self.assertNotIn("pip install gameright", written)

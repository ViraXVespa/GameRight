from cisetupkit import *  # noqa: F401,F403
import unittest
from pathlib import Path
from gameright.core.cisetup import (
    AUTORENDER_WORKFLOW_REL,
    WORKFLOW_REL,
    build_ci,
    detect_surfaces,
    discover_default_branch,
    job_surfaces,
    regenerate_workflows,
    render_workflow,
    renderable_surfaces,
)
from cisetupkit import FULL_TREE_FILES, make_tree


class WorkflowsSurface_part2:
    def test_regeneration_creates_no_autorender_file(self):
        # Issue #1308: the auto-render workflow's authoring
        # role is retired — no generation produces the file,
        # the regeneration included.
        with make_tree(FULL_TREE_FILES) as root:
            build_ci(Path(root))
            checks = Path(root) / WORKFLOW_REL
            checks.write_text("name: Stale\n", encoding="utf-8")
            found = regenerate_workflows(Path(root))
            self.assertEqual(found.status, "PASS", found.lines)
            self.assertFalse((Path(root) / AUTORENDER_WORKFLOW_REL).exists())


if __name__ == "__main__":
    unittest.main()

"""The Pages workflow uploads once and retries the deploy (GR #1847)."""

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "pages.yml"


class PagesWorkflowTests(unittest.TestCase):
    def test_one_upload_and_a_bounded_deploy_retry(self):
        text = WORKFLOW.read_text(encoding="utf-8")
        self.assertEqual(
            text.count("uses: actions/upload-pages-artifact@"), 1)
        self.assertEqual(text.count("uses: actions/deploy-pages@"), 4)
        self.assertIn("run: sleep 5\n", text)
        self.assertIn("run: sleep 20\n", text)
        self.assertIn("run: sleep 60\n", text)
        self.assertIn("steps.deployment.outcome == 'failure'", text)
        self.assertIn(
            "steps.deployment_retry_1.outcome == 'failure'", text)
        self.assertIn(
            "steps.deployment_retry_2.outcome == 'failure'", text)
        self.assertNotIn("upload-pages-artifact@v5", text)
        self.assertNotIn("deploy-pages@v5", text)

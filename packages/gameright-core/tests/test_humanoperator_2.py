from humanoperatorkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.core.routedrift import check_route_drift
from gameright.core.starter import build_starter
from humanoperatorkit import DOC_AVAILABLE


@unittest.skipUnless(DOC_AVAILABLE, "the doc toolset is not installed")
class StarterLayDownTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def _lay_down(self, **kwargs):
        found = build_starter(self.root, **kwargs)
        self.assertEqual(found.status, "PASS", found.lines)
        return found

    def test_human_example_lays_down_an_operator_doc(self):
        self._lay_down(agents=["human-operator"])
        operator_doc = self.root / "documentation/protocol/operator-human-operator.md"
        self.assertTrue(operator_doc.is_file())
        self.assertFalse(
            (self.root / "documentation/protocol/agent-human-operator-setup.md").is_file()
        )
        text = operator_doc.read_text(encoding="utf-8")
        self.assertIn("You are the operator", text)
        declaration = (self.root / "documentation/design/routes.yaml").read_text(
            encoding="utf-8"
        )
        self.assertIn("operator: human", declaration)
        agents = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("You, the human operator (human-operator, Local)",
                      agents)
        index = (self.root / "documentation/protocol/README.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("documentation/protocol/operator-human-operator.md", index)

    def test_laid_down_human_tree_is_drift_current(self):
        self._lay_down(agents=["human-operator"])
        found = check_route_drift(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["drifted"], 0)
        self.assertEqual(found.fields["missing"], 0)

    def test_hand_edit_of_the_operator_doc_is_drift(self):
        self._lay_down(agents=["human-operator"])
        path = self.root / "documentation/protocol/operator-human-operator.md"
        text = path.read_text(encoding="utf-8")
        path.write_text(
            text.replace("You are the operator", "You are the boss"),
            encoding="utf-8",
        )
        found = check_route_drift(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "route-surface-stale")
        self.assertIn(
            "documentation/protocol/operator-human-operator.md differs",
            "\n".join(found.lines),
        )

    def test_operator_file_without_a_declaration_is_a_leftover(self):
        protocol = self.root / "protocol"
        protocol.mkdir(parents=True)
        (protocol / "operator-hand.md").write_text(
            "# Operating as hand\n", encoding="utf-8"
        )
        found = check_route_drift(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "route-surface-leftover")
        self.assertIn(
            "protocol/operator-hand.md stands in the tree",
            "\n".join(found.lines),
        )


if __name__ == "__main__":
    unittest.main()

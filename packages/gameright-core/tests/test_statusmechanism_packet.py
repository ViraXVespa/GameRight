from statusmechanismkit import *  # noqa: F401,F403
import json
import unittest
from gameright.core import definitions, found, mcp, platformfact, statusmechanism, statuspacket, statustool
from gameright.core.statusmechanism import (
    compute_section,
    extract_references,
    parse_next_steps,
    resolve_references,
    run_mechanism_check,
)
from gameright.core.statuspacket import build_packet
from gameright.core.statusreport import build_report
from statusmechanismkit import CHECKPOINT, CONFIG, FakeGh, NOW, QUEUE_LIVE, REPORT_CHECKPOINT, WORKERS_LIVE, fake_substrates, issue, make_tree, patched, pr, report_tree


class PacketSectionTests(unittest.TestCase):
    def test_plain_packet_carries_no_section(self):
        tmp, root = make_tree({"design/status.yaml": CONFIG})
        self.addCleanup(tmp.cleanup)
        gh_patch, path_patch, pypi_patch = patched(FakeGh())
        with gh_patch, path_patch, pypi_patch:
            _found, packet = build_packet(root, requester="hub", now=NOW)
        self.assertNotIn("mechanisms", packet)

    def test_packet_with_steps_carries_the_section(self):
        tmp, root = make_tree({"design/status.yaml": CONFIG})
        self.addCleanup(tmp.cleanup)
        gh = FakeGh(prs={"acme/widgets": [pr(10)]})
        steps = parse_next_steps(CHECKPOINT)
        subs = fake_substrates(
            {"queue-status": QUEUE_LIVE[1:], "worker-list": WORKERS_LIVE[1:]}
        )
        gh_patch, path_patch, pypi_patch = patched(gh)
        with gh_patch, path_patch, pypi_patch, subs:
            _found, packet = build_packet(
                root, requester="hub", now=NOW, next_steps=steps
            )
        section = packet["mechanisms"]
        self.assertEqual(section["state"], "sound")
        self.assertEqual(
            [s["verdict"] for s in section["steps"]],
            ["ok", "human-gated"],
        )
        json.dumps(packet)  # the section is packet-shaped: JSON-safe

    def test_report_renders_the_gate_and_carries_its_fields(self):
        tmp, root = report_tree()
        self.addCleanup(tmp.cleanup)
        gh = FakeGh(
            issues={"acme/widgets": [issue(3)]},
            prs={"acme/widgets": [pr(10)]},
        )
        gh_patch, path_patch, pypi_patch = patched(gh)
        with gh_patch, path_patch, pypi_patch:
            found, text = build_report(root, requester="hub", now=NOW)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["mechanism_check"], "sound")
        self.assertEqual(found.fields["mechanism_problems"], 0)
        self.assertIn("Next-step check:", text)
        self.assertIn("not verified", text)

    def test_report_names_a_defective_step(self):
        checkpoint = REPORT_CHECKPOINT.replace(
            "the running worker advances PR #10 toward merge",
            "wrap up the loose ends",
        )
        tmp, root = report_tree(checkpoint=checkpoint)
        self.addCleanup(tmp.cleanup)
        gh = FakeGh(
            issues={"acme/widgets": [issue(3)]},
            prs={"acme/widgets": [pr(10)]},
        )
        gh_patch, path_patch, pypi_patch = patched(gh)
        with gh_patch, path_patch, pypi_patch:
            found, text = build_report(root, requester="hub", now=NOW)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["mechanism_check"], "defective")
        self.assertEqual(found.fields["mechanism_problems"], 1)
        self.assertIn("mechanism-less", text)


if __name__ == "__main__":
    unittest.main()

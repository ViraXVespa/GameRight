from statuspacketkit import *  # noqa: F401,F403
import json
import unittest
from gameright.core.doclayout import tree_path
from gameright.core import definitions, found, mcp, statuspacket, statustool
from statuspacketkit import BLOB_SHA, DERIVE_BOARD_ISSUES, DERIVE_ROADMAP_SOURCE, LATER, LATER_ISO, NOW_ISO, StampGh, T0, THIRD, THIRD_ISO, WIDGET_ISSUES, WIDGET_PRS, github_api, issue, list_calls, make_tree, read_stamps, read_state, run_packet, seed_state, stamp_gh


class StampReuseCases:
    def test_a_changed_citation_rederives_and_restamps(self):
        run_packet(self.root, stamp_gh(), repos_override=["acme/widgets"])
        board = [
            (
                issue(14, state="CLOSED", closed="2026-01-17T00:00:00Z")
                if rec["number"] == 14
                else rec
            )
            for rec in DERIVE_BOARD_ISSUES
        ]
        gh = stamp_gh(issues=board, activity=[board[3]])
        found, packet = run_packet(
            self.root, gh, repos_override=["acme/widgets"], now=LATER
        )
        self.assertNotEqual(list_calls(gh), [])
        (section,) = packet["repos"]
        roadmap = section["roadmap"]
        self.assertNotIn("reused_stamp", roadmap["derivation"])
        self.assertFalse(roadmap["stamp"]["reused"])
        self.assertEqual(roadmap["stamp"]["run_at"], LATER_ISO)
        # open-piece's only citation closed: it derives done.
        self.assertEqual(roadmap["done"], 2)
        stamp = read_stamps(self.root)["default"]["acme/widgets"]
        self.assertEqual(stamp["run_at"], LATER_ISO)
        self.assertEqual(stamp["citations"]["14"], "CLOSED")
        self.assertEqual(stamp["items"]["open-piece"], "done")

    def test_a_moved_head_rederives(self):
        run_packet(self.root, stamp_gh(), repos_override=["acme/widgets"])
        text = DERIVE_ROADMAP_SOURCE.replace(
            "Landed piece", "Landed piece, renamed"
        )
        api = github_api(text)
        api["repos/acme/widgets/contents/design/roadmap.yaml"]["sha"] = (
            "f" * 40
        )
        gh = StampGh(
            issues={"acme/widgets": DERIVE_BOARD_ISSUES},
            prs={"acme/widgets": []},
            api=api,
            graphql_states={
                rec["number"]: rec["state"] for rec in DERIVE_BOARD_ISSUES
            },
        )
        found, packet = run_packet(
            self.root, gh, repos_override=["acme/widgets"], now=LATER
        )
        self.assertNotEqual(list_calls(gh), [])
        (section,) = packet["repos"]
        roadmap = section["roadmap"]
        self.assertNotIn("reused_stamp", roadmap["derivation"])
        self.assertEqual(roadmap["stamp"]["head"]["sha"], "f" * 40)
        stamp = read_stamps(self.root)["default"]["acme/widgets"]
        self.assertEqual(stamp["head"]["sha"], "f" * 40)
        self.assertEqual(stamp["run_at"], LATER_ISO)

    def test_a_stamped_failure_is_reused_then_paid_again_on_change(self):
        board = [rec for rec in DERIVE_BOARD_ISSUES if rec["number"] != 14]
        found, packet = run_packet(
            self.root, stamp_gh(issues=board),
            repos_override=["acme/widgets"],
        )
        (section,) = packet["repos"]
        self.assertEqual(
            section["roadmap"]["derivation"]["state"], "source-state"
        )
        stamp = read_stamps(self.root)["default"]["acme/widgets"]
        self.assertEqual(stamp["derivation"]["state"], "source-state")
        self.assertIsNone(stamp["citations"]["14"])
        # Second run, nothing changed: the failure is reused,
        # not re-paid — no list reads, and the line names both
        # the failure and the reuse.
        gh = stamp_gh(issues=board)
        found, packet = run_packet(
            self.root, gh, repos_override=["acme/widgets"], now=LATER
        )
        self.assertEqual(list_calls(gh), [])
        (section,) = packet["repos"]
        derivation = section["roadmap"]["derivation"]
        self.assertEqual(derivation["state"], "source-state")
        self.assertEqual(derivation["reused_stamp"]["run_at"], NOW_ISO)
        summary = self._summary(found)
        self.assertIn("state NOT derived:", summary)
        self.assertIn("reused", summary)
        # Third run: the missing citation lands on the board —
        # the derivation is paid again and now runs live.
        gh = stamp_gh(activity=[DERIVE_BOARD_ISSUES[3]])
        found, packet = run_packet(
            self.root, gh, repos_override=["acme/widgets"], now=THIRD
        )
        self.assertNotEqual(list_calls(gh), [])
        (section,) = packet["repos"]
        derivation = section["roadmap"]["derivation"]
        self.assertEqual(derivation["state"], "live")
        self.assertNotIn("reused_stamp", derivation)
        stamp = read_stamps(self.root)["default"]["acme/widgets"]
        self.assertEqual(stamp["run_at"], THIRD_ISO)
        self.assertEqual(stamp["citations"]["14"], "OPEN")

    def test_a_malformed_stamp_is_no_stamp(self):
        run_packet(self.root, stamp_gh(), repos_override=["acme/widgets"])
        path = tree_path(self.root, "design/status-watermarks.json")
        state = json.loads(path.read_text(encoding="utf-8"))
        state["stamps"]["default"]["acme/widgets"]["open_total"] = "many"
        path.write_text(json.dumps(state), encoding="utf-8")
        gh = stamp_gh()
        found, packet = run_packet(
            self.root, gh, repos_override=["acme/widgets"], now=LATER
        )
        self.assertEqual(found.status, "PASS")
        self.assertNotEqual(list_calls(gh), [])
        self.assertEqual(found.fields["stamps_reused"], 0)
        stamp = read_stamps(self.root)["default"]["acme/widgets"]
        self.assertEqual(stamp["open_total"], 2)

    def test_checkout_mode_stamps_and_reuses(self):
        checkout = self.root / "checkout"
        (checkout / "design").mkdir(parents=True)
        (tree_path(checkout, "design/roadmap.yaml")).write_text(
            DERIVE_ROADMAP_SOURCE, encoding="utf-8"
        )
        (tree_path(self.root, "design/status.yaml")).write_text(
            "checkouts:\n  acme/widgets: " + str(checkout) + "\n",
            encoding="utf-8",
        )

        def checkout_gh():
            return StampGh(
                issues={"acme/widgets": WIDGET_ISSUES},
                prs={"acme/widgets": WIDGET_PRS},
                api=github_api(),
                graphql_states={},
            )

        found, packet = run_packet(
            self.root, checkout_gh(), repos_override=["acme/widgets"]
        )
        (section,) = packet["repos"]
        self.assertEqual(
            section["roadmap"]["derivation"]["state"], "source-state"
        )
        stamp = read_stamps(self.root)["default"]["acme/widgets"]
        self.assertEqual(stamp["head"]["source"], "checkout")
        self.assertIn("text_sha256", stamp["head"])
        gh = checkout_gh()
        found, packet = run_packet(
            self.root, gh, repos_override=["acme/widgets"], now=LATER
        )
        self.assertEqual(list_calls(gh), [])
        (section,) = packet["repos"]
        derivation = section["roadmap"]["derivation"]
        self.assertEqual(derivation["state"], "source-state")
        self.assertEqual(
            derivation["reused_stamp"]["head"], "checkout unversioned"
        )
        self.assertEqual(found.fields["stamps_reused"], 1)

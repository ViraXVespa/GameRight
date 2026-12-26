from flowreviewkit import *  # noqa: F401,F403
import hashlib
import tempfile
import unittest
from flowreviewkit import APPROVE, DIFF, PATCH, ROUTES_ENGINE_ONLY, ROUTES_SAME_ONLY, built_tree, deposit, deposit_empty, deposit_nothing, record_of, review_of, run_review


class ReviewRunTests(unittest.TestCase):
    def test_seating_states_the_seat_on_the_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = built_tree(tmp)
            status, lines, fields, _record = run_review(root)
            self.assertEqual(status, "INFO", lines)
            self.assertEqual(fields["state"], "awaiting")
            self.assertEqual(fields["reviewer"], "web-reviewer")
            self.assertEqual(fields["disposition"], "opposite-route")
            entry = review_of(root)
            self.assertEqual(entry["act"], "review")
            self.assertEqual(entry["state"], "awaiting")
            self.assertEqual(entry["builder"]["profile"], "local-builder")
            self.assertEqual(entry["builder"]["route"], "local")
            seat = entry["seat"]
            self.assertEqual(seat["reviewer"], "web-reviewer")
            self.assertEqual(seat["route"], "web")
            self.assertEqual(
                seat["distance"],
                ["reach", "code", "execution", "persistence"])
            self.assertIn("greatest route distance", seat["reason"])
            judged = entry["reviews"]
            self.assertEqual(judged["step"], "implement")
            self.assertEqual(judged["attempt"], 1)
            data = DIFF.encode("utf-8")
            self.assertEqual(
                judged["diff"]["sha256"],
                hashlib.sha256(data).hexdigest())
            self.assertEqual(judged["diff"]["bytes"], len(data))
            self.assertEqual(
                entry["assignment"]["artefact"],
                "flow-runs/run1/review.md")
            body = "\n".join(lines)
            self.assertIn("opposite-route", body)
            self.assertIn("web-reviewer", body)

    def test_an_awaiting_review_rerenders_without_a_second_entry(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = built_tree(tmp)
            run_review(root)
            status, lines, fields, _record = run_review(
                root, builder_name=None)
            self.assertEqual(status, "INFO", lines)
            self.assertEqual(fields["state"], "awaiting")
            self.assertEqual(len(record_of(root)["reviews"]), 1)

    def test_an_approve_deposit_completes_the_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = built_tree(tmp)
            status, lines, fields, _record = run_review(
                root, agent_executor=deposit(APPROVE))
            self.assertEqual(status, "PASS", lines)
            self.assertEqual(fields["verdict"], "approved")
            data = APPROVE.encode("utf-8")
            self.assertEqual(
                fields["sha256"], hashlib.sha256(data).hexdigest())
            entry = review_of(root)
            self.assertEqual(entry["state"], "done")
            self.assertEqual(entry["verdict"]["form"], "approved")
            self.assertEqual(
                entry["verdict"]["artefact"]["path"],
                "flow-runs/run1/review.md")
            self.assertEqual(
                entry["verdict"]["artefact"]["sha256"],
                hashlib.sha256(data).hexdigest())

    def test_a_patch_deposit_completes_with_its_paths_named(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = built_tree(tmp)
            status, lines, fields, _record = run_review(
                root, agent_executor=deposit(PATCH))
            self.assertEqual(status, "PASS", lines)
            self.assertEqual(fields["verdict"], "patch")
            entry = review_of(root)
            self.assertEqual(entry["state"], "done")
            self.assertEqual(entry["verdict"]["form"], "patch")
            self.assertEqual(
                entry["verdict"]["paths"], ["src/receipts.py"])
            self.assertIn("a patch", "\n".join(lines))

    def test_a_done_review_reports_its_standing_verdict(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = built_tree(tmp)
            run_review(root, agent_executor=deposit(APPROVE))
            status, lines, fields, _record = run_review(
                root, builder_name=None)
            self.assertEqual(status, "PASS", lines)
            self.assertEqual(fields["state"], "done")
            self.assertEqual(fields["verdict"], "approved")
            self.assertEqual(len(record_of(root)["reviews"]), 1)

    def test_a_deposit_speaking_no_verdict_records_a_failed_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = built_tree(tmp)
            status, lines, _fields, _record = run_review(
                root, agent_executor=deposit("Looks fine to me.\n"))
            self.assertEqual(status, "FAIL", lines)
            entry = review_of(root)
            self.assertEqual(entry["state"], "failed")
            self.assertIn("neither verdict form", entry["detail"])

    def test_a_session_depositing_nothing_records_a_failed_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = built_tree(tmp)
            status, lines, _fields, _record = run_review(
                root, agent_executor=deposit_nothing)
            self.assertEqual(status, "FAIL", lines)
            entry = review_of(root)
            self.assertEqual(entry["state"], "failed")
            self.assertIn("produced no review", entry["detail"])

    def test_an_empty_deposit_records_a_failed_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = built_tree(tmp)
            status, lines, _fields, _record = run_review(
                root, agent_executor=deposit_empty)
            self.assertEqual(status, "FAIL", lines)
            entry = review_of(root)
            self.assertEqual(entry["state"], "failed")
            self.assertIn("is empty", entry["detail"])

    def test_a_vanished_diff_records_a_failed_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = built_tree(tmp)
            (root / "flow-runs" / "run1" / "diff.patch").unlink()
            status, lines, _fields, _record = run_review(root)
            self.assertEqual(status, "FAIL", lines)
            entry = review_of(root)
            self.assertEqual(entry["state"], "failed")
            self.assertIn("does not stand in the tree", entry["detail"])

    def test_the_same_engine_disposition_seats_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = built_tree(tmp, ROUTES_SAME_ONLY)
            status, lines, fields, _record = run_review(root)
            self.assertEqual(status, "INFO", lines)
            self.assertEqual(fields["disposition"], "same-engine")
            self.assertEqual(fields["reviewer"], "local-builder")
            entry = review_of(root)
            self.assertEqual(entry["seat"]["disposition"], "same-engine")
            self.assertIn("same-engine", "\n".join(lines))

    def test_the_engine_only_disposition_seats_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = built_tree(tmp, ROUTES_ENGINE_ONLY)
            status, lines, fields, _record = run_review(root)
            self.assertEqual(status, "INFO", lines)
            self.assertEqual(fields["disposition"], "opposite-engine")
            self.assertEqual(fields["reviewer"], "local-reviewer")

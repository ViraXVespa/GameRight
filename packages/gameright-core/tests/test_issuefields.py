"""The issue fields' write face (GR #3188): the
definitions resolved by name at the act, the
create-or-update choice judged on the standing the
read carries, no mutation where the value already
stands, a refusal in plain words where the account's
definitions name no such field or value — over a
doubled transport, the logic judged without the
platform.
"""
from __future__ import annotations
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core.found import issuefields  # noqa: E402

DEFS = [
    {"id": "F-priority", "name": "Priority", "options": [
        {"id": "O-critical", "name": "critical"},
        {"id": "O-high", "name": "high"},
        {"id": "O-medium", "name": "medium"},
        {"id": "O-low", "name": "low"}]},
    {"id": "F-severity", "name": "Severity", "options": [
        {"id": "O-blocker", "name": "blocker"},
        {"id": "O-major", "name": "major"}]},
]


def _read_data(standings=()):
    return {
        "user": {"issueFields": {"nodes": DEFS}},
        "repository": {"issue": {
            "id": "I-4243",
            "issueFieldValues": {"nodes": [
                {"id": f"V-{field}", "name": value,
                 "field": {"name": field}}
                for field, value in standings]},
        }},
    }


class FakeTransport:
    """The GraphQL transport, doubled: the read answers
    the specimen's standings; every call is recorded in
    order, mutations by their kind."""

    def __init__(self, standings=()):
        self.standings = standings
        self.calls: list[tuple[str, dict]] = []

    def __call__(self, query, variables):
        if "createIssueFieldValue" in query:
            self.calls.append(("create", variables))
        elif "updateIssueFieldValue" in query:
            self.calls.append(("update", variables))
        else:
            self.calls.append(("read", variables))
            return _read_data(self.standings)
        return {}


class SetFieldTests(unittest.TestCase):
    def test_an_unset_field_is_created(self):
        transport = FakeTransport()
        standing = issuefields.set_field(
            "ViraXVespa/GameRight", 4243, "Priority", "high",
            graphql=transport)
        self.assertEqual(standing, "high")
        self.assertEqual(
            [kind for kind, _ in transport.calls],
            ["read", "create"])
        create = transport.calls[1][1]
        self.assertEqual(create["issue"], "I-4243")
        self.assertEqual(create["field"], "F-priority")
        self.assertEqual(create["option"], "O-high")

    def test_a_standing_value_is_not_mutated(self):
        transport = FakeTransport(standings=(("Priority", "high"),))
        standing = issuefields.set_field(
            "ViraXVespa/GameRight", 4243, "Priority", "high",
            graphql=transport)
        self.assertEqual(standing, "high")
        self.assertEqual(
            [kind for kind, _ in transport.calls], ["read"])

    def test_another_standing_is_updated_in_place(self):
        # The update act names the issue and the field's
        # new value alone — no value id stands in its
        # input (the shape the platform's schema carries,
        # proved live on the course's specimen).
        transport = FakeTransport(standings=(("Priority", "medium"),))
        standing = issuefields.set_field(
            "ViraXVespa/GameRight", 4243, "Priority", "critical",
            graphql=transport)
        self.assertEqual(standing, "critical")
        self.assertEqual(
            [kind for kind, _ in transport.calls],
            ["read", "update"])
        update = transport.calls[1][1]
        self.assertEqual(update["issue"], "I-4243")
        self.assertEqual(update["field"], "F-priority")
        self.assertEqual(update["option"], "O-critical")
        self.assertNotIn("value", update)

    def test_severity_resolves_its_own_definitions(self):
        transport = FakeTransport()
        standing = issuefields.set_field(
            "ViraXVespa/GameRight", 4243, "Severity", "major",
            graphql=transport)
        self.assertEqual(standing, "major")
        create = transport.calls[1][1]
        self.assertEqual(create["field"], "F-severity")
        self.assertEqual(create["option"], "O-major")

    def test_an_unnamed_value_refuses_before_any_mutation(self):
        transport = FakeTransport()
        with self.assertRaises(issuefields.FieldError) as caught:
            issuefields.set_field(
                "ViraXVespa/GameRight", 4243, "Priority", "urgent",
                graphql=transport)
        self.assertIn("no Priority field with a urgent option",
                      str(caught.exception))
        self.assertEqual(
            [kind for kind, _ in transport.calls], ["read"])

    def test_an_unnamed_field_refuses(self):
        transport = FakeTransport()
        with self.assertRaises(issuefields.FieldError):
            issuefields.set_field(
                "ViraXVespa/GameRight", 4243, "Effort", "high",
                graphql=transport)


class StandingTests(unittest.TestCase):
    def test_standing_reads_the_value_and_absence(self):
        transport = FakeTransport(standings=(("Priority", "low"),))
        self.assertEqual(
            issuefields.field_standing(
                "ViraXVespa/GameRight", 4243, "Priority",
                graphql=transport),
            "low")
        self.assertEqual(
            issuefields.field_standing(
                "ViraXVespa/GameRight", 4243, "Severity",
                graphql=transport),
            "")

    def test_a_malformed_repo_refuses(self):
        with self.assertRaises(issuefields.FieldError):
            issuefields.field_standing(
                "no-slash", 4243, "Priority",
                graphql=FakeTransport())


if __name__ == "__main__":
    unittest.main()

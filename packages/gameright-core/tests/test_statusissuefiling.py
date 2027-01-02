"""The filing form's specimens (GR #3059): the
per-unit forms validated before any write — Triage
refused by name, a kind's missing or undeclared
fields refused, Report's thin summary refused, a
body without its Acceptance head refused — and a
filing composed and performed in its standing
order against a fake ledger home: header, Row
line, labels, the milestone's PATCH, the sub-issue
attach and the blocked-by links addressed by
database id, the field acts (GR #3188: the Priority
field set in the filing act, a carried severity's
field beside it — the field the one record since
GR #3189 retired the label families), the
read-back; and the one-argument close.
"""
from __future__ import annotations
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core.statusissuefiling import commands  # noqa: E402
from gameright.core.statusissuefiling.client import (  # noqa: E402
    FilingClient,
)

BODY = """The ground stands in the specimen.

## Acceptance

The filing stands on the board, composed by the form.
"""

BUG_BODY = """The defect stands in the specimen.

## Acceptance

The repro reads clean after the cure.
"""


class _Out:
    def __init__(self):
        self.lines: list[str] = []

    def line(self, text: str) -> None:
        self.lines.append(text)


class FakeHome:
    """The ledger home's filing surface, doubled:
    every act recorded in order, the board's facts
    stated by the specimen."""

    def __init__(self, labels=(), milestones=(), issues=None):
        self.repo = "ViraXVespa/GameRight"
        self._labels = list(labels)
        self._milestones = list(milestones)
        self.issues = dict(issues or {})
        self.acts: list[tuple] = []
        self._next = 4242
        self.fail_graphql = False

    def board_labels(self):
        return list(self._labels)

    def milestones(self):
        return list(self._milestones)

    def issue(self, n):
        return self.issues[n]

    def create_issue(self, title, body, labels):
        self._next += 1
        rec = {"id": 9000 + self._next, "number": self._next,
               "state": "open", "title": title, "body": body,
               "labels": list(labels), "pull_request": False}
        self.issues[self._next] = rec
        self.acts.append(("create", title, body, list(labels)))
        return rec

    def set_milestone(self, n, milestone):
        self.acts.append(("milestone", n, milestone))

    def add_sub_issue(self, parent, child_id):
        self.acts.append(("sub-issue", parent, child_id))

    def add_blocked_by(self, n, blocker_id):
        self.acts.append(("blocked-by", n, blocker_id))

    def close_issue(self, n, reason):
        self.issues[n]["state"] = "closed"
        self.acts.append(("close", n, reason))
        return self.issues[n]

    def graphql(self, query, variables):
        """The home's GraphQL operation, doubled (GR
        #3188): the read answers the account's standing
        definitions and an unset card; the mutations
        record their kind and variables in the acts, in
        order, as the home's other acts record."""
        if self.fail_graphql:
            raise RuntimeError("specimen graphql refusal")
        if "createIssueFieldValue" in query:
            self.acts.append(("field-create", variables))
            return {}
        if "updateIssueFieldValue" in query:
            self.acts.append(("field-update", variables))
            return {}
        self.acts.append(("field-read", variables))
        return {
            "user": {"issueFields": {"nodes": [
                {"id": "F-priority", "name": "Priority",
                 "options": [
                     {"id": "O-critical", "name": "critical"},
                     {"id": "O-high", "name": "high"},
                     {"id": "O-medium", "name": "medium"},
                     {"id": "O-low", "name": "low"}]},
                {"id": "F-severity", "name": "Severity",
                 "options": [
                     {"id": "O-blocker", "name": "blocker"},
                     {"id": "O-critical-s", "name": "critical"},
                     {"id": "O-major", "name": "major"},
                     {"id": "O-minor", "name": "minor"}]}]}},
            "repository": {"issue": {
                "id": "I-filed",
                "issueFieldValues": {"nodes": []}}},
        }


def _rec(number, db_id):
    return {"id": db_id, "number": number, "state": "open",
            "title": f"issue {number}", "body": "",
            "labels": [], "pull_request": False}


class FilingTestCase(unittest.TestCase):
    def setUp(self):
        self.home = FakeHome(
            labels=["task:signal", "task:doc"],
            milestones=[{"number": 7, "title": "Ground-up "
                         "reassessment", "state": "open",
                         "description": "the charter"}],
            issues={100: _rec(100, 5001), 200: _rec(200, 5002)})
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.body = self.root / "body.md"
        self.body.write_text(BODY, encoding="utf-8")
        client = FilingClient("ViraXVespa/GameRight", home=self.home)
        patcher = mock.patch.object(
            commands, "FilingClient", lambda repo: client)
        patcher.start()
        self.addCleanup(patcher.stop)

    def _ctx(self, **over):
        args = SimpleNamespace(
            repo="ViraXVespa/GameRight", root=str(self.root),
            unit="C", kind="census", title="A census of things",
            owner="GameRight", field=[
                "population=the standing things",
                "classes=standing, gone"],
            body_file=str(self.body), priority="high",
            task="signal", row="signal · census row",
            door="", job="", milestone=None, parent=None,
            blocked_by=[])
        for key, value in over.items():
            setattr(args, key, value)
        out = _Out()
        return SimpleNamespace(args=args, out=out), out

    def _file(self, **over):
        ctx, out = self._ctx(**over)
        status, fields = commands.issue_file(ctx)
        return status, fields, out


class FormRefusalTests(FilingTestCase):
    def test_triage_is_refused_by_name(self):
        status, fields, out = self._file(unit="T")
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "triage-files-nothing")
        self.assertIn("reorganization flow", out.lines[0])
        self.assertEqual(self.home.acts, [])

    def test_a_missing_kind_field_refuses(self):
        status, fields, _ = self._file(field=["population=x"])
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "missing-field")
        self.assertEqual(self.home.acts, [])

    def test_an_undeclared_field_refuses(self):
        status, fields, _ = self._file(field=[
            "population=x", "classes=y", "bogus=z"])
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "undeclared-field")
        self.assertEqual(self.home.acts, [])

    def test_a_body_without_acceptance_refuses(self):
        self.body.write_text("No head stands here.\n",
                             encoding="utf-8")
        status, fields, _ = self._file()
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "no-acceptance")
        self.assertEqual(self.home.acts, [])

    def test_a_body_opening_with_a_header_refuses(self):
        self.body.write_text(
            "kind: census\n\n## Acceptance\n\nStands.\n",
            encoding="utf-8")
        status, fields, _ = self._file()
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "body-carries-header")

    def test_reports_thin_summary_refuses(self):
        self.body.write_text(BUG_BODY, encoding="utf-8")
        status, fields, _ = self._file(
            unit="R", kind="bug", title="It breaks",
            field=["repro=run it", "expected=works",
                   "actual=breaks", "summary=It breaks",
                   "evidence=the log", "unproven-remainder=the rest"])
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "thin-summary")
        self.assertEqual(self.home.acts, [])

    def test_a_bug_under_report_without_evidence_refuses(self):
        self.body.write_text(BUG_BODY, encoding="utf-8")
        status, fields, _ = self._file(
            unit="R", kind="bug", title="It breaks",
            field=["repro=run it", "expected=works",
                   "actual=breaks",
                   "summary=a summary with enough words to "
                   "stand as a readable summary apart"])
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "missing-field")

    def test_an_unstanding_label_refuses(self):
        status, fields, _ = self._file(task="nope")
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "unknown-label")
        self.assertEqual(self.home.acts, [])

    def test_an_unstanding_milestone_refuses(self):
        status, fields, _ = self._file(milestone="Nowhere")
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "unknown-milestone")
        self.assertEqual(self.home.acts, [])


class FilingActTests(FilingTestCase):
    def test_a_census_filing_composes_and_performs_in_order(self):
        status, fields, out = self._file(
            milestone="Ground-up reassessment", parent=100,
            blocked_by=[200], door="signal", job="census")
        self.assertEqual(status, "PASS")
        number = fields["issue"]
        kinds = [a[0] for a in self.home.acts]
        self.assertEqual(
            kinds, ["create", "milestone", "sub-issue",
                    "blocked-by", "field-read", "field-create"])
        create = self.home.acts[0]
        self.assertEqual(create[1], "A census of things")
        self.assertEqual(create[3], ["task:signal"])
        body = create[2]
        self.assertTrue(body.startswith(
            "kind: census\nowner: GameRight\n"
            "population: the standing things\n"
            "classes: standing, gone\n"
            "Row: signal · census row\n"))
        self.assertIn("## Acceptance", body)
        self.assertEqual(self.home.acts[1],
                         ("milestone", number, 7))
        created = self.home.issues[number]
        self.assertEqual(self.home.acts[2],
                         ("sub-issue", 100, created["id"]))
        self.assertEqual(self.home.acts[3],
                         ("blocked-by", number, 5002))
        text = "\n".join(out.lines)
        self.assertIn("no kind:census label yet", text)
        self.assertIn("door/job: signal/census", text)

    def test_a_work_order_carries_done_when_up(self):
        status, fields, _ = self._file(
            unit="A", kind="work-order", title="Build the thing",
            field=["evidence=the read at the address"])
        self.assertEqual(status, "PASS")
        body = self.home.acts[0][2]
        self.assertIn(
            "done-when: The filing stands on the board, "
            "composed by the form.", body)
        self.assertIn("evidence: the read at the address", body)

    def test_a_report_bug_files_with_its_standards_fields(self):
        self.body.write_text(BUG_BODY, encoding="utf-8")
        status, fields, _ = self._file(
            unit="R", kind="bug", title="It breaks",
            field=["repro=run it", "expected=works",
                   "actual=breaks",
                   "summary=the thing breaks when the run "
                   "stands it up in the morning light",
                   "evidence=the log at the address",
                   "unproven-remainder=the windows leg"])
        self.assertEqual(status, "PASS")
        body = self.home.acts[0][2]
        self.assertIn("summary: the thing breaks", body)
        self.assertIn("unproven-remainder: the windows leg", body)


class FieldActTests(FilingTestCase):
    """The filing's field acts (GR #3188): the priority
    stated once and set as its field in the one act —
    no label carries it (the priority:/severity: label
    families retired at GR #3189, the field the one
    record); a carried severity the same; a refused
    field act failing the filing's form with the card
    named."""

    def test_a_filing_sets_its_priority_field(self):
        status, fields, out = self._file()
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["priority_field"], "high")
        self.assertIsNone(fields["severity_field"])
        creates = [a for a in self.home.acts
                   if a[0] == "field-create"]
        self.assertEqual(len(creates), 1)
        self.assertEqual(creates[0][1]["field"], "F-priority")
        self.assertEqual(creates[0][1]["option"], "O-high")
        self.assertIn("Priority field: stands at high",
                      "\n".join(out.lines))

    def test_a_carried_severity_sets_its_field_alone(self):
        status, fields, out = self._file(severity="major")
        self.assertEqual(status, "PASS")
        create = self.home.acts[0]
        self.assertNotIn("severity:major", create[3])
        self.assertEqual(fields["severity_field"], "major")
        kinds = [a[1]["field"] for a in self.home.acts
                 if a[0] == "field-create"]
        self.assertEqual(kinds, ["F-priority", "F-severity"])
        self.assertIn("Severity field: stands at major",
                      "\n".join(out.lines))

    def test_a_severity_the_definitions_do_not_name_fails_named(self):
        # No label stands to refuse it before the write
        # any more: the field act itself refuses, in the
        # filing's field-failed form, the card named.
        status, fields, _ = self._file(severity="huge")
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["state"], "field-failed")
        self.assertEqual(fields["field_failed"], "Severity")
        self.assertEqual(fields["priority_field"], "high")

    def test_a_refused_field_act_names_the_filed_card(self):
        self.home.fail_graphql = True
        status, fields, out = self._file()
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["state"], "field-failed")
        self.assertEqual(fields["field_failed"], "Priority")
        number = fields["issue"]
        self.assertIn(number, self.home.issues)
        text = "\n".join(out.lines)
        self.assertIn(f"#{number} stands filed", text)
        self.assertIn("its Priority field could not be set", text)


class CloseTests(FilingTestCase):
    def test_the_one_argument_close(self):
        ctx = SimpleNamespace(
            args=SimpleNamespace(
                repo="ViraXVespa/GameRight",
                root=str(self.root), issue=100,
                reason="duplicate"),
            out=_Out())
        status, fields = commands.issue_close(ctx)
        self.assertEqual(status, "PASS")
        self.assertEqual(self.home.acts,
                         [("close", 100, "duplicate")])
        self.assertEqual(fields["closed_state"], "closed")

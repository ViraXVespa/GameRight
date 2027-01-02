"""The live suite's own specimens (GR #3028): the pure
forms — the leg registry's completeness against the
scenario's order, the channel census composed from both
schemas' records, the repro's mechanically written body
carrying the required command line, the repro filing's
field act (GR #3188: the Priority field set in the
filing act, a refused set named on the card's face),
and the queue leg's role derivation from the standing
declaration's rows.
The legs themselves are live acts; they prove on the
live layer, in the suite's own runs, not here.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.livesuite import reads, runner
from gameright.signal.livesuite.legs import Leg


class _Cursor:
    def __init__(self, rows):
        self._rows = rows

    def fetchall(self):
        return self._rows

    def fetchone(self):
        return self._rows[0] if self._rows else None


class _Db:
    """A read connection's shape over canned rows, keyed
    by a marker in the query text."""

    def __init__(self, answers):
        self.answers = answers

    def execute(self, query, params=()):
        for marker, rows in self.answers:
            if marker in query:
                return _Cursor(rows)
        return _Cursor([])


class LegRegistryTests(unittest.TestCase):
    def test_every_ordered_leg_stands_registered(self):
        for name in runner.LEG_ORDER:
            self.assertIn(name, runner._LEGS)

    def test_cleanup_closes_the_order(self):
        self.assertEqual(runner.LEG_ORDER[-1], "cleanup")
        self.assertEqual(runner.LEG_ORDER[0], "surface")


class CensusTests(unittest.TestCase):
    def test_census_composes_both_schemas(self):
        db = _Db([
            ("FROM public.notices", [("gameright_domain", 10),
                                     ("gameright_wake", 2)]),
            ("FROM design.notices", [("gameright_design", 4)]),
        ])
        census = reads.channel_census(db)
        self.assertEqual(census, {"gameright_domain": 10,
                                  "gameright_wake": 2,
                                  "gameright_design": 4})


class ReproTests(unittest.TestCase):
    def test_repro_carries_the_required_command_line(self):
        run = runner.Run.__new__(runner.Run)
        run.run_id = "20270101-120000"
        run.deployment = "/deployment"
        leg = Leg("relay", "gameright_relay")
        leg.lines.append("the ask fired no relay notice")
        leg.verdict(False, "the ask fired no relay notice in"
                           " the record")
        body = runner.repro_body(run, leg)
        self.assertIn("gameright signal suite run --legs relay"
                      " --deployment /deployment", body)
        self.assertIn("the ask fired no relay notice", body)
        self.assertIn("GR #3028", body)

    def _repro_run(self):
        run = runner.Run.__new__(runner.Run)
        run.run_id = "20270102-120000"
        run.deployment = "/deployment"
        run.repo = "ViraXVespa/GameRight"
        run.root = ""
        leg = Leg("wake", "gameright_wake")
        leg.lines.append("the wake never arrived")
        leg.verdict(False, "the wake never arrived")
        return run, leg

    def _file_repro(self, set_field):
        """file_repro over doubled seams: the gh create
        answers a specimen card's address, the trigger
        arm records, the field set is the given act.
        Returns (result, gh calls, arm calls)."""
        run, leg = self._repro_run()
        gh_calls: list[list] = []
        arm_calls: list[tuple] = []

        def fake_run(argv, **kwargs):
            gh_calls.append(list(argv))
            return SimpleNamespace(
                returncode=0,
                stdout="https://github.com/ViraXVespa/"
                       "GameRight/issues/4321\n",
                stderr="")

        def fake_cli(ctx, *argv):
            arm_calls.append(argv)
            return ""

        with mock.patch.object(
                runner, "subprocess",
                SimpleNamespace(run=fake_run)), \
                mock.patch.object(
                    runner.legmod, "_cli", fake_cli), \
                mock.patch.object(
                    runner.issuefields, "set_field", set_field):
            result = runner.file_repro(run, leg)
        return result, gh_calls, arm_calls

    def test_the_repro_filing_sets_its_priority_field(self):
        sets: list[tuple] = []

        def recording(repo, number, field, value):
            sets.append((repo, number, field, value))
            return value

        result, gh_calls, arm_calls = self._file_repro(recording)
        self.assertEqual(
            result, (4321, "suite-repro-4321-closed"))
        self.assertEqual(
            sets, [("ViraXVespa/GameRight", 4321,
                    "Priority", "high")])
        self.assertEqual(len(arm_calls), 1)
        self.assertEqual(len(gh_calls), 1)

    def test_a_refused_field_set_is_named_on_the_card(self):
        def refusing(repo, number, field, value):
            raise runner.issuefields.FieldError(
                "the platform refused the set")

        result, gh_calls, _arms = self._file_repro(refusing)
        self.assertEqual(
            result, (4321, "suite-repro-4321-closed"))
        self.assertEqual(len(gh_calls), 2)
        comment = gh_calls[1]
        self.assertEqual(comment[:3],
                         ["gh", "issue", "comment"])
        self.assertIn("4321", comment)
        self.assertIn("the field stands empty", comment[-1])


class RoleDerivationTests(unittest.TestCase):
    def test_routing_roles_stand_in_step_order(self):
        db = _Db([
            ("routes_worktree_routing_steps",
             [("gather", 0), ("uip", 1), ("document", 4)]),
        ])
        self.assertEqual(
            reads.routing_roles(db, "gather-uip-document"),
            ["gather", "uip", "document"])

    def test_role_units_group_by_role(self):
        db = _Db([
            ("routes_worktree_role_units",
             [("gather", "G"), ("uip", "I"), ("uip", "P"),
              ("uip", "U")]),
        ])
        roles = reads.role_units(db)
        self.assertEqual(roles["gather"], ["G"])
        self.assertEqual(sorted(roles["uip"]), ["I", "P", "U"])


class _Resp:
    def __init__(self, body: bytes):
        self._body = body

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def read(self):
        return self._body


class PayloadFieldTests(unittest.TestCase):
    def test_fields_read_through_either_rendering(self):
        compact = '{"number":3115,"action":"taken"}'
        spaced = '{"piece": 95, "statement": 140}'
        self.assertEqual(reads.payload_fields(compact),
                         {"number": 3115, "action": "taken"})
        self.assertEqual(reads.payload_fields(spaced),
                         {"piece": 95, "statement": 140})
        self.assertEqual(reads.payload_fields({"id": 1, "key": "w"}),
                         {"id": 1, "key": "w"})
        self.assertEqual(reads.payload_fields("workers"), {})

    def test_wait_notice_matches_on_fields_not_spacing(self):
        db = _Db([
            ("FROM public.notices",
             [(7, "gameright_claims",
               '{"action":"taken","number":3115}', None)]),
        ])
        row = reads.wait_notice(db, "public", "gameright_claims", 0,
                                fields={"number": 3115,
                                        "action": "taken"},
                                bound=1.0, pace=0.01)
        self.assertIsNotNone(row)
        self.assertEqual(row[0], 7)


class RefusalTailTests(unittest.TestCase):
    """GR #3161: a refused act's evidence carries the
    refusal's tail — the end where its name stands —
    never a head truncation that files a repro unable
    to name its own failure."""

    def test_a_short_refusal_stands_whole(self):
        from gameright.signal.livesuite.legs import _refusal_tail
        self.assertEqual(_refusal_tail("  refused: no such piece  "),
                         "refused: no such piece")

    def test_a_tracebacks_exception_line_survives(self):
        from gameright.signal.livesuite.legs import _refusal_tail
        frames = "\n".join(
            f'  File "mod{i}.py", line {i}, in act{i}'
            for i in range(120))
        text = ("Traceback (most recent call last):\n" + frames
                + "\npsycopg.errors.DeadlockDetected: deadlock"
                  " detected")
        carried = _refusal_tail(text)
        self.assertIn("psycopg.errors.DeadlockDetected: deadlock"
                      " detected", carried)
        self.assertIn("[...head elided...]", carried)
        self.assertLess(len(carried), len(text))


class SpecimenEntryTests(unittest.TestCase):
    def test_entry_stands_in_pr_submit_form(self):
        from gameright.signal.livesuite.legs import (
            specimen_entry, supply_specimen_entry)
        rel, text = specimen_entry("20270101-203755")
        self.assertEqual(
            rel, "changelog/unreleased/next-live-suite-run-"
                 "20270101-203755.md")
        for header in ("bump: patch", "ship: no", "kind: changed"):
            self.assertIn(header, text)
        self.assertIn("20270101-203755", text)

    def test_supply_writes_the_entry_into_a_tree(self):
        import tempfile
        from gameright.signal.livesuite.legs import (
            specimen_entry, supply_specimen_entry)
        with tempfile.TemporaryDirectory() as tmp:
            rel = supply_specimen_entry(Path(tmp),
                                        "20270101-203755")
            written = (Path(tmp) / rel).read_text(
                encoding="utf-8")
        self.assertEqual(written, specimen_entry(
            "20270101-203755")[1])


class FetchStateTests(unittest.TestCase):
    def test_truncated_read_retries_and_reads_whole(self):
        import http.client
        import urllib.request
        calls = []

        def flaky(url, timeout=None):
            calls.append(url)
            if len(calls) == 1:
                raise http.client.IncompleteRead(b"{}", 10)
            return _Resp(b'{"workers": []}')

        original = urllib.request.urlopen
        urllib.request.urlopen = flaky
        try:
            state = reads.fetch_state("http://serve.invalid")
        finally:
            urllib.request.urlopen = original
        self.assertEqual(state, {"workers": []})
        self.assertEqual(len(calls), 2)

    def test_the_fetch_travels_the_serves_route(self):
        # GR #3112: the read opens through the surface
        # configuration's opener for the serve's own
        # address — the carriage the serve's readers
        # stand on — not through a bare urlopen of the
        # caller's own.
        seen = []

        def recording_opener(url, env=None):
            seen.append(url)

            def open_(opened, timeout=None):
                seen.append(opened)
                return _Resp(b'{"workers": []}')

            return open_

        original = reads.surfacecredential.opener_for
        reads.surfacecredential.opener_for = recording_opener
        try:
            state = reads.fetch_state(
                "https://vincentv-laptop.tail34b98c.ts.net")
        finally:
            reads.surfacecredential.opener_for = original
        self.assertEqual(state, {"workers": []})
        self.assertEqual(
            seen,
            ["https://vincentv-laptop.tail34b98c.ts.net/state"] * 2)


class RunResilienceTests(unittest.TestCase):
    def test_a_raising_leg_fails_and_the_run_continues(self):
        def boom(run):
            raise RuntimeError("the specimen stand-in blew up")

        def fine(run):
            leg = Leg("cleanup", None)
            leg.verdict(True, "closed")
            return leg

        saved = dict(runner._LEGS)
        runner._LEGS["domain"] = boom
        runner._LEGS["cleanup"] = fine
        try:
            db = _Db([
                ("max(id)", [(0,)]),
                ("standing_conditions", []),
            ])
            clean, account = runner.run_suite(
                db, db, lambda: db, deployment="/deployment",
                serve_url="http://serve.invalid", root="/tmp",
                worker="suite-test", pace=0.0, only=("domain",),
                file_repros=False, emit_self=False,
                out=lambda line: None)
        finally:
            runner._LEGS.clear()
            runner._LEGS.update(saved)
        self.assertFalse(clean)
        text = "\n".join(account)
        self.assertIn("[FAIL] leg domain", text)
        self.assertIn("blew up", text)
        self.assertIn("[PASS] leg cleanup", text)


class GitCwdTests(unittest.TestCase):
    """GR #3196: _git reads the run's root as its
    siblings do — an empty root is the documented
    default (the current directory), never an empty
    cwd, which subprocess raises as FileNotFoundError
    on the empty string. The wiring leg's opening acts
    are the suite's only no-worktree git calls, so the
    leg died at its first act on any run whose
    invocation carried no --root (run 20270102-062944).
    These specimens run inside the checkout, where the
    current directory is a work tree."""

    def test_empty_root_reads_as_the_current_directory(self):
        from types import SimpleNamespace

        from gameright.signal.livesuite.legs import _git

        ctx = SimpleNamespace(root="")
        self.assertEqual(
            _git(ctx, "rev-parse", "--is-inside-work-tree"),
            "true")

    def test_standing_root_reads_as_that_checkout(self):
        from types import SimpleNamespace

        from gameright.signal.livesuite.legs import _git

        root = Path(__file__).resolve().parents[3]
        ctx = SimpleNamespace(root=str(root))
        top = _git(ctx, "rev-parse", "--show-toplevel")
        self.assertEqual(Path(top).resolve(), root)


class FieldDocumentShapeTests(unittest.TestCase):
    """GR #3204: the wake leg died at the platform's
    validation in whole run 20270102-065452 — the
    field set's mutation selected id directly on the
    IssueFieldValue union, and the platform refuses
    every direct selection on a union whole. GR
    #3187's specimens stood on the layer's side of
    the leg, over stubbed deliveries; no specimen
    judged the leg's own GraphQL, so the documents'
    shape was first exercised in the whole run.
    These specimens judge the documents themselves:
    every selection the leg opens on a union rides
    an inline fragment on a concrete type."""

    def _documents(self):
        from gameright.signal.livesuite.legs import (
            _CREATE_FIELD_VALUE_MUTATION,
            _FIELD_DEFINITIONS_QUERY)

        return [_CREATE_FIELD_VALUE_MUTATION,
                _FIELD_DEFINITIONS_QUERY % "owner"]

    def test_no_bare_union_selection_stands(self):
        import re

        for doc in self._documents():
            self.assertIsNone(
                re.search(r"issueFieldValue\s*\{\s*[A-Za-z_]", doc),
                doc)
            self.assertIsNone(
                re.search(r"\bfield\s*\{\s*name\b", doc), doc)

    def test_the_mutation_reads_the_standing_through_its_fragment(self):
        from gameright.signal.livesuite.legs import (
            _CREATE_FIELD_VALUE_MUTATION as doc)

        fragment = ("... on IssueFieldSingleSelectValue"
                    " { id name")
        self.assertIn(fragment, doc)
        self.assertIn(
            "field { ... on IssueFieldSingleSelect"
            " { name } }", doc)


if __name__ == "__main__":
    unittest.main()

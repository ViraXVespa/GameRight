"""The design-note dispatch's deadlock retry (GR #3161),
against unit doubles — no database stands: the retry's
shape is the handler's own, and the doubles carry its
posture exactly (a transaction entered per attempt, the
dispatch inside it, the server's abort stated as an
exception carrying its SQLSTATE).

The pinned behaviour: an act the server aborted whole
(a deadlock's chosen victim, 40P01; a serialization
failure, 40001) is re-run entire — apply and dispatch
together — and lands once inside the bound; an abort
that outlives the bound propagates after exactly the
bounded attempts; a failure of any other class (an
unknown-outcome error, a stated refusal) is never
re-run.
"""
from __future__ import annotations

import sys
import unittest
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.doc import designdb


class _DbError(Exception):
    """A driver error's shape: the SQLSTATE rides it."""

    def __init__(self, sqlstate, text="the server aborted the act"):
        super().__init__(text)
        self.sqlstate = sqlstate


class _Conn:
    """A connection double: a transaction per attempt,
    entered and left clean; the dispatch stub decides
    each attempt's outcome."""

    def __init__(self):
        self.transactions = 0
        self.closed = False

    @contextmanager
    def transaction(self):
        self.transactions += 1
        yield

    def close(self):
        self.closed = True


class _Out:
    def __init__(self):
        self.lines = []

    def line(self, text):
        self.lines.append(text)


def _ctx():
    return SimpleNamespace(
        args=SimpleNamespace(
            piece="protocol/gather.md", kind="note",
            body="the specimen's note", standing=None,
            source="GameRight#3161", author="the specimen",
            adoption=None),
        out=_Out())


class DesignNoteRetryTests(unittest.TestCase):
    def _run(self, dispatch):
        conn = _Conn()
        with mock.patch.object(designdb, "_connect",
                               return_value=conn), \
                mock.patch.object(designdb.schema, "apply",
                                  return_value=None) as apply, \
                mock.patch.object(designdb.store, "dispatch_note",
                                  side_effect=dispatch) as disp:
            result = designdb.design_note(_ctx())
        return result, conn, apply, disp

    def test_an_aborted_act_is_rerun_entire_and_lands_once(self):
        outcomes = [_DbError("40P01"), 4242]

        def dispatch(conn, **kw):
            outcome = outcomes.pop(0)
            if isinstance(outcome, Exception):
                raise outcome
            return outcome

        (status, fields), conn, apply, disp = self._run(dispatch)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["statement"], 4242)
        self.assertEqual(disp.call_count, 2)
        self.assertEqual(apply.call_count, 2)
        self.assertEqual(conn.transactions, 2)
        self.assertTrue(conn.closed)

    def test_a_serialization_failure_is_the_same_class(self):
        outcomes = [_DbError("40001"), 7]

        def dispatch(conn, **kw):
            outcome = outcomes.pop(0)
            if isinstance(outcome, Exception):
                raise outcome
            return outcome

        (status, fields), conn, apply, disp = self._run(dispatch)
        self.assertEqual(status, "PASS")
        self.assertEqual(disp.call_count, 2)

    def test_an_abort_outliving_the_bound_propagates(self):
        def dispatch(conn, **kw):
            raise _DbError("40P01")

        conn = _Conn()
        with mock.patch.object(designdb, "_connect",
                               return_value=conn), \
                mock.patch.object(designdb.schema, "apply",
                                  return_value=None), \
                mock.patch.object(designdb.store, "dispatch_note",
                                  side_effect=dispatch) as disp:
            with self.assertRaises(_DbError):
                designdb.design_note(_ctx())
        self.assertEqual(disp.call_count, designdb._APPLY_ATTEMPTS)
        self.assertTrue(conn.closed)

    def test_an_unknown_outcome_failure_is_never_rerun(self):
        def dispatch(conn, **kw):
            raise _DbError("08006", "the connection was lost")

        conn = _Conn()
        with mock.patch.object(designdb, "_connect",
                               return_value=conn), \
                mock.patch.object(designdb.schema, "apply",
                                  return_value=None), \
                mock.patch.object(designdb.store, "dispatch_note",
                                  side_effect=dispatch) as disp:
            with self.assertRaises(_DbError):
                designdb.design_note(_ctx())
        self.assertEqual(disp.call_count, 1)

    def test_a_stated_refusal_is_never_rerun(self):
        def dispatch(conn, **kw):
            raise designdb.store.DesignDbError(
                "The piece does not stand. Nothing was written.")

        (status, fields), conn, apply, disp = self._run(dispatch)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "dispatch-refused")
        self.assertEqual(disp.call_count, 1)


class DesignRenderRetryTests(unittest.TestCase):
    """The render rides the same apply-transaction: an
    aborted check is re-run entire and answers on the
    second attempt (this course's own render act died
    on the cycle the note's retry answers)."""

    def test_an_aborted_render_check_is_rerun_entire(self):
        outcomes = [_DbError("40P01"), []]

        def check(conn, root):
            outcome = outcomes.pop(0)
            if isinstance(outcome, Exception):
                raise outcome
            return outcome

        conn = _Conn()
        ctx = SimpleNamespace(
            args=SimpleNamespace(check=True, root="/tree"),
            out=_Out())
        with mock.patch.object(designdb, "_connect",
                               return_value=conn), \
                mock.patch.object(designdb.schema, "apply",
                                  return_value=None) as apply, \
                mock.patch.object(designdb.render, "check_renders",
                                  side_effect=check) as chk:
            status, fields = designdb.design_render(ctx)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["drift"], 0)
        self.assertEqual(chk.call_count, 2)
        self.assertEqual(apply.call_count, 2)
        self.assertTrue(conn.closed)


if __name__ == "__main__":
    unittest.main()

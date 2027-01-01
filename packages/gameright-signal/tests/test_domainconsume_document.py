"""The Document worker consumer (GR #3032), at unit grain:
the cycle folds the unfolded set whole, in the statements'
order, each fold in its own transaction — a refusal names
its statement and never takes the cycle's other folds down;
the wake's dead letters stand on the result; a drained set
records nothing. The fold route's acts are doubles here, in
the construction's stated form (the route itself is proved
against a scratch PostgreSQL in gameright-doc's fold
specimens); the connections are doubles in the framework's
own form, so no database stands for these cases.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.domainconsume import DocumentConsumer  # noqa: E402
from gameright.signal.domainconsume.notices import (  # noqa: E402
    DeadLetter,
)


class FakeDb:
    """The acting connection's double: the framework's
    boundary reads commit/rollback and nothing else where
    the route's acts are doubles."""

    def __init__(self):
        self.commits = 0
        self.rollbacks = 0
        self.autocommit = False

    def commit(self):
        self.commits += 1

    def rollback(self):
        self.rollbacks += 1

    def close(self):
        pass


def _consumer(*, standing, folds, provenance=None, floor_id=103):
    def read_set(db, *, floor_id):
        return [row for row in standing if row["id"] >= floor_id]

    def fold(db, statement_id, *, source=None, verbatim_origin=""):
        outcome = folds[statement_id]
        if isinstance(outcome, Exception):
            raise outcome
        return {"statement": statement_id, "piece": outcome,
                "section": 500 + statement_id}

    listener_db = FakeDb()
    db = FakeDb()
    consumer = DocumentConsumer(
        listener_db, db, fold=fold, read_set=read_set,
        floor_id=floor_id, provenance=provenance)
    return consumer


class DocumentConsumerTests(unittest.TestCase):
    def test_the_cycle_folds_the_set_whole_in_order(self):
        consumer = _consumer(
            standing=[{"id": 103}, {"id": 104}, {"id": 108}],
            folds={103: "design/signal.md", 104: "design/signal.md",
                   108: "design/doc-system.md"})
        result = consumer._act([], [])
        self.assertEqual(
            result.folded,
            [(103, "design/signal.md", 603),
             (104, "design/signal.md", 604),
             (108, "design/doc-system.md", 608)])
        self.assertEqual(result.refused, [])
        self.assertEqual(result.dead_letters, [])

    def test_a_refusal_names_its_statement_and_the_cycle_continues(self):
        consumer = _consumer(
            standing=[{"id": 103}, {"id": 104}, {"id": 105}],
            folds={103: "design/signal.md",
                   104: RuntimeError("already carries its fold"),
                   105: "design/signal.md"})
        result = consumer._act([], [])
        self.assertEqual(
            [row[0] for row in result.folded], [103, 105])
        self.assertEqual(
            result.refused, [(104, "already carries its fold")])

    def test_the_floor_bounds_the_set(self):
        consumer = _consumer(
            standing=[{"id": 99}, {"id": 103}],
            folds={99: "design/signal.md", 103: "design/signal.md"},
            floor_id=103)
        result = consumer._act([], [])
        self.assertEqual([row[0] for row in result.folded], [103])

    def test_a_drained_set_records_nothing(self):
        consumer = _consumer(standing=[], folds={})
        result = consumer._act([], [])
        self.assertEqual(result.folded, [])
        self.assertEqual(result.refused, [])

    def test_dead_letters_stand_on_the_result(self):
        consumer = _consumer(standing=[], folds={})
        dead = [DeadLetter("gameright_design", "raw", "not an object")]
        result = consumer._act([], dead)
        self.assertEqual(result.dead_letters, dead)

    def test_provenance_reaches_the_fold_per_statement(self):
        seen = {}

        def read_set(db, *, floor_id):
            return [{"id": 104}]

        def fold(db, statement_id, *, source=None,
                 verbatim_origin=""):
            seen["source"] = source
            seen["verbatim_origin"] = verbatim_origin
            return {"statement": statement_id,
                    "piece": "design/signal.md", "section": 604}

        consumer = DocumentConsumer(
            FakeDb(), FakeDb(), fold=fold, read_set=read_set,
            floor_id=103,
            provenance={104: {"source": "GameRight#3026",
                              "verbatim_origin": "her commission"}})
        result = consumer._act([], [])
        self.assertEqual(seen, {"source": "GameRight#3026",
                                 "verbatim_origin": "her commission"})
        self.assertEqual(len(result.folded), 1)

    def test_the_consumer_stands_on_the_design_channel(self):
        self.assertEqual(
            DocumentConsumer.CHANNELS, ("gameright_design",))
        self.assertEqual(
            DocumentConsumer.CONNECTION_NAME, "consumer-document")


if __name__ == "__main__":
    unittest.main()

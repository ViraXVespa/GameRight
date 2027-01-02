"""The area wake consumer (GR #3145), at unit grain:
a state notice naming the seated area composes one
packet — the account read whole and the composed
area view, the burst's firings counted — however
many firings the burst carries; a firing naming
another area, or no area, is passed over and named,
with no read spent on it; the wake's dead letters
stand on the result; an empty wake records nothing.
The read faces are doubles here, in the
construction's stated form (the faces themselves are
proved against a scratch PostgreSQL in gameright-doc's
state specimens); the connections are doubles in the
framework's own form, so no database stands for
these cases.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.domainconsume import AreaWakeConsumer  # noqa: E402
from gameright.signal.domainconsume.notices import (  # noqa: E402
    DeadLetter,
    Notice,
)


class FakeDb:
    """The acting connection's double: the framework's
    boundary reads commit/rollback and nothing else where
    the read faces are doubles."""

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


class ReadFaces:
    """The read faces' double: every call recorded,
    each face answering in its stated form."""

    def __init__(self):
        self.area_calls = []
        self.view_calls = []

    def read_area(self, db, slug):
        self.area_calls.append(slug)
        return {"slug": slug, "body": f"the account of {slug}",
                "updated_at": "the write's moment"}

    def read_area_view(self, db, slug):
        self.view_calls.append(slug)
        return {"slug": slug, "currency": "current"}


def _consumer(faces, *, area="domain-layer"):
    return AreaWakeConsumer(
        FakeDb(), FakeDb(), area=area,
        read_area=faces.read_area,
        read_area_view=faces.read_area_view)


def _notice(payload):
    return Notice("gameright_state", payload)


class AreaWakeConsumerTests(unittest.TestCase):
    def test_a_firing_on_the_seated_area_composes_the_packet(self):
        faces = ReadFaces()
        consumer = _consumer(faces)
        result = consumer._act([_notice({"area": "domain-layer"})], [])
        self.assertEqual(result.area, "domain-layer")
        self.assertEqual(len(result.packets), 1)
        packet = result.packets[0]
        self.assertEqual(packet["area"], "domain-layer")
        self.assertEqual(packet["firings"], 1)
        self.assertEqual(
            packet["account"],
            {"slug": "domain-layer",
             "body": "the account of domain-layer",
             "updated_at": "the write's moment"})
        self.assertEqual(
            packet["view"],
            {"slug": "domain-layer", "currency": "current"})
        self.assertEqual(result.passed_over, [])
        self.assertEqual(result.dead_letters, [])
        self.assertEqual(faces.area_calls, ["domain-layer"])
        self.assertEqual(faces.view_calls, ["domain-layer"])

    def test_another_areas_firing_is_passed_over_with_no_read(self):
        faces = ReadFaces()
        consumer = _consumer(faces)
        result = consumer._act([_notice({"area": "signal-serve"})], [])
        self.assertEqual(result.packets, [])
        self.assertEqual(result.passed_over, ["signal-serve"])
        self.assertEqual(faces.area_calls, [])
        self.assertEqual(faces.view_calls, [])

    def test_a_mixed_burst_yields_one_packet_and_names_the_rest(self):
        faces = ReadFaces()
        consumer = _consumer(faces)
        result = consumer._act(
            [_notice({"area": "domain-layer"}),
             _notice({"area": "signal-serve"}),
             _notice({"area": "domain-layer"})], [])
        self.assertEqual(len(result.packets), 1)
        self.assertEqual(result.packets[0]["firings"], 2)
        self.assertEqual(result.passed_over, ["signal-serve"])
        self.assertEqual(faces.area_calls, ["domain-layer"])
        self.assertEqual(faces.view_calls, ["domain-layer"])

    def test_a_keyless_payload_is_passed_over_and_named(self):
        faces = ReadFaces()
        consumer = _consumer(faces)
        result = consumer._act([_notice({"piece": 1314})], [])
        self.assertEqual(result.packets, [])
        self.assertEqual(result.passed_over, ["no area named"])
        self.assertEqual(faces.area_calls, [])
        self.assertEqual(faces.view_calls, [])

    def test_dead_letters_stand_on_the_result(self):
        faces = ReadFaces()
        consumer = _consumer(faces)
        dead = [DeadLetter("gameright_state", "raw", "not an object")]
        result = consumer._act([], dead)
        self.assertEqual(result.dead_letters, dead)
        self.assertEqual(result.packets, [])

    def test_an_empty_wake_records_nothing(self):
        faces = ReadFaces()
        consumer = _consumer(faces)
        result = consumer._act([], [])
        self.assertEqual(result.packets, [])
        self.assertEqual(result.passed_over, [])
        self.assertEqual(result.dead_letters, [])
        self.assertEqual(faces.area_calls, [])
        self.assertEqual(faces.view_calls, [])

    def test_the_consumer_stands_on_the_state_channel(self):
        self.assertEqual(
            AreaWakeConsumer.CHANNELS, ("gameright_state",))
        self.assertEqual(
            AreaWakeConsumer.CONNECTION_NAME, "consumer-area-wake")


if __name__ == "__main__":
    unittest.main()

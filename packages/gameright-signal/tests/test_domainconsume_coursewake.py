"""The course wake consumer (GR #3147), at unit grain:
a course notice naming the seated course composes one
packet — the course's list composed at the asking,
the burst's firings counted — however many firings the
burst carries; a closure firing on the seated course
composes the successor's packet (the seated course
retires in the closure act, and the wake's target is
the successor), and a closure naming the seated course
as its successor composes the seated course's packet;
a firing naming another course, or no course, is
passed over and named, with no read spent on it; the
wake's dead letters stand on the result; an empty wake
records nothing. The read face is a double here, in
the construction's stated form (the face itself is
proved against a scratch PostgreSQL in gameright-doc's
course-notice specimens); the connections are doubles
in the framework's own form, so no database stands for
these cases.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.domainconsume import CourseWakeConsumer  # noqa: E402
from gameright.signal.domainconsume.notices import (  # noqa: E402
    DeadLetter,
    Notice,
)


class FakeDb:
    """The acting connection's double: the framework's
    boundary reads commit/rollback and nothing else where
    the read face is a double."""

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


class ReadFace:
    """The read face's double: every call recorded,
    each call answering in its stated form — a course
    composed, or None where no course stands."""

    def __init__(self, standing=None):
        self.calls = []
        self.standing = standing or {}

    def read_course(self, db, key):
        self.calls.append(key)
        return self.standing.get(key)


def _consumer(face, *, course="specimen-course"):
    return CourseWakeConsumer(
        FakeDb(), FakeDb(), course=course,
        read_course=face.read_course)


def _notice(payload):
    return Notice("gameright_course", payload)


def _composed(key, items=1):
    return {"key": key, "title": f"The {key} course",
            "standing": "standing", "items": items,
            "text": f"the composed list of {key}"}


class CourseWakeConsumerTests(unittest.TestCase):
    def test_a_firing_on_the_seated_course_composes_the_packet(self):
        face = ReadFace({"specimen-course": _composed("specimen-course")})
        consumer = _consumer(face)
        result = consumer._act([_notice({"course": "specimen-course"})], [])
        self.assertEqual(result.course, "specimen-course")
        self.assertEqual(len(result.packets), 1)
        packet = result.packets[0]
        self.assertEqual(packet["course"], "specimen-course")
        self.assertEqual(packet["firings"], 1)
        self.assertIsNone(packet["closed"])
        self.assertEqual(
            packet["standing"], _composed("specimen-course"))
        self.assertEqual(result.passed_over, [])
        self.assertEqual(result.dead_letters, [])
        self.assertEqual(face.calls, ["specimen-course"])

    def test_a_mixed_burst_yields_one_packet_and_names_the_rest(self):
        face = ReadFace({"specimen-course": _composed("specimen-course")})
        consumer = _consumer(face)
        result = consumer._act(
            [_notice({"course": "specimen-course"}),
             _notice({"course": "other-course"}),
             _notice({"course": "specimen-course"})], [])
        self.assertEqual(len(result.packets), 1)
        self.assertEqual(result.packets[0]["firings"], 2)
        self.assertEqual(result.passed_over, ["other-course"])
        self.assertEqual(face.calls, ["specimen-course"])

    def test_a_closure_on_the_seated_course_composes_the_successor(self):
        face = ReadFace(
            {"successor-course": _composed("successor-course", items=2)})
        consumer = _consumer(face)
        result = consumer._act(
            [_notice({"course": "specimen-course",
                      "successor": "successor-course"})], [])
        self.assertEqual(len(result.packets), 1)
        packet = result.packets[0]
        self.assertEqual(packet["course"], "successor-course")
        self.assertEqual(packet["closed"], "specimen-course")
        self.assertEqual(packet["firings"], 1)
        self.assertEqual(
            packet["standing"], _composed("successor-course", items=2))
        self.assertEqual(face.calls, ["successor-course"])

    def test_a_closure_naming_the_seated_course_as_successor(self):
        face = ReadFace({"specimen-course": _composed("specimen-course")})
        consumer = _consumer(face)
        result = consumer._act(
            [_notice({"course": "closing-course",
                      "successor": "specimen-course"})], [])
        self.assertEqual(len(result.packets), 1)
        packet = result.packets[0]
        self.assertEqual(packet["course"], "specimen-course")
        self.assertEqual(packet["firings"], 1)
        self.assertEqual(face.calls, ["specimen-course"])
        self.assertEqual(result.passed_over, [])

    def test_another_courses_firing_is_passed_over_with_no_read(self):
        face = ReadFace()
        consumer = _consumer(face)
        result = consumer._act([_notice({"course": "other-course"})], [])
        self.assertEqual(result.packets, [])
        self.assertEqual(result.passed_over, ["other-course"])
        self.assertEqual(face.calls, [])

    def test_a_keyless_payload_is_passed_over_and_named(self):
        face = ReadFace()
        consumer = _consumer(face)
        result = consumer._act([_notice({"area": "domain-layer"})], [])
        self.assertEqual(result.packets, [])
        self.assertEqual(result.passed_over, ["no course named"])
        self.assertEqual(face.calls, [])

    def test_a_retired_course_reads_as_the_reads_own_answer(self):
        # A closure with no successor standing: the
        # seated course's rows are gone at the asking,
        # and the packet carries the read's answer —
        # no list stands — as it stands.
        face = ReadFace()
        consumer = _consumer(face)
        result = consumer._act(
            [_notice({"course": "specimen-course",
                      "successor": None})], [])
        self.assertEqual(len(result.packets), 1)
        packet = result.packets[0]
        self.assertEqual(packet["course"], "specimen-course")
        self.assertIsNone(packet["standing"])
        self.assertEqual(face.calls, ["specimen-course"])

    def test_dead_letters_stand_on_the_result(self):
        face = ReadFace()
        consumer = _consumer(face)
        dead = [DeadLetter("gameright_course", "raw", "not an object")]
        result = consumer._act([], dead)
        self.assertEqual(result.dead_letters, dead)
        self.assertEqual(result.packets, [])

    def test_an_empty_wake_records_nothing(self):
        face = ReadFace()
        consumer = _consumer(face)
        result = consumer._act([], [])
        self.assertEqual(result.packets, [])
        self.assertEqual(result.passed_over, [])
        self.assertEqual(result.dead_letters, [])
        self.assertEqual(face.calls, [])

    def test_the_consumer_stands_on_the_course_channel(self):
        self.assertEqual(
            CourseWakeConsumer.CHANNELS, ("gameright_course",))
        self.assertEqual(
            CourseWakeConsumer.CONNECTION_NAME, "consumer-course-wake")


if __name__ == "__main__":
    unittest.main()

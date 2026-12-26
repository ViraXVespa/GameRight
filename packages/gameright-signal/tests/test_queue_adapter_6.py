from queueadapterkit import *  # noqa: F401,F403
import json
import unittest
from gameright.signal.queue_adapter import (
    CHAIN_STALLED, JOB_FAILED, JOB_FINISHED, JOB_QUEUED, JOB_REPEATING,
    JOB_STARTED, TENANT_IDLE, TENANT_VERIFICATION_ONLY, DictQueueSource,
    LiveQueueSource, QueueAdapter, QueueConfig, QueueReadError,
    classify_job, live_ps, snapshot_from_state, JobRecord, watch_ps)
from queueadapterkit import HOUSE, SPECIMEN_TITLE, T0, job, result, specimen_blob, types, wire_bytes


class WireEncoding(unittest.TestCase):
    """GR #1706: the queue read takes the host's stream in the
    encoding it is actually written in, tolerates a legacy
    stream, and never dies on the bytes."""

    def source_over(self, payload):
        class Proc:
            returncode = 0
            stderr = b""
            stdout = payload

        return LiveQueueSource(
            config=HOUSE, runner=lambda *a, **k: Proc(),
            clock=lambda: T0)

    def test_pinned_stream_decodes_the_true_title(self):
        snap = self.source_over(wire_bytes(specimen_blob())).snapshot()
        self.assertEqual(snap.jobs["job-2176"].title, SPECIMEN_TITLE)
        self.assertTrue(all(snap.sections_ok.values()))

    def test_legacy_stream_fails_as_a_named_read_error(self):
        # The specimen's own stream, byte for byte: the OEM
        # page folded the title's closing quote onto the
        # structural quote byte (0x22) inside the string, so
        # the document's JSON itself is broken. It cannot be
        # tolerated into a parse — and it no longer kills the
        # read raw: the failure stands in QueueReadError's
        # named form, which the adapter holds as UNKNOWN.
        source = self.source_over(
            wire_bytes(specimen_blob(), legacy=True))
        with self.assertRaises(QueueReadError):
            source.snapshot()

    def test_merely_misdecoded_stream_parses_whole(self):
        # A legacy stream whose damage is prose only: the
        # title's é written as the single ANSI byte 0xE9.
        # The ladder recovers it whole.
        blob = specimen_blob(done_title="DD café run — job-2176")
        payload = json.dumps(blob, ensure_ascii=False).encode("cp1252")
        snap = self.source_over(payload).snapshot()
        self.assertTrue(all(snap.sections_ok.values()))
        self.assertEqual(snap.jobs["job-2176"].title,
                         "DD café run — job-2176")
        self.assertTrue(snap.done["job-2176"].succeeded)

    def test_undecodable_stream_is_a_read_error(self):
        source = self.source_over(b"\x81\x8d not a document at all")
        with self.assertRaises(QueueReadError):
            source.snapshot()

    def test_runner_decode_error_is_a_read_error(self):
        def runner(*a, **k):
            raise UnicodeDecodeError(
                "utf-8", b"\x83", 0, 1, "invalid start byte")

        source = LiveQueueSource(config=HOUSE, runner=runner)
        with self.assertRaises(QueueReadError):
            source.snapshot()

    def test_decode_ladder(self):
        from gameright.signal.queue_source import decode_host_output
        self.assertEqual(decode_host_output(None), "")
        self.assertEqual(decode_host_output("text"), "text")
        self.assertEqual(
            decode_host_output("café —".encode("utf-8")), "café —")
        self.assertEqual(decode_host_output(b"caf\xe9"), "café")
        # A byte no candidate page carries: replaced, never raised.
        self.assertIn("�", decode_host_output(b"\x81"))

    def test_scripts_pin_the_wire_encoding(self):
        for script in (live_ps(r"C:\Users\Vira\Muse\queue"),
                       watch_ps(r"C:\Users\Vira\DepthDriver"
                                r"\smoke-watch.lock")):
            self.assertIn(
                "[Console]::OutputEncoding = [Text.Encoding]::UTF8",
                script)
            self.assertIn("Get-Content -Raw -Encoding UTF8", script)

    def test_adapter_survives_the_specimen_stream_and_recovers(self):
        # The recovery arc in the defect's own shape: the
        # specimen's legacy stream fails one poll in the named
        # form (no events, the error on the health line, the
        # queue UNKNOWN) — where the pre-cure code let a raw
        # UnicodeDecodeError escape the adapter and kill the
        # loop's cycle. The pinned stream then primes the
        # baseline, and the next diff derives the failure the
        # dark span existed to report.
        standing = specimen_blob()
        standing["done"] = []
        standing["running"] = [{
            "job": job("job-leg", title=SPECIMEN_TITLE),
            "file_created": "2026-12-17T05:01:00-06:00"}]
        fallen = specimen_blob()
        fallen["done"] = [{
            "job": job("job-leg", title=SPECIMEN_TITLE),
            "result": result("job-leg", title=SPECIMEN_TITLE,
                             status="failed", exit_code=1)}]
        payloads = [wire_bytes(specimen_blob(), legacy=True),
                    wire_bytes(standing), wire_bytes(fallen)]

        class Proc:
            returncode = 0
            stderr = b""

            def __init__(self, payload):
                self.stdout = payload

        source = LiveQueueSource(
            config=HOUSE,
            runner=lambda *a, **k: Proc(payloads.pop(0)),
            clock=lambda: T0)
        adapter = QueueAdapter(source, config=HOUSE)
        self.assertEqual(adapter.poll(), [])
        self.assertIsNotNone(adapter.last_error)
        self.assertEqual(adapter.poll(), [])
        self.assertIsNone(adapter.last_error)
        events = adapter.poll()
        self.assertIn(JOB_FAILED, types(events))
        self.assertIsNone(adapter.last_error)


if __name__ == "__main__":
    unittest.main()

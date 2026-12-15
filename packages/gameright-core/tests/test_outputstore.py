"""Output store tests: whole bodies behind the short-output surface.

Pins the store itself (handles, retention by count and size, the
cache's degradation), the verdict-line selection on the contract's
own vocabulary, the Reporter's stored presentation (head, verdict
lines, tail, handle), and the ``look output`` read surface.
"""
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import contract, outputstore


def _store(tmp: str, **kwargs) -> outputstore.OutputStore:
    return outputstore.OutputStore(Path(tmp) / "output-store", **kwargs)


class StoreTests(unittest.TestCase):
    def test_put_get_roundtrip_and_handles_in_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = _store(tmp)
            first = store.put(["alpha", "beta"], "prove prove")
            second = store.put(["gamma"], "doc roadmap")
            self.assertEqual((first, second), ("q1", "q2"))
            self.assertEqual(store.get("q1"), ["alpha", "beta"])
            self.assertEqual(store.get("q2"), ["gamma"])
            row = store.describe("q1")
            self.assertEqual(row["label"], "prove prove")
            self.assertEqual(row["lines"], 2)
            self.assertEqual(row["bytes"], len("alpha\nbeta\n".encode()))

    def test_entries_newest_first(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = _store(tmp)
            store.put(["a"], "one")
            store.put(["b"], "two")
            self.assertEqual(
                [row["handle"] for row in store.entries()], ["q2", "q1"]
            )

    def test_retention_by_count_drops_oldest_and_its_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = _store(tmp, max_entries=3)
            for i in range(5):
                store.put([f"body {i}"], "cmd")
            self.assertEqual(
                [row["handle"] for row in store.entries()], ["q5", "q4", "q3"]
            )
            self.assertIsNone(store.get("q2"))
            self.assertFalse(store.entry_path("q1").exists())

    def test_retention_by_size_drops_oldest(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = _store(tmp, max_bytes=30)
            store.put(["0123456789"], "a")  # 11 bytes
            store.put(["0123456789"], "b")  # 22 total
            store.put(["0123456789"], "c")  # 33 total -> q1 pruned
            self.assertEqual(
                [row["handle"] for row in store.entries()], ["q3", "q2"]
            )

    def test_newest_body_stands_even_over_the_size_budget(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = _store(tmp, max_bytes=5)
            handle = store.put(["a body far over five bytes"], "big")
            self.assertEqual(store.get(handle), ["a body far over five bytes"])

    def test_missing_handle_and_bad_handles_read_as_none(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = _store(tmp)
            store.put(["a"], "x")
            self.assertIsNone(store.get("q99"))
            self.assertIsNone(store.describe("q99"))
            for bad in ("../q1", "q", "x1", "q1.txt", ""):
                self.assertIsNone(store.get(bad), bad)
                self.assertIsNone(store.describe(bad), bad)

    def test_lost_index_still_serves_and_never_reissues_a_handle(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = _store(tmp)
            store.put(["kept"], "x")
            (store.root / outputstore.INDEX_NAME).unlink()
            self.assertEqual(store.get("q1"), ["kept"])
            self.assertEqual(store.describe("q1")["handle"], "q1")
            self.assertEqual(store.put(["next"], "y"), "q2")

    def test_corrupt_index_is_a_cache_loss_not_a_crash(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = _store(tmp)
            store.root.mkdir(parents=True)
            (store.root / outputstore.INDEX_NAME).write_text("{nope")
            handle = store.put(["fine"], "x")
            self.assertEqual(store.get(handle), ["fine"])


class VerdictLineTests(unittest.TestCase):
    def test_selects_the_contracts_vocabulary(self):
        lines = [
            "an ordinary body line",
            "check file-cap: FAIL",
            "the FAILURE count is not a verdict",
            "a PASSING grade is not one either",
            "check diff-stale: PASS",
            "RESULT INFO tools=3",
            "prose about failing tests, lower case, is not denominated",
        ]
        self.assertEqual(
            outputstore.verdict_lines(lines),
            ["check file-cap: FAIL", "check diff-stale: PASS", "RESULT INFO tools=3"],
        )

    def test_limit_and_total_count(self):
        lines = [f"check c{i}: FAIL" for i in range(15)]
        self.assertEqual(len(outputstore.verdict_lines(lines)), 10)
        self.assertEqual(outputstore.count_verdict_lines(lines), 15)


class StoredPresentationTests(unittest.TestCase):
    def _run(self, lines, **kwargs):
        stream = io.StringIO()
        reporter = contract.Reporter(stream, **kwargs)
        for text in lines:
            reporter.line(text)
        code = reporter.finish("FAIL", bad=1)
        return code, stream.getvalue().splitlines()

    def test_head_verdicts_tail_and_handle_served(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = _store(tmp)
            lines = [f"body line {i}" for i in range(40)]
            lines[20] = "check widgets: FAIL"
            code, printed = self._run(
                lines, max_lines=10, max_bytes=100_000, store=store, label="prove prove"
            )
            self.assertEqual(code, 1)
            self.assertEqual(printed[0], "body line 0")
            self.assertIn("check widgets: FAIL", printed)
            self.assertIn("body line 39", printed)
            self.assertEqual(printed[-1], "RESULT FAIL bad=1")
            note = printed[-2]
            self.assertIn("line(s) omitted (stdout budget)", note)
            self.assertIn("output=q1", note)
            self.assertIn(f"detail={store.entry_path('q1')}", note)
            self.assertEqual(store.get("q1"), lines)
            body_printed = [
                text
                for text in printed
                if text.startswith("body line") or text == "check widgets: FAIL"
            ]
            self.assertLessEqual(len(body_printed), 10)

    def test_verdict_header_denominates_served_of_total(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = _store(tmp)
            lines = [f"plain {i}" for i in range(60)]
            for i in range(15, 30):
                lines[i] = f"check c{i}: FAIL"
            _, printed = self._run(lines, max_lines=30, max_bytes=100_000, store=store)
            headers = [t for t in printed if "verdict lines from the omitted body" in t]
            self.assertEqual(len(headers), 1)
            self.assertIn("(10 of 15)", headers[0])

    def test_fitting_body_is_not_stored(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = _store(tmp)
            code, printed = self._run(["short"], max_lines=10, store=store)
            self.assertEqual(code, 1)
            self.assertEqual(printed, ["short", "RESULT FAIL bad=1"])
            self.assertEqual(store.entries(), [])

    def test_byte_budget_trims_tail_before_verdicts(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = _store(tmp)
            lines = ["head"]
            lines += [f"mid {i}" for i in range(8)]
            lines.append("check core: FAIL")
            lines += ["tail " + "x" * 60 for _ in range(6)]
            _, printed = self._run(lines, max_lines=30, max_bytes=120, store=store)
            self.assertIn("check core: FAIL", printed)
            self.assertNotIn("tail " + "x" * 60, printed)

    def test_byte_only_overflow_serves_no_line_twice(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = _store(tmp)
            lines = ["y" * 40, "z" * 40, "w" * 40]
            _, printed = self._run(lines, max_lines=30, max_bytes=100, store=store)
            served = [t for t in printed if t in lines]
            self.assertEqual(len(served), len(set(served)))
            self.assertEqual(store.get("q1"), lines)


class ReadSurfaceTests(unittest.TestCase):
    def _filled(self, tmp: str) -> outputstore.OutputStore:
        store = _store(tmp)
        store.put([f"row {i}" for i in range(1, 8)], "prove prove")
        store.put(["only line"], "doc roadmap")
        return store

    def test_list_mode_names_entries_newest_first(self):
        with tempfile.TemporaryDirectory() as tmp:
            found = outputstore.build_output(self._filled(tmp))
            self.assertEqual(found.status, "INFO")
            self.assertEqual(found.fields["entries"], 2)
            self.assertIn("q2", found.lines[1])
            self.assertIn("q1", found.lines[2])

    def test_list_mode_empty_store_is_plain_info(self):
        with tempfile.TemporaryDirectory() as tmp:
            found = outputstore.build_output(_store(tmp))
            self.assertEqual(found.status, "INFO")
            self.assertEqual(found.fields["entries"], 0)
            self.assertIn("never the source of a fact", found.lines[1])

    def test_page_mode_serves_the_slice_and_points_onward(self):
        with tempfile.TemporaryDirectory() as tmp:
            found = outputstore.build_output(
                self._filled(tmp), "q1", start=3, count=2
            )
            self.assertEqual(found.fields["from"], 3)
            self.assertEqual(found.fields["to"], 4)
            self.assertIn("row 3", found.lines)
            self.assertIn("row 4", found.lines)
            self.assertTrue(any("--start 5" in line for line in found.lines))

    def test_match_mode_serves_numbered_hits(self):
        with tempfile.TemporaryDirectory() as tmp:
            found = outputstore.build_output(self._filled(tmp), "q1", match="row 6")
            self.assertEqual(found.fields["matched"], 1)
            self.assertIn("6: row 6", found.lines)

    def test_missing_handle_is_info_not_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            found = outputstore.build_output(self._filled(tmp), "q99")
            self.assertEqual(found.status, "INFO")
            self.assertEqual(found.fields["found"], 0)
            self.assertIn("Re-run the command", found.lines[1])

    def test_start_past_the_end_is_plain_info(self):
        with tempfile.TemporaryDirectory() as tmp:
            found = outputstore.build_output(self._filled(tmp), "q1", start=99)
            self.assertEqual(found.status, "INFO")
            self.assertEqual(found.fields["found"], 0)


if __name__ == "__main__":
    unittest.main()

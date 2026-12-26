from outputstorekit import *  # noqa: F401,F403
import tempfile
import unittest
from gameright.core import contract, outputstore
from outputstorekit import _store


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

from scenarioprofilekit import *  # noqa: F401,F403
import unittest
from pathlib import Path
from unittest import mock
from gameright.core import definitions, scenarioprofile, setupproof
from scenarioprofilekit import make_tree


class WriteFormTests(unittest.TestCase):
    """Issue #1093: the block writer carries the stated
    write form (docs/setup.md: the files the setup writes
    carry \\n endings on every platform; the write form
    names them). The byte read is the pin the issue names;
    the recorded kwargs follow the house's standing
    write-form pin — a byte read alone
    cannot see the platform text mode's translation on a
    platform whose text mode does not translate, so the
    form itself is pinned beside the bytes."""

    def _writes(self, notes):
        raise NotImplementedError

    def test_block_writes_carry_lf_bytes(self):
        tmp, root = make_tree({})
        self.addCleanup(tmp.cleanup)
        notes = root / "SETUP_NOTES.md"
        seen: list[dict] = []
        real_write_text = Path.write_text

        def recording(self, data, *args, **kwargs):
            seen.append(kwargs)
            return real_write_text(self, data, *args, **kwargs)

        with mock.patch.object(Path, "write_text", recording):
            self._writes(notes)
        self.assertTrue(seen)
        for kwargs in seen:
            self.assertEqual(kwargs.get("newline"), "\n")
            self.assertEqual(kwargs.get("encoding"), "utf-8")
        data = notes.read_bytes()
        self.assertNotIn(b"\r\n", data)
        self.assertIn(b"\n", data)

    def _writes(self, notes):
        scenarioprofile.write_block(notes, "shared", "2026-12-17")
        notes.write_text(
            notes.read_text(encoding="utf-8") + "\nProse.\n",
            encoding="utf-8", newline="\n",
        )
        scenarioprofile.write_block(notes, "solo", "2026-12-18")


if __name__ == "__main__":
    unittest.main()

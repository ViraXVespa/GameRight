from setuproofkit import *  # noqa: F401,F403
import unittest
from pathlib import Path
from unittest import mock
from gameright.core import (
    __version__, definitions, scenarioprofile, setupproof, starter,
)
from setuproofkit import BASE_FILES, dummy_registry, make_tree, record_all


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

    def test_block_writes_carry_lf_bytes(self):
        tmp, root = make_tree(BASE_FILES)
        self.addCleanup(tmp.cleanup)
        registry = dummy_registry()
        notes = root / "SETUP_NOTES.md"
        seen: list[dict] = []
        real_write_text = Path.write_text

        def recording(self, data, *args, **kwargs):
            seen.append(kwargs)
            return real_write_text(self, data, *args, **kwargs)

        with mock.patch.object(Path, "write_text", recording):
            # create beside the standing prose, then replace
            # between the markers: both of the writer's paths.
            setupproof.write_block(notes, record_all(root, registry))
            setupproof.write_block(notes, record_all(root, registry))
        self.assertTrue(seen)
        for kwargs in seen:
            self.assertEqual(kwargs.get("newline"), "\n")
            self.assertEqual(kwargs.get("encoding"), "utf-8")
        data = notes.read_bytes()
        self.assertNotIn(b"\r\n", data)
        self.assertIn(b"\n", data)


if __name__ == "__main__":
    unittest.main()

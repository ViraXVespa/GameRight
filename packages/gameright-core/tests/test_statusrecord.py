"""``gameright status record-append`` (issue #1049):
the dated-entry append over specimen record files —
an entry filed in the standing format with its index
line written, the same entry re-run appending nothing,
a second entry standing after the first, a stale
index line refreshed in place with its block left
standing, and a format mismatch refused in plain
words with the file byte-unchanged. The in-file index
form and the config's refusals stand here too.
"""
import io
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import definitions, statusrecord
from gameright.core.cli import Context
from gameright.core.contract import Reporter
from gameright.core.registry import Registry

AT = "2026-12-17T21:05:00-06:00"
DATE = "2026-12-17"


class RecordAppendTests(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.record = self.dir / "log.md"
        self.index = self.dir / "INDEX.md"
        registry = Registry()
        definitions.register(registry)
        self.command = registry.get("status", "record-append")

    def run_tool(self, title="First entry", entry="Body one.", **over):
        args = SimpleNamespace(
            file=str(self.record),
            title=title,
            entry=entry,
            entry_file=None,
            at=AT,
            config=None,
        )
        for key, value in over.items():
            setattr(args, key, value)
        out = Reporter(io.StringIO())
        ctx = Context(self.command, args, out, Registry())
        status, fields = statusrecord.record_append(ctx)
        return status, fields, out.buffered

    def test_append_creates_record_and_index(self):
        status, fields, lines = self.run_tool()
        self.assertEqual(status, "PASS")
        self.assertEqual(
            (fields["block"], fields["index"], fields["created"]),
            ("appended", "appended", "record+index"),
        )
        self.assertEqual(
            self.record.read_text(encoding="utf-8"),
            f"## {DATE} — First entry\n\nBody one.\n",
        )
        self.assertEqual(
            self.index.read_text(encoding="utf-8"), f"- {DATE} — First entry\n"
        )
        self.assertTrue(any("block: appended" in line for line in lines))

    def test_rerun_appends_nothing_and_says_so(self):
        self.run_tool()
        record_bytes = self.record.read_bytes()
        index_bytes = self.index.read_bytes()
        status, fields, _ = self.run_tool()
        self.assertEqual(status, "PASS")
        self.assertEqual((fields["block"], fields["index"]), ("standing", "standing"))
        self.assertEqual(fields["created"], "none")
        self.assertEqual(self.record.read_bytes(), record_bytes)
        self.assertEqual(self.index.read_bytes(), index_bytes)

    def test_second_entry_stands_after_the_first(self):
        self.run_tool()
        status, fields, _ = self.run_tool(
            title="Second entry", entry="Body two.", at="2026-12-18T09:00:00-06:00"
        )
        self.assertEqual((fields["block"], fields["index"]), ("appended", "appended"))
        self.assertEqual(
            self.record.read_text(encoding="utf-8"),
            f"## {DATE} — First entry\n\nBody one.\n\n"
            "## 2026-12-18 — Second entry\n\nBody two.\n",
        )
        self.assertEqual(
            self.index.read_text(encoding="utf-8"),
            f"- {DATE} — First entry\n- 2026-12-18 — Second entry\n",
        )

    def test_stale_index_line_refreshed_block_not_duplicated(self):
        self.run_tool()
        self.run_tool(title="Second entry", entry="Body two.", at="2026-12-18T09:00:00-06:00")
        stale = self.index.read_text(encoding="utf-8").replace(
            f"- {DATE} — First entry", f"- {DATE}: First entry (old form)"
        )
        self.index.write_text(stale, encoding="utf-8", newline="\n")
        status, fields, _ = self.run_tool(entry="Moved-on text.")
        self.assertEqual((fields["block"], fields["index"]), ("standing", "refreshed"))
        self.assertEqual(
            self.index.read_text(encoding="utf-8"),
            f"- {DATE} — First entry\n- 2026-12-18 — Second entry\n",
        )
        # The standing block is never rewritten: the first writing stands.
        self.assertIn("Body one.", self.record.read_text(encoding="utf-8"))
        self.assertNotIn("Moved-on text.", self.record.read_text(encoding="utf-8"))

    def test_crlf_record_refused_byte_unchanged(self):
        self.record.write_bytes(b"## Old\r\n\r\nBody.\r\n")
        before = self.record.read_bytes()
        status, fields, lines = self.run_tool()
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "crlf-standing")
        self.assertTrue(any("refused" in line for line in lines))
        self.assertEqual(self.record.read_bytes(), before)
        self.assertFalse(self.index.exists())

    def test_in_file_index_blocks_above_index_last(self):
        config = self.dir / "format.toml"
        config.write_text('index_heading = "## Index"\n', encoding="utf-8")
        self.record.write_text("# Log\n", encoding="utf-8", newline="\n")
        status, fields, _ = self.run_tool(config=str(config))
        self.assertEqual(status, "FAIL")  # heading absent from a non-empty file
        self.record.write_text("# Log\n\n## Index\n", encoding="utf-8", newline="\n")
        status, fields, _ = self.run_tool(config=str(config))
        self.assertEqual((fields["block"], fields["index"]), ("appended", "appended"))
        self.run_tool(title="Second entry", entry="Body two.", config=str(config))
        self.assertEqual(
            self.record.read_text(encoding="utf-8"),
            "# Log\n\n"
            f"## {DATE} — First entry\n\nBody one.\n\n"
            f"## {DATE} — Second entry\n\nBody two.\n\n"
            f"## Index\n- {DATE} — First entry\n- {DATE} — Second entry\n",
        )
        self.assertFalse(self.index.exists())

    def test_config_and_input_refusals(self):
        bad = self.dir / "bad.toml"
        bad.write_text('heading = "## {date} only"\n', encoding="utf-8")
        status, fields, _ = self.run_tool(config=str(bad))
        self.assertEqual((status, fields["error"]), ("FAIL", "bad-template"))
        both = self.dir / "both.toml"
        both.write_text(
            'index_file = "I.md"\nindex_heading = "## Index"\n', encoding="utf-8"
        )
        status, fields, _ = self.run_tool(config=str(both))
        self.assertEqual((status, fields["error"]), ("FAIL", "bad-config"))
        status, fields, _ = self.run_tool(at="not a timestamp")
        self.assertEqual((status, fields["error"]), ("FAIL", "bad-timestamp"))
        status, fields, _ = self.run_tool(entry="  \n\n")
        self.assertEqual((status, fields["error"]), ("FAIL", "empty-entry"))
        status, fields, _ = self.run_tool(entry_file=str(self.record))
        self.assertEqual((status, fields["error"]), ("FAIL", "entry-source"))
        self.assertFalse(self.record.exists())

    def test_custom_templates_and_entry_file(self):
        config = self.dir / "format.toml"
        config.write_text(
            'heading = "### {title} ({date})"\nindex_line = "* {title} — {date}"\n',
            encoding="utf-8",
        )
        entry_file = self.dir / "entry.md"
        entry_file.write_text("\nFiled from a file.\n\n", encoding="utf-8")
        status, fields, _ = self.run_tool(
            entry=None, entry_file=str(entry_file), config=str(config)
        )
        self.assertEqual(status, "PASS")
        self.assertEqual(
            self.record.read_text(encoding="utf-8"),
            f"### First entry ({DATE})\n\nFiled from a file.\n",
        )
        self.assertEqual(
            self.index.read_text(encoding="utf-8"), f"* First entry — {DATE}\n"
        )


if __name__ == "__main__":
    unittest.main()

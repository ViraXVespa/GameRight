"""The design index composition (GR #2493, census stage 11):
the index renders from the design docs' own Status and Read
when headers; a doc without its header is a named problem;
and the block standing in this tree's design/README.md is
pinned to the composition, as stage 9's rendered block is
pinned in its doc."""
import tempfile
import unittest
from pathlib import Path

from gameright.doc.designindex import (
    BEGIN,
    END,
    compose_block,
    parse_header,
    read_entries,
    render_index_text,
)

ROOT = Path(__file__).resolve().parents[3]


def _doc(status: str = "current plan", read_when: str = "doing the thing") -> str:
    return f"# A doc\n\nStatus: {status}\nRead when: {read_when}\n\nBody.\n"


class HeaderTests(unittest.TestCase):
    def test_parse_header_strips_the_markdown_break(self):
        text = "# T\n\nStatus: index  \nRead when: you need a topic file  \n"
        self.assertEqual(
            parse_header(text), ("index", "you need a topic file")
        )

    def test_missing_header_reads_empty(self):
        self.assertEqual(parse_header("# T\n\nBody.\n"), ("", ""))


class EntryTests(unittest.TestCase):
    def _folder(self, files: dict[str, str]) -> Path:
        folder = Path(tempfile.mkdtemp())
        for name, text in files.items():
            (folder / name).write_text(text, encoding="utf-8")
        return folder

    def test_entries_in_name_order_index_excepted(self):
        folder = self._folder(
            {"b.md": _doc(), "a.md": _doc("record", "the record"), "README.md": _doc("index", "the front door")}
        )
        entries, problems = read_entries(folder)
        self.assertEqual(problems, [])
        self.assertEqual(
            entries,
            [("a.md", "record", "the record"), ("b.md", "current plan", "doing the thing")],
        )

    def test_doc_without_a_header_is_a_named_problem(self):
        folder = self._folder({"a.md": "# A\n\nNo headers here.\n"})
        entries, problems = read_entries(folder)
        self.assertEqual(entries, [])
        self.assertEqual(len(problems), 1)
        self.assertIn("a.md", problems[0])
        self.assertIn("Status", problems[0])


class BlockTests(unittest.TestCase):
    def test_block_shape(self):
        block = compose_block([("a.md", "record", "the record")])
        lines = block.split("\n")
        self.assertEqual(lines[0], BEGIN)
        self.assertEqual(lines[-1], END)
        self.assertIn("| `a.md` | record | the record |", lines)

    def test_render_replaces_the_standing_block(self):
        text = f"prose\n\n{compose_block([('a.md', 'record', 'old')])}\n\nafter\n"
        new, problem = render_index_text(
            text, [("a.md", "record", "new"), ("b.md", "index", "the door")]
        )
        self.assertEqual(problem, "")
        self.assertIn("| `a.md` | record | new |", new)
        self.assertIn("| `b.md` | index | the door |", new)
        self.assertTrue(new.startswith("prose"))
        self.assertTrue(new.endswith("after\n"))

    def test_render_without_markers_refuses(self):
        _new, problem = render_index_text("no markers here\n", [])
        self.assertIn("no single pair", problem)


class StandingIndexPinTests(unittest.TestCase):
    """The pin: the block standing in this tree's design/README.md
    is the composition over this tree's design docs — a design
    landing that births a doc re-renders the block in its own
    act or reds here."""

    def test_readme_block_is_the_composition(self):
        readme = (ROOT / "design" / "README.md").read_text(encoding="utf-8")
        entries, problems = read_entries(ROOT / "design")
        self.assertEqual(problems, [])
        begin = readme.index(BEGIN)
        end = readme.index(END) + len(END)
        self.assertEqual(readme[begin:end], compose_block(entries))


if __name__ == "__main__":
    unittest.main()

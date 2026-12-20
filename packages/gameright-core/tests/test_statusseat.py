"""``gameright status seat-span`` / ``seat-table``
(issue #1480): the seat leg's phase-span records — a
record appended once per seat with its spans as fields,
the Prove leg's two halves stated apart, a duplicate
refused with the first writing standing, the store
resolved --store → the config's seat_spans: path
(layered) → seat-spans.d at the root, and the table
rendering every record with the medians the acceptance
reads, the small builds' own among them. A malformed
record fails the table's read and names its file.
"""
import io
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import definitions, statuspacket, statusseat, statusseattable
from gameright.core.cli import Context
from gameright.core.contract import Reporter
from gameright.core.registry import Registry

SPANS = dict(
    setup=240,
    survey=900,
    build=1500,
    prove_cheap=30,
    prove_heavy_local=0,
    ci_wait=600,
    landing=300,
    regates=1,
)


def make_ctx(command, **args):
    out = Reporter(io.StringIO())
    return Context(command, SimpleNamespace(**args), out, Registry()), out


class SeatSpanTests(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.store = self.dir / "spans"
        registry = Registry()
        definitions.register(registry)
        self.span_cmd = registry.get("status", "seat-span")
        self.table_cmd = registry.get("status", "seat-table")

    def run_span(self, seat="seat-a", **over):
        args = dict(
            root=str(self.dir),
            requester="default",
            store=str(self.store),
            seat=seat,
            repo="ViraXVespa/GameRight",
            issue="1480",
            size="small",
            date="2026-12-20",
            contention="pool stood down; sole seat",
            **SPANS,
        )
        args.update(over)
        ctx, out = make_ctx(self.span_cmd, **args)
        status, fields = statusseat.seat_span(ctx)
        return status, fields, out.buffered

    def run_table(self, **over):
        args = dict(
            root=str(self.dir), requester="default", store=str(self.store)
        )
        args.update(over)
        ctx, out = make_ctx(self.table_cmd, **args)
        status, fields = statusseattable.seat_table(ctx)
        return status, fields, out.buffered

    def test_record_written_with_spans_as_fields(self):
        status, fields, _ = self.run_span()
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["total_s"], 3570)
        text = (self.store / "seat-a.md").read_text(encoding="utf-8")
        record = statusseat.parse_record(text, "seat-a.md")
        self.assertEqual(record.spans["prove_cheap"], 30)
        self.assertEqual(record.spans["prove_heavy_local"], 0)
        self.assertEqual(record.regates, 1)
        self.assertEqual(record.build, "small")
        self.assertEqual(record.total, 3570)

    def test_duplicate_seat_refuses_first_writing_stands(self):
        self.run_span()
        before = (self.store / "seat-a.md").read_bytes()
        status, fields, lines = self.run_span(survey=1)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "already-recorded")
        self.assertEqual((self.store / "seat-a.md").read_bytes(), before)
        self.assertTrue(any("first writing stands" in line for line in lines))

    def test_bad_inputs_refuse(self):
        for over, slug in [
            (dict(seat="a/b"), "bad-seat"),
            (dict(repo="noslash"), "bad-repo"),
            (dict(issue="x1"), "bad-issue"),
            (dict(size="medium"), "bad-build"),
            (dict(date="20-12-2026"), "bad-date"),
            (dict(setup=-1), "bad-span"),
            (dict(ci_wait="soon"), "bad-span"),
        ]:
            status, fields, _ = self.run_span(**over)
            self.assertEqual(status, "FAIL", over)
            self.assertEqual(fields["error"], slug, over)
        self.assertFalse(self.store.exists())

    def test_table_renders_rows_and_medians(self):
        self.run_span()
        self.run_span(
            seat="seat-b",
            size="large",
            setup=600,
            survey=1800,
            build=7200,
            prove_cheap=45,
            prove_heavy_local=900,
            ci_wait=1200,
            landing=400,
            regates=3,
        )
        status, fields, lines = self.run_table()
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["records"], 2)
        self.assertEqual(fields["median_small_total_s"], 3570)
        table = "\n".join(lines)
        self.assertIn("| seat-a |", table)
        self.assertIn("| seat-b |", table)
        self.assertIn("small builds: 1", table)

    def test_table_refuses_an_empty_store(self):
        status, fields, _ = self.run_table()
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "no-store")
        self.store.mkdir(parents=True)
        status, fields, _ = self.run_table()
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "no-records")

    def test_table_names_a_malformed_record(self):
        self.store.mkdir(parents=True)
        (self.store / "broken.md").write_text(
            "# Seat span record — broken\n\n- **seat:** broken\n",
            encoding="utf-8",
        )
        status, fields, lines = self.run_table()
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "malformed-record")
        self.assertTrue(any("broken.md" in line for line in lines))

    def test_config_declares_the_store_layered(self):
        tree = self.dir / "tree"
        (tree / "design").mkdir(parents=True)
        configured = self.dir / "configured-store"
        (tree / "design" / "status.yaml").write_text(
            "requesters:\n  main:\n"
            f"    seat_spans: {configured}\n",
            encoding="utf-8",
        )
        config, problems = statuspacket.load_config(tree)
        self.assertEqual(problems, [])
        watch = statuspacket.resolve_watch(config, "main", None, "")
        self.assertEqual(watch.seat_spans, str(configured))
        status, fields, _ = self.run_span(
            root=str(tree), requester="main", store=""
        )
        self.assertEqual(status, "PASS")
        self.assertTrue((configured / "seat-a.md").exists())

    def test_default_store_stands_at_the_root(self):
        status, fields, _ = self.run_span(root=str(self.dir), store="")
        self.assertEqual(status, "PASS")
        self.assertTrue((self.dir / "seat-spans.d" / "seat-a.md").exists())


if __name__ == "__main__":
    unittest.main()

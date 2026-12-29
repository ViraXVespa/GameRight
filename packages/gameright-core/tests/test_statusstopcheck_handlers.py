from statusstopcheckkit import *  # noqa: F401,F403
import io
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from gameright.core import definitions
from gameright.core.contract import Reporter
from gameright.core.registry import Context, Registry
from gameright.core.statusstopcheck import stop_check
from statusstopcheckkit import gates_record, write_tree


def dispatch(args: SimpleNamespace):
    registry = Registry()
    definitions.register(registry)
    command = registry.get("status", "stop-check")
    stream = io.StringIO()
    out = Reporter(stream)
    ctx = Context(command, args, out, registry)
    status, fields = stop_check(ctx)
    return status, fields, out.buffered


def make_args(**overrides) -> SimpleNamespace:
    base = {
        "root": "",
        "requester": "",
        "record": "",
        "tree": "",
        "serve": "",
        "rows_read": "",
        "queue_read": "",
        "surface": [],
    }
    base.update(overrides)
    return SimpleNamespace(**base)


class HandlerTests(unittest.TestCase):
    def test_the_handler_is_the_command_under_test(self):
        self.assertEqual(
            stop_check.__module__,
            "gameright.core.statusstopcheck.check",
        )

    def test_a_named_record_runs_without_a_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp) / "tree")
            record = Path(tmp) / "record.json"
            record.write_text(
                json.dumps(gates_record()), encoding="utf-8"
            )
            status, fields, out = dispatch(
                make_args(record=str(record), tree=str(root))
            )
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "sound")
        self.assertTrue(any("stop check over" in line for line in out))

    def test_the_configured_record_runs_by_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp))
            design = root / "design"
            (design / "status.yaml").write_text(
                "stand_downs: records/sd.json\n", encoding="utf-8"
            )
            records = root / "records"
            records.mkdir()
            (records / "sd.json").write_text(
                json.dumps(gates_record()), encoding="utf-8"
            )
            status, fields, _out = dispatch(make_args(root=str(root)))
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["stand_downs"], 1)

    def test_a_missing_configured_record_is_unverified(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            design = root / "design"
            design.mkdir(parents=True)
            (design / "status.yaml").write_text(
                "stand_downs: records/sd.json\n", encoding="utf-8"
            )
            status, fields, _out = dispatch(make_args(root=str(root)))
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["state"], "unverified")

    def test_a_handed_rows_read_reaches_the_rows_leg(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp) / "tree")
            record = Path(tmp) / "record.json"
            record.write_text(
                json.dumps(
                    {
                        "stand_downs": [
                            {
                                "subject": "The rows",
                                "act": "GR #1951, 2026-12-24",
                                "claims": [{"class": "rows"}],
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            handed = Path(tmp) / "state.json"
            handed.write_text(
                json.dumps({"state": {"workers": [], "work_records": []}}),
                encoding="utf-8",
            )
            status, fields, _out = dispatch(
                make_args(
                    record=str(record),
                    tree=str(root),
                    rows_read=str(handed),
                )
            )
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "sound")

    def test_an_unreadable_handed_read_makes_the_leg_unverified(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp) / "tree")
            record = Path(tmp) / "record.json"
            record.write_text(
                json.dumps(
                    {
                        "stand_downs": [
                            {
                                "subject": "The rows",
                                "act": "GR #1951, 2026-12-24",
                                "claims": [{"class": "rows"}],
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            status, fields, _out = dispatch(
                make_args(
                    record=str(record),
                    tree=str(root),
                    rows_read=str(Path(tmp) / "absent.json"),
                )
            )
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["state"], "unverified")


if __name__ == "__main__":
    unittest.main()

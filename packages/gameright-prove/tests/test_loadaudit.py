"""prove load-audit: the demo's check load-audit, restored."""
from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from gameright.core.cli import main
from gameright.prove.loadaudit import audit, load_audit


def _call(i: str, name: str, **a: object) -> dict:
    return {"type": "assistant", "content": "", "tool_calls": [{"id": i, "name": name, "arguments": json.dumps(a)}]}


ROWS = [
    _call("1", "read_file", target_file="C:\\x\\design\\protocol.md"),
    {"type": "tool_result", "tool_call_id": "1", "content": "p" * 100},
    _call("2", "read_file", target_file="C:\\x\\design\\ui-hud.md"),
    {"type": "tool_result", "tool_call_id": "2", "content": "h" * 50},
    _call("3", "read_file", target_file="C:\\x\\shot.png"),
    {"type": "tool_result", "tool_call_id": "3", "content": "Read image file"},
    _call("4", "ask_user_question", q="x"),
    {"type": "assistant", "content": "I used protocol.md", "tool_calls": []},
]


def _run(*argv: str) -> tuple[int, str]:
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = main(list(argv))
    return code, buf.getvalue()


class LoadAuditTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        (self.dir / "chat_history.jsonl").write_text("\n".join(json.dumps(r) for r in ROWS), encoding="utf-8")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_flags_exactly_the_doc_never_named_again(self) -> None:
        res = audit(ROWS)
        self.assertEqual(res["first_ask_row"], 6)
        self.assertEqual([r["path"] for r in res["reads"] if not r["used"]], ["C:\\x\\design\\ui-hud.md"])

    def test_session_report_is_info_not_a_pass(self) -> None:
        code, out = _run("prove", "load-audit", "--session", str(self.dir))
        self.assertEqual(code, 0, out)
        self.assertIn("RESULT INFO", out)
        self.assertIn("ui-hud.md", out)
        self.assertIn("reads: 3", out)

    def test_file_flag_reads_the_named_log(self) -> None:
        found = load_audit(None, str(self.dir / "chat_history.jsonl"))
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["unused"], 1)

    def test_missing_log_fails_plainly(self) -> None:
        code, out = _run("prove", "load-audit", "--file", str(self.dir / "none.jsonl"))
        self.assertEqual(code, 1, out)
        self.assertIn("Nothing was audited", out)
        self.assertNotIn("PASS", out)

    def test_no_session_named_fails_plainly(self) -> None:
        found = load_audit(None, None)
        self.assertEqual(found.status, "FAIL")
        self.assertIn("no session named", found.lines[0])


if __name__ == "__main__":
    unittest.main()

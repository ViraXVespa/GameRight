"""The done-before-open gate (issue #538): the parse
(a declaration's shape problems are named in plain
words and run nothing), the run (every declared entry
runs; exit 0 passes, a non-zero exit is a MISS with
the entry's fix printed verbatim, an entry that
cannot run is unrunnable — its own class, never
skipped, never a pass), the verdict classes (clear /
missed / defective / unverified, and no declaration
anywhere is a refusal, never a vacuous pass), the
handler's path resolution (--config direct, the
landing: key, the design/landing.yaml default), the
boundary-2 answer (a declared test-suite run is
treated as what it is declared as — the protocol
detects no intent — with the doctrine on the
verdict's face), and the MCP posture (classified
write, refused outright through the server).

Fixture checks are small Python scripts written into
temporary trees and run for real; no test touches a
live declaration.
"""
import io
import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import definitions, mcp, statuslanding
from gameright.core.contract import Reporter
from gameright.core.registry import Context, Registry, load_registry
from gameright.core.statuslanding import parse_declaration, run_landing_check

NOW = datetime(2026, 12, 14, 8, 0, 0, tzinfo=timezone.utc)
PY = sys.executable

SCRIPTS = {
    "ok.py": "import sys\nsys.exit(0)\n",
    "bad.py": (
        "import sys\n"
        "print('the changelog has no entry for this change')\n"
        "sys.exit(3)\n"
    ),
    "loud.py": (
        "import sys\n"
        "for i in range(25):\n"
        "    print(f'line {i}')\n"
        "sys.exit(1)\n"
    ),
    "slow.py": "import time\ntime.sleep(5)\n",
    "marker.py": (
        "import pathlib, sys\n"
        "pathlib.Path(sys.argv[1]).write_text('ran', encoding='utf-8')\n"
    ),
}


def write_files(root: Path, files: dict[str, str]) -> None:
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def make_tree(files: dict[str, str]) -> tuple[tempfile.TemporaryDirectory, Path]:
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    write_files(root, files)
    return tmp, root


def declaration(entries: list[tuple[str, str, str, int | None]]) -> str:
    lines = ["checks:"]
    for name, run, fix, timeout in entries:
        lines.append(f"  {name}:")
        lines.append(f"    run: {run}")
        lines.append(f"    fix: {fix}")
        if timeout is not None:
            lines.append(f"    timeout: {timeout}")
    return "\n".join(lines) + "\n"


def script_run(root: Path, script: str, extra: str = "") -> str:
    return f"{PY} {root / script}{extra}"


class ParseTests(unittest.TestCase):
    def test_entries_parse_in_declaration_order_with_defaults(self):
        entries, problems = parse_declaration(
            declaration(
                [
                    ("changelog", "gameright doc changelog check", "Add the entry.", None),
                    ("caps", "gameright prove file-cap", "Cut the file.", 45),
                ]
            )
        )
        self.assertEqual(problems, [])
        self.assertEqual([e["name"] for e in entries], ["changelog", "caps"])
        self.assertEqual(entries[0]["timeout"], statuslanding.DEFAULT_TIMEOUT)
        self.assertEqual(entries[1]["timeout"], 45)

    def test_a_missing_fix_is_a_problem_and_parses_no_entries(self):
        entries, problems = parse_declaration(
            "checks:\n  changelog:\n    run: gameright doc changelog check\n"
        )
        self.assertEqual(entries, [])
        self.assertTrue(any("no fix:" in p for p in problems), problems)

    def test_a_missing_run_is_a_problem(self):
        _entries, problems = parse_declaration(
            "checks:\n  changelog:\n    fix: Add the entry.\n"
        )
        self.assertTrue(any("no run:" in p for p in problems), problems)

    def test_unknown_keys_at_either_level_are_problems(self):
        _e, problems = parse_declaration(
            "checks:\n  a:\n    run: x\n    fix: y\n    speedy: yes\nother: 1\n"
        )
        self.assertTrue(any("unknown key 'speedy'" in p for p in problems), problems)
        self.assertTrue(any("unknown key 'other'" in p for p in problems), problems)

    def test_a_bad_timeout_is_a_problem(self):
        for bad in ("soon", "0", "-3"):
            _e, problems = parse_declaration(
                f"checks:\n  a:\n    run: x\n    fix: y\n    timeout: {bad}\n"
            )
            self.assertTrue(
                any("positive whole number" in p for p in problems),
                (bad, problems),
            )

    def test_no_checks_declared_is_a_problem(self):
        for text in ("checks: {}\n", "checks:\n", ""):
            _e, problems = parse_declaration(text)
            self.assertTrue(problems, text)

    def test_the_docstring_example_parses_cleanly(self):
        # The declaration example in the module docstring is the
        # shape the docs promise; it must be a shape the parser
        # takes (issue #597: the example once wrapped its fix:
        # value, a form the parser refuses).
        lines = statuslanding.__doc__.splitlines()
        start = lines.index("    checks:")
        block = []
        for line in lines[start:]:
            if line.strip() and not line.startswith("    "):
                break
            block.append(line[4:])
            if not line.strip():
                break
        entries, problems = parse_declaration("\n".join(block) + "\n")
        self.assertEqual(problems, [])
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["name"], "changelog")
        self.assertEqual(entries[0]["run"], "gameright doc changelog check")
        self.assertEqual(
            entries[0]["fix"],
            "Add the entry this change owes under "
            "changelog/unreleased/, in the pool's shape.",
        )
        self.assertEqual(entries[0]["timeout"], 120)

    def test_a_wrapped_value_is_refused_with_the_single_line_remedy(self):
        entries, problems = parse_declaration(
            "checks:\n"
            "  changelog:\n"
            "    run: gameright doc changelog check\n"
            "    fix: Add the entry this change owes under\n"
            "      changelog/unreleased/, in the pool's shape.\n"
        )
        self.assertEqual(entries, [])
        self.assertEqual(len(problems), 1)
        self.assertIn("line 5 is not a landing entry", problems[0])
        self.assertIn("has no 'key:' shape", problems[0])
        self.assertIn("values are single-line", problems[0])
        self.assertIn("the whole value belongs on its key's line", problems[0])


class RunTests(unittest.TestCase):
    def setUp(self):
        self.tmp, self.root = make_tree(SCRIPTS)
        self.addCleanup(self.tmp.cleanup)
        self.config = self.root / "landing.yaml"

    def run_gate(self, entries):
        self.config.write_text(declaration(entries), encoding="utf-8")
        return run_landing_check(self.config, self.root, now=NOW)

    def test_all_passing_is_a_pass_with_every_entry_named(self):
        found, _detail = self.run_gate(
            [
                ("one", script_run(self.root, "ok.py"), "Fix one.", None),
                ("two", script_run(self.root, "ok.py"), "Fix two.", None),
            ]
        )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["state"], "clear")
        self.assertEqual(found.fields["passed"], 2)
        text = "\n".join(found.lines)
        self.assertIn("ok one", text)
        self.assertIn("ok two", text)
        self.assertIn("landing check: PASS", text)

    def test_a_miss_prints_the_fix_verbatim_and_names_the_passes(self):
        fix = "Add the entry this change owes under changelog/unreleased/, in the pool's shape."
        found, _detail = self.run_gate(
            [
                ("one", script_run(self.root, "ok.py"), "Fix one.", None),
                ("changelog", script_run(self.root, "bad.py"), fix, None),
            ]
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["state"], "missed")
        self.assertEqual(found.fields["missed"], 1)
        text = "\n".join(found.lines)
        self.assertIn("ok one", text)
        self.assertIn("MISS changelog — exit 3", text)
        self.assertIn(f"Fix: {fix}", text)
        self.assertIn("the changelog has no entry for this change", text)

    def test_the_output_tail_is_bounded_and_labelled(self):
        found, _detail = self.run_gate(
            [("loud", script_run(self.root, "loud.py"), "Quiet it.", None)]
        )
        text = "\n".join(found.lines)
        self.assertIn("output (last 10 of 25 line(s)):", text)
        self.assertIn("line 24", text)
        self.assertNotIn("line 14", text)

    def test_a_missing_command_is_unrunnable_never_skipped(self):
        found, _detail = self.run_gate(
            [
                ("gone", "gameright-no-such-executable-538 check", "Fix the path.", None),
                ("one", script_run(self.root, "ok.py"), "Fix one.", None),
            ]
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["state"], "defective")
        self.assertEqual(found.fields["unrunnable"], 1)
        self.assertEqual(found.fields["passed"], 1)
        text = "\n".join(found.lines)
        self.assertIn("UNRUNNABLE gone", text)
        self.assertIn("could not be run", text)

    def test_a_timeout_is_unrunnable_not_a_miss(self):
        found, _detail = self.run_gate(
            [("slow", script_run(self.root, "slow.py"), "Speed it up.", 1)]
        )
        self.assertEqual(found.fields["state"], "defective")
        self.assertEqual(found.fields["unrunnable"], 1)
        self.assertEqual(found.fields["missed"], 0)
        self.assertIn("timed out after 1s", "\n".join(found.lines))

    def test_a_malformed_declaration_runs_nothing(self):
        marker = self.root / "marker.txt"
        self.config.write_text(
            declaration(
                [
                    ("writer", script_run(self.root, "marker.py", f" {marker}"), "Fix.", None),
                    ("broken", script_run(self.root, "ok.py"), "", None),
                ]
            ).replace("    fix: \n", ""),
            encoding="utf-8",
        )
        found, _detail = run_landing_check(self.config, self.root, now=NOW)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "malformed-declaration")
        self.assertFalse(marker.exists())

    def test_an_unreadable_declaration_is_unverified(self):
        found, _detail = run_landing_check(
            self.root / "absent.yaml", self.root, now=NOW
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["state"], "unverified")

    def test_a_declared_test_suite_is_a_check_like_any_other(self):
        # Boundary 2, as designed: the protocol detects no
        # intent. A declaration that names a test-suite run
        # gets a MISS when it fails — and the doctrine
        # excluding tests stands on the verdict's face.
        tmp, tree = make_tree(
            {
                "tests/test_failing.py": (
                    "import unittest\n\n"
                    "class T(unittest.TestCase):\n"
                    "    def test_it(self):\n"
                    "        self.assertEqual(1, 2)\n"
                ),
                "landing.yaml": declaration(
                    [
                        (
                            "suite",
                            f"{PY} -m unittest discover -s tests",
                            "Make the suite green.",
                            None,
                        )
                    ]
                ),
            }
        )
        self.addCleanup(tmp.cleanup)
        found, _detail = run_landing_check(tree / "landing.yaml", tree, now=NOW)
        self.assertEqual(found.fields["state"], "missed")
        text = "\n".join(found.lines)
        self.assertIn("MISS suite", text)
        self.assertIn("Test suites are not landing checks", text)


class HandlerTests(unittest.TestCase):
    def call(self, root: Path, **overrides):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "landing-check")
        values = {"root": str(root), "requester": "", "config": ""}
        values.update(overrides)
        args = SimpleNamespace(**values)
        out = Reporter(io.StringIO())
        ctx = Context(command, args, out, registry)
        status, fields = statuslanding.landing_check(ctx)
        return status, fields, "\n".join(out.buffered)

    def test_no_declaration_anywhere_refuses(self):
        tmp, root = make_tree({})
        self.addCleanup(tmp.cleanup)
        status, fields, text = self.call(root)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "no-declaration")
        self.assertIn("no landing checks are declared", text)

    def test_the_default_declaration_runs(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        write_files(
            root,
            {
                **SCRIPTS,
                "design/landing.yaml": declaration(
                    [("one", script_run(root, "ok.py"), "Fix.", None)]
                ),
            },
        )
        status, fields, _text = self.call(root)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "clear")

    def test_the_configured_landing_path_runs(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        write_files(
            root,
            {
                **SCRIPTS,
                "design/status.yaml": "landing: custom/checks.yaml\n",
                "custom/checks.yaml": declaration(
                    [("one", script_run(root, "ok.py"), "Fix.", None)]
                ),
            },
        )
        status, fields, _text = self.call(root)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["checks"], 1)

    def test_config_direct_skips_a_broken_status_config(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        write_files(
            root,
            {
                **SCRIPTS,
                "design/status.yaml": "bogus-key: 1\n",
                "elsewhere.yaml": declaration(
                    [("one", script_run(root, "ok.py"), "Fix.", None)]
                ),
            },
        )
        status, fields, _text = self.call(
            root, config=str(root / "elsewhere.yaml")
        )
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "clear")


class RegistrationAndMcpTests(unittest.TestCase):
    def test_the_command_and_its_arguments(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "landing-check")
        self.assertEqual(
            [arg.name for arg in command.args],
            ["root", "requester", "config"],
        )

    def test_access_classifies_the_gate_as_writing(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "landing-check")
        self.assertEqual(mcp.ACCESS["status landing-check"], "write")
        self.assertTrue(mcp.command_writes(command, {}))

    def test_mcp_dispatch_refuses_the_gate_outright(self):
        registry = load_registry()
        server = mcp.Server(registry, write=True)
        line = json.dumps(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {
                    "name": "gameright_status",
                    "arguments": {"op": "landing-check"},
                },
            }
        )
        reply = json.loads(server.handle(line))
        result = reply["result"]
        self.assertTrue(result["isError"])
        text = result["content"][0]["text"]
        self.assertIn("local CLI surface", text)
        self.assertIn("cannot be called through the server", text)


if __name__ == "__main__":
    unittest.main()

from provekit import *  # noqa: F401,F403
import os
import sys
import tempfile
import unittest
from pathlib import Path
from gameright.godot.prove import (
    dupes_check,
    format_check,
    script_cap,
    style_check,
    unused_check,
)
import fixtures
from fakebin import executable_form, filesystem_is_case_sensitive  # noqa: E402
from provekit import REPO_ROOT, write


FAKE_GDFORMAT = '''\
import sys

bad = 0
for name in sys.argv[2:]:
    text = open(name, encoding="utf-8").read()
    if "BROKEN" in text:
        sys.stderr.write(
            name + ":\\n\\nBROKEN\\n^\\n\\n"
            "Unexpected token Token('COLON', ':') at line 1, column 1.\\n"
        )
        bad += 1
    elif "MESSY" in text:
        sys.stderr.write("would reformat " + name + "\\n")
        bad += 1
if bad:
    sys.stderr.write("%d files would be reformatted\\n" % bad)
sys.exit(1 if bad else 0)
'''


FAKE_GDLINT = '''\
import sys

problems = 0
for name in sys.argv[1:]:
    lines = open(name, encoding="utf-8").read().splitlines()
    if any("BROKEN" in line for line in lines):
        sys.stderr.write(
            name + ":\\n\\nBROKEN\\n^\\n\\n"
            "Unexpected token Token('COLON', ':') at line 1, column 1.\\n"
        )
        problems += 1
        continue
    for n, line in enumerate(lines, 1):
        if "BadName" in line:
            sys.stderr.write(
                '%s:%d: Error: Class-scope variable name "BadName" '
                "is not valid (class-variable-name)\\n" % (name, n)
            )
            problems += 1
if problems:
    sys.stderr.write("Failure: %d problems found\\n" % problems)
else:
    print("Success: no problems found")
sys.exit(1 if problems else 0)
'''


def plant_fake(bin_dir: Path, name: str, source: str) -> None:
    script = bin_dir / name
    script.write_text(f"#!{sys.executable}\n" + source, encoding="utf-8")
    script.chmod(0o755)
    executable_form(script)


class GdtoolkitSurfaceTests(unittest.TestCase):
    """Issue #1005: prove format / prove style — the gdtoolkit pair.

    The specimens run against fake gdformat/gdlint programs planted
    on PATH (the deps machinery's own resolution finds them there),
    each fake speaking the real program's output grammar, verified
    against gdtoolkit 4.8.0: gdformat --check prints a `would
    reformat <path>` line per file to stderr and exits 1 when any
    stand, gdlint prints `<path>:<line>: Error: <words> (<rule>)`
    per problem to stderr, and both print an unparseable file as a
    block headed by the file's path alone.
    """

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(self._tmp.name)
        self.tree = self.base / "tree"
        self.tree.mkdir()
        self.bin = self.base / "bin"
        self.bin.mkdir()
        plant_fake(self.bin, "gdformat", FAKE_GDFORMAT)
        plant_fake(self.bin, "gdlint", FAKE_GDLINT)
        self._old_path = os.environ.get("PATH", "")
        os.environ["PATH"] = str(self.bin)
        self.addCleanup(self._restore_path)

    def _restore_path(self):
        os.environ["PATH"] = self._old_path

    def test_gdtoolkit_pair_declared_in_the_godot_manifest(self):
        from gameright.core.deps import read_manifest_set

        # The godot manifest stands as per-dependency fragments
        # (issue #2388); the specimen reads the composed set.
        folder = REPO_ROOT / "src" / "gameright" / "godot" / "data" / "deps"
        deps = {
            d.name: d
            for d in read_manifest_set(
                "gameright-godot", tuple(sorted(folder.glob("*.toml")))
            )
        }
        for name in ("gdformat", "gdlint"):
            self.assertIn(name, deps)
            self.assertEqual(deps[name].kind, "program")
            self.assertFalse(deps[name].required)
            self.assertEqual(deps[name].find, (name,))

    def test_format_clean_tree_passes(self):
        write(self.tree, "scripts/clean.gd", "extends RefCounted\n")
        found = format_check(self.tree)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["files"], 1)
        self.assertEqual(found.fields["reformat"], 0)
        self.assertEqual(found.fields["unreadable"], 0)

    def test_format_messy_files_as_findings_and_writes_nothing(self):
        messy = write(
            self.tree, "scripts/messy.gd", "# MESSY\nextends RefCounted\n"
        )
        before = messy.read_bytes()
        found = format_check(self.tree)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["reformat"], 1)
        self.assertIn("FORMAT\tscripts/messy.gd", found.lines)
        # The read-only pin: the check changed no byte of the tree.
        self.assertEqual(messy.read_bytes(), before)

    def test_format_unreadable_file_is_named(self):
        write(self.tree, "scripts/broken.gd", "# BROKEN\nextends RefCounted\n")
        found = format_check(self.tree)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["unreadable"], 1)
        self.assertTrue(
            any(
                line.startswith("UNREADABLE\tscripts/broken.gd\t")
                and "Unexpected token" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_format_no_scripts_passes_with_none_counted(self):
        found = format_check(self.tree)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["files"], 0)

    def test_format_missing_tool_is_the_named_info(self):
        empty = self.base / "empty"
        empty.mkdir()
        os.environ["PATH"] = str(empty)
        write(self.tree, "scripts/a.gd", "extends RefCounted\n")
        found = format_check(self.tree)
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["gdformat"], "missing")
        self.assertIn("declared, not installed", "\n".join(found.lines))

    def test_style_clean_tree_passes(self):
        write(self.tree, "scripts/clean.gd", "extends RefCounted\n")
        found = style_check(self.tree)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["problems"], 0)

    def test_style_violation_rows_carry_the_rule(self):
        write(
            self.tree,
            "scripts/linty.gd",
            "extends RefCounted\n\nvar BadName: int = 1\n",
        )
        found = style_check(self.tree)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["problems"], 1)
        self.assertTrue(
            any(
                line.startswith("STYLE\tscripts/linty.gd:3\tclass-variable-name\t")
                for line in found.lines
            ),
            found.lines,
        )

    def test_style_unreadable_file_is_named(self):
        write(self.tree, "scripts/broken.gd", "# BROKEN\nextends RefCounted\n")
        found = style_check(self.tree)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["unreadable"], 1)

    def test_style_missing_tool_is_the_named_info(self):
        empty = self.base / "empty"
        empty.mkdir()
        os.environ["PATH"] = str(empty)
        write(self.tree, "scripts/a.gd", "extends RefCounted\n")
        found = style_check(self.tree)
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["gdlint"], "missing")

    def test_negative_limit_and_timeout_refused(self):
        write(self.tree, "scripts/a.gd", "extends RefCounted\n")
        found = format_check(self.tree, limit=-1)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "negative-limit")
        found = style_check(self.tree, timeout=-5)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "negative-timeout")

    def test_cli_dispatches_both_checks(self):
        write(self.tree, "scripts/messy.gd", "# MESSY\nextends RefCounted\n")
        code, text = fixtures.run_cli(
            ["prove", "format", "--root", str(self.tree)], self.base
        )
        self.assertEqual(code, 1, text)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("FORMAT\tscripts/messy.gd", text)
        code, text = fixtures.run_cli(
            ["prove", "style", "--root", str(self.tree)], self.base
        )
        self.assertEqual(code, 0, text)
        self.assertIn("RESULT PASS", text)

    def test_no_fixing_form_exists(self):
        # The stated form refuses a fixing form by name: neither
        # command carries an argument that could rewrite the tree.
        from gameright.core.registry import load_registry

        commands = {c.id: c for c in load_registry().commands()}
        for cid in ("prove format", "prove style"):
            self.assertIn(cid, commands)
            for arg in commands[cid].args:
                self.assertNotIn("fix", arg.name, (cid, arg.name))
                self.assertNotIn("write", arg.name, (cid, arg.name))
                self.assertNotIn("apply", arg.name, (cid, arg.name))


if __name__ == "__main__":
    unittest.main()

from provekit import *  # noqa: F401,F403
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
from provekit import write


from provekit import ScriptCapCase  # noqa: E402


class ScriptCapDeclaredRootsTests(ScriptCapCase):
    def test_declared_src_roots_pass_with_no_strays(self):
        write(self.root, "design/routes.yaml", "code_roots: [src]\n")
        write(self.root, "src/a.gd", "extends Node\n")
        write(self.root, "src/deep/b.gd", "extends Node\n")
        found = script_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["checked"], 2)
        self.assertEqual(found.fields["stray"], 0)
        self.assertEqual(found.fields["roots"], "src")

    def test_src_tree_without_a_declaration_reports_strays(self):
        # The pre-#64 behaviour, kept as the undeclared default: a
        # src/ layout is outside the demo's roots, so its scripts
        # are strays until the tree declares its roots.
        write(self.root, "src/a.gd", "extends Node\n")
        found = script_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["stray"], 1)

    def test_declared_roots_still_catch_strays_and_oversize(self):
        write(self.root, "design/routes.yaml", "code_roots: [src]\n")
        write(self.root, "src/big.gd", "#" * 10_000)
        write(self.root, "scenes/door.gd", "extends Node\n")
        found = script_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["over"], 1)
        self.assertEqual(found.fields["stray"], 1)
        self.assertTrue(any("scenes/door.gd" in line for line in found.lines))

    def test_broken_declaration_fails_plainly(self):
        write(self.root, "design/routes.yaml", "code_roots: src\n")
        write(self.root, "src/a.gd", "extends Node\n")
        found = script_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "code-roots-unreadable")
        self.assertEqual(found.fields["checked"], 0)

    def test_declared_stray_ok_acquits_fixture_folders(self):
        # Issue #283: the demo's STRAY_OK as the tree's own data —
        # fixture scripts in a declared folder are not strays.
        write(
            self.root,
            "design/routes.yaml",
            "code_roots: [scripts]\nstray_ok: [examples]\n",
        )
        write(self.root, "scripts/a.gd", "extends Node\n")
        write(self.root, "examples/sample/game.gd", "extends Node\n")
        found = script_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["stray"], 0)
        self.assertTrue(
            any("stray_ok" in line and "examples/sample/game.gd" not in line
                for line in found.lines),
            found.lines,
        )

    def test_undeclared_folder_still_strays_beside_a_declaration(self):
        # The declaration acquits the folders it names, no others.
        write(
            self.root,
            "design/routes.yaml",
            "code_roots: [scripts]\nstray_ok: [examples]\n",
        )
        write(self.root, "scripts/a.gd", "extends Node\n")
        write(self.root, "examples/sample/game.gd", "extends Node\n")
        write(self.root, "scenes/door.gd", "extends Node\n")
        found = script_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["stray"], 1)
        self.assertTrue(any("scenes/door.gd" in line for line in found.lines))

    def test_stray_ok_files_are_still_capped_and_duped(self):
        # The acquittal is the stray rule only: the cap and the
        # duplicate rule judge fixture files exactly as before.
        write(
            self.root,
            "design/routes.yaml",
            "code_roots: [scripts]\nstray_ok: [examples]\n",
        )
        write(self.root, "scripts/a.gd", "extends Node\n")
        write(self.root, "examples/one/big.gd", "#" * 10_000)
        write(self.root, "examples/two/big.gd", "extends Node\n")
        found = script_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["stray"], 0)
        self.assertEqual(found.fields["over"], 1)
        self.assertEqual(found.fields["dupes"], 1)

    def test_broken_stray_ok_declaration_fails_plainly(self):
        write(
            self.root,
            "design/routes.yaml",
            "code_roots: [scripts]\nstray_ok: examples\n",
        )
        write(self.root, "scripts/a.gd", "extends Node\n")
        found = script_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "stray-ok-unreadable")
        self.assertEqual(found.fields["checked"], 0)

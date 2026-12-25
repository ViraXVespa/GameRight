from __future__ import annotations
from extractkit import *  # noqa: F401,F403
from godot_qa import dupes, dupes_gate, extract
from extractkit import ExtractTree


class ExtractPass(ExtractTree):
    def test_pass_existing_owner_with_arithmetic(self):
        rep = extract.run(self.root, key=self.near["key"], owner="scripts/owner.gd")
        self.assertEqual(rep.status, "PASS", rep.lines)
        owner_bytes = (self.root / "scripts/owner.gd").stat().st_size
        a_lines = (self.root / "scripts/a.gd").read_bytes().splitlines(keepends=True)
        moved = sum(len(line) for line in a_lines[2:7])  # first copy: a.gd lines 3-7
        self.assertEqual(rep.fields["owner_bytes"], owner_bytes)
        self.assertEqual(rep.fields["moved_bytes"], moved)
        self.assertEqual(rep.fields["after_bytes"], owner_bytes + moved)
        self.assertEqual(rep.fields["limit"], 10_000)
        self.assertTrue(any("gate owner floor" in line for line in rep.lines))

    def test_owner_holding_a_copy_does_not_grow(self):
        rep = extract.run(self.root, key=self.near["key"], owner="scripts/a.gd")
        self.assertEqual(rep.status, "PASS", rep.lines)
        size = (self.root / "scripts/a.gd").stat().st_size
        self.assertEqual(rep.fields["after_bytes"], size)
        self.assertGreater(rep.fields["moved_bytes"], 0)
        self.assertTrue(any("already holds a copy" in line for line in rep.lines))

    def test_pass_new_module(self):
        rep = extract.run(self.root, key=self.near["key"], new_module="scripts/shared.gd")
        self.assertEqual(rep.status, "PASS", rep.lines)
        self.assertEqual(rep.fields["owner_bytes"], 0)
        self.assertEqual(rep.fields["after_bytes"], rep.fields["moved_bytes"])

    def test_span_bytes_measures_the_named_lines(self):
        p = self.root / "scripts" / "owner.gd"
        self.assertEqual(
            extract._span_bytes(self.root, "scripts/owner.gd:1-2"),
            len("extends RefCounted\n") + 1,
        )
        self.assertEqual(
            extract._span_bytes(self.root, "scripts/owner.gd:3-4"),
            len("static func host() -> void:\n") + len("\tpass\n"),
        )
        self.assertGreater(p.stat().st_size, 0)


class ExtractShapeRefusals(ExtractTree):
    def test_both_owners_refused(self):
        rep = extract.run(
            self.root, key=self.near["key"], owner="scripts/owner.gd",
            new_module="scripts/shared.gd",
        )
        self.assertEqual(rep.status, "FAIL")
        self.assertEqual(rep.fields["error"], "two-owners")

    def test_no_owner_refused(self):
        rep = extract.run(self.root, key=self.near["key"])
        self.assertEqual(rep.status, "FAIL")
        self.assertEqual(rep.fields["error"], "no-owner")

    def test_missing_owner_refused_with_the_remedy(self):
        rep = extract.run(self.root, key=self.near["key"], owner="scripts/nope.gd")
        self.assertEqual(rep.status, "FAIL")
        self.assertEqual(rep.fields["error"], "owner-missing")
        self.assertTrue(any("name it as the new module" in line for line in rep.lines))

    def test_existing_new_module_refused(self):
        rep = extract.run(self.root, key=self.near["key"], new_module="scripts/a.gd")
        self.assertEqual(rep.status, "FAIL")
        self.assertEqual(rep.fields["error"], "module-exists")

    def test_owner_outside_the_tree_refused(self):
        rep = extract.run(self.root, key=self.near["key"], owner="../outside.gd")
        self.assertEqual(rep.status, "FAIL")
        self.assertEqual(rep.fields["error"], "owner-outside-tree")

    def test_no_proposal_is_info_not_a_verdict(self):
        rep = extract.run(self.root)
        self.assertEqual(rep.status, "INFO")
        self.assertEqual(rep.fields["error"], "no-proposal")

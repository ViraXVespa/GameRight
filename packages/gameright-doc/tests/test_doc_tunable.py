from dockit import *  # noqa: F401,F403
import tempfile
from pathlib import Path
from gameright.doc.tunables import build_tunable
from dockit import TUNABLES, TUNABLES_COMBAT, TunableCase


class TunableTests(TunableCase):
    def test_get_exact_and_alias(self):
        found = self.tunable("get", key="CAM_PITCH")
        self.assertEqual(found.status, "PASS")
        self.assertIn("`CAM_PITCH` = -58", found.lines[1])
        alias = self.tunable("get", key="ZOOM_MAX")
        self.assertEqual(alias.fields["matches"], 1)

    def test_get_verbose_shows_aliases(self):
        found = self.tunable("get", key="move_speed", verbose=True)
        self.assertIn("aliases:", "\n".join(found.lines))

    def test_get_miss_fails_plainly(self):
        found = self.tunable("get", key="no_such_key")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["matches"], 0)

    def test_get_missing_main_file_is_info_no_rows(self):
        # The adoption guide's state table promises "no rows to read"
        # for an absent design/tunables*.md; the read actions degrade
        # to INFO. (This test previously pinned a FAIL, contradicting
        # the guide — round-13 audit F5.)
        bare = Path(tempfile.mkdtemp())
        found = build_tunable(bare, "get", {"key": "x"})
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["matches"], 0)
        self.assertIn("no tunables rows to read", found.lines[0])

    def test_list_and_diff_missing_main_file_are_info_no_rows(self):
        # Round-13 audit F5: list and diff are read actions too —
        # same guide-promised degradation as get.
        bare = Path(tempfile.mkdtemp())
        listed = build_tunable(bare, "list", {})
        self.assertEqual(listed.status, "INFO")
        self.assertEqual(listed.fields["rows"], 0)
        self.assertIn("no tunables rows to read", listed.lines[0])
        diffed = build_tunable(bare, "diff", {})
        self.assertEqual(diffed.status, "INFO")
        self.assertIn("no tunables rows to read", diffed.lines[0])

    def test_set_missing_main_file_still_refuses(self):
        # Control: the write actions keep refusing on an absent
        # tunables file — only reads degrade.
        bare = Path(tempfile.mkdtemp())
        found = build_tunable(bare, "set", {"key": "x", "set": "1"})
        self.assertEqual(found.status, "FAIL")

    def test_set_changes_one_cell(self):
        found = self.tunable("set", key="CAM_PITCH", set="-60")
        self.assertEqual(found.fields["changed"], 1)
        self.assertIn("| `CAM_PITCH` | -60 | pitch |", self.read("design/tunables.md").decode())

    def test_set_same_value_skips(self):
        found = self.tunable("set", key="CAM_PITCH", set="-58")
        self.assertEqual(found.fields["changed"], 0)

    def test_set_ambiguous_refuses_and_writes_nothing(self):
        # "ZOOM" substring-matches the combined row's aliases only once;
        # add a true duplicate in combat to make a key ambiguous.
        self.write("design/tunables-combat.md", TUNABLES_COMBAT + "\n## Copy\n\n| Key | Live | Note |\n|-----|------|------|\n| `CAM_PITCH` | -50 | copy |\n")
        before = self.read("design/tunables.md")
        found = self.tunable("set", key="CAM_PITCH", set="0")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("exactly one row", found.lines[0])
        self.assertEqual(self.read("design/tunables.md"), before)

    def test_set_preserves_bom_and_crlf(self):
        self.write("design/tunables.md", TUNABLES.replace("\n", "\r\n"), bom=True)
        self.tunable("set", key="CAM_PITCH", set="-60")
        data = self.read("design/tunables.md")
        self.assertTrue(data.startswith(b"\xef\xbb\xbf"))
        self.assertIn(b"| -60 | pitch |\r\n", data)

    def test_set_dry_run_writes_nothing(self):
        before = self.read("design/tunables.md")
        found = self.tunable("set", key="CAM_PITCH", set="-60", dry_run=True)
        self.assertEqual(found.fields["changed"], 1)
        self.assertEqual(self.read("design/tunables.md"), before)

    def test_add_inserts_row_after_anchor(self):
        found = self.tunable("add", key="CAM_ROLL", after="CAM_PITCH", set="0.1")
        self.assertEqual(found.fields["changed"], 1)
        text = self.read("design/tunables.md").decode()
        row = "| `CAM_ROLL` | 0.1 | - |"
        self.assertIn(row, text)
        self.assertLess(text.index("CAM_PITCH"), text.index("CAM_ROLL"))
        self.assertLess(text.index("CAM_ROLL"), text.index("ZOOM_MIN"))

    def test_add_existing_key_skips(self):
        found = self.tunable("add", key="CAM_PITCH", after="move_speed", set="1")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["changed"], 0)

    def test_add_unknown_anchor_refuses(self):
        found = self.tunable("add", key="NEW", after="ghost", set="1")
        self.assertEqual(found.status, "FAIL")

    def test_list_counts_and_filters(self):
        found = self.tunable("list")
        self.assertEqual(found.fields["total"], 4)
        filtered = self.tunable("list", key="zoom")
        self.assertEqual(filtered.fields["rows"], 1)
        combat = self.tunable("list", system="combat")
        self.assertEqual(combat.fields["total"], 1)

    def test_diff_clean(self):
        found = self.tunable("diff")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["conflicts"], 0)

    def test_diff_flags_conflicting_duplicate(self):
        self.write("design/tunables-combat.md", TUNABLES_COMBAT + "\n## Copy\n\n| Key | Live | Note |\n|-----|------|------|\n| `move_speed` | 9.9 | drifted |\n")
        found = self.tunable("diff")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("drift", found.lines[1])
        # Same value twice is a consistent duplicate, not drift.
        self.write("design/tunables-combat.md", TUNABLES_COMBAT + "\n## Copy\n\n| Key | Live | Note |\n|-----|------|------|\n| `move_speed` | 4.2 | same |\n")
        self.assertEqual(self.tunable("diff").status, "PASS")


def _one_row_doc(title: str, key: str, live: str) -> str:
    return (
        f"# {title}\n\n## Rows\n\n"
        "| Key | Live | Note |\n|-----|------|------|\n"
        f"| `{key}` | {live} | note |\n"
    )

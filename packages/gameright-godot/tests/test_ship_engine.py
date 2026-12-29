"""Ship's Godot 4.8 version parse and declared-engine pin choice."""
import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from fakebin import executable_form  # noqa: E402
from test_ship_itch import ITCH_FAKE_GODOT, make_itch_tree  # noqa: E402
from test_ship_itch import TemplatesCase  # noqa: E402

from gameright.godot.ship import (  # noqa: E402
    _godot_templates_version,
    build_ship_check,
    run_export_itch,
)
from gameright.godot.shipengine import (  # noqa: E402
    order_pinned_godot,
    parse_templates_version,
)

GODOT_48 = ITCH_FAKE_GODOT.replace(
    'print("4.7.2.stable.official.test")',
    'print("4.8.stable.official.6b1d9928d")',
)
# The pinned install's name on this platform, the layout the
# godot dep's home glob reads (issue #2296). The macOS glob
# names one Godot.app, so two pins cannot stand side by side there.
_PIN_FORM = {
    "win32": "Godot_v{}-stable_win64.exe",
    "darwin": "Godot.app/Contents/MacOS/Godot",
}.get(sys.platform, "Godot_v{}-stable_linux.x86_64")
PIN_47 = _PIN_FORM.format("4.7.2")
PIN_48 = _PIN_FORM.format("4.8")
ONE_PIN_SLOT = sys.platform == "darwin"


def declare(root: Path, feature: str) -> None:
    path = root / "project.godot"
    text = path.read_text(encoding="utf-8")
    path.write_text(
        text + f'\nconfig/features=PackedStringArray("{feature}", "Forward Plus")\n',
        encoding="utf-8",
    )


class ParseTests(unittest.TestCase):
    def test_two_part_4_8_is_the_templates_folder(self):
        folder, problem = parse_templates_version(
            "4.8.stable.official.6b1d9928d"
        )
        self.assertEqual(problem, "")
        self.assertEqual(folder, "4.8.stable")

    def test_three_part_4_7_2_parses_as_before(self):
        folder, problem = parse_templates_version(
            "4.7.2.stable.official.test"
        )
        self.assertEqual(problem, "")
        self.assertEqual(folder, "4.7.2.stable")

    def test_unreadable_version_still_refuses(self):
        folder, problem = parse_templates_version("not-a-version")
        self.assertEqual(folder, "")
        self.assertIn("unreadable Godot version string", problem)

    def test_declared_pin_beats_lexical_order(self):
        ordered = order_pinned_godot([PIN_47, PIN_48], "4.8")
        self.assertEqual(ordered[0], PIN_48)

    def test_no_declaration_prefers_the_newer_pin(self):
        ordered = order_pinned_godot([PIN_47, PIN_48], "")
        self.assertEqual(ordered[0], PIN_48)

    def test_legacy_declaration_selects_4_7_2(self):
        ordered = order_pinned_godot([PIN_48, PIN_47], "4.7")
        self.assertEqual(ordered[0], PIN_47)


class EngineCheckTests(TemplatesCase):
    def install(self, folder_name: str):
        folder, patch = self.templates_folder(folder_name)
        (folder / "version.txt").write_text(folder_name + "\n", encoding="utf-8")
        return patch

    def test_explicit_4_8_passes_the_templates_parse(self):
        exe = make_itch_tree(self.root, godot_text=GODOT_48)
        declare(self.root, "4.8")
        with self.install("4.8.stable"):
            found = build_ship_check(self.root, godot=str(exe))
            folder, problem = _godot_templates_version(exe)
        self.assertEqual(problem, "", folder)
        self.assertEqual(folder, "4.8.stable")
        self.assertEqual(found.status, "PASS", found.lines)
        joined = "\n".join(found.lines)
        self.assertIn("4.8.stable", joined)
        self.assertIn("matches the tree's declared 4.8", joined)
        self.assertEqual(found.fields["engine"], "4.8")
        self.assertEqual(found.fields["declared_engine"], "4.8")

    def test_export_preflight_runs_on_a_4_8_tree(self):
        exe = make_itch_tree(self.root, godot_text=GODOT_48)
        declare(self.root, "4.8")
        with self.install("4.8.stable"):
            found = run_export_itch(
                self.root,
                godot=str(exe),
                preset="Windows Desktop",
                channel="windows",
            )
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertNotIn("unreadable", "\n".join(found.lines))

    def test_mismatch_refuses_instead_of_passing(self):
        exe = make_itch_tree(self.root)
        declare(self.root, "4.8")
        with self.install("4.7.2.stable"):
            found = build_ship_check(self.root, godot=str(exe))
        self.assertEqual(found.status, "FAIL")
        joined = "\n".join(found.lines)
        self.assertIn("resolved Godot 4.7.2", joined)
        self.assertIn("declared engine 4.8", joined)
        self.assertNotIn("ready:", joined)
        self.assertEqual(found.fields["engine"], "4.7.2")
        self.assertEqual(found.fields["declared_engine"], "4.8")

    def test_legacy_4_7_matches_a_4_7_2_binary(self):
        exe = make_itch_tree(self.root)
        declare(self.root, "4.7")
        with self.install("4.7.2.stable"):
            found = build_ship_check(self.root, godot=str(exe))
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn(
            "resolved 4.7.2 matches the tree's declared 4.7",
            "\n".join(found.lines),
        )

    def _pins(self, *names: str) -> Path:
        home = self.root / "home"
        folder = home / ".local" / "share" / "godot"
        folder.mkdir(parents=True)
        self._pin_versions = getattr(self, "_pin_versions", {})
        for name in names:
            path = folder / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("pin\n", encoding="utf-8")
            path.chmod(0o755)
            self._pin_versions[str(path)] = "4.8" if "4.8" in name else "4.7.2"
        return home

    def _version_of(self, argv, **_kwargs):
        name = Path(argv[0]).name
        version = getattr(self, "_pin_versions", {}).get(str(Path(argv[0])))
        if "--version" in argv:
            text = (
                "4.8.stable.official.6b1d9928d"
                if (version or ("4.8" if "4.8" in name else "")) == "4.8"
                else "4.7.2.stable.official.test"
            )
            return subprocess.CompletedProcess(argv, 0, text + "\n", "")
        return subprocess.CompletedProcess(argv, 0, "", "")

    def _bare(self, feature: str, *names: str, templates: str):
        make_itch_tree(self.root)
        declare(self.root, feature)
        home = self._pins(*names)
        with mock.patch(
            "gameright.godot.shipengine.Path.home", return_value=home
        ), self.install(templates), mock.patch(
            "gameright.core.deps.shutil.which", return_value=None
        ), mock.patch(
            "gameright.godot.shipengine.subprocess.run",
            side_effect=self._version_of,
        ):
            os.environ.pop("GODOT_BIN", None)
            return build_ship_check(self.root)

    def test_bare_check_resolves_the_declared_pin(self):
        pins = (PIN_48,) if ONE_PIN_SLOT else (PIN_47, PIN_48)
        found = self._bare("4.8", *pins, templates="4.8.stable")
        self.assertEqual(found.status, "PASS", found.lines)
        joined = "\n".join(found.lines)
        self.assertIn(PIN_48, joined)
        if not ONE_PIN_SLOT:
            self.assertNotIn(PIN_47, joined)
        self.assertIn("matches the tree's declared 4.8", joined)
        self.assertEqual(found.fields["engine"], "4.8")

    def test_bare_legacy_tree_resolves_4_7_2(self):
        pins = (PIN_47,) if ONE_PIN_SLOT else (PIN_48, PIN_47)
        found = self._bare("4.7", *pins, templates="4.7.2.stable")
        self.assertEqual(found.status, "PASS", found.lines)
        joined = "\n".join(found.lines)
        self.assertIn(PIN_47, joined)
        if not ONE_PIN_SLOT:
            self.assertNotIn(PIN_48, joined)
        self.assertEqual(found.fields["engine"], "4.7.2")

    def test_bare_wrong_only_pin_names_the_mismatch(self):
        found = self._bare("4.8", PIN_47, templates="4.7.2.stable")
        self.assertEqual(found.status, "FAIL", found.lines)
        joined = "\n".join(found.lines)
        self.assertIn(PIN_47, joined)
        self.assertIn("declared engine 4.8", joined)
        self.assertNotIn("ready:", joined)


if __name__ == "__main__":
    unittest.main()

"""The shot-protocol artifact: probed from protocol.py, emitted,
and checked for authored defects — its freshness is a
regeneration note, never a failure (issue #737)."""
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core.registry import Registry
from gameright.godot_shot.definitions import register
from gameright.godot_shot.protocol import (
    ERROR_NEEDLES,
    FLOW_DIR,
    FLOW_KEYS,
    SHOT_MARK_PATTERN,
    SHOT_PREFIX,
    ShotConfig,
    capture_argv,
)
from gameright.godot_shot.protocol_probe import predicted_tokens
from gameright.godot_shot.protocolgen import (
    artifact_path,
    check_path,
    check_text,
    main,
    path_verdict,
    protocol_emit,
    render,
    text_defects,
    text_notes,
    write_at,
)
from gameright.godot_shot.record import movie_marks


class _Out:
    def __init__(self):
        self.lines: list[str] = []

    def line(self, text):
        self.lines.append(text)


class _Ctx:
    def __init__(self, dest):
        self.args = type("A", (), {"dest": dest})()
        self.out = _Out()


class ProtocolArtifactTests(unittest.TestCase):
    def test_package_artifact_carries_no_defect(self):
        # The landed-tree property (issue #737): the committed
        # artifact is a genuine emission — never authored content
        # in a generated file's place. Its freshness against this
        # generator is the landing re-emission's office, so a
        # stale copy earns notes here, never a failure.
        defects, _notes = path_verdict(artifact_path())
        self.assertEqual(defects, [])

    def test_regeneration_is_clean_and_idempotent(self):
        # A fresh emission carries no findings at all, and
        # emitting over an emission changes no byte — the
        # property the landing machinery verifies on the
        # landed tree.
        self.assertEqual(check_text(render()), [])
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "shot_protocol.json"
            write_at(dest)
            first = dest.read_bytes()
            write_at(dest)
            self.assertEqual(dest.read_bytes(), first)
            self.assertEqual(check_path(dest), [])

    def test_body_is_the_protocol_constants(self):
        doc = json.loads(render())
        self.assertEqual(doc["producer"]["surface"], "shot-protocol")
        self.assertEqual(doc["flow_keys"], list(FLOW_KEYS))
        self.assertEqual(doc["flow_dir"], FLOW_DIR)
        self.assertEqual(doc["error_needles"], list(ERROR_NEEDLES))
        self.assertEqual(doc["marks"]["prefix"], SHOT_PREFIX)
        self.assertEqual(doc["marks"]["parsed"][0]["pattern"], SHOT_MARK_PATTERN)
        flags = {item["flag"]: item for item in doc["flags"]}
        self.assertEqual(flags["--gameright-shot"]["value"]["shape"], "bare")
        self.assertEqual(flags["--gameright-shot-seed"]["value"]["clamp_min"], 1)
        self.assertEqual(flags["--gameright-shot-floor"]["value"]["clamp_min"], 1)
        self.assertEqual(flags["--gameright-shot-settle-ms"]["value"]["clamp_min"], 0)
        self.assertEqual(flags["--gameright-shot-aim"]["value"], {"shape": "const", "const": "0"})
        self.assertIs(flags["--gameright-shot-aim"]["when"]["is"], False)
        self.assertNotIn("--gameright-shot-fixed-fps", flags)
        self.assertIn("fixed_fps", doc["flow_keys"])

    def test_artifact_embeds_no_probed_path(self):
        text = render()
        self.assertNotIn("Users", text)
        self.assertNotIn("C:", text)
        doc = json.loads(text)
        for flag in doc["flags"]:
            blob = json.dumps(flag["value"])
            self.assertNotIn("/", blob)
            self.assertNotIn("\\", blob)

    def test_spec_predicts_capture_argv(self):
        cfg = ShotConfig(
            fixed_fps=30, movie="m", width=20, hud=2, seed=0, dpr=2.0,
            aim_line=True, scene_flag="hub",
        )
        out = Path("o.png")
        argv = capture_argv("godot", Path("."), out, cfg)
        rest = argv[argv.index("--") + 1 :]
        self.assertEqual(rest, predicted_tokens(cfg, out))
        self.assertTrue(all(token.startswith("--gameright-shot") for token in rest))
        self.assertNotIn("--fixed-fps", rest)

    def test_hand_edit_is_a_defect_staleness_is_a_note(self):
        text = render()
        edited = text.replace("SCRIPT ERROR:", "SCRIPT ERR:", 1)
        self.assertTrue(any(item.startswith("hand-edited:") for item in text_defects(edited)))
        self.assertEqual(text_notes(edited), [])
        doc = json.loads(text)
        doc["producer"]["gameright"] = "0.0.0"
        stale = json.dumps(doc, indent=2) + "\n"
        self.assertEqual(text_defects(stale), [])
        self.assertTrue(any(item.startswith("stale:") for item in text_notes(stale)))
        drifted = text[:-1] + " \n"
        self.assertEqual(text_defects(drifted), [])
        self.assertTrue(any("bytes differ" in item for item in text_notes(drifted)))
        unstamped = json.dumps({"flags": []}) + "\n"
        self.assertTrue(any(item.startswith("unstamped:") for item in text_defects(unstamped)))

    def test_missing_artifact_is_a_regeneration_note(self):
        missing = Path(tempfile.gettempdir()) / "no-such-shot-protocol.json"
        defects, notes = path_verdict(missing)
        self.assertEqual(defects, [])
        self.assertTrue(any(item.startswith("missing:") for item in notes))

    def test_emit_writes_a_scratch_consumer(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "game" / "tools" / "shot_protocol.json"
            ctx = _Ctx(str(dest))
            status, fields = protocol_emit(ctx)
            self.assertEqual(status, "INFO")
            self.assertEqual(fields["surface"], "shot-protocol")
            self.assertEqual(dest.read_bytes(), render().encode("utf-8"))
            self.assertTrue(any(str(dest) in line for line in ctx.out.lines))

    def test_emit_without_a_path_fails_and_writes_nothing(self):
        ctx = _Ctx("  ")
        status, fields = protocol_emit(ctx)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "no-dest")

    def test_command_is_registered(self):
        registry = Registry()
        register(registry)
        command = registry.get("shot", "protocol-emit")
        self.assertEqual(command.handler, "gameright.godot_shot.protocolgen:protocol_emit")
        self.assertEqual(command.args[0].name, "dest")

    def test_mark_pattern_still_reads_movie_marks(self):
        self.assertEqual(
            movie_marks(["noise", "SHOT: mark name=start frame=12", "SHOT: mark name=end frame=99"]),
            {"start": 12, "end": 99},
        )

    def test_module_check_passes_and_refuses_both_modes(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(["--check"])
        self.assertEqual(code, 0)
        self.assertIn("RESULT PASS", buf.getvalue())
        with tempfile.TemporaryDirectory() as tmp:
            dest = str(Path(tmp) / "shot_protocol.json")
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = main(["--check", "--emit", dest])
            self.assertEqual(code, 1)
            self.assertIn("RESULT FAIL", buf.getvalue())
            self.assertFalse(Path(dest).exists())


if __name__ == "__main__":
    unittest.main()

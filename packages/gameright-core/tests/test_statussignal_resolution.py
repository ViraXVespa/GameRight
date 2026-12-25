from statussignalkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.core import definitions, mcp, statussignal
from gameright.core.registry import Context, Registry
from gameright.core.statussignal import run_signal
from statussignalkit import NOW, OVERRIDDEN, RELEASED, UNCITED_OVERRIDE, UNCITED_RELEASE, WAITING, run


class ResolutionTests(unittest.TestCase):
    def test_a_waiting_gate_refuses_in_plain_words(self):
        with tempfile.TemporaryDirectory() as tmp:
            found, detail = run(tmp, WAITING)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["verdict"], "refused")
        self.assertEqual(found.fields["blocking"], 1)
        text = "\n".join(found.lines)
        self.assertIn("Signal refused", text)
        self.assertIn("G-1", text)
        self.assertIn("WAITING", text)
        # What releases it, in the entry's own words.
        self.assertIn("her certification of the current", text)
        # A refusal prints no signal text: no line a
        # relay could mistake for the signal itself.
        self.assertFalse(
            any(line.startswith("shoot signal") for line in found.lines)
        )

    def test_a_released_gate_prints_the_signal_with_its_citation(self):
        with tempfile.TemporaryDirectory() as tmp:
            found, _detail = run(
                tmp, RELEASED, kind="send", work="finished thing"
            )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["verdict"], "signal")
        text = "\n".join(found.lines)
        self.assertIn("send signal — finished thing", text)
        self.assertIn("RELEASED", text)
        # The citation the signal stands on, carried.
        self.assertIn("2026-12-13", text)
        self.assertIn("#526", text)

    def test_no_matching_gate_passes_and_says_so(self):
        with tempfile.TemporaryDirectory() as tmp:
            found, _detail = run(
                tmp, WAITING, kind="publish", work="the weekly digest"
            )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["matched"], 0)
        text = "\n".join(found.lines)
        self.assertIn("No gate in the registry names this work", text)

    def test_matching_reads_the_held_work_too(self):
        with tempfile.TemporaryDirectory() as tmp:
            found, _detail = run(tmp, WAITING, work="adopted tree")
        self.assertEqual(found.fields["matched"], 1)
        self.assertEqual(found.fields["blocking"], 1)

    def test_a_defective_registry_refuses_outright(self):
        with tempfile.TemporaryDirectory() as tmp:
            found, _detail = run(tmp, UNCITED_RELEASE, kind="send",
                                  work="finished thing")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["registry_state"], "defective")
        self.assertIn("defective", "\n".join(found.lines))

    def test_an_unreadable_registry_refuses_as_unverified(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "gates.md"
            found, _detail = run_signal(
                missing, "shoot", "trailer shoot", "binding", now=NOW
            )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["registry_state"], "unverified")


class OverrideTests(unittest.TestCase):
    """The override exists only as the Author's word
    recorded on the entry: a cited override releases
    its one gate for the signal; an uncited one is a
    registry defect; and the command takes no override
    argument at all."""

    def test_a_cited_override_releases_its_gate_for_the_signal(self):
        with tempfile.TemporaryDirectory() as tmp:
            found, _detail = run(tmp, OVERRIDDEN)
        self.assertEqual(found.status, "PASS")
        text = "\n".join(found.lines)
        self.assertIn("the Author's word recorded on the entry", text)
        self.assertIn("2026-12-13", text)

    def test_an_uncited_override_is_a_defect_and_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            found, _detail = run(tmp, UNCITED_OVERRIDE)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["registry_state"], "defective")

    def test_the_command_takes_no_override_argument(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "signal")
        names = {arg.name for arg in command.args}
        self.assertNotIn("override", names)
        self.assertEqual(
            names, {"kind", "work", "root", "requester", "registry", "mode"}
        )


class ModeTests(unittest.TestCase):
    def test_shadow_reports_a_refusal_without_binding(self):
        with tempfile.TemporaryDirectory() as tmp:
            found, _detail = run(tmp, WAITING, mode="shadow")
        # Shadow advises: the run passes, the verdict is
        # framed as advice, and the would-be refusal is
        # printed in full so the disagreement is visible.
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["verdict"], "refused")
        self.assertEqual(found.fields["mode"], "shadow")
        text = "\n".join(found.lines)
        self.assertIn("Shadow signal check", text)
        self.assertIn("would refuse", text)
        self.assertIn("G-1", text)

    def test_shadow_reports_a_signal_without_binding(self):
        with tempfile.TemporaryDirectory() as tmp:
            found, _detail = run(
                tmp, RELEASED, kind="send", work="finished thing",
                mode="shadow",
            )
        self.assertEqual(found.status, "PASS")
        text = "\n".join(found.lines)
        self.assertIn("would print", text)
        self.assertIn("send signal — finished thing", text)

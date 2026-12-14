"""The assembly arm over the real packet builder (issue
#552, S3): the G step's execution against gameright-look's
own ``build_packet`` — the core suite pins the contract
over a stub builder; this suite pins the integration. The
derived target is the declared area the task names (the
task-keyed adaptation: a keyword gather over the whole
task text is the fallback, not the path), the composed
packet carries the area's own packet, assembly over the
real builder is byte-identical across runs, and the run
record's digest is the packet's.
"""
import hashlib
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core.flowrun import assemble_packet, derive_targets, execute_gather
from gameright.core.registry import load_registry

NOW = datetime(2026, 12, 14, 8, 0, 0, tzinfo=timezone.utc)
TASK = "Fix the receipts gate watermark race"

DECLARATION = """\
steps:
  gather:
    kind: harness
    impl: assembly
    language: flow-gather-assembly
  understand:
    kind: agent
    language: flow-understand
    needs: [packet, task]
    produces: [approach]
"""


def make_tree(root: Path) -> Path:
    design = root / "design"
    design.mkdir(parents=True)
    (design / "flow.yaml").write_text(DECLARATION, encoding="utf-8")
    (design / "code-map.md").write_text(
        "# Code map\n"
        "\n"
        "| System | Live files |\n"
        "| --- | --- |\n"
        "| receipts gate — the hourly receipts completeness gate | `src/receipts.py` |\n"
        "| status packet — the coordinator packet assembly | `src/packet.py` |\n",
        encoding="utf-8",
    )
    (design / "routes.yaml").write_text(
        "status:\n  doors: [packet, receipts]\n", encoding="utf-8"
    )
    src = root / "src"
    src.mkdir()
    (src / "receipts.py").write_text("# the receipts gate\n", encoding="utf-8")
    (src / "packet.py").write_text("# the status packet\n", encoding="utf-8")
    return root


class RealAssemblyTests(unittest.TestCase):
    def test_the_derived_target_is_the_declared_area(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_tree(Path(tmp))
            self.assertEqual(
                derive_targets(root, TASK), [("receipts gate", "code-map area")]
            )

    def test_assembly_is_byte_identical_across_runs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_tree(Path(tmp))
            registry = load_registry()
            first, _t, _m, problem = assemble_packet(root, TASK, registry)
            second, _t, _m, _p = assemble_packet(root, TASK, registry)
            self.assertEqual(problem, "")
            self.assertEqual(first, second)

    def test_the_packet_carries_the_areas_own_packet(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_tree(Path(tmp))
            text, targets, _m, problem = assemble_packet(
                root, TASK, load_registry()
            )
            self.assertEqual(problem, "")
            self.assertIn("# Context packet: receipts gate", text)
            self.assertIn("receipts gate — the hourly receipts", text)
            self.assertIn("src/receipts.py", text)

    def test_the_run_records_the_real_packet_and_its_digest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_tree(Path(tmp))
            status, lines, fields, record = execute_gather(
                root,
                root / "design" / "flow.yaml",
                task=TASK,
                run_id="run1",
                moment=NOW,
                registry=load_registry(),
            )
            self.assertEqual(status, "PASS", lines)
            packet_path = root / "flow-runs" / "run1" / "packet.md"
            data = packet_path.read_bytes()
            self.assertEqual(fields["sha256"], hashlib.sha256(data).hexdigest())
            self.assertEqual(
                record["steps"][0]["artefacts"]["packet"]["sha256"],
                fields["sha256"],
            )
            self.assertIn(
                "# Context packet: receipts gate", data.decode("utf-8")
            )

    def test_successive_runs_over_one_tree_are_byte_identical(self):
        # The record stands at the tree's root, outside the
        # builder's design-documents sweep: a first run's
        # packet must never feed a second run's assembly.
        with tempfile.TemporaryDirectory() as tmp:
            root = make_tree(Path(tmp))
            packets = []
            for run_id in ("run1", "run2"):
                status, lines, _fields, _record = execute_gather(
                    root,
                    root / "design" / "flow.yaml",
                    task=TASK,
                    run_id=run_id,
                    moment=NOW,
                    registry=load_registry(),
                )
                self.assertEqual(status, "PASS", lines)
                packets.append(
                    (root / "flow-runs" / run_id / "packet.md").read_bytes()
                )
            self.assertEqual(packets[0], packets[1])


if __name__ == "__main__":
    unittest.main()

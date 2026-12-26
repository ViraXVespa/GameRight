import io
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from types import SimpleNamespace
from gameright.core import definitions, scenarioprofile, setupproof
from gameright.core.contract import Reporter
from gameright.core.registry import (
    GROUP_NAMES, Command, Context, Registry, load_registry,
)






def _full_surface() -> bool:
    groups = {c.group for c in load_registry().commands()}
    return set(GROUP_NAMES) <= groups


requires_full_surface = unittest.skipUnless(
    _full_surface(), "needs every toolset installed (full-install job)"
)


def make_tree(files: dict[str, str]) -> tuple[tempfile.TemporaryDirectory, Path]:
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp, root


def notes_with_scenario(name: str) -> str:
    return (
        "# Setup notes\n\nThe record.\n\n## Scenario\n\n"
        + scenarioprofile.render_block(name, "2026-12-14")
        + "\n"
    )


def proof_registry() -> Registry:
    registry = Registry()
    definitions.register(registry)
    for _step_id, argv, _key in setupproof.STEPS:
        if (argv[0], argv[1]) == ("doc", "changelog"):
            continue
        registry.register(Command(
            name=argv[1], group=argv[0], help="dummy",
            handler="gameright.core.setupproof:proof", args=(),
        ))
    return registry


def call_proof(root: Path, registry) -> tuple[str, dict, str]:
    command = registry.get("setup", "proof")
    values = {"root": str(root), "check": False, "record": False}
    out = Reporter(io.StringIO())
    ctx = Context(command, SimpleNamespace(**values), out, registry)
    status, fields = setupproof.proof(ctx)
    return status, fields, "\n".join(out.buffered)


def notes_with_posture(posture: scenarioprofile.Posture) -> str:
    return (
        "# Setup notes\n\nThe record.\n\n## Scenario\n\n"
        + scenarioprofile.render_block(
            "shared", "2026-12-17", posture)
        + "\n"
    )

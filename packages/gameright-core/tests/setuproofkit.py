import io
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from types import SimpleNamespace
from gameright.core import (
    __version__, definitions, scenarioprofile, setupproof, starter,
)
from gameright.core.contract import Reporter
from gameright.core.registry import (
    GROUP_NAMES, Arg, Command, Context, Registry, load_registry,
)






def _full_surface() -> bool:
    """Every built-in toolset installed (test_generate's
    idiom): the starter's own run generates surfaces through
    the doc toolset's commands, so the tests that run it end
    to end skip on a single-package install."""
    groups = {c.group for c in load_registry().commands()}
    return set(GROUP_NAMES) <= groups


requires_full_surface = unittest.skipUnless(
    _full_surface(), "needs every toolset installed (full-install job)"
)


def dummy_registry() -> Registry:
    # One dummy per closing step, derived from the step
    # table itself (the ids are data here, not references
    # to the real commands — this suite exercises the proof
    # machinery, not the steps' own handlers).
    registry = Registry()
    for _step_id, argv, _key in setupproof.STEPS:
        registry.register(Command(
            name=argv[1], group=argv[0], help="dummy",
            handler="gameright.core.setupproof:proof", args=(),
        ))
    return registry


def make_tree(files: dict[str, str]) -> tuple[tempfile.TemporaryDirectory, Path]:
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp, root


BASE_FILES = {
    "SETUP_NOTES.md": "# Setup notes\n\nThe record.\n",
    "CHANGELOG.md": "# Changelog\n",
    "documentation/design/routes.yaml": "code_roots: [src]\n",
    "documentation/design/code-map.md": "# Code map\n",
    "src/app.py": "x = 1\n",
}


def record_all(root: Path, registry) -> dict:
    """A record as --record would write it: every step at
    its current fingerprint, with a healthy verdict."""
    steps = {}
    for step_id, _argv, key in setupproof.STEPS:
        digest, groups = setupproof.fingerprint(root, key, registry)
        steps[step_id] = {
            "verdict": "RESULT PASS (exit 0) @ 2026-12-14T00:00:00+00:00",
            "fingerprint": digest,
            "inputs": setupproof._inputs_text(groups),
        }
    return {"version": __version__, "recorded": "2026-12-14T00:00:00+00:00",
            "steps": steps}


def states_by_step(root, registry, record):
    return {s["step"]: s for s in setupproof.step_states(root, registry, record)}


def call_proof(root: Path, registry, **flags):
    command = registry.get("setup", "proof")
    values = {"root": str(root), "check": False, "record": False}
    values.update(flags)
    out = Reporter(io.StringIO())
    ctx = Context(command, SimpleNamespace(**values), out, registry)
    status, fields = setupproof.proof(ctx)
    return status, fields, "\n".join(out.buffered)


def run_registry(with_look: bool = True) -> Registry:
    # Core's own definitions (setup proof itself, prove
    # deps, the changelog step, the status coordination
    # steps), then dummies for the steps other toolsets
    # own — the proof machinery is what is exercised;
    # _run_cli is faked, so no dummy's handler ever runs.
    registry = Registry()
    definitions.register(registry)
    for _step_id, argv, _key in setupproof.STEPS:
        if (argv[0], argv[1]) == ("doc", "changelog"):
            continue
        registry.register(Command(
            name=argv[1], group=argv[0], help="dummy",
            handler="gameright.core.setupproof:proof", args=(),
        ))
    if with_look:
        registry.register(Command(
            name="xref", group="look", help="dummy",
            handler="gameright.core.setupproof:proof",
            args=(Arg("pattern", kind="positional"), Arg("root")),
        ))
        registry.register(Command(
            name="context", group="look", help="dummy",
            handler="gameright.core.setupproof:proof",
            args=(Arg("target", kind="positional"), Arg("root")),
        ))
    return registry


def bare_registry() -> Registry:
    # Only setup proof itself, the changelog step and the
    # recorded steps' dummies: prove deps and the lookups
    # are absent from this install.
    full = Registry()
    definitions.register(full)
    registry = Registry()
    registry.register(full.get("setup", "proof"))
    registry.register(full.get("doc", "changelog"))
    for _step_id, argv, _key in setupproof.STEPS:
        if (argv[0], argv[1]) == ("doc", "changelog"):
            continue
        registry.register(Command(
            name=argv[1], group=argv[0], help="dummy",
            handler="gameright.core.setupproof:proof", args=(),
        ))
    return registry


def call_run(root: Path, registry, **flags):
    command = registry.get("setup", "proof")
    values = {"root": str(root), "check": False, "record": False,
              "run": False, "name": None, "keyword": None}
    values.update(flags)
    out = Reporter(io.StringIO())
    ctx = Context(command, SimpleNamespace(**values), out, registry)
    status, fields = setupproof.proof(ctx)
    return status, fields, "\n".join(out.buffered)


def fake_runner(calls: list, failures=()):
    def fake_run_cli(argv, prefix="gameright-starter-"):
        calls.append(list(argv))
        if " ".join(argv[:2]) in failures:
            return 1, ["RESULT FAIL judged"]
        return 0, ["RESULT PASS judged"]
    return fake_run_cli

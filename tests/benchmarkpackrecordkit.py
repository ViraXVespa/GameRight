from __future__ import annotations
import argparse
import importlib.util
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


PACKRECORD_PY = ROOT / "state" / "benchmarks" / "runner" / "packrecord.py"


def _load_module():
    spec = importlib.util.spec_from_file_location(
        "benchmark_packrecord", PACKRECORD_PY)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


PR = _load_module()


MEMBERS = ["write-changelog-entry", "re-save-baseline",
           "run-landing-check", "verify-and-merge"]


MODS = {"write-changelog-entry": ["step 4 replaced"],
        "re-save-baseline": ["step 6 disabled"]}


def _add_args(**overrides) -> argparse.Namespace:
    base = dict(
        pack="landing", pack_version=1, fixture="landing-composite",
        arm="with-pack", member=None, configuration="unmodified",
        modifications=None, completion="complete",
        gameright_version="0.3.2+tree", provenance="test",
        tool_calls=10, reads=1, steering=0, stops=0,
        downstream=None, interactions=None, agent_id="a1",
        model=None, input_tokens=100, output_tokens=20,
        total_tokens=None, steps=5, graded_scored=18, graded_of=18,
        instrument="test-instrument", route="local", date="2026-12-15",
        notes="",
    )
    base.update(overrides)
    return argparse.Namespace(**base)


def _run_row(member=None, arm="singles", total=100, steps=5,
             scored=3, of=3, stops=0, configuration="unmodified",
             mods=None):
    return {
        "kind": "pack-run", "pack": "landing", "pack_version": 1,
        "fixture": "landing-composite", "arm": arm, "member": member,
        "configuration": configuration,
        "modifications": mods or {},
        "input_tokens": total - 10, "output_tokens": 10,
        "total_tokens": total, "steps": steps,
        "completion": "complete", "graded_scored": scored,
        "graded_of": of, "stops": stops, "steering": 0,
    }

from __future__ import annotations
import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


PACKS_DIR = ROOT / "state" / "benchmarks" / "fixtures" / "packs"


def _load_builder(name: str):
    path = PACKS_DIR / name / "build_fixture.py"
    spec = importlib.util.spec_from_file_location(
        f"{name}_build_fixture", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _ground_truth(name: str) -> dict:
    return json.loads(
        (PACKS_DIR / name / "ground-truth.json").read_text(
            encoding="utf-8"))


def _tree_bytes(root: Path) -> dict[str, bytes]:
    out = {}
    for path in sorted(root.rglob("*")):
        if path.is_file() and ".git" not in path.parts:
            out[str(path.relative_to(root))] = path.read_bytes()
    return out


def _partition(ground_truth: dict) -> dict:
    by_member: dict = {}
    for item in ground_truth["items"]:
        by_member.setdefault(item["member"], []).append(item["id"])
    return by_member

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core.registry import load_registry
from gameright.core.routedecl import Profile, SkillsPlacement, declared_routes






COMMAND_IDS = {c.id for c in load_registry().commands()}


DOC_AVAILABLE = {"doc roadmap", "doc task"} <= COMMAND_IDS


def _profile(entry: dict) -> Profile:
    _routes, profiles = declared_routes({"boot": {"profiles": {"p": entry}}})
    return profiles[0]

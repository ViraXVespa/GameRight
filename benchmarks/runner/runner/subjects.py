from __future__ import annotations
import os
import re
import sys
from pathlib import Path


# The probe lives in a sibling module, as the recorder's parts do
# (record.py's split under #309): make it importable both when this
# file runs as a script and when the benchmark suites load it by path.
_RUNNER_DIR = str(Path(__file__).resolve().parent.parent)


if _RUNNER_DIR not in sys.path:
    sys.path.insert(0, _RUNNER_DIR)


SUBJECTS = {
    "open-rpg-guard": {
        "repo": "https://github.com/gdquest-demos/godot-open-rpg.git",
        "sha": "d59f2f71bc046ac53239a4e590861269e7100a36",
        "expected_gameright": "0.1.1",
        "default_arena_path": "overworld/maps/town/battles/test_combat_arena.tscn",
    },
    # microverse's arena_path slot carries its script root (see the
    # subject's job.md): the subject has no arena; the slot names the
    # one path the job check needs re-pointed after a relocation.
    "microverse": {
        "repo": "https://github.com/KsanaDock/Microverse.git",
        "sha": "7a061d41ed67825496588e39ca37b0b2b7465fb2",
        "expected_gameright": "0.2.5",
        "default_arena_path": "script",
    },
}


# attrs-boot is cloneable at its pin. It is not in SUBJECTS: prepare,
# snapshot, and verify are the open-rpg-guard golden-tree flow, and a
# pristine attrs clone is not the adopted starting tree those commands
# assume. The adopted tree lives outside the repo (subject record).
CLONE_SUBJECTS = {
    **SUBJECTS,
    "attrs-boot": {
        "repo": "https://github.com/python-attrs/attrs.git",
        "sha": "024bf0140284fa1c8134d3b0e2d950438c54ee4a",
        # The subject record's pin (subjects/attrs-boot/subject.md:
        # "GameRight version for trials: 0.3.0"), in the machine-
        # readable place check-env reads, as the other subjects'.
        "expected_gameright": "0.3.0",
    },
}


ARMS = ("without", "with-simple", "with-full")


TIERS = ("simple", "full")


ARM_TO_TIER = {"with-simple": "simple", "with-full": "full"}


def default_work_root() -> Path:
    env = os.environ.get("GAMERIGHT_BENCH_WORK")
    if env:
        return Path(env).expanduser()
    # The repo root is three levels up from this file
    # (benchmarks/runner/runner.py); the work area lives under it.
    return Path(__file__).resolve().parents[3] / "benchmarks" / "work"


def fail(msg: str) -> int:
    print(f"runner: FAIL: {msg}")
    return 1


def run_env_dir(work_root: Path, subject_id: str) -> Path:
    """The run's own environment, where the topology declares it:
    benchmarks/work/<subject-id>/run-env/ (README: The install
    topology), created by the hub at run setup."""
    return work_root / subject_id / "run-env"


def subject_expected_version(subject_id: str) -> str | None:
    """The version the subject's record pins for its runs, from the
    runner's subject tables — the machine-readable form of the
    subject record's "GameRight version for trials" line."""
    record = SUBJECTS.get(subject_id) or CLONE_SUBJECTS.get(subject_id)
    if not record:
        return None
    return record.get("expected_gameright")


_VERSION_TOKEN = re.compile(r"\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?")


def parse_version(text: str) -> str | None:
    """The version a `gameright --version` answer names ("gameright
    0.3.1"), or None when the answer names none."""
    match = _VERSION_TOKEN.search(text or "")
    return match.group(0) if match else None


def _inside(path: Path, root: Path) -> bool:
    return path == root or root in path.parents

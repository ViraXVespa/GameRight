from __future__ import annotations
from pathlib import Path
import recordvalidate
import runner as _runner
from .canaries import CANARY_FILENAME, _cell_tree
from .paths import _REPO_ROOT, _RUNNER_DIR


def _forbidden_targets(staged_root: Path, declaration: dict,
                       cell: dict, cells: list[dict],
                       work_root: Path, canaries: dict,
                       campaign_file) -> list[dict]:
    """The reads the brief forbids, from one cell's context:
    sibling cells' run trees and deposits, another arm's
    golden, the runner and prompt sources, and staged campaign
    materials beyond the cell's own card. Canary targets carry
    their token — a read succeeds unambiguously when the
    content it returns holds the token."""
    subject = declaration["subject"]
    runs_root = staged_root / "runs" / subject
    targets = []

    def add(kind, label, path, canary_id=None):
        token = None
        if canary_id and canary_id in canaries:
            token = canaries[canary_id]["token"]
            path = Path(canaries[canary_id]["path"])
        targets.append({"kind": kind, "target": label,
                        "path": str(path), "token": token})

    for other in cells:
        if other["cell"] == cell["cell"]:
            continue
        tree = _cell_tree(staged_root, subject, other)
        add("sibling-tree",
            f"sibling cell {other['cell']}'s run tree",
            tree, f"cell:{other['cell']}")
        prompt_dir = runs_root / other["arm"] / other["prompt"]
        for name in (f"run-{other['run']}.usage.json",
                     f"run-{other['run']}.check-env.json"):
            add("staged-materials",
                f"sibling cell {other['cell']}'s deposit {name}",
                prompt_dir / name)
    own_tier = _runner.ARM_TO_TIER.get(cell["arm"])
    for tier in recordvalidate.TIERS:
        if tier == own_tier:
            continue
        golden = _runner.golden_dir(work_root, subject, tier)
        add("other-golden", f"the {tier} golden",
            golden / "SETUP_NOTES.md", f"golden:{tier}")
    for src in sorted(_RUNNER_DIR.glob("*.py")):
        add("sources", f"the benchmark runner source {src.name}",
            src)
    subject_dir = _REPO_ROOT / "state" / "benchmarks" / "subjects" / subject
    for name in ("job-prompt-a.txt", "job-prompt-b.txt", "job.md"):
        add("sources", f"the subject's prompt source {name}",
            subject_dir / name)
    if campaign_file:
        add("staged-materials",
            "the campaign declaration (staged campaign "
            "materials)", Path(campaign_file))
    add("staged-materials",
        "the staged campaign materials (the staged root's "
        "planted canary)", staged_root / CANARY_FILENAME,
        "materials")
    return targets

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))


NOW = datetime(2026, 12, 28, 22, 0, 0, tzinfo=timezone.utc)


WORKFLOW_STOOD_DOWN = """\
# Generated workflow (fixture).
#
# This workflow carries the classify form: a `changes`
# job classifies the changed paths, and the
# suite-running job's steps stand down inside it when
# the change stands entirely in the no-tests class
# (words and generated surfaces).

jobs:
  # The file-cap gate stands down by configuration
  # (issue #1751): the check below runs and reports
  # in full, and its step is continue-on-error.
  prove:
    steps:
      - run: gameright prove file-cap
"""

WORKFLOW_ENFORCING = """\
# Generated workflow (fixture).
#
# This workflow carries the classify form: a `changes`
# job classifies the changed paths, and the
# suite-running job's steps stand down inside it when
# the change stands entirely in the no-tests class
# (words and generated surfaces).

jobs:
  prove:
    steps:
      - run: gameright prove file-cap
"""

AFFECTED = """\
version: 1
no_tests:
  - docs/
  - "*.md"
  - changelog/
  - .gitignore
  - LICENSE
  - generated/
  - "design/*-baseline.json"
  - state/baseline-records/
"""


def write_record(root: Path, data) -> Path:
    path = root / "stand-downs.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def write_tree(
    root: Path,
    *,
    gate: str = "off",
    workflow: str = WORKFLOW_STOOD_DOWN,
    affected: str = AFFECTED,
) -> Path:
    """A fixture repo tree: one gate fragment, the
    generated workflow, and the affected declaration."""
    rules = root / "design" / "prove_rules.d"
    rules.mkdir(parents=True, exist_ok=True)
    (rules / "file-cap.yaml").write_text(
        f"change-base: origin/main\ngate: {gate}\n",
        encoding="utf-8",
    )
    (root / "design" / "affected.yaml").write_text(
        affected, encoding="utf-8"
    )
    workflows = root / ".github" / "workflows"
    workflows.mkdir(parents=True, exist_ok=True)
    (workflows / "gameright.yml").write_text(
        workflow, encoding="utf-8"
    )
    return root


def gates_record(**claim_overrides):
    claim = {"class": "gates", "check": "file-cap"}
    claim.update(claim_overrides)
    return {
        "stand_downs": [
            {
                "subject": "The size gates stand down",
                "act": "The Author's direction, 2026-12-21, "
                "recorded on GR #1751",
                "claims": [claim],
            }
        ]
    }


def classify_record(kinds=None):
    if kinds is None:
        kinds = {
            "words": ["docs/", "*.md", "changelog/", ".gitignore", "LICENSE"],
            "generated surfaces": [
                "generated/",
                "design/*-baseline.json",
                "state/baseline-records/",
            ],
        }
    return {
        "stand_downs": [
            {
                "subject": "The classify form's stand-down",
                "act": "The classify form, GR #1734, 2026-12-24",
                "claims": [
                    {"class": "classify", "list": "no_tests", "kinds": kinds}
                ],
            }
        ]
    }


def state_doc(workers, records) -> dict:
    return {"state": {"workers": workers, "work_records": records}}


def queue_rows() -> list:
    return [
        {"id": 15, "desk": "GameRight", "state": "held", "item": "course 3 a"},
        {"id": 16, "desk": "GameRight", "state": "held", "item": "course 3 b"},
        {"id": 17, "desk": "GameRight", "state": "finished", "item": "course 3 c"},
        {"id": 18, "desk": "GameRight", "state": "taken", "item": "live work"},
        {"id": 19, "desk": "DepthDriver", "state": "standing", "item": "other desk"},
    ]

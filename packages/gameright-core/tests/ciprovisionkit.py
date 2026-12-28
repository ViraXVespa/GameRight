import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core.ciform import CoupledForm, HomeForm
from gameright.core.ciprovision import (
    EMPTY_PROVISIONING,
    GODOT_VERSION,
    Provisioning,
    provisioning_field,
    provisioning_head,
    provisioning_note,
    provisioning_steps,
    read_provisioning,
)
from test_cisetup import ALL_SURFACES, make_tree
from test_cisetup_steps import WORK_STEP_CLASSES, job_steps, step_kind






SURFACES = [*ALL_SURFACES, "affected-tests"]


SPEC = Provisioning(
    ("ffmpeg", "fontconfig", "tesseract-ocr", "xvfb"),
    GODOT_VERSION,
    ("viewer",),
)


CARRIED_IF = "if: steps.affected_tests_carry.outputs.carried == 'true'"


# The classify form's conditions (issue #1734): the gated
# job's steps stand down on the change set's
# classification, and its closing step reports the
# stood-down sentence on the classification's other side.
CLASSIFY_IF = "if: needs.changes.outputs.tests == 'true'"


CLASSIFY_DOWN_IF = "if: needs.changes.outputs.tests != 'true'"


CLASSIFY_CARRIED_IF = (
    "if: needs.changes.outputs.tests == 'true' && "
    "steps.affected_tests_carry.outputs.carried == 'true'"
)


COUPLED_FORM = CoupledForm(
    repository="ViraXVespa/GameRight",
    branch="main",
    checkout_path=".coupling/GameRight",
    version_dist="gameright-core",
    python="3.12",
    packages=frozenset(
        {"gameright-core", "gameright-doc", "gameright-prove"}
    ),
    partner_name="gameright",
)


def bundled(package_rel: str, *deps_rows: tuple[str, str, bool, str]) -> dict[str, str]:
    """Fixture entries for a package's bundled manifest in
    fragment form (issue #2388): one file per dep under the
    package's data/deps/ folder, each carrying manifest()'s
    text for its one row. ``package_rel`` is the package's
    src-relative package folder (e.g.
    ``packages/gameright-media/src/gameright/media``)."""
    return {
        f"{package_rel}/data/deps/{row[0]}.toml": manifest(row)
        for row in deps_rows
    }


def manifest(*deps: tuple[str, str, bool, str]) -> str:
    """deps.toml text for (name, kind, required, find) rows:
    the fields parse_manifest validates, filled honestly."""
    lines = []
    for name, kind, required, find in deps:
        lines.append(f"[{name}]")
        lines.append(f'kind = "{kind}"')
        lines.append(f"required = {'true' if required else 'false'}")
        if find:
            lines.append(f"find = [{find}]")
        if kind == "python-module":
            lines.append(f'module = "{name}"')
        lines.append(f'needed_by = "the tests of {name}"')
        lines.append(f'get = "Install {name}."')
        lines.append("")
    return "\n".join(lines)


def step_script(step: str) -> str:
    """A step's run script, extracted from its rendered
    text — the carry suite's extraction, shared shape."""
    lines = step.splitlines()
    return "\n".join(lines[lines.index("run: |") + 1 :]) + "\n"


def work_classes(steps: list[str], kind_of) -> list[int]:
    """Every work step's duration class, in order — the
    step-ordering pin's read (issue #259): each work step
    classified exactly once."""
    classes = []
    for step in steps:
        if kind_of(step) != "work":
            continue
        matched = [
            seconds
            for needle, seconds in WORK_STEP_CLASSES.items()
            if needle in step
        ]
        assert len(matched) == 1, step
        classes += matched
    return classes

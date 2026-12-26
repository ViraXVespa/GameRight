from __future__ import annotations
from .. import (
    cisetup,
    enginefact,
    memberplace,
    platformfact,
    routegen,
    scenarioprofile,
    skillplace,
)
from ..found import (
    Found,
    _missing_root,
    _rel,
    _root,
    _tree_root_from,
    github_stand_down,
    read_only_stand_down,
    read_routes,
)
from ..doclayout import canonical_rel, relocate_rel, relocate_text, tree_path
from .constants import FINISHING_CHECKS, STARTER_TASK_ID, STARTER_TASK_TITLE
from .run import _Run
from .checks import _result_line
from gameright.core import starter as _starter


def _starter_finish(s: _Run) -> Found | None:
    """One stage of ``build_starter``; returns a refusal, or
    None to go on to the next stage."""

    # ---- the generated surfaces, through their owning commands --------
    s.generated: list[str] = []
    s.gen_failures: list[str] = []
    if not (tree_path(s.root_path, 'design/roadmap.yaml')).is_file():
        s.argv = ["doc", "roadmap", "init", "--root", str(s.root_path)]
        if s.roadmap_mode != "milestones":
            s.argv += ["--mode", s.roadmap_mode]
        s.code, s.glines = _starter._run_cli(s.argv)
        if s.code == 0:
            s.generated.append("design/roadmap.yaml (doc roadmap init)")
        else:
            s.gen_failures.append(f"doc roadmap init: {_result_line(s.glines)}")
    s.code, s.glines = _starter._run_cli(["doc", "roadmap", "render", "--root", str(s.root_path)])
    if s.code == 0:
        s.generated.append("ROADMAP.md + roadmap-badge.json + the README block (doc roadmap render)")
    else:
        s.gen_failures.append(f"doc roadmap render: {_result_line(s.glines)}")
    if not (tree_path(s.root_path, 'design/tasks')).is_dir():
        s.code, s.glines = _starter._run_cli([
            "doc", "task", "new",
            "--id", STARTER_TASK_ID, "--owner", "docs",
            "--title", STARTER_TASK_TITLE,
            "--done-when",
            "design/overview.md, design/constraints.md and the "
            f"first-topic door (design/{s.topic}.md) carry the "
            "project's real answers instead of the starter's "
            "prompts, and the routes, the indexes and the code "
            "map describe the project as it now stands",
            "--resume",
            "Open design/overview.md and answer its questions in "
            "place; then design/constraints.md; then the "
            f"first-topic door (design/{s.topic}.md). Keep the "
            "indexes and design/routes.yaml true in the same "
            "change, and run the checks (protocol/prove.md).",
            "--body",
            "## Steps\n"
            "\n"
            "- [ ] Answer the overview's questions in place "
            "(purpose, scope, principles, non-goals, acceptance).\n"
            "- [ ] Write the real hard constraints.\n"
            "- [ ] Rename or replace the first-topic door: the "
            "file, its routes.yaml door and the design index row "
            "move in one change.\n"
            "- [ ] Add the first code-map row when the first code "
            "lands, in the same change as the code.\n"
            "- [ ] Settle the protocol docs: replace each Status "
            "line's prompt with the real lifecycle, owner and "
            "date as each doc is adopted.\n"
            "- [ ] Record the project's actor surfaces if they "
            "differ from the default (re-run `gameright setup "
            "starter --surface <name>`), and pick any opt-in "
            "modules the project wants (`--module`).\n",
            "--root", str(s.root_path),
        ])
        if s.code == 0:
            s.generated.append(f"design/tasks/ + the {STARTER_TASK_ID} task (doc task new)")
        else:
            s.gen_failures.append(f"doc task new: {_result_line(s.glines)}")
    s.fields["generated"] = len(s.generated)
    if s.gen_failures:
        return s.fail(
            "generator-failed",
            "A generator failed mid-lay-down: "
            + "; ".join(s.gen_failures)
            + ". The authored files are written; fix the cause "
            "and re-run — a re-run skips what already matches "
            "and completes the rest.",
        )

    # ---- CI at lay-down (the #141 lesson) ------------------------------
    # The posture (issue #1124): the generation phase takes
    # the behaviour `setup ci` itself takes — under the
    # local-git and none postures the CI render stands down
    # by name, through the same stand-down the command's
    # handler consults (same surface, same sentence), so a
    # lay-down on such a tree writes no GitHub-shaped
    # workflow files behind the posture's back. The block
    # on disk carries this run's effective posture by now:
    # the authored write and the block-keeping act above
    # both precede generation. Workflow files of the
    # generator's family already standing (an earlier
    # github-posture run rendered them) are left standing —
    # named, never compared or removed: the posture governs
    # what this run renders, and #944's discipline reaches
    # no further (the stated form stands on issue #1124).
    s.ci_down = github_stand_down(
        s.root_path, "The CI setup", cisetup.CI_STAND_DOWN_DISABLES,
    )
    if s.ci_down is not None and s.ci_down.status == "FAIL":
        return Found(
            lines=s.lines + [f"ci: {s.line}" for s.line in s.ci_down.lines],
            status="FAIL",
            fields={**s.fields, "error": "posture-unreadable"},
        )
    if s.ci_down is not None:
        s.lines += [f"ci: {s.line}" for s.line in s.ci_down.lines]
        s.fields["ci_stood_down"] = True
        s.ci_left_standing = [
            s.rel for s.rel in cisetup.CI_WORKFLOW_RELS
            if (s.root_path / s.rel).is_file()
        ]
        for s.rel in s.ci_left_standing:
            s.lines.append(
                f"ci: left standing: {s.rel} — a CI workflow file "
                "this run does not render under the tree's "
                f"{s.eff_posture.source_control} posture; it is "
                "not compared or removed (delete it by hand, "
                "or return the tree to the github posture and "
                "re-run to render it again)"
            )
        s.fields["ci_left_standing"] = len(s.ci_left_standing)
    else:
        s.ci = cisetup.build_ci(
            s.root_path, force=s.force,
            first_recording=s.platform_first_recording,
        )
        s.lines += [f"ci: {s.line}" for s.line in s.ci.lines]
        if s.ci.status == "FAIL":
            return Found(
                lines=s.lines,
                status="FAIL",
                fields={**s.fields, "error": s.ci.fields.get("error", "ci-failed")},
            )

    # ---- prove the lay-down against its own checkers -------------------
    s.checks_passed = 0
    for s.name, s.argv in FINISHING_CHECKS:
        s.code, s.glines = _starter._run_cli(s.argv + ["--root", str(s.root_path)])
        s.lines.append(f"check {s.name}: {_result_line(s.glines)}")
        if s.code == 0:
            s.checks_passed += 1
    s.fields["checks"] = f"{s.checks_passed}/{len(FINISHING_CHECKS)}"
    if s.checks_passed != len(FINISHING_CHECKS):
        return Found(
            lines=s.lines + [
                "The laid-down tree does not pass its own checks "
                f"({s.checks_passed} of {len(FINISHING_CHECKS)} passed; "
                "see the check lines above). The starter's output "
                "must pass the starter's checkers; the failing "
                "check names what to fix."
            ],
            status="FAIL",
            fields={**s.fields, "error": "checks-failed"},
        )

    s.lines.insert(0, (
        f"starter: {len(s.written)} file(s) written, {s.skipped} already "
        f"in place, {len(s.generated)} generated surface(s) via their "
        "owning commands"
    ))
    if s.selected:
        s.lines.append(f"modules: {', '.join(s.selected)}")
    s.fields["changed"] = len(s.written) + len(s.generated)
    return Found(lines=s.lines, status="PASS", fields=s.fields)

from __future__ import annotations
from .plan import _Plan


def _classification_rows(plan: _Plan) -> list[tuple[str, str, str]]:
    """(file, class, kept by) for every file the starter lays
    down — the authored / generated / tool-maintained /
    CI-derived map the protocol index carries."""
    rows = [
        ("AGENTS.md (the starter section)", "authored", "the project; the section by `setup starter`"),
        ("README.md (the roadmap markers)", "authored", "the project; the block between the markers by `doc roadmap render`"),
        ("design/README.md", "authored", "the project"),
        ("design/overview.md", "authored", "the project"),
        ("design/constraints.md", "authored", "the project"),
        ("design/routes.yaml", "authored", "the project, in the same change as the docs it routes"),
        ("design/prove_rules.yaml", "authored", "the project, in the same change as the checks it retunes"),
        (f"design/{plan.topic}.md", "authored", "the project"),
        ("design/code-map.md", "tool-maintained", "new system rows written into the table; membership by `doc code-map patch`, in the same change as the code"),
        ("design/tunables.md", "tool-maintained", "`doc tunable set/add`, one row at a time"),
        ("design/refs/README.md", "authored", "the project"),
        ("state/benchmarks/README.md", "authored", "the project; the records it indexes are measured, not written from memory"),
        ("design/roadmap.yaml", "tool-maintained", "`doc roadmap` (init / pillar / milestone / add / set)"),
        ("ROADMAP.md", "generated", "`doc roadmap render` — never edited by hand"),
        ("roadmap-badge.json", "generated", "`doc roadmap render` — never edited by hand"),
        ("design/tasks/<id>.md", "tool-maintained", "`doc task new/update/done`"),
        ("design/tasks/README.md (the index block)", "generated", "`doc task` — the block between its markers"),
        ("protocol/README.md", "authored", "the project"),
        ("protocol/*.md", "authored", "the project"),
        ("changelog/unreleased/<entry>.md", "authored", "whoever makes the change the entry records"),
        ("CHANGELOG.md", "generated", "`doc changelog assemble`, at release time"),
        ("changelog/README.md", "create-once", "`setup starter` writes it once, at lay-down; the project owns it from then on — never compared or replaced on re-runs"),
        ("SETUP_NOTES.md", "create-once", "`setup starter` writes the skeleton once, at lay-down; the project keeps it as the setup's record"),
        (".github/workflows/gameright.yml", "tool-maintained", "`setup ci` generates it; the project owns it thereafter"),
        ("the checks' verdicts", "CI-derived", "the workflows above, on every pull request"),
    ]
    if plan.cloud:
        rows.append((
            "protocol/maintenance.md", "authored",
            "the project — amended by decision, never by drift; its job table's data block is the part a job loop reads",
        ))
    for route in plan.routes:
        rows.append((
            plan.route_file(route.name), "authored",
            "the project; rendered by `setup starter` from the route declaration in `design/routes.yaml`",
        ))
    for profile in plan.profiles:
        doc_rel = (
            plan.operator_file(profile.name) if profile.human
            else f"protocol/agent-{profile.name}-setup.md"
        )
        rows.append((
            doc_rel, "authored",
            "the project; rendered by `setup starter` from the profile declaration in `design/routes.yaml`",
        ))
        for path, _what in profile.files:
            rows.append((
                path, "authored",
                f"the project; the frame by `setup starter` from the {profile.name} profile declaration — its owner section is the project's to complete",
            ))
    return rows

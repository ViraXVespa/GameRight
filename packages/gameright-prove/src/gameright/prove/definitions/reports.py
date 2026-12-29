"""The prove command definitions: triage, cluster-report, bot-status."""

from __future__ import annotations

from gameright.core.registry import Arg, Command, Registry, DRY, DRY_FORM, flag, read_form

from gameright.core.definitions import register_about

prove_root = Arg(
    "root",
    help="Tree to check (default: the project tree the working directory is in).",
)


def register_reports(registry: Registry) -> None:
    registry.register(
        Command(
            name="triage",
            group="prove",
            help="Speciate a red prove umbrella (issue #728): run the umbrella the way the failure arrived, read each failing check's own lines, and name every failure's species over the closed four — real defect (the check names something the change set itself broke; a failed case likewise), baseline banking (a size check's ratchet moved: stale entries bank on a plain re-save through the owning check's --save-baseline, new and grown debt is unbaselined and banks only as a deliberate raise with --allow-raise/--raise-issue recorded), a stale generated surface (regenerate with the owning command, never hand-edit), or registry divergence (the tree's generated catalog states commands this build's registry does not carry, so this build lags the tree's registry and its verdict cannot judge the change set — the tree build's verdict judges). A failure no tell names is reported indeterminate with its lines carried and no remedy invented. Triage performs no remedy: it names the species and the remedy each prescribes, and the close-out is a whole-umbrella re-run.",
            handler="gameright.prove.prove:triage_cmd",
            args=(
                prove_root,
                Arg("range", help="Git range to prove (e.g. origin/main...HEAD); default: the working tree."),
                Arg("timeout", type="int", default=120, help="Seconds allowed per selftest when selftests are selected (default 120)."),
                Arg("gates", kind="flag", help="Also run the Godot-runtime gate gd-load over the changed scripts."),
            ),
            access="read",
        )
    )
    registry.register(
        Command(
            name="cluster-report",
            group="status",
            help="The Maintenance constitution's per-cluster report format, as data: print the report skeleton (the change and its job id, every file cut with its bytes before and after, the changelog entry's path, what still stands over the floor, the next job the punch list names, the rough edges), or with --check validate a filled report against the format and the tree's own job table.",
            handler="gameright.prove.clusterreport:cluster_report_cmd",
            args=(
                prove_root,
                Arg("job", help="Stamp this job id (from the tree's constitution table) into the emitted skeleton."),
                Arg("check", help="Validate the filled report at this path instead of emitting the skeleton."),
            ),
            access="read",
        )
    )
    registry.register(
        Command(
            name="bot-status",
            group="status",
            help="The Maintenance's standing worklist for a tree: read the job table its constitution (protocol/maintenance.md) lays down, measure every job's punch list with the checks the table names (over-floor files and the sweep band, unconfessed duplicates, unmapped files, over-budget docs, the warnscan baseline), surface the tree's open task queue (design/tasks/) beside the jobs, report whether main moved since the last measurement, and name the next job — one job, one change, then stop.",
            handler="gameright.prove.botstatus:bot_status_cmd",
            args=(
                prove_root,
                Arg("dry-run", kind="flag", help="Measure and report, but record nothing: the wake state in design/bot-status.json does not move."),
            ),
            access=lambda a: not flag(a, "dry_run"),
            posture=read_form(DRY, DRY_FORM, specimens=({}, {"dry_run": True})),
        )
    )

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_reports

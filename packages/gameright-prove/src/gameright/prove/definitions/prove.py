"""The prove command definitions: prove, re-gate."""

from __future__ import annotations

from gameright.core.registry import Arg, Command, Registry

from gameright.core.definitions import register_about

prove_root = Arg(
    "root",
    help="Tree to check (default: the project tree the working directory is in).",
)


def register_prove(registry: Registry) -> None:
    registry.register(
        Command(
            name="prove",
            group="prove",
            help="Diff-driven verification: pick the checks a change set needs, run them, one verdict. Selection, the docs-size limit and the failure classes (drift / claim / stale) come from the tree's design/prove_rules.yaml when it carries one; without one, the built-in default ruleset selects as it always has. The tree's prove cases — declared in design/prove_cases.yaml and derived from the shot flows on disk — whose routes fire over the change set run after the checks, judged by their judge kinds and recorded in the verdict ledger (design/prove-ledger.jsonl), a failed case's failure classes joining the run's failed_classes; --case runs one named case alone; --job runs the work standing at one address instead of the change set's selection.",
            handler="gameright.prove.prove:prove",
            args=(
                prove_root,
                Arg("range", help="Git range to prove (e.g. origin/main...HEAD); default: the working tree."),
                Arg("timeout", type="int", default=120, help="Seconds allowed per selftest when selftests are selected (default 120)."),
                Arg("gates", kind="flag", help="Also run the Godot-runtime gate gd-load over the changed scripts."),
                Arg("baseline-base", help="Judge each selected baseline check's (docs-size / file-cap / script-cap) standing baseline against its version at this git ref, overriding any per-check baseline-base the tree's prove ruleset declares (issue #828)."),
                Arg("change-base", help="Judge each selected baseline check (docs-size / file-cap / script-cap) as a change against the baseline at this git ref (issue #873), overriding any per-check change-base the tree's prove ruleset declares: the working baseline files are read only as claims, new and grown debt against the ref's baselines fails, and stale is reported, never taxed, because it banks at landing."),
                Arg("case", help="Run only this one prove case by name — declared in design/prove_cases.yaml, or derived from the shot flows on disk (shot-<flow>) — whatever the change set selects: one case, one verdict, recorded in the ledger."),
                Arg("job", help="Run the prove work standing at this address (issue #1227): a door.job from the tree's design/routes.yaml — the checks and cases whose verdicts carry the address — or a bare door for every address under it. No change set is read; an address the routes do not carry is refused, and gd-load still needs --gates. Names a different run than --case; the two together are refused."),
            ),
            access="read",
            whole_body=True,
        )
    )
    registry.register(
        Command(
            name="re-gate",
            group="prove",
            help="The delta-scoped re-gate (issue #1480): prove the delta since the ref the seat last gated at — --since, or the tree's re-gate marker (a git-directory state file a green re-gate writes, carrying the last-gated head and the main point it was gated against). The delta separates into the branch's own advance, main's advance and their intersection (issue #1544): a main-side-only delta that touches nothing the branch changed and no shared surface (the changelog fragments, the growth ledgers) carries the marker's verdict with no run at all, the marker advancing to the new head and main point; any other delta is judged by the umbrella over the branch-side span <main>...HEAD — the span the PR-range check reads — with its selection scoped to the branch's own advance plus the intersection, so base-side material is never judged as the branch's change. A span that cannot be separated falls back to the union range <since>...HEAD, named as the fallback. The verdict is the umbrella's own selection, unweakened; the run reports the separation's counts, and the marker advances to HEAD only on green. No --since and no marker refuses in plain words.",
            handler="gameright.prove.regate:re_gate",
            args=(
                prove_root,
                Arg("since", help="The ref the seat last gated at (a commit, a branch, a tag). Without it, the tree's re-gate marker supplies the point."),
                Arg("main", help="The main-side ref the span's other count is read against (default: origin/main). The verdict does not rest on it."),
                Arg("timeout", type="int", default=120, help="Seconds allowed per selftest when selftests are selected (default 120)."),
                Arg("gates", kind="flag", help="Also run the Godot-runtime gate gd-load over the changed scripts."),
            ),
            access="read",
            whole_body=True,
        )
    )

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_prove

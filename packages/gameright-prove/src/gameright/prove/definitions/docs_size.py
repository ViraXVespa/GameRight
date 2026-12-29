"""The prove command definitions: docs-size."""

from __future__ import annotations

from gameright.core.registry import Arg, Command, Registry, NO_SAVE, SAVE_FORM, read_form, value

from gameright.core.definitions import register_about

prove_root = Arg(
    "root",
    help="Tree to check (default: the project tree the working directory is in).",
)


def register_docs_size(registry: Registry) -> None:
    registry.register(
        Command(
            name="docs-size",
            group="prove",
            help="Sweep a tree's docs by size: root, design/, docs/ and skill docs at or over the limit, largest first. Under the prove umbrella the sweep judges by the ruleset's tiers, and that judgement ratchets against a size baseline (design/docs-baseline.json when it stands): recorded debt stands, new or grown debt fails, and a shrunk entry fails until the baseline is re-saved. With --dupes, run the repeated-sentence sweep instead (the demo's doc signal-to-noise half): sentences standing in two or more docs, each a candidate for one canonical home — a repeat confessed in the allow file with a written why stands resolved. The served body is the exceptions form (issue #2718): the verdict, the population as counts, and the exception lines (new, grown and stale debt); --all serves the whole listing.",
            handler="gameright.prove.prove:docs_size_cmd",
            args=(
                prove_root,
                Arg("limit", type="int", default=8000, help="Size limit in bytes (default 8000)."),
                Arg("all", kind="flag", help="List every doc, not only those at or over the limit."),
                Arg("baseline", help="Size baseline the tier judgement ratchets against (default design/docs-baseline.json when it stands; an empty value disables the ratchet)."),
                Arg("save-baseline", help="Write the current over-budget docs, judged under the tree's prove-ruleset tiers, as a size baseline JSON here."),
                Arg("landing-with", help="With --save-baseline: derive the baseline at landing — the named ref is the incoming side of the merge (a branch, origin/main, MERGE_HEAD while a merge stands uncommitted); the baseline is recomputed from this tree's measurements judged against the union of the two landings' recorded claims, so a sibling landing that moved the same baseline is an ordinary event, not a conflict."),
                Arg("allow-raise", help="With --save-baseline: authorise the re-save's upward moves (a raised entry, a new entry) as deliberate; the reason is recorded on each raised entry beside its --raise-issue."),
                Arg("raise-issue", help="With --allow-raise: the issue authorising the deliberate raise, in the form #1234; recorded on each raised entry."),
                Arg("baseline-base", help="Also judge the standing baseline against its version at this git ref: an entry that rose since the ref without a raise record standing on it fails the run."),
                Arg("change-base", help="Judge the change against the baseline as it stands at this git ref instead of the working file (issue #873): the working file is read only as claims — an upward claim applies where its raise records chain from the ref's value to the claimed value — new and grown debt against the ref's baseline fails, and stale is reported, never taxed, because it banks at landing. The change judgement joins no save, no --baseline-base and no --limit slice."),
                Arg("dupes", kind="flag", help="Run the repeated-sentence sweep over the same doc set instead of the size sweep (--limit and --all do not apply)."),
                Arg("min-chars", type="int", default=60, help="--dupes: minimum normalized sentence length to compare (default 60)."),
                Arg("allow", help="--dupes: allow file naming the confessed repeats (default design/doc-dupes-allow.json)."),
            ),
            access=lambda a: bool(value(a, "save_baseline")),
            posture=read_form(NO_SAVE, SAVE_FORM, specimens=({"save_baseline": "b.json"}, {})),
        )
    )

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_docs_size

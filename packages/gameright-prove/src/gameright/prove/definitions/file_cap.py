"""The prove command definitions: file-cap."""

from __future__ import annotations

from gameright.core.registry import Arg, Command, Registry, NO_SAVE, SAVE_FORM, read_form, value

from gameright.core.definitions import register_about

prove_root = Arg(
    "root",
    help="Tree to check (default: the project tree the working directory is in).",
)


def register_file_cap(registry: Registry) -> None:
    registry.register(
        Command(
            name="file-cap",
            group="prove",
            help="Cap files per configured file type: size cap and duplicate basenames for the types design/routes.yaml declares (defaults: python and gdscript at 10000 bytes; the dupe rule counts per type in its declared scope — package for python, roots for gdscript — or off, with a dupe_allow list). The verdict ratchets against a size baseline (design/file-cap-baseline.json when it stands): recorded debt stands, new or grown debt fails, and a shrunk entry fails until the baseline is re-saved; the baseline records duplicate basenames with their paths too, and a recorded dupe stands at exactly its recorded paths.",
            handler="gameright.prove.prove:file_cap_cmd",
            args=(
                prove_root,
                Arg("type", help="Check only this configured file type (e.g. python)."),
                Arg("all", kind="flag", help="Serve the whole standing body — every population row (over, band, dupes, components) — instead of the default exceptions form: the verdict, the population as counts, and the exception lines (new, grown and stale debt), with the full listing behind this flag (issue #2718)."),
                Arg("limit", type="int", help="Override the cap in bytes for the --type type (requires --type)."),
                Arg("baseline", help="Size baseline the verdict ratchets against (default design/file-cap-baseline.json when it stands; an empty value disables the ratchet)."),
                Arg("save-baseline", help="Write the current over-cap files as a size baseline JSON here (the whole standing debt; takes no --type/--limit slice)."),
                Arg("landing-with", help="With --save-baseline: derive the baseline at landing — the named ref is the incoming side of the merge (a branch, origin/main, MERGE_HEAD while a merge stands uncommitted); the baseline is recomputed from this tree's measurements judged against the union of the two landings' recorded claims, so a sibling landing that moved the same baseline is an ordinary event, not a conflict."),
                Arg("allow-raise", help="With --save-baseline: authorise the re-save's upward moves (a raised entry, a new entry, a dupe at more paths) as deliberate; the reason is recorded on each raised entry beside its --raise-issue."),
                Arg("raise-issue", help="With --allow-raise: the issue authorising the deliberate raise, in the form #1234; recorded on each raised entry."),
                Arg("baseline-base", help="Also judge the standing baseline against its version at this git ref: an entry that rose since the ref without a raise record standing on it fails the run."),
                Arg("change-base", help="Judge the change against the baseline as it stands at this git ref instead of the working file (issue #873): the working file is read only as claims — an upward claim applies where its raise records chain from the ref's value to the claimed value — new and grown debt against the ref's baseline fails, and stale is reported, never taxed, because it banks at landing. The change judgement joins no save, no --baseline-base and no --type/--limit slice."),
            ),
            access=lambda a: bool(value(a, "save_baseline")),
            posture=read_form(NO_SAVE, SAVE_FORM, specimens=({"save_baseline": "b.json"}, {})),
        )
    )

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_file_cap

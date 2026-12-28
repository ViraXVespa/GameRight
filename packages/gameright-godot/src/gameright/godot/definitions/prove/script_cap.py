from __future__ import annotations
from gameright.core.registry import Arg, Command, Registry, NO_SAVE, SAVE_FORM, read_form, value


prove_root = Arg(
    "root",
    help="Tree to check (default: the project tree the working directory is in).",
)


def _register_script_cap(registry: Registry) -> None:
    registry.register(
        Command(
            name="script-cap",
            group="prove",
            help="Check a Godot tree's scripts: duplicate .gd basenames, strays outside the code roots (design/routes.yaml code_roots; default scripts/ + tools/data/), and the size cap. The oversize and duplicate verdicts ratchet against a cap baseline (design/script-cap-baseline.json when it stands): recorded debt stands at exactly its recorded shape, new or grown debt fails, and a shrunk or resolved entry fails until the baseline is re-saved; strays are never baselined.",
            handler="gameright.godot.prove:script_cap_cmd",
            args=(
                prove_root,
                Arg("limit", type="int", default=10000, help="Size cap in bytes; a script at or over it fails (default 10000)."),
                Arg("baseline", help="Cap baseline the verdict ratchets against (default design/script-cap-baseline.json when it stands; an empty value disables the ratchet)."),
                Arg("save-baseline", help="Write the current oversize scripts and duplicate basenames as a cap baseline JSON here (the whole standing debt; takes no --limit override)."),
                Arg("landing-with", help="With --save-baseline: derive the baseline at landing — the named ref is the incoming side of the merge (a branch, origin/main, MERGE_HEAD while a merge stands uncommitted); the baseline is recomputed from this tree's measurements judged against the union of the two landings' recorded claims, so a sibling landing that moved the same baseline is an ordinary event, not a conflict."),
                Arg("allow-raise", help="With --save-baseline: authorise the re-save's upward moves (a raised entry, a new entry, a dupe at more paths) as deliberate; the reason is recorded on each raised entry beside its --raise-issue."),
                Arg("raise-issue", help="With --allow-raise: the issue authorising the deliberate raise, in the form #1234; recorded on each raised entry."),
                Arg("baseline-base", help="Also judge the standing baseline against its version at this git ref: an entry that rose since the ref without a raise record standing on it fails the run."),
                Arg("change-base", help="Judge the change against the baseline as it stands at this git ref instead of the working file (issue #873): the working file is read only as claims — an upward claim applies where its raise records chain from the ref's value to the claimed value — new and grown debt against the ref's baseline fails, and stale is reported, never taxed, because it banks at landing. The change judgement joins no save, no --baseline-base and no --limit slice."),
            ),
            access=lambda a: bool(value(a, "save_baseline")),
            posture=read_form(NO_SAVE, SAVE_FORM, specimens=({"save_baseline": "b.json"}, {})),
        )
    )

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = _register_script_cap

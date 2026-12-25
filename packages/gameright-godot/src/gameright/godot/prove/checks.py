from __future__ import annotations
from pathlib import Path
from gameright.core.found import (
    Found,
    _clip,
    _missing_root,
    _rel,
    _root,
    _walk,
    code_roots,
    stray_ok,
)
from .files import SCRIPT_CAP_BYTES


def _godot_qa_missing(what: str) -> Found:
    return Found(
        lines=[
            f"{what} needs the godot_qa kit (folded into the "
            "gameright-godot package), which is not importable for "
            "this Python.",
            "Install it with: python3 -m pip install gameright-godot, "
            "or run the checker standalone: python -m godot_qa.",
        ],
        fields={"godot_qa": "missing"},
    )


def dupes_check(
    root: Path,
    *,
    lang: str = "all",
    # The threshold defaults mirror godot_qa.dupes' DEFAULT_*
    # constants as literals, deliberately: the kit is imported
    # lazily (it may not be installed), so its constants cannot
    # be referenced here. The kit's numbers are the truth; if
    # they ever move, these move with them.
    min_lines: int = 4,
    min_block: int = 8,
    min_run: int = 4,
    min_clone: int = 6,
    gate: bool = False,
    gate_score: int = 12,
    top: int = 40,
) -> Found:
    """Duplicate-code sweep over a tree, via the godot-qa kit's dupes checker."""
    if top < 0:
        return Found(
            lines=[
                f"--top must be 0 or more, got {top}: a negative top "
                "slices from the end and invents elided rows that do "
                "not exist. Nothing was swept."
            ],
            status="FAIL",
            fields={"error": "negative-top", "top": top},
        )
    # The thresholds get the same refusal: a negative one counts
    # from below zero, so --min-lines -2 reported rows the default
    # (and 0, which means unset) never would — a different verdict
    # from a meaningless value (round-14 audit F1).
    for flag, key, value in (
        ("--min-lines", "min_lines", min_lines),
        ("--min-block", "min_block", min_block),
        ("--min-run", "min_run", min_run),
        ("--min-clone", "min_clone", min_clone),
        ("--gate-score", "gate_score", gate_score),
    ):
        if value < 0:
            return Found(
                lines=[
                    f"{flag} must be 0 or more, got {value}: a negative "
                    "threshold counts from below zero and reports rows "
                    "the real thresholds never would. Nothing was swept."
                ],
                status="FAIL",
                fields={"error": f"negative-{key.replace('_', '-')}", key: value},
            )
    if not root.is_dir():
        return _missing_root(root, "a tree to sweep for duplicates")
    try:
        from godot_qa import dupes as _dupes
    except ImportError:
        return _godot_qa_missing("prove dupes")
    rep = _dupes.run(
        root,
        lang=lang,
        min_lines=min_lines,
        min_block=min_block,
        min_run=min_run,
        min_clone=min_clone,
        gate=gate,
        gate_score=gate_score,
        top=top,
    )
    return Found(lines=rep.lines, status=rep.status, fields=rep.fields)


def unused_check(root: Path, *, limit: int = 24) -> Found:
    """Dead-code sweep over a tree, via the godot-qa kit's unused checker."""
    if limit < 0:
        return Found(
            lines=[
                f"--limit must be 0 or more, got {limit}: a negative "
                "limit slices from the end and invents elided rows "
                "that do not exist. Nothing was swept."
            ],
            status="FAIL",
            fields={"error": "negative-limit", "limit": limit},
        )
    if not root.is_dir():
        return _missing_root(root, "a tree to sweep for dead code")
    try:
        from godot_qa import unused as _unused
    except ImportError:
        return _godot_qa_missing("prove unused")
    rep = _unused.run(root, limit=limit)
    return Found(lines=rep.lines, status=rep.status, fields=rep.fields)


def extract_check(
    root: Path,
    *,
    key: str | None = None,
    owner: str | None = None,
    new_module: str | None = None,
    limit: int = SCRIPT_CAP_BYTES,
    lang: str = "all",
    # The threshold defaults mirror godot_qa.dupes' DEFAULT_*
    # constants as literals, deliberately — see dupes_check.
    min_lines: int = 4,
    min_block: int = 8,
    min_run: int = 4,
    min_clone: int = 6,
    gate_score: int = 12,
) -> Found:
    """Judge one named extraction against the demo's gated flow.

    The proposal is a dupes cluster (by the key `prove dupes
    --gate` prints) plus one receiving owner; the gates and their
    judging reads are godot_qa.extract's. Read-only: the verdict
    rules on the proposal, nothing is moved."""
    if not key:
        return Found(
            lines=[
                "--key names the dupes cluster to judge (the keys "
                "`gameright prove dupes --gate` prints). Without one "
                "there is no proposal to judge. Nothing was measured."
            ],
            status="FAIL",
            fields={"error": "no-key"},
        )
    # The thresholds and the floor get dupes' refusal: a negative
    # one counts from below zero and judges a different proposal
    # than the values name.
    for flag, field, value in (
        ("--limit", "limit", limit),
        ("--min-lines", "min_lines", min_lines),
        ("--min-block", "min_block", min_block),
        ("--min-run", "min_run", min_run),
        ("--min-clone", "min_clone", min_clone),
        ("--gate-score", "gate_score", gate_score),
    ):
        if value < 0:
            return Found(
                lines=[
                    f"{flag} must be 0 or more, got {value}: a negative "
                    "value counts from below zero and judges rows the "
                    "real values never would. Nothing was judged."
                ],
                status="FAIL",
                fields={"error": f"negative-{field.replace('_', '-')}", field: value},
            )
    if limit == 0:
        return Found(
            lines=[
                "--limit must be 1 or more, got 0: a floor of 0 bytes "
                "refuses every owner before the gates are read. "
                "Nothing was judged."
            ],
            status="FAIL",
            fields={"error": "zero-limit", "limit": limit},
        )
    if not root.is_dir():
        return _missing_root(root, "a tree to judge an extraction in")
    try:
        from godot_qa import extract as _extract
    except ImportError:
        return _godot_qa_missing("prove extract")
    rep = _extract.run(
        root,
        key=key,
        owner=owner,
        new_module=new_module,
        limit=limit,
        lang=lang,
        min_lines=min_lines,
        min_block=min_block,
        min_run=min_run,
        min_clone=min_clone,
        gate_score=gate_score,
    )
    return Found(lines=rep.lines, status=rep.status, fields=rep.fields)

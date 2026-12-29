from __future__ import annotations
import re
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Reads:
    """One run's live reads, gathered by the run
    before any claim is judged: the repo tree the
    claims stand in, the serve base the rows leg
    fetches (or ""), the rows composition handed to
    the run (or None) with the source that carried
    it, the desk queue's rows handed to the run (or
    None) with their source, and the extra invoking
    surfaces handed with --surface."""

    tree: Path
    serve: str = ""
    rows_doc: dict | None = None
    rows_source: str = ""
    rows_problem: str = ""
    queue_rows: list | None = None
    queue_source: str = ""
    queue_problem: str = ""
    surfaces: list[Path] = field(default_factory=list)


def _verdict(state: str, defects=(), note: str = "") -> dict:
    return {
        "state": state,
        "defects": [
            {"kind": kind, "detail": detail}
            for kind, detail in defects
        ],
        "note": note,
    }


# ----------------------------------------------------------------
# gates: the declaration's read, and the render standing
# in the tree
# ----------------------------------------------------------------

_STAND_DOWN_PHRASE = re.compile(r"stands down|stood down|stand-down")


def _workflow_blocks(text: str) -> list[list[str]]:
    """The workflow's comment blocks: runs of comment
    lines, each block the lines with their markers
    stripped."""
    blocks: list[list[str]] = []
    current: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            current.append(stripped.lstrip("#").strip())
        elif current:
            blocks.append(current)
            current = []
    if current:
        blocks.append(current)
    return blocks


def check_gates(claim: dict, reads: Reads) -> dict:
    """One gates claim: the named check's gate
    declaration reads stood down, and the generated
    workflow standing in the tree carries the check
    in its stood-down form."""
    from ..cisetup.read_baseline_bases import read_gate_offs

    name = str(claim.get("check") or "")
    offs, problems = read_gate_offs(reads.tree)
    if problems:
        return _verdict(
            "defective",
            [
                ("declaration-unreadable", problem)
                for problem in problems
            ],
        )
    if name not in offs:
        return _verdict(
            "defective",
            [
                (
                    "read-not-stood-down",
                    f"check {name!r} carries no gate: off "
                    "in the tree's composed prove rules — "
                    "its gate declaration reads on, or "
                    "names no gate this configuration can "
                    "stand down",
                )
            ],
        )
    workflow = reads.tree / ".github" / "workflows" / "gameright.yml"
    if not workflow.is_file():
        return _verdict(
            "unverified",
            note=(
                "the declaration reads stood down, but "
                "no generated workflow stands in the "
                "tree, so the render leg stands unread"
            ),
        )
    try:
        text = workflow.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        return _verdict(
            "unverified",
            note=f"the generated workflow cannot be read: {exc}",
        )
    named = re.compile(rf"\b{re.escape(name)}\b")
    if not named.search(text):
        return _verdict(
            "unverified",
            note=(
                f"the generated workflow names no surface "
                f"for {name!r}; the render leg stands "
                "unread for a check with no workflow form"
            ),
        )
    for block in _workflow_blocks(text):
        if any(_STAND_DOWN_PHRASE.search(line) for line in block) and any(
            named.search(line) for line in block
        ):
            return _verdict(
                "stands",
                note=(
                    "the declaration reads gate: off and "
                    "the generated workflow carries the "
                    "check in its stood-down form"
                ),
            )
    return _verdict(
        "defective",
        [
            (
                "render-not-stood-down",
                f"check {name!r} stands down in its "
                "declaration, but the generated workflow "
                "standing in the tree carries it in no "
                "stood-down form — the stand-down "
                "reached the read and not the render "
                "(GR #1943's species)",
            )
        ],
    )


# ----------------------------------------------------------------
# classify: the list against the header that names it
# ----------------------------------------------------------------

_CLASS_RE = re.compile(r"no-tests class \((.*?)\)", re.DOTALL)


def _header_kinds(workflow_text: str) -> list[str] | None:
    """The kinds the workflow header's description of
    the no-tests class names, or None when the header
    carries no readable description."""
    comments: list[str] = []
    for line in workflow_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            comments.append(stripped.lstrip("#").strip())
        elif comments:
            break
    match = _CLASS_RE.search(" ".join(comments))
    if not match:
        return None
    kinds = [
        part.strip()
        for part in re.split(r",| and ", match.group(1))
        if part.strip()
    ]
    return kinds or None


def _declared_list(tree: Path, list_name: str) -> list[str] | None:
    """The tree's declared list under design/
    affected.yaml (the no_tests block, in the
    declaration's subset form), or None when the tree
    declares no such list this read can compose."""
    path = tree / "design" / "affected.yaml"
    if not path.is_file():
        return None
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeDecodeError):
        return None
    items: list[str] = []
    inside = False
    for line in lines:
        if re.match(rf"^{re.escape(list_name)}:\s*$", line):
            inside = True
            continue
        if inside:
            item = re.match(r"^\s+-\s+(.+?)\s*$", line)
            if item:
                items.append(item.group(1).strip("\"'"))
            elif line.strip() and not line.strip().startswith("#"):
                break
    return items if inside else None


def check_classify(claim: dict, reads: Reads) -> dict:
    """One classify claim: the claim's kinds are the
    kinds the list's header names — no more, no
    fewer — and the composed list covers every
    pattern each kind must carry."""
    workflow = reads.tree / ".github" / "workflows" / "gameright.yml"
    if not workflow.is_file():
        return _verdict(
            "unverified",
            note="no generated workflow stands in the tree, "
            "so the header the claim is judged against "
            "stands unread",
        )
    try:
        header_kinds = _header_kinds(
            workflow.read_text(encoding="utf-8-sig")
        )
    except (OSError, UnicodeDecodeError) as exc:
        return _verdict(
            "unverified", note=f"the workflow cannot be read: {exc}"
        )
    if header_kinds is None:
        return _verdict(
            "defective",
            [
                (
                    "header-unreadable",
                    "the workflow header carries no "
                    "readable description of the no-tests "
                    "class, so the list stands against no "
                    "header this check can read",
                )
            ],
        )
    claimed: dict = claim.get("kinds") or {}
    defects: list[tuple[str, str]] = []
    for kind in header_kinds:
        if kind not in claimed:
            defects.append(
                (
                    "claim-narrows-header",
                    f"the header names kind {kind!r} and "
                    "the claim does not carry it — a "
                    "claim may not quietly narrow what "
                    "its header names",
                )
            )
    for kind in claimed:
        if kind not in header_kinds:
            defects.append(
                (
                    "claim-names-unnamed-kind",
                    f"the claim names kind {kind!r}, "
                    "which the header does not name",
                )
            )
    if defects:
        return _verdict("defective", defects)
    entries = _declared_list(reads.tree, str(claim.get("list") or ""))
    if entries is None:
        return _verdict(
            "unverified",
            note=(
                "the tree declares no list this read can "
                "compose — the composed list stands in "
                "the derivation's defaults, which this "
                "read does not re-derive"
            ),
        )
    for kind, patterns in claimed.items():
        for pattern in patterns:
            if pattern not in entries:
                defects.append(
                    (
                        "list-omits-named-kind",
                        f"kind {kind!r} must cover "
                        f"{pattern!r}, and the composed "
                        "list omits it — the list does "
                        "not reach what its header names "
                        "(GR #1952's species)",
                    )
                )
    if defects:
        return _verdict("defective", defects)
    return _verdict(
        "stands",
        note=(
            "the claim's kinds are the header's kinds, "
            "and the composed list covers every pattern "
            "each kind must carry"
        ),
    )

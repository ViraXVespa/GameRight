from __future__ import annotations
from pathlib import Path
from .. import dupes, dupes_gate
from ..model import DataFileError, Report


# The demo's ship floor (BOT.md, SHIP_BYTES): a live script at or
# over this many bytes fails the script cap. The bridge passes
# gameright.godot.prove's SCRIPT_CAP_BYTES, which is this number.
SHIP_FLOOR = 10_000


def _span_bytes(root: Path, where: str) -> int:
    """The byte size of one copy: the lines its span names in its
    file, terminators included. Spans are the dupes rows' own
    (file, first line, last line), 1-based and inclusive."""
    f, a, b = dupes_gate._span(where)
    lines = (root / f).read_bytes().splitlines(keepends=True)
    return sum(len(line) for line in lines[a - 1 : b])


def _fail(lines: list[str], fields: dict) -> Report:
    return Report(checker="extract", status="FAIL", counts={}, rows=[], lines=lines, fields=fields)


def _inside(root: Path, rel: str) -> Path | None:
    """The path `rel` names under `root`, or None when it escapes
    the tree (the lint writers' refusal, applied to a read)."""
    p = (root / rel).resolve()
    try:
        p.relative_to(root.resolve())
    except ValueError:
        return None
    return p


def _proposal_shape(
    root: Path,
    head: str,
    key: str,
    owner: str | None,
    new_module: str | None,
):
    """Gate 1, the proposal's shape: the owner path and its tree-relative name, or the refusal."""
    # Gate 1 — the proposal's shape, before any sweep.
    if owner and new_module:
        return _fail(
            [
                head,
                f"refused: both an owner ({owner}) and a new module ({new_module}) are "
                "named. An extraction routes a cluster to exactly one receiving owner; "
                "name one of them.",
            ],
            {"error": "two-owners", "key": key},
        )
    if not owner and not new_module:
        return _fail(
            [
                head,
                "refused: no receiving owner is named. The extract flow routes a "
                "cluster to one owner — an existing file, or a new module in its "
                "owner's stem folder. Name one; the flow does not choose for you.",
            ],
            {"error": "no-owner", "key": key},
        )
    owner_rel = owner or new_module
    owner_path = _inside(root, owner_rel)
    if owner_path is None:
        return _fail(
            [
                head,
                f"refused: {owner_rel} resolves outside the tree. The receiving "
                "owner must live in the tree the cluster was measured in.",
            ],
            {"error": "owner-outside-tree", "key": key, "owner": owner_rel},
        )
    if owner and not owner_path.is_file():
        return _fail(
            [
                head,
                f"refused: the owner {owner} is not a file in this tree. If it is "
                "to be created by the extraction, name it as the new module instead.",
            ],
            {"error": "owner-missing", "key": key, "owner": owner},
        )
    if new_module and owner_path.exists():
        return _fail(
            [
                head,
                f"refused: the new module {new_module} already exists. An existing "
                "file is an existing owner — name it as the owner, so its size "
                "counts against the floor.",
            ],
            {"error": "module-exists", "key": key, "owner": new_module},
        )
    return owner_path, owner_rel

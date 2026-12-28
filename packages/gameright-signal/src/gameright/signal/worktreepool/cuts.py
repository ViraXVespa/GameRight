"""The protocol cutting (GR #2361, slice 3 of the
worktree queue's full form): the prep's protocol
swap, as the design states it — where a job's flow
has a predetermined role, the queue cuts the tree's
protocols and skills down to exactly what that role
requires. The claim's configuration declares the
role; the cut is mechanical, never the worker's own
assembly.

The sets stand declared in the corpus's own
declared-configuration home: the taken tree's
``design/routes.yaml``, its ``worktree_roles``
section — each role mapped to the protocol and
skill files its set carries, in the form the
routes file's standing name-to-file sections
(``worker_jobs``, ``recipes``, ``skills``) already
stand in. The derivation reads the tree's own copy
through the house's routes reader
(``gameright.core.found.parse_routes``, the subset
parser every routes consumer reads by — the house
carries no YAML dependency), so the declaration
travels with the repo and the cut a tree receives
is the cut its own corpus declares.

The cut's standing place is the tree's root, as the
queue's prepared files stand: an untracked
``protocol-cut/`` dir holding a copy of exactly the
set's files, each at its repo-relative path, headed
by the queue's own record (``cut.md``: the role,
the phase it was cut for, the files). No tracked
file is touched — the corpus stands whole in the
tree for the gates the worker runs, the worker's
branch carries none of the cut, and the release's
reset act (``WorktreeOps.sync``, ``git clean -fd``)
removes the dir whole, so the slot returns with
nothing of the job left in it. A swap is the dir
replaced in one act: the previous phase's set is
gone, exactly the standing role's set stands.

The derivation judges before anything is
assembled: a role the tree's corpus does not
declare, or a set naming a file the tree does not
carry, is a refusal in plain words, and no partial
cut stands — the caller (the dispatch's take, the
cycle's prep turn) names the refusal on its own
record and the tree stands as it stood.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from gameright.core import protocolsrc
from gameright.core.found import parse_routes

__all__ = [
    "CUT_DIRNAME", "CutRefusal", "apply_cut",
    "cut_files", "cut_set", "declared_roles",
]

#: The cut's dir at a taken tree's root.
CUT_DIRNAME = "protocol-cut"

#: The queue's own record at the cut's head.
CUT_RECORD = "cut.md"


class CutRefusal(RuntimeError):
    """A cut refused, in plain words: the role the
    tree's corpus does not declare, or the file its
    set names that the tree does not carry."""


def declared_roles(tree) -> dict:
    """The cut table a tree's corpus declares: its
    ``design/routes.yaml``'s ``worktree_roles``
    section, role → the declared file list as it
    stands. A tree carrying no routes file, or a
    routes file carrying no section, declares no
    roles — the empty table, which every role is
    undeclared against."""
    routes = Path(tree) / "design" / "routes.yaml"
    if not routes.is_file():
        return {}
    data = parse_routes(routes.read_text(encoding="utf-8"))
    section = data.get("worktree_roles")
    if not isinstance(section, dict):
        return {}
    return section


def cut_set(tree, role: str) -> list[str]:
    """The exact set the role's cut carries, derived
    from the tree's declared table and verified
    whole against the tree: every named file stands
    in the tree, or the cut refuses in plain words
    and nothing is derived. The derivation judges;
    it assembles nothing — with one named exception:
    a declared protocol render missing in a tree that
    carries the protocol source is materialized from
    the tree's own templates in the act (the renders
    stand unversioned there, GR #2493), as the prep
    materializes the session documents, and the set
    then verifies whole."""
    roles = declared_roles(tree)
    if role not in roles:
        named = ", ".join(sorted(roles)) or "none"
        raise CutRefusal(
            f"the tree's corpus declares no cut for "
            f"the role {role!r}: design/routes.yaml's "
            f"worktree_roles names {named}")
    files = roles[role]
    if not isinstance(files, list) or not files:
        raise CutRefusal(
            f"the role {role!r}'s declared cut is not "
            f"a file list standing in design/routes.yaml: "
            f"the cut is the declared set, read as it "
            f"stands")
    root = Path(tree)
    missing = [
        entry
        for entry in files
        if isinstance(entry, str) and not (root / entry).is_file()
    ]
    if missing and protocolsrc.carries_source(root) and all(
        entry.startswith("protocol/")
        and entry[len("protocol/"):]
        in protocolsrc.tree_template_names(root)
        for entry in missing
    ):
        ok, lines = protocolsrc.run_tree_protocol_sync(root)
        if not ok:
            raise CutRefusal(
                f"the role {role!r}'s cut names protocol "
                f"renders the tree does not carry, and "
                f"rendering them from the tree's own "
                f"templates failed: "
                f"{lines[-1] if lines else 'the tree render did not answer'}")
    for entry in files:
        if not isinstance(entry, str) \
                or not (root / entry).is_file():
            raise CutRefusal(
                f"the role {role!r}'s cut names "
                f"{entry!r}, which the tree does not "
                f"carry: the set stands unverified and "
                f"no cut is made from it")
    return [str(entry) for entry in files]


def apply_cut(tree, role: str, job_phase: int) -> list[str]:
    """Stand the role's cut in the tree: the set
    verified whole (the derivation above), assembled
    in a fresh ``protocol-cut/`` dir — each file a
    copy at its repo-relative path, the queue's
    record at its head — replacing the standing cut
    in one act, so exactly the role's files stand.
    Returns the set that stands."""
    files = cut_set(tree, role)
    root = Path(tree)
    staging = root / (CUT_DIRNAME + ".new")
    standing = root / CUT_DIRNAME
    if staging.exists():
        shutil.rmtree(staging)
    try:
        for entry in files:
            dest = staging / entry
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(root / entry, dest)
        lines = [
            "# The standing cut — cut by the worktree"
            " queue (GR #2361)",
            "",
            f"Role: {role}",
            f"Phase: {job_phase}",
            "",
            "The files this phase's work reads, cut"
            " from the tree's corpus to exactly what"
            " the role requires. The corpus itself"
            " stands whole in the tree; this dir is"
            " the queue's prepared set, removed whole"
            " when the tree returns to the pool.",
            "",
            *[f"- {entry}" for entry in files],
            "",
        ]
        (staging / CUT_RECORD).write_text(
            "\n".join(lines), encoding="utf-8")
    except Exception:
        shutil.rmtree(staging, ignore_errors=True)
        raise
    if standing.exists():
        shutil.rmtree(standing)
    staging.rename(standing)
    return files


def cut_files(tree) -> list[str]:
    """The files standing in a tree's cut, as
    repo-relative paths, the queue's record aside —
    the empty list where no cut stands."""
    standing = Path(tree) / CUT_DIRNAME
    if not standing.is_dir():
        return []
    return sorted(
        str(p.relative_to(standing))
        for p in standing.rglob("*")
        if p.is_file() and p.name != CUT_RECORD)

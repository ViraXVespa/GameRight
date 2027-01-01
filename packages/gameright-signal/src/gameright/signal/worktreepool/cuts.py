"""The protocol cutting (GR #2361, slice 3 of the
worktree queue's full form; the cutting restated at
unit grain, GR #3058): the prep's protocol swap, as
the design states it — where a job's flow has a
predetermined role, the queue cuts the tree's
protocols and skills down to exactly what that role
requires. The claim's configuration declares the
role; the cut is mechanical, never the worker's own
assembly.

The sets stand declared in the corpus's own
declared-configuration home: the taken tree's
``design/routes.yaml``, its ``worktree_roles``
section — restated at unit grain (design §2.4,
statement 131): a ``trunk`` entry naming the trunk
files every role carries (the worker trunk, the
slice cycle), named as trunk and not as steps; and
each role mapped to the units it carries (their
letters, in the alphabet the envelope grammar
states) and the role's other declared files,
standing as they stand. A role's assembled set is
the trunk, then one rendered piece per unit (the
design render's file for the unit's piece,
``protocol/<unit>.md`` — the unit's own text: its
independent form, its pairing and history
adjustments, its artefacts with their successor
notes addressed by letter), then the role's files.
Two roles' sets differ exactly where their units
differ, and read the same where they do not — the
specimen the file form stood convicted by, the
gather and uip roles' identical sets, cannot stand
in this form. The derivation reads the tree's own
copy through the house's routes reader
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
the phase it was cut for, the trunk named as trunk,
the units by letter, the files). No tracked file is
touched — the corpus stands whole in the tree for
the gates the worker runs, the worker's branch
carries none of the cut, and the release's reset
act (``WorktreeOps.sync``, ``git clean -fd``)
removes the dir whole, so the slot returns with
nothing of the job left in it. A swap is the dir
replaced in one act: the previous phase's set is
gone, exactly the standing role's set stands.

The derivation judges before anything is
assembled: a role the tree's corpus does not
declare, a role entry standing in the retired
file-list form, a unit letter the alphabet does
not carry, or a set naming a file the tree does
not carry, is a refusal in plain words, and no
partial cut stands — the caller (the dispatch's
take, the cycle's prep turn) names the refusal on
its own record and the tree stands as it stood.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from gameright.core import protocolsrc
from gameright.core.found import parse_routes

from ..envelope.refusals import (
    ASSIGNMENT_STEP_NAMES, ASSIGNMENT_STEPS,
)

__all__ = [
    "CUT_DIRNAME", "CutRefusal", "apply_cut",
    "cut_files", "cut_set", "declared_roles",
    "declared_trunk", "unit_piece",
]

#: The cut's dir at a taken tree's root.
CUT_DIRNAME = "protocol-cut"

#: The queue's own record at the cut's head.
CUT_RECORD = "cut.md"

#: The roles section's trunk entry: the files every
#: role carries, named as trunk, never a role.
TRUNK_KEY = "trunk"


class CutRefusal(RuntimeError):
    """A cut refused, in plain words: the role the
    tree's corpus does not declare, the role entry
    standing in the retired file-list form, the unit
    letter the alphabet does not carry, or the file
    its set names that the tree does not carry."""


def _roles_section(tree) -> dict:
    """The raw ``worktree_roles`` section a tree's
    corpus declares, trunk entry and roles together.
    A tree carrying no routes file, or a routes file
    carrying no section, declares nothing — the
    empty table."""
    routes = Path(tree) / "design" / "routes.yaml"
    if not routes.is_file():
        return {}
    data = parse_routes(routes.read_text(encoding="utf-8"))
    section = data.get("worktree_roles")
    if not isinstance(section, dict):
        return {}
    return section


def declared_trunk(tree) -> list[str]:
    """The trunk a tree's corpus declares: its
    ``worktree_roles`` section's ``trunk`` entry —
    the files every role carries, named as trunk.
    A section naming no trunk entry declares no
    trunk: the empty list, read as it stands."""
    trunk = _roles_section(tree).get(TRUNK_KEY)
    if not isinstance(trunk, list):
        return []
    return [str(entry) for entry in trunk]


def declared_roles(tree) -> dict:
    """The cut table a tree's corpus declares: its
    ``design/routes.yaml``'s ``worktree_roles``
    section, role → the role's declaration as it
    stands (its units and its files), the trunk
    entry aside — the trunk is no role, and a worker
    standing under its name is undeclared against
    this table. A tree carrying no routes file, or
    a routes file carrying no section, declares no
    roles — the empty table, which every role is
    undeclared against."""
    section = _roles_section(tree)
    return {
        role: declaration
        for role, declaration in section.items()
        if role != TRUNK_KEY
    }


def unit_piece(letter: str) -> str:
    """The rendered piece a unit's letter assembles:
    ``protocol/<unit>.md``, the design render's file
    for the unit's piece — the names the protocol
    population states, in the alphabet's own order.
    A letter the alphabet does not carry names no
    unit; the derivation refuses it before this is
    asked."""
    name = ASSIGNMENT_STEP_NAMES[ASSIGNMENT_STEPS.index(letter)]
    return f"protocol/{name.lower()}.md"


def _role_parts(tree, role: str) -> tuple[list[str], list[str]]:
    """A role's declared parts — (its units' letters,
    its other declared files) — derived from the
    tree's declared table and judged as they stand:
    the role stands declared, and its entry stands
    in the restated form, a mapping of ``units`` and
    ``files``. The retired file-list form refuses in
    plain words; it is not read two ways. A letter
    the alphabet does not carry refuses likewise.
    The derivation judges; it assembles nothing."""
    roles = declared_roles(tree)
    if role not in roles:
        named = ", ".join(sorted(roles)) or "none"
        raise CutRefusal(
            f"the tree's corpus declares no cut for "
            f"the role {role!r}: design/routes.yaml's "
            f"worktree_roles names {named}")
    declaration = roles[role]
    if not isinstance(declaration, dict):
        raise CutRefusal(
            f"the role {role!r}'s declared cut stands "
            f"in the file-list form design/routes.yaml's "
            f"worktree_roles carried before the cutting "
            f"was restated at unit grain (GR #3058): a "
            f"role's entry is a mapping of its units and "
            f"its files, and the old form is not read "
            f"two ways")
    units = declaration.get("units")
    files = declaration.get("files")
    if units is None:
        units = []
    if files is None:
        files = []
    if not isinstance(units, list) \
            or not all(isinstance(u, str) and u for u in units) \
            or not isinstance(files, list) \
            or not all(isinstance(f, str) and f for f in files):
        raise CutRefusal(
            f"the role {role!r}'s declared cut is not "
            f"a mapping of unit letters and files "
            f"standing in design/routes.yaml: the cut "
            f"is the declared set, read as it stands")
    for letter in units:
        if letter not in ASSIGNMENT_STEPS:
            raise CutRefusal(
                f"the role {role!r}'s declared cut "
                f"names the unit {letter!r}, which the "
                f"protocol's alphabet does not carry: "
                f"the units are {ASSIGNMENT_STEPS} "
                f"({', '.join(ASSIGNMENT_STEP_NAMES)})")
    return [str(u) for u in units], [str(f) for f in files]


def cut_set(tree, role: str) -> list[str]:
    """The exact set the role's cut carries, derived
    from the tree's declared table at unit grain —
    the trunk files, one rendered piece per unit the
    role carries, the role's other declared files —
    and verified whole against the tree: every named
    file stands in the tree, or the cut refuses in
    plain words and nothing is derived. The
    derivation judges; it assembles nothing — with
    one named exception: a declared protocol render
    missing in a tree that carries the protocol
    source is materialized from the tree's own
    templates in the act (the renders stand
    unversioned there, GR #2493), as the prep
    materializes the session documents, and the set
    then verifies whole. A unit's rendered piece is
    no template render — it is the design render's
    file, standing in the corpus as the design
    renders stand; a tree not carrying it refuses,
    naming it, as it refuses any missing file."""
    units, files = _role_parts(tree, role)
    derived = declared_trunk(tree) \
        + [unit_piece(letter) for letter in units] \
        + files
    root = Path(tree)
    missing = [
        entry for entry in derived
        if not (root / entry).is_file()
    ]
    if missing and protocolsrc.carries_source(root) and any(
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
    for entry in derived:
        if not (root / entry).is_file():
            raise CutRefusal(
                f"the role {role!r}'s cut names "
                f"{entry!r}, which the tree does not "
                f"carry: the set stands unverified and "
                f"no cut is made from it")
    return derived


def apply_cut(tree, role: str, job_phase: int) -> list[str]:
    """Stand the role's cut in the tree: the set
    verified whole (the derivation above), assembled
    in a fresh ``protocol-cut/`` dir — each file a
    copy at its repo-relative path, the queue's
    record at its head, the record stating the trunk
    as trunk and the units by letter — replacing the
    standing cut in one act, so exactly the role's
    files stand. Returns the set that stands."""
    files = cut_set(tree, role)
    units, _ = _role_parts(tree, role)
    trunk = declared_trunk(tree)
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
            " queue (GR #2361; the cutting at unit"
            " grain, GR #3058)",
            "",
            f"Role: {role}",
            f"Phase: {job_phase}",
            f"Trunk: {', '.join(trunk) if trunk else 'none'}",
            f"Units: {''.join(units) if units else 'none'}",
            "",
            "The files this phase's work reads, cut"
            " from the tree's corpus to exactly what"
            " the role requires: the trunk every role"
            " carries, named as trunk; one rendered"
            " piece per unit the role carries, the"
            " unit's successor notes standing in its"
            " piece addressed by letter; and the"
            " role's other declared files. The corpus"
            " itself stands whole in the tree; this"
            " dir is the queue's prepared set, removed"
            " whole when the tree returns to the pool.",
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

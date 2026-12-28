"""The session documents (GR #2361, slice 4 of the
worktree queue's full form): the prep's session
preparation, as the design states it — the Gather
phase prepares ``session-plan.md`` and
``session-context.md`` in the worktree root for
the main worker (the slice machinery's files,
``protocol/slice.md``), standing in the slot for
the phases behind it. The queue is the prepper:
the documents stand in the tree before the worker
starts, so no seat prepares its own ground.

The preparation is the slice machinery's own acts,
run by the queue — no new seed or packet form
stands here. The card is the machinery's
mechanical seed (``gameright.core.sliceplan.seed``'s
``ensure``: the address judged against the tree's
carried map before anything is written, the
written card read back and judged a second time);
the packet is its expand
(``gameright.core.sliceexpand.build_expand``: the
context packet built from the standing card's
index and from nothing else, written to
``session-context.md``). A standing card is the
session's state: the preparation never re-seeds
over it — the seed writes only where no card
stands — while the packet is rebuilt from the
standing card at every preparation, so the
hand-off the next phase reads is fresh against
the card as it stands.

The preparation follows the Gather role: where a
taken row's standing phase runs under the role
the corpus's declared table names ``gather`` —
the role whose set carries ``protocol/slice.md``,
the session machinery's own charter — the queue
prepares the documents, addressed as the course's
configuration states. A course under any other
role, or none, takes no session preparation,
exactly as a course with no role takes no cut;
and a Gather course whose configuration states
no address takes none either — the preparation
follows the address declaration as the cut
follows the role declaration. A stated address
the tree's carried map does not resolve is a
defective declaration and refuses in plain
words, at the take and at the prep turn alike.

The documents stand at the tree's root, untracked,
in the cut's standing form: the queue records no
exclude lines for them (``slice open``'s exclude
act is the worker's own opening form, not the
queue's preparation), so the release's reset act
(``WorktreeOps.sync``, ``git clean -fd``) removes
them whole and the slot returns with nothing of
the job left in it.

The derivation judges before anything is written:
an address the tree's carried map does not
resolve is a refusal in plain words, and no
partial preparation stands — a card this act
wrote is removed again when its packet then
fails, and a packet that names what does not
stand is not left standing. The caller (the
dispatch's take, the cycle's prep turn) names
the refusal on its own record and the tree
stands as it stood.
"""

from __future__ import annotations

from pathlib import Path

from gameright.core import sliceexpand
from gameright.core.found import read_routes
from gameright.core.sliceplan.rel import address_problems
from gameright.core.sliceplan.seed import ensure
from gameright.core.statusdoors import read_map_checkout

__all__ = [
    "CONTEXT_NAME", "GATHER_ROLE", "PLAN_NAME",
    "SessionRefusal", "address_refusal",
    "prepare_session_documents", "session_files",
    "split_address", "standing_address",
]

#: The session card's name at a taken tree's root.
PLAN_NAME = "session-plan.md"

#: The context packet's name beside it.
CONTEXT_NAME = "session-context.md"

#: The role the session preparation follows: the
#: Gather phase's own name in the corpus's
#: declared role table.
GATHER_ROLE = "gather"


class SessionRefusal(RuntimeError):
    """A session preparation refused, in plain
    words: an address the tree's carried map does
    not resolve, or a packet the standing card's
    index cannot build true."""


def split_address(statement: str) -> tuple[str, str]:
    """The (door, job) an address statement
    carries: the statement stands in door form
    (``signal``) or in ``door.job`` form
    (``signal.queue``) — the two forms the
    dispatch's configuration states its door in."""
    statement = (statement or "").strip()
    door, dot, job = statement.partition(".")
    return door.strip(), job.strip() if dot else ""


def address_refusal(tree, statement: str) -> str | None:
    """Judge an address statement against the
    tree's carried map, writing nothing: the
    refusal's words where the address does not
    resolve, None where it stands. The take runs
    this before the binding stands, in the cut's
    form — the defect is the statement's against
    the corpus, the same at every candidate tree."""
    door, job = split_address(statement)
    if not door:
        return (
            "the stated address names no door: state "
            "the course's door (--door door, or "
            "--door door.job) so the seed can resolve "
            "it against the tree's carried map")
    root = Path(tree)
    door_map, _provenance, _note = read_map_checkout(root)
    data, _problem = read_routes(
        root / "design" / "routes.yaml")
    routes = data if isinstance(data, dict) else {}
    problems = address_problems(
        root, door_map, routes, door, job)
    if problems:
        return (
            "the session documents' address does not "
            "resolve against the tree's carried map: "
            + "; ".join(problems))
    return None


def standing_address(tree) -> tuple[str, str] | None:
    """The (door, job) the standing card's identity
    carries — its job in bare form, the identity's
    ``door.job`` spelling aside — or None where no
    card stands in the tree."""
    idx = sliceexpand.load(Path(tree))
    if idx is None:
        return None
    door = idx.get("door")
    job = idx.get("job")
    if job in ("", "(none)"):
        job = ""
    elif "." in job:
        job = job.split(".", 1)[-1]
    if door in ("", "(none)"):
        door = ""
    return door, job


def prepare_session_documents(tree, door: str, job: str,
                              area: str = "") -> list[str]:
    """Stand the session documents in the tree:
    the card seeded where none stands (the seed
    judges the address against the tree's carried
    map before it writes, and reads the written
    card back against the map), the packet built
    from the standing card's index. Returns the
    documents standing. A refusal is plain words
    and leaves the tree as it stood: a card this
    act wrote is removed again when its packet
    fails, and a packet that cannot build true
    does not stand."""
    root = Path(tree)
    card_stood = (root / PLAN_NAME).is_file()
    found, _action = ensure(root, door, job, area=area)
    if found.status != "PASS":
        raise SessionRefusal(
            "the session card's seed refused: "
            + "; ".join(found.lines))
    packet = sliceexpand.build_expand(
        root, False, CONTEXT_NAME, [],
        sliceexpand.BUDGET)
    if packet.status != "PASS":
        (root / CONTEXT_NAME).unlink(missing_ok=True)
        if not card_stood:
            (root / PLAN_NAME).unlink(missing_ok=True)
        raise SessionRefusal(
            "the session packet does not build from "
            "the standing card's index: "
            + "; ".join(packet.lines))
    return [PLAN_NAME, CONTEXT_NAME]


def session_files(tree) -> list[str]:
    """The session documents standing in a tree,
    of the two the preparation stands — the empty
    list where neither stands."""
    root = Path(tree)
    return [name for name in (PLAN_NAME, CONTEXT_NAME)
            if (root / name).is_file()]

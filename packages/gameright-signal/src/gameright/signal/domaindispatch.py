"""The dispatch's tree act (GR #2246): on a
``started`` emission naming a course, the seat's tree
stands ready in the act — taken from the worktree
pool where a prepared tree stands, and bound to the
course in the same act.

The design (GR #1731, #1958): per repo the pool
stands prepared worktrees — clean at ``origin/main``,
verified — filled by the pool's cycle
(``gameright.signal.domainpool``) and drawn by the
assignment (``domainassign``). The pool stood live
and was taken zero times in the eight hours after
(GR #2137's charged reads) for one named reason: no
act existed by which a prepared tree became a
course's tree — the house's work binds to
course-named trees on course branches (briefs, start
records, landing acts, cleanup all key on the course
name), and taking a pool tree cost a rename-and-
rebranch dance no act carried, so seats ran the raw
``git worktree add`` the pool existed to pre-empt.
Step 4 of the stoppage course first misread that
absence as the design and retired the pool, born-ing
trees at dispatch instead; the Author's correction
(2026-12-27) reversed the retirement the same day:
the queue was to be implemented, not retired. The
binding act is this module.

The take: the repo's oldest standing ``prepped`` row
whose tree verifies (the pool's first discipline —
the reset act, ``WorktreeOps.sync``; a tree whose
reset cannot be verified is quarantined in the act
and the next row is tried) is bound to the course in
its slot (GR #2361's slot form: the pool's standing
dirs are the surface's seat slots, each holding its
tree, its install, and its scratch): the course's
branch (``seat/<course>``) stands created at the
tree's head and checked out in the slot's tree, the
result verified (on its branch, clean), and the
binding written through the write side
(``domainwrite.worktree_bound``): in one transaction
the row is re-keyed to the course — its name the
course, its path the slot tree's path — stands
``taken`` with the take stamped, and links the
holding worker's open Job where one stands. The
take's return names the slot dir, so the seat's
install and scratch live in the slot from the act.
At a first dispatch the Job does not yet — the
emission's own ingestion opens it — and the row
records the take without the link.

Where no prepared tree stands, the dispatch-born
creation is the fallback, named as the fallback:
the course's branch and tree created from
``origin/main`` in one git act at the course's own
path (``worktrees/<repo>/<course>``), the take
written through the bridge (a prepared movement,
then an assigned one) so the queue row stands
``taken`` under the course's name, and the pool's
cycle refills the stock behind it. The fallback is
not the design; a pool standing empty at a dispatch
is the fill's lag, priced on the queue's own
record. A fallback tree stands in no slot — its
seat's storage has no slot to live in — and that
absence is the fallback's stated limit; the pool's
release adopts the tree into a free slot when it
returns.

Refusals are plain and final for the act: a failed
fetch (no take against refs the act could not
refresh), the course's branch already standing, a
tree already standing at the course's own path in
git's registry off its own act, an unverifiable
result (the tree reset to the pool in the act where
the act can, the refusal naming what stands). A
course whose row stands taken as its own by its
job link (GR #3191, on GR #3182's verdict), its
tree on its own branch standing clean, is the
dispatch's own earlier act read back: the leg
names it as standing and returns it; a taken row
the course's job link does not name is not its
read-back, whatever name it stands under, and a
taken row whose tree does not so stand refuses,
the row standing on the queue's record for the
desk to read.

The protocol cutting at the take (GR #2361,
slice 3): where the dispatch declares the course's
role — the role its first phase runs under, stated
in the course's configuration on the emission —
the binding writes the role on the row, and the
act stands the first phase's cut in the bound tree
(``worktreepool.cuts``: exactly the files the
tree's corpus declares for the role, assembled in
the tree's ``protocol-cut/`` dir, the corpus itself
untouched). The set is verified whole before the
binding stands — against the synced stock tree on
the pool take, against the created tree on the
fallback — and a role the corpus does not declare,
or a set naming a file the tree does not carry,
refuses the dispatch in plain words: no half-cut
course stands. A dispatch declaring no role takes
its tree uncut, exactly as before this slice.

The session documents at the take (GR #2361,
slice 4): where the declared role is the Gather
role (``worktreepool.sessiondocs``' ``gather`` —
the role whose set carries the session machinery's
own charter), the act also stands the phase's
session documents in the bound tree —
``session-plan.md`` seeded by the slice machinery's
mechanical seed, ``session-context.md`` its packet
built from the card's index — addressed by the
dispatch's stated door (the emission's ``--door``,
in door or ``door.job`` form). Where an address is
stated, it is judged against the tree's carried
map before the binding stands, in the cut's form,
and the documents themselves stand before the
binding too (in the stock tree on the pool take,
in the created tree on the fallback), so a stated
address the map does not resolve refuses the
dispatch whole: no half-prepared course stands.
Where no address is stated, the take stands with
no session preparation — the preparation follows
the address declaration as the cut follows the
role declaration. A dispatch under any other role,
or none, takes no session preparation.

The merge-beneath flag at the take (GR #2361,
slice 5): where the dispatch declares the flag —
the emission's ``--merge-beneath`` — the binding
writes it on the row on both take paths, and the
take's return names it, as the read-back carries
the row's own standing. While the flag stands,
the queue's cycle pulls origin/main beneath the
job (``domainpool``'s pull turn) and informs the
worker where a conflict has appeared. A dispatch
declaring no flag takes its row unflagged, exactly
as before this slice.

The routing at the take (GR #2361, slice 6, the
routing variable): where the dispatch declares a
routing — the emission's ``--routing``, the
phase-to-worker grouping the course runs under —
the binding writes it on the row on both take
paths, and the take's role is the routing's first
worker's role: the routing is derived whole from
the tree's own declared table
(``worktreepool.routings``) and every worker's
role's cut set verified whole against the tree
before the binding stands, as the role's set is,
so a routing the corpus does not declare, a
worker carrying no steps, a worker under an
undeclared role, or a set naming a file the tree
does not carry refuses the dispatch in plain
words. A role stated beside a routing that names
a different first worker refuses the same way —
the declaration judged whole, never silently
overridden. The take's return names the routing,
as the read-back carries the row's own standing.
A dispatch declaring no routing takes its course
exactly as before this slice.
"""

from __future__ import annotations

import os
from pathlib import Path

from .domainwrite import DomainWriter, resolve_repository
from .worktreepool import (
    PoolChange, PoolConfig, PoolRefusal, WorktreeOps,
    load_config,
)
from .worktreepool.cuts import (
    CUT_DIRNAME, CutRefusal, apply_cut, cut_set,
)
from .worktreepool.routings import (
    RoutingRefusal, routing_workers,
)
from .worktreepool.sessiondocs import (
    CONTEXT_NAME, GATHER_ROLE, PLAN_NAME, SessionRefusal,
    address_refusal, prepare_session_documents,
    session_files, split_address,
)

__all__ = ["DispatchRefusal", "create_course_tree", "dispatch_dsn"]


class DispatchRefusal(RuntimeError):
    """A dispatch tree act refused, in plain words."""


def dispatch_dsn(deployment: str = "") -> str:
    """The dispatch leg's DSN resolution, in the
    relay resolution's standing order: a deployment
    declaring the domain layer first, then the domain
    DSN's environment variable, then the discovery —
    the deployment's env file sought in its standing
    places (GR #3162, in GR #3038's form). The
    discovery fills an absence; it never overrides a
    presence. The value is never printed."""
    from .setup import DSN_ENV, discovered_dsn, load_deployment

    dsn = ""
    if deployment:
        config = load_deployment(deployment)
        if config.get("domain_init"):
            dsn = str(config.get("domain", ""))
    if not dsn:
        dsn = os.environ.get(DSN_ENV, "")
    if not dsn:
        dsn = discovered_dsn(os.environ, deployment or None)
    return dsn


def _resolve_repo(config: PoolConfig, repo: str) -> str:
    """The configured repo key a stated repo resolves
    to: the pool config's one resolution (GR #3167),
    read here in the dispatch's refusal form — the
    rule stands in one place, on the config that
    owns the pools, and no second copy stands here."""
    try:
        return config.resolve(repo)
    except PoolRefusal as refusal:
        raise DispatchRefusal(str(refusal)) from refusal


def _record_repo(db, repo: str) -> str:
    """The name the record knows the dispatch's repo
    by (GR #3180): the standing row's full name,
    through the record's own resolution — the
    dispatch's draw and its movements read and write
    the one partition the record stands, whatever
    form the dispatch stated the repo in. A stated
    full name with no standing row stands as stated
    (the take's binding creates the row under it);
    a bare name with no standing row refuses — the
    dispatch names a standing repository, or the
    full name it stocks."""
    resolved = resolve_repository(db, repo)
    if resolved is not None:
        return f"{resolved[1]}/{resolved[2]}"
    if "/" in str(repo):
        return str(repo)
    raise DispatchRefusal(
        f"no repository row stands under the bare "
        f"name {repo!r}: state the repo's full "
        f"owner/name, or stand its row first")


def create_course_tree(db, *, repo: str, course: str,
                       worker: str, at: float,
                       workspace: str = "",
                       config: PoolConfig | None = None,
                       role: str = "",
                       address: str = "",
                       merge_beneath: bool = False,
                       routing: str = "",
                       ) -> dict:
    """The dispatch act: the course's tree stands
    ready — taken from the pool and bound where a
    prepared tree stands, born at the dispatch as the
    fallback where none does — and the queue row
    records the take. Returns what stands: the branch,
    the path, whether the act created the tree or read
    its own earlier act back, whether the tree
    came from the pool, and the role the take declared
    (GR #2361, slice 3 — the empty string where none
    stands, the read-back carrying the row's own).
    Where the declared role is the Gather role and
    an address is stated, the session documents
    stand in the tree addressed by
    ``address`` — the dispatch's stated door, in door
    or ``door.job`` form (slice 4) — and the return
    names their standing as ``session``. Where the
    dispatch declares the merge-beneath flag
    (slice 5), the binding writes it on the row and
    the return names it as ``merge_beneath``, as the
    read-back carries the row's own standing. Where
    the dispatch declares a routing (slice 6), the
    binding writes it on the row, the take's role is
    the routing's first worker's role, and the
    return names it as ``routing``, as the read-back
    carries the row's own standing."""
    if config is None:
        root = workspace or str(Path.home() / "workspace")
        try:
            config = load_config(None, root)
        except PoolRefusal as refusal:
            raise DispatchRefusal(str(refusal)) from refusal
    key = _resolve_repo(config, repo)
    record = _record_repo(db, repo)
    pool = config.repo(key)
    ops = WorktreeOps(pool)
    branch = f"seat/{course}"
    path = str(Path(pool.pool_root) / course)
    writer = DomainWriter(db)

    def movement(action: str, base: str = "",
                 move_role: str = "",
                 move_merge: bool = False,
                 move_routing: str = "") -> None:
        writer.worktree_movement(PoolChange(
            action=action, repo=record, path=path,
            worker=worker, base=base, role=move_role,
            merge_beneath=move_merge, routing=move_routing,
            at=at))

    taken = _taken_row(db, course)
    if taken is not None:
        held = taken["path"]
        clean_names = [CUT_DIRNAME]
        if taken["role"] == GATHER_ROLE:
            clean_names += [PLAN_NAME, CONTEXT_NAME]
        if Path(held).exists() \
                and ops.current_branch(held) == branch \
                and (ops.clean(held)
                     or ops.clean_except(held, *clean_names)):
            return {"repo": key, "course": course,
                    "branch": branch, "path": held,
                    "created": False, "took": False,
                    "slot": _slot_of(pool, held),
                    "role": taken["role"],
                    "merge_beneath": taken["merge_beneath"],
                    "routing": taken["routing"],
                    "session": taken["role"] == GATHER_ROLE
                    and session_files(held) == [
                        PLAN_NAME, CONTEXT_NAME]}
        raise DispatchRefusal(
            f"the course {course} already stands taken "
            f"at {held}, and the tree there does not "
            f"stand on {branch} standing clean: the take "
            f"stands on the queue's record for the desk "
            f"to read, and no second dispatch stands "
            f"for the course")
    if not ops.fetch():
        raise DispatchRefusal(
            f"the fetch of {key}'s origin failed: no "
            f"tree is born against refs the act could "
            f"not refresh")
    base = ops.main_head()
    if path in ops.list_trees() or Path(path).exists():
        # A tree standing at the course's own path is
        # off this act — unless the course's own taken
        # row names that path (GR #3191): then the
        # standing tree is the take's own record
        # standing there, its read-back above did not
        # claim it, and the dispatch proceeds against
        # the pool — the branch check below judges the
        # course's branch as it stands, and the take
        # itself retires by its own course's acts,
        # never by this act's adoption.
        named = db.execute(
            "SELECT 1 FROM worktree_queue WHERE name = %s"
            " AND state = 'taken' AND path = %s LIMIT 1",
            (course, path)).fetchone()
        if named is None:
            raise DispatchRefusal(
                f"a tree already stands at the course's own "
                f"path {path} off this act: the standing "
                f"tree is the desk's to read before the "
                f"course is dispatched again")
    if ops.branch_stands(branch):
        raise DispatchRefusal(
            f"the branch {branch} already stands in "
            f"{key}: name the course's own branch, or "
            f"land and delete the standing one first")
    bound = _take_prepped(
        db, writer, ops, key, record, course, branch,
        worker, at, role, address, merge_beneath, routing)
    if bound is not None:
        return bound
    if not ops.add_tree_on_branch(path, branch, "origin/main"):
        raise DispatchRefusal(
            f"git would not add the course's tree at "
            f"{path} on {branch}: the dispatch stands "
            f"without its tree")
    if ops.current_branch(path) != branch or not ops.clean(path):
        ops.remove_tree(path)
        ops.delete_branch(branch)
        raise DispatchRefusal(
            f"the tree at {path} could not be verified "
            f"on {branch} standing clean: it stands "
            f"removed, and no dispatch stands for it")
    if routing:
        try:
            role = _routing_first_role(path, routing, role)
        except DispatchRefusal:
            ops.remove_tree(path)
            ops.delete_branch(branch)
            raise
    if role:
        try:
            cut_set(path, role)
        except CutRefusal as refusal:
            ops.remove_tree(path)
            ops.delete_branch(branch)
            raise DispatchRefusal(
                f"the dispatch declares the role "
                f"{role!r}, and {refusal}: the tree "
                f"stands removed, and no dispatch "
                f"stands for the course") from refusal
    session = False
    if role == GATHER_ROLE and address:
        refusal_text = address_refusal(path, address)
        if refusal_text is not None:
            ops.remove_tree(path)
            ops.delete_branch(branch)
            raise DispatchRefusal(
                f"the dispatch declares the role "
                f"{role!r}, and {refusal_text}: the "
                f"tree stands removed, and no dispatch "
                f"stands for the course")
        door, job = split_address(address)
        try:
            prepare_session_documents(
                path, door, job, area=course)
        except SessionRefusal as refusal:
            ops.remove_tree(path)
            ops.delete_branch(branch)
            raise DispatchRefusal(
                f"the dispatch declares the role "
                f"{role!r}, and the session preparation "
                f"refused: {refusal}: the tree stands "
                f"removed, and no dispatch stands for "
                f"the course") from refusal
        session = True
    movement("prepared", base=base)
    movement("assigned", move_role=role,
             move_merge=merge_beneath, move_routing=routing)
    if role:
        apply_cut(path, role, 0)
    return {"repo": key, "course": course,
            "branch": branch, "path": path,
            "created": True, "took": False, "slot": "",
            "role": role, "session": session,
            "merge_beneath": merge_beneath,
            "routing": routing}


def _slot_of(pool, path: str) -> str:
    """The slot dir a tree path stands in, or "" where
    the tree stands in no slot (a fallback tree, or
    stock not yet adopted)."""
    n = pool.slot_number(path)
    return pool.slot_dir(n) if n is not None else ""


def _routing_first_role(tree: str, routing: str,
                        stated_role: str) -> str:
    """The role a routed take stands its first phase
    under (GR #2361, slice 6): the routing's first
    worker's role, derived whole from the tree's
    declared table — the routing declared, every
    worker carrying its steps under a declared role —
    and judged against the dispatch's stated role
    where one stands: a stated role naming a
    different first worker refuses, the declaration
    judged whole, never silently overridden. The
    derivation judges; the caller verifies each
    worker's cut set against its own tree in its own
    form."""
    try:
        workers = routing_workers(tree, routing)
    except RoutingRefusal as refusal:
        raise DispatchRefusal(
            f"the dispatch declares the routing "
            f"{routing!r}, and {refusal}") from refusal
    first = workers[0][0]
    if stated_role and stated_role != first:
        raise DispatchRefusal(
            f"the dispatch declares the routing "
            f"{routing!r}, whose first worker runs "
            f"under the role {first!r}, and states the "
            f"role {stated_role!r} beside it: the "
            f"declaration is judged whole, and the "
            f"two statements name different first "
            f"phases")
    return first


def _take_prepped(db, writer: DomainWriter,
                  ops: WorktreeOps, key: str, record: str,
                  course: str,
                  branch: str, worker: str,
                  at: float, role: str = "",
                  address: str = "",
                  merge_beneath: bool = False,
                  routing: str = "") -> dict | None:
    """The take: the repo's oldest prepared tree that
    verifies is bound to the course in its slot — the
    course's branch checked out in the tree where it
    stands, its row bound to the course at the tree's
    own path in the binding's transaction, the slot
    named in the return. Returns the standing account,
    or None where no prepared tree stands to take
    (the caller's fallback). A candidate whose reset
    cannot be verified is quarantined in the act and
    the next is tried; an act that fails after the
    branch stands resets the tree to the pool before
    it refuses. Where the dispatch declares a role
    (GR #2361, slice 3), its cut's set is verified
    whole against the synced stock tree before the
    branch stands — the defect is the declaration's
    against the corpus, the same at every candidate,
    so the dispatch refuses on it in plain words
    rather than trying the next tree — and the cut
    stands in the bound tree in the act. Where the
    declared role is the Gather role (slice 4), the
    session documents stand in the stock tree before
    the branch stands, on the same ground: the
    address judged against the synced stock tree's
    carried map, the preparation itself stood there,
    so a refusal leaves the tree in the pool with
    nothing of the course in it — the binding then
    carries the documents as it carries the tree."""
    rows = _prepped_rows(db, record)
    for row in rows:
        stock = row["path"]
        if not Path(stock).exists():
            continue  # a row whose tree is gone is the
            # cycle's ground, not this act's take
        if not ops.sync(stock):
            ops.remove_tree(stock)
            writer.worktree_movement(PoolChange(
                action="quarantined", repo=record, path=stock,
                at=at))
            continue
        if routing:
            # The routing's declaration is the corpus's,
            # the same at every candidate (slice 6, in
            # slice 3's form): derived whole against the
            # synced stock tree — the routing declared,
            # its first worker the take's role, and
            # every worker's role's set verified whole —
            # and a defect refuses the dispatch in plain
            # words rather than trying the next tree.
            role = _routing_first_role(stock, routing, role)
            try:
                for worker_role, _steps in routing_workers(
                        stock, routing):
                    cut_set(stock, worker_role)
            except CutRefusal as refusal:
                raise DispatchRefusal(
                    f"the dispatch declares the routing "
                    f"{routing!r}, and {refusal}: the tree "
                    f"stands in the pool, and no dispatch "
                    f"stands for the course") from refusal
        if role:
            try:
                cut_set(stock, role)
            except CutRefusal as refusal:
                raise DispatchRefusal(
                    f"the dispatch declares the role "
                    f"{role!r}, and {refusal}: the tree "
                    f"stands in the pool, and no dispatch "
                    f"stands for the course") from refusal
        session = False
        if role == GATHER_ROLE and address:
            refusal_text = address_refusal(stock, address)
            if refusal_text is not None:
                raise DispatchRefusal(
                    f"the dispatch declares the role "
                    f"{role!r}, and {refusal_text}: the "
                    f"tree stands in the pool, and no "
                    f"dispatch stands for the course")
            door, job = split_address(address)
            try:
                prepare_session_documents(
                    stock, door, job, area=course)
            except SessionRefusal as refusal:
                ops.sync(stock)
                raise DispatchRefusal(
                    f"the dispatch declares the role "
                    f"{role!r}, and the session "
                    f"preparation refused: {refusal}: "
                    f"the tree stands reset in the pool, "
                    f"and no dispatch stands for the "
                    f"course") from refusal
            session = True
        ok, err = ops.checkout_branch(stock, branch)
        if not ok:
            if session:
                ops.sync(stock)
            raise DispatchRefusal(
                f"the course's branch could not stand "
                f"in the prepared tree at {stock}: "
                f"{err} — the tree stands in the pool, "
                f"and no dispatch stands for the course")
        if ops.current_branch(stock) != branch \
                or not (ops.clean(stock)
                        or (session
                            and ops.clean_except(
                                stock, PLAN_NAME,
                                CONTEXT_NAME))):
            ops.sync(stock)
            ops.delete_branch(branch)
            raise DispatchRefusal(
                f"the taken tree at {stock} could not "
                f"be verified on {branch} standing "
                f"clean: it stands reset in the pool, "
                f"and no dispatch stands for it")
        writes = writer.worktree_bound(
            row["id"], name=course, path=stock,
            worker=worker, role=role,
            merge_beneath=merge_beneath, routing=routing,
            at=at)
        if not writes:
            ops.sync(stock)
            ops.delete_branch(branch)
            raise DispatchRefusal(
                f"the pool row for {stock} no longer "
                f"stands prepped — another take drew "
                f"it in the act: the tree stands reset "
                f"in the pool, and this dispatch takes "
                f"nothing")
        if role:
            apply_cut(stock, role, 0)
        return {"repo": key, "course": course,
                "branch": branch, "path": stock,
                "created": True, "took": True,
                "slot": _slot_of(ops.pool, stock),
                "role": role,
                "merge_beneath": merge_beneath,
                "routing": routing,
                "session": session}
    return None


def _prepped_rows(db, repo: str) -> list[dict]:
    """The repo's standing prepped rows, oldest first.
    The repo is resolved through the record's own
    resolution (GR #3180): the take reads the one
    partition the record stands, under either of the
    repo's forms. The loose name match this replaces
    read rows by the stated name and owner — the
    fill's rows under the full name, and the
    malformed partition's under neither spelling,
    the split GR #3180's fold retired."""
    resolved = resolve_repository(db, repo)
    if resolved is None:
        return []
    rows = db.execute(
        "SELECT q.id, q.path, q.prepped_at"
        " FROM worktree_queue q"
        " WHERE q.repository_id = %s"
        " AND q.state = 'prepped'"
        " ORDER BY q.prepped_at, q.id",
        (resolved[0],),
    ).fetchall()
    return [{"id": int(r[0]), "path": str(r[1]),
             "prepped_at": r[2]} for r in rows]


def _taken_row(db, course: str) -> dict | None:
    """The taken row standing as the course's own
    take, or None: the read-back keys on the course's
    job link (GR #3191, on GR #3182's verdict) — the
    row is the course's where its Job's own record
    names it as its tree, or where no link stands yet
    and the take stands at its first phase (a first
    dispatch's take, whose Job the emission's own
    ingestion opens after the binding). A taken row
    whose job link names a Job that does not name it
    back is not the course's read-back: it stands for
    its own course's acts, and no dispatch adopts it
    by the name's ambient standing match. The
    read-back carries the role the take declared
    (GR #2361, slice 3) as it stands — and the
    merge-beneath flag (slice 5), carried the same
    way — and the routing the take declared
    (slice 6), carried the same way."""
    rows = db.execute(
        "SELECT q.path, q.role, q.merge_beneath, q.routing"
        " FROM worktree_queue q"
        " WHERE q.name = %s AND q.state = 'taken'"
        " AND ((q.job_id IS NULL AND q.job_phase = 0)"
        " OR EXISTS (SELECT 1 FROM work_records wr"
        " WHERE wr.id = q.job_id"
        " AND wr.worktree_queue_id = q.id))"
        " ORDER BY q.taken_at DESC LIMIT 1",
        (course,),
    ).fetchall()
    return {"path": str(rows[0][0]),
            "role": str(rows[0][1] or ""),
            "merge_beneath": bool(rows[0][2]),
            "routing": str(rows[0][3] or "")} if rows else None

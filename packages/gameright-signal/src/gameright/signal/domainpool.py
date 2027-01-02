"""The worktree pool's fill, on the domain layer
(GR #1958): GR #1731's prepare, release, and cycle
acts, re-homed from the journal form onto the domain
tables — the adoption GR #1506's record named.

The seam the cutover left: the draw stands domain-form
(``domainassign.assign_next`` takes the next ``prepped``
row of ``worktree_queue``) and the write side's bridge
stands (``domainwrite.worktree_movement``) — but the
fill existed only in the journal form, so nothing could
prep a row for the draw. This module is the fill:
git substrate's verified acts (``worktreepool``'s
``WorktreeOps``), each movement written through the
bridge. A tree whose reset cannot be verified is
quarantined — removed, its row spent.
The cycle reaps takes whose course stands finished
on its own record (GR #3191, on GR #3182's verdict:
its worker's finish, no worker in its tree, its
phases complete — a worker's finish at a phase
boundary is the ordinary mid-course event, not the
course's completion); a take whose Job stands open
under a finished worker is
the reconciler's stranded class, its tree adopted by
the next prepare. The assignment is the draw's act,
not this module's; no lease stands on a tree. The
journal actor this replaces (``worktreepool.Pool``)
retired in the #1958 crossing.

The fill's standing, restated at GR #2246's
correction (2026-12-27): the pool stood live on
GR #2137's registration and was taken zero times in
eight hours — not for want of stock but for want of
the binding act, a prepared tree becoming a course's
tree. Step 4 of the stoppage course misread that
absence as the design and retired the fill in this
module; the Author's correction reversed the
retirement the same day. What stands: the fill
preps the pool, the dispatch takes a prepped tree
and binds it to its course in the act
(``gameright.signal.domaindispatch``), the draw
takes what stands, and the cycle refills behind
every take.

The slot form (GR #2361, slice 1 of the worktree
queue's full form): the pool's standing dirs are the
surface's seat slots — one standing dir per seat in
the repo's configured arrangement (``RepoPool``'s
``seats``, falling back to the standing size figure),
each holding its tree, its install (``venv``), and
its scratch (``scratch``). The fill stands the
slots, cleans a free slot's scratch in place
between occupants, and never removes a slot dir;
the release returns a slot whole — tree reset in
the slot, scratch emptied, the install left standing
for the next occupant. Stock standing outside a
slot — the pre-slot form's ``pool-<n>`` trees, and
trees an earlier release left at their course
paths — is adopted into a free slot by the fill's
own move act where one stands, the adoption's
record a struck row at the old path and a prepared
row at the slot's; where no slot stands free it is
synced where it stands and a later release adopts
it. One form stands: no per-course storage dir is
created by any act of this module, and a seat's
storage lives in its slot from this landing.

The phase choreography (GR #2361, slice 2): a taken
row is a job's item, and its course stands on the
row as three flags — ``ready``, ``in_use``,
``job_phase`` — moved by the write side's phase
acts (``domainwrite``'s worktree phases), each
firing the item's NOTIFY at its commit. The cycle
carries the queue's half of the choreography: its
prep turn. A taken row standing at a phase boundary
(``ready`` 0, ``in_use`` 0, its course not standing
finished) is prepped
for the phase ``job_phase`` names — the turn
verifies the tree stands on its branch and stands
``ready`` again through the write side. The turn
never touches a taken tree's contents: the job's
branch carries its work across its phases, and
what the prep puts in the tree (the next phase's
protocols, its materials) is the cutting and
session slices' content, landing in this turn's
form. A tree that does not stand is left as it
stands — the reconciler's stranded class owns the
vanished holder, not the prep.

The protocol cutting (GR #2361, slice 3): the prep
puts the next phase's protocols in the tree, in
this turn. A taken row carries its declared role
(``role`` — written by the dispatch take from the
course's declared configuration, and restated by
the terminating worker's exit where the next phase
runs under another), and where a role stands the
prep turn performs the cut before ``ready`` stands:
the set the tree's own corpus declares for the role
(``design/routes.yaml``'s ``worktree_roles``,
derived and applied by ``worktreepool.cuts``) is
verified whole against the tree and assembled in
the tree's ``protocol-cut/`` dir — exactly the
role's files at their repo-relative paths, the
corpus itself untouched, the previous phase's set
gone. A role the corpus does not declare, or a set
naming a file the tree does not carry, refuses the
row's prep: ``ready`` stands 0, no partial cut
stands, and the cycle's result names the refusal
(``cut_refused``) beside its prep turns. A row with
no role declared takes the turn exactly as slice 2
landed it — the cut follows a declaration; no
declaration, no cut.

The session documents (GR #2361, slice 4): the
prep also puts the Gather phase's session
documents in the tree, in this turn. Where the
row's role stands as the Gather role
(``worktreepool.sessiondocs``' ``gather``), the
turn — after the cut, before ``ready`` stands —
stands ``session-plan.md`` and
``session-context.md`` in the tree's root: the
packet built from the standing card's index in
every case, the card seeded where none stands,
addressed by the row's Job's door. The documents
are the slice machinery's own files, prepared by
its own acts (the mechanical seed, the expand);
a standing card is never re-seeded over. A
preparation the machinery refuses leaves the row
unready beside the cut's refusals: ``ready``
stands 0, and the cycle's result names the
refusal (``session_refused``) beside
``cut_refused``. Other phases' turns leave the
documents as they stand — the phases behind
Gather read them, and the release's reset
removes them whole when the tree returns.

The merge-beneath flag (GR #2361, slice 5): a
taken row may carry the flag (``merge_beneath`` —
declared by the dispatch at the take, written by
the binding acts), and where it stands the cycle
carries the pull turn, between the fill and the
prep turn, on the fill's fresh refs. Per flagged
taken row whose course stands unfinished, the turn pulls
origin/main into the tree's branch where main has
moved beneath the job: a clean pull stands as a
merge in the tree, the pulled head recorded on
the row (``beneath_head``) through the write
side's act, its NOTIFY informing the worker in
the act; a conflicting pull is aborted whole —
the tree stands as it stood — with the conflicted
paths recorded on the row (``beneath_conflict``)
until a pull or the worker's own resolving merge
clears them; a pull git refuses for another cause
defers, untouched, its refusal named on the
cycle's line. Where main already stands merged,
no pull runs, but the row's record is brought to
the standing where it disagrees. The turn is the
one cycle act that touches a taken tree's
contents, and only under the flag: an unflagged
row is never pulled.

The record's resolution (GR #3180): every act of
this module names its repo in whatever form it
holds it and resolves it through the record's own
resolution (``domainwrite.resolve_repository``) —
the acts read and write the one partition the
record stands, and the movements they write carry
the standing row's full name. The pool config's
spelling governs the pool (clone, pool root) and
nothing else: the split this cures had each
config's spelling minting its own side of the
repositories record — stock under the full name
on one side, the cycle's reads under the short
key on the other, a take stranded where the
prep's partition never saw it.
"""



from __future__ import annotations

from pathlib import Path

from .domainwrite import DomainWriter, resolve_repository
from .worktreepool import (
    PoolChange, PoolConfig, PoolRefusal, WorktreeOps,
)
from .worktreepool.cuts import CutRefusal, apply_cut
from .worktreepool.routings import (
    RoutingRefusal, role_at_phase, routing_workers,
)
from .worktreepool.sessiondocs import (
    GATHER_ROLE, SessionRefusal, prepare_session_documents,
    standing_address,
)

__all__ = ["DomainPool", "read_queue", "read_routing_measures"]


def _phases_complete(path: str, routing: str,
                     job_phase: int) -> bool:
    """Whether a taken row's course stands at its
    phases' end (GR #3191): under a declared routing,
    the standing phase stands past the routing's last
    step — the step total derived from the tree's own
    corpus, as the prep turn derives it. A derivation
    that does not stand (the corpus refuses the
    routing, the tree does not stand to be read)
    completes nothing: a course is never judged
    finished on a derivation that failed. A row under
    no routing carries no phases to complete — its
    course's record is its worker's finish and its
    tree's standing alone."""
    if not routing:
        return True
    try:
        workers = routing_workers(path, routing)
    except (RoutingRefusal, OSError):
        return False
    total = sum(len(steps) for _role, steps in workers)
    return job_phase >= total


def _course_finished(r) -> bool:
    """The finished-read over one queue row, judged
    on the course's own record (GR #3191, on
    GR #3182's verdict): its worker's finish stands
    — the linked Job's finish, or, where no link
    stands, the recorded worker's own standing
    (GR #2790) — AND no worker stands in its tree,
    AND its phases stand complete. A worker's finish
    at a phase boundary is the ordinary mid-course
    event, not the course's completion: a mid-flight
    course with a finished worker is neither
    finished nor reap ground."""
    worker_finish = r[8] is not None or (
        r[4] is None and str(r[19] or "") == "finished")
    if not worker_finish or int(r[10]) != 0:
        return False
    return _phases_complete(
        str(r[2]), str(r[17] or ""), int(r[11]))


def read_queue(db, repo: str) -> list[dict]:
    """The repo's standing worktree_queue rows (state
    ``prepped`` or ``taken``; ``spent`` rows are history),
    with the holding worker's name where it stands —
    the name the binding recorded on the row and that
    worker's own finish where the Job
    link never stood (GR #2790) — and the course's
    finish judged on the course's own record
    (GR #3191: its worker's finish, no worker in its
    tree, its phases complete — never a worker's
    finish alone) — and a taken row's phase flags
    (GR #2361: ``ready``, ``in_use``, ``job_phase`` —
    a prepped row's stand at their defaults, carrying
    no job) and its declared role (slice 3: the role
    its standing phase runs under, the empty string
    where none stands), and its Job's door (slice 4:
    the prep turn's seed address where no card
    stands, the empty string where no Job or door
    stands), and its merge-beneath record (slice 5:
    the flag the dispatch declared, the head last
    pulled beneath, and a standing conflict's
    account, each at its default where none stands),
    and its declared routing (slice 6: the routing
    its course runs under, the empty string where
    none stands). The repo is named in whatever form
    the caller holds it and resolved through the
    record's own resolution (GR #3180): the rows read
    are the one standing repository's, under either
    form — the name-split this replaces keyed the
    read on the stated spelling, so each spelling
    read its own partition of the record — and a
    repo no row stands for reads as an empty queue.
    The rows carry the resolved row's full name as
    their ``repo``."""
    resolved = resolve_repository(db, repo)
    if resolved is None:
        return []
    repo_id, owner, name = resolved
    rows = db.execute(
        "SELECT q.id, q.name, q.path, q.state, q.job_id,"
        " q.prepped_at, q.taken_at, w.name,"
        " wr.finished_at, q.ready, q.in_use, q.job_phase,"
        " q.role, wr.door,"
        " q.merge_beneath, q.beneath_head, q.beneath_conflict,"
        " q.routing, q.worker, hw.standing"
        " FROM worktree_queue q"
        " LEFT JOIN work_records wr ON wr.id = q.job_id"
        " LEFT JOIN workers w ON w.id = wr.worker_id"
        " LEFT JOIN workers hw ON hw.name = q.worker"
        " WHERE q.repository_id = %s"
        " AND q.state IN ('prepped', 'taken')"
        " ORDER BY q.path, q.prepped_at",
        (repo_id,),
    ).fetchall()
    return [
        {
            "id": int(r[0]),
            "repo": f"{owner}/{name}",
            "name": str(r[1]),
            "path": str(r[2]),
            "state": str(r[3]),
            "job_id": int(r[4]) if r[4] is not None else None,
            "prepped_at": r[5],
            "taken_at": r[6],
            # The holder's name: the linked Job's worker
            # where the link stands, the name the binding
            # recorded on the row where it does not
            # (GR #2790).
            "worker": str(r[7] or r[18] or ""),
            # The finish the reap reads, judged on
            # the course's own record (GR #3191):
            # its worker's finish, no worker in its
            # tree, its phases complete.
            "job_finished": _course_finished(r),
            "ready": int(r[9]),
            "in_use": int(r[10]),
            "job_phase": int(r[11]),
            "role": str(r[12] or ""),
            "job_door": str(r[13] or ""),
            "merge_beneath": int(r[14]),
            "beneath_head": str(r[15] or ""),
            "beneath_conflict": str(r[16] or ""),
            "routing": str(r[17] or ""),
        }
        for r in rows
    ]


def read_routing_measures(db, repo: str = "") -> list[dict]:
    """The routing measure's comparison read
    (GR #2361, slice 6; the token kinds and unit
    grain GR #3059): the record read by routing and
    by unit — for each routing, its routing-grain
    row group first (``unit`` None), then one group
    per unit the routing's courses stated measures
    under. Each group states the completed jobs
    counted, the total summed over the rows that
    state one, and the cost per total-stating row;
    each of the four kinds likewise — summed over
    the rows that state it, with the count of rows
    stating it standing beside the sum as the
    calculation's basis. A measure no row in the
    group states reads as None, never zero: the
    record keeps the reported figures, and a kind's
    absence is a surface that did not report it,
    not a zero it reported. Narrowed to one
    repository where one is named, through the
    course rows the measures stand against — the
    repository resolved through the record's own
    resolution (GR #3180), under either of its
    forms, as every consumer of the record now
    reads it; a named repo no row stands for
    narrows the read to nothing."""
    query = (
        "SELECT m.routing, m.unit, COUNT(*),"
        " SUM(m.token_cost), COUNT(m.token_cost),"
        " SUM(m.cached_input_tokens),"
        " COUNT(m.cached_input_tokens),"
        " SUM(m.input_tokens), COUNT(m.input_tokens),"
        " SUM(m.output_tokens), COUNT(m.output_tokens),"
        " SUM(m.reasoning_tokens),"
        " COUNT(m.reasoning_tokens)"
        " FROM routing_measures m"
        " JOIN worktree_queue q ON q.id = m.worktree_queue_id"
    )
    params: list = []
    if repo:
        resolved = resolve_repository(db, repo)
        if resolved is None:
            return []
        query += " WHERE q.repository_id = %s"
        params = [resolved[0]]
    query += (
        " GROUP BY m.routing, m.unit"
        " ORDER BY m.routing, m.unit NULLS FIRST"
    )

    def _sum(value, rows: int):
        return int(value) if rows else None

    out = []
    for r in db.execute(query, params).fetchall():
        total = _sum(r[3], int(r[4]))
        out.append({
            "routing": str(r[0]),
            "unit": str(r[1]) if r[1] is not None else None,
            "jobs": int(r[2]),
            "token_cost": total,
            "token_rows": int(r[4]),
            "cost_per_job": (
                total / int(r[4]) if int(r[4]) else None),
            "cached_input_tokens": _sum(r[5], int(r[6])),
            "cached_input_rows": int(r[6]),
            "input_tokens": _sum(r[7], int(r[8])),
            "input_rows": int(r[8]),
            "output_tokens": _sum(r[9], int(r[10])),
            "output_rows": int(r[10]),
            "reasoning_tokens": _sum(r[11], int(r[12])),
            "reasoning_rows": int(r[12]),
        })
    return out


class DomainPool:
    """The pool's fill over one domain database: its
    acts run the git substrate, verify their result, and
    write what stands through the bridge — the queue
    rows are the record, and the draw reads them."""

    def __init__(self, config: PoolConfig, db):
        self.config = config
        self.db = db
        self.writer = DomainWriter(db)

    def _record_name(self, repo: str) -> str:
        """The name the record knows the repo by
        (GR #3180): the standing row's full name,
        resolved through the record's own resolution
        — the pool's acts read and write the queue
        under the one partition the record stands,
        whatever form the act stated the repo in.
        Where no row stands, a stated full name
        stands as stated (the fill's first stocking
        creates the row under it, at the movement);
        a bare name with no standing row refuses in
        plain words — a short key alone resolves to
        a standing row or refuses, it never creates
        one. The form this replaces (GR #3167) keyed
        the acts on the pool config's resolved key,
        and the key's spelling became the record's
        partition: the deployment runner's config
        keys by full names and stocked one side, the
        default config keys by clone names and the
        cycle read the other. The config's own
        resolution (``PoolConfig.resolve``) still
        governs the pool the acts work — clone and
        pool root, read from the stated form at each
        act's config lookup — and keys no partition
        of the record."""
        resolved = resolve_repository(self.db, repo)
        if resolved is not None:
            return f"{resolved[1]}/{resolved[2]}"
        if "/" in str(repo):
            return str(repo)
        raise PoolRefusal(
            f"no repository row stands under the bare "
            f"name {repo!r}: the pool's acts resolve a "
            f"repo through the record, and a bare name "
            f"names a standing row or nothing — state "
            f"the repo's full owner/name, or stand its "
            f"row first")

    # -- the record's side

    def _movement(self, action: str, repo: str, path: str,
                  *, worker: str = "", base: str = "",
                  at: float) -> None:
        self.writer.worktree_movement(PoolChange(
            action=action, repo=repo, path=path,
            worker=worker, base=base, at=at))

    def state(self, repo: str) -> list[dict]:
        return read_queue(self.db, repo)

    def _standing(self, repo: str) -> dict[str, dict]:
        """Standing rows by path: at most one stands per
        tree — a ``taken`` row outranks a ``prepped`` one
        where history left both."""
        by_path: dict[str, dict] = {}
        for row in self.state(repo):
            held = by_path.get(row["path"])
            if held is None or row["state"] == "taken":
                by_path[row["path"]] = row
        return by_path

    # -- the acts

    def prepare(self, repo: str, now: float) -> list[dict]:
        """Stand the repo's slots at the configured
        arrangement: adopt stock standing outside a slot
        into a free slot where one stands (syncing it
        where it stands where none does), stand each
        slot's storage and tree — creating the missing,
        quarantining any whose sync cannot be verified —
        and clean every free slot's scratch in place.
        Returns the acts taken."""
        repo = self._record_name(repo)
        pool = self.config.repo(repo)
        ops = WorktreeOps(pool)
        acts: list[dict] = []
        if not ops.fetch():
            raise PoolRefusal(
                f"the fetch of {repo}'s origin failed: the "
                f"pool does not prepare trees against refs "
                f"it could not refresh")
        base = ops.main_head()
        root = str(Path(pool.pool_root)) + "/"
        standing = self._standing(repo)
        taken = {p for p, r in standing.items()
                 if r["state"] == "taken"}
        in_git = {p for p in ops.list_trees()
                  if p.startswith(root)}
        slots = {pool.slot_number(p): p for p in in_git
                 if pool.slot_number(p) is not None
                 and p == pool.slot_tree(
                     pool.slot_number(p) or 0)}

        def free_slot() -> int | None:
            for n in range(1, pool.stock + 1):
                if n not in slots \
                        and pool.slot_tree(n) not in taken:
                    return n
            return None

        # The crossing: stock standing outside a slot —
        # the pre-slot form's trees, and trees an
        # earlier release left at their course paths —
        # is adopted into a free slot where one stands.
        # A tree no row names is not the fill's to touch.
        for path in sorted(in_git):
            if pool.slot_number(path) is not None \
                    or path in taken:
                continue
            if path not in standing \
                    and not Path(path).name.startswith("pool-"):
                continue
            n = free_slot()
            if n is not None and ops.sync(path) \
                    and ops.move_tree(path, pool.slot_tree(n)):
                ops.stand_slot_storage(n)
                self._movement("quarantined", repo, path,
                               at=now)
                self._movement("prepared", repo,
                               pool.slot_tree(n), base=base,
                               at=now)
                acts.append({"action": "adopted",
                             "path": pool.slot_tree(n),
                             "from": path, "base": base})
                slots[n] = pool.slot_tree(n)
                continue
            if ops.sync(path):
                self._movement("prepared", repo, path,
                               base=base, at=now)
                acts.append({"action": "prepared",
                             "path": path, "base": base})
            else:
                ops.remove_tree(path)
                self._movement("quarantined", repo, path,
                               at=now)
                acts.append({"action": "quarantined",
                             "path": path})

        # The slots themselves, in the arrangement's
        # order: storage stands, the tree stands
        # verified, a free slot's scratch is cleaned in
        # place. A held slot is not the fill's to reset
        # or clean.
        for n in range(1, pool.stock + 1):
            tree = pool.slot_tree(n)
            if tree in taken:
                continue
            ops.stand_slot_storage(n)
            if slots.get(n) == tree:
                if ops.sync(tree):
                    self._movement("prepared", repo, tree,
                                   base=base, at=now)
                    acts.append({"action": "prepared",
                                 "path": tree, "base": base})
                else:
                    ops.remove_tree(tree)
                    self._movement("quarantined", repo,
                                   tree, at=now)
                    acts.append({"action": "quarantined",
                                 "path": tree})
                    del slots[n]
            if slots.get(n) != tree:
                if not ops.add_tree(tree, "origin/main"):
                    raise PoolRefusal(
                        f"git would not add the slot tree "
                        f"at {tree}: the pool stands short "
                        f"of its configured arrangement")
                if ops.sync(tree):
                    self._movement("prepared", repo, tree,
                                   base=base, at=now)
                    acts.append({"action": "prepared",
                                 "path": tree, "base": base})
                    slots[n] = tree
                else:
                    ops.remove_tree(tree)
                    self._movement("quarantined", repo,
                                   tree, at=now)
                    acts.append({"action": "quarantined",
                                 "path": tree})
                    break
            ops.clean_slot_scratch(n)
        return acts

    def release(self, repo: str, now: float, *,
                worker: str = "", path: str = "") -> dict:
        """Return a taken tree to the pool: the reset act
        — the seat's branch deleted, the tree cleaned and
        back at origin/main, verified — its taken row
        retired and a fresh prepped row standing. A tree
        returning from outside a slot is adopted into
        the lowest free slot in the act, and a slot
        returns whole: its scratch cleaned in place, its
        install left standing for the next occupant. A
        tree whose reset cannot be verified is
        quarantined instead, and the refusal names it."""
        repo = self._record_name(repo)
        pool = self.config.repo(repo)
        ops = WorktreeOps(pool)
        held = [row for row in self._standing(repo).values()
                if row["state"] == "taken"]
        if path:
            held = [row for row in held
                    if row["path"] == path]
        if worker:
            held = [row for row in held
                    if row["worker"] == worker]
        if not held:
            raise PoolRefusal(
                f"no taken tree in {repo}'s pool matches: "
                f"the release names the tree or the worker "
                f"holding it, and the queue holds no such "
                f"take")
        row = held[0]
        path = row["path"]
        holder = row["worker"]
        branch = (ops.current_branch(path)
                  if Path(path).exists() else "")
        if not Path(path).exists() or not ops.sync(path):
            ops.remove_tree(path)
            self._movement("quarantined", repo, path,
                           worker=holder, at=now)
            raise PoolRefusal(
                f"the tree at {path} could not be reset "
                f"and verified: it stands quarantined, "
                f"out of the pool, and no release stands "
                f"for it")
        if branch:
            ops.delete_branch(branch)
        target = path
        slot_n = pool.slot_number(path)
        if slot_n is None:
            standing = self._standing(repo)
            taken = {p for p, r in standing.items()
                     if r["state"] == "taken"}
            in_git = set(ops.list_trees())
            for n in range(1, pool.stock + 1):
                tree = pool.slot_tree(n)
                if tree in taken or tree in in_git:
                    continue
                ops.stand_slot_storage(n)
                if ops.move_tree(path, tree):
                    target = tree
                    slot_n = n
                break
        self._movement("released", repo, path,
                       worker=holder, at=now)
        self._movement("prepared", repo, target,
                       base=ops.main_head(), at=now)
        if slot_n is not None:
            ops.stand_slot_storage(slot_n)
            ops.clean_slot_scratch(slot_n)
        return {"action": "released", "repo": repo,
                "path": target, "worker": holder,
                "slot": (pool.slot_dir(slot_n)
                         if slot_n is not None else "")}

    def phase_prep(self, repo: str, now: float) -> list[dict]:
        """The queue's prep turn (GR #2361, the phase
        choreography): every taken row standing at a
        phase boundary — ``ready`` 0, ``in_use`` 0, its
        course not standing finished — is prepped for the phase its
        ``job_phase`` names: the turn verifies the tree
        stands on its branch, performs the phase's
        protocol cut where the row's role stands
        declared (slice 3: the standing cut replaced by
        exactly the role's set, from the tree's own
        corpus), stands the phase's session documents
        where the role is the Gather role (slice 4:
        the packet built from the standing card, the
        card seeded where none stands, addressed by
        the card's identity or the row's Job's door
        where one stands), and the write
        side stands ``ready``
        again, its NOTIFY waking the worker that waits
        on it. Where the row carries a declared
        routing (slice 6, the routing variable), the
        phase's worker is derived from the routing the
        tree's own corpus declares — the worker whose
        step run contains the standing ``job_phase`` —
        and the prep serves that worker: the cut to
        its role, the session documents where its role
        is the Gather role, and the derived role
        standing on the row in the prep act itself. A
        derivation the corpus refuses leaves the row
        unready, its refusal named in the turn's acts
        beside the cut's; a row standing past its
        routing's last step stands at its course's
        end and is left for the reap, nothing prepped
        for a phase the routing does not carry. A row whose tree does not stand is left
        standing as it is (the stranded class's ground,
        not the prep's); a row whose cut the corpus
        refuses is left unready, its refusal named in
        the turn's acts — and a row whose session
        preparation the machinery refuses likewise.
        Returns the turns taken.
        ``now`` is accepted for the acts' standing
        signature; the write stamps its own moment."""
        pool = self.config.repo(repo)
        ops = WorktreeOps(pool)
        acts: list[dict] = []
        for row in self.state(repo):
            if row["state"] != "taken" \
                    or row["ready"] != 0 or row["in_use"] != 0 \
                    or row["job_finished"]:
                continue
            path = row["path"]
            if not Path(path).exists() \
                    or not ops.current_branch(path):
                continue
            role = row["role"]
            if row["routing"]:
                try:
                    workers = routing_workers(
                        path, row["routing"])
                except RoutingRefusal as refusal:
                    acts.append({
                        "action": "routing_refused",
                        "path": path,
                        "routing": row["routing"],
                        "job_phase": row["job_phase"],
                        "refusal": str(refusal)})
                    continue
                derived = role_at_phase(
                    workers, row["job_phase"])
                if derived is None:
                    continue
                role = derived
            if role:
                try:
                    apply_cut(path, role,
                              row["job_phase"])
                except CutRefusal as refusal:
                    acts.append({
                        "action": "cut_refused",
                        "path": path,
                        "role": role,
                        "job_phase": row["job_phase"],
                        "refusal": str(refusal)})
                    continue
            if role == GATHER_ROLE:
                standing = standing_address(path)
                if standing is not None:
                    door, job = standing
                elif row["job_door"]:
                    door, job = row["job_door"], ""
                else:
                    door, job = "", ""
                if door:
                    try:
                        prepare_session_documents(
                            path, door, job,
                            area=row["name"])
                    except SessionRefusal as refusal:
                        acts.append({
                            "action": "session_refused",
                            "path": path,
                            "role": row["role"],
                            "job_phase": row["job_phase"],
                            "refusal": str(refusal)})
                        continue
            writes = self.writer.worktree_phase_prepared(
                row["id"], role if row["routing"] else "")
            if writes == ["worktree.phase_prepared"]:
                acts.append({"action": "phase_prepped",
                             "path": path,
                             "job_phase": row["job_phase"]})
        return acts

    def pull_main_beneath(self, repo: str,
                          now: float) -> list[dict]:
        """The queue's merge-beneath turn (GR #2361,
        slice 5): per taken row carrying the flag
        whose course stands unfinished, pull origin/main into
        the tree's branch where a main merge has
        landed beneath the job. The turn runs on the
        fill's fresh refs, before the prep turn, so
        the prep works the pulled tree. Three outcomes
        stand named in the turn's acts: ``main_pulled``
        (the merge stands, or the record was brought
        to a standing the tree already carried — the
        act's ``pulled`` says which), ``merge_conflict``
        (the pull conflicted and was aborted whole;
        the account stands on the row), and
        ``merge_deferred`` (git refused for another
        cause; nothing written, the next cycle
        retries). A tree missing or standing on no
        branch is passed by — the stranded class's
        ground, not this turn's. An unflagged row is
        never pulled. ``now`` is accepted for the
        acts' standing signature; the write stamps
        its own moment."""
        pool = self.config.repo(repo)
        ops = WorktreeOps(pool)
        acts: list[dict] = []
        head = ops.main_head()
        for row in self.state(repo):
            if row["state"] != "taken" \
                    or not row["merge_beneath"] \
                    or row["job_finished"]:
                continue
            path = row["path"]
            if not Path(path).exists() \
                    or not ops.current_branch(path):
                continue
            if ops.main_merged(path):
                if row["beneath_head"] != head \
                        or row["beneath_conflict"]:
                    self.writer.worktree_main_pulled(
                        row["id"], head)
                    acts.append({
                        "action": "main_pulled",
                        "path": path, "pulled": False,
                        "head": head})
                continue
            outcome, account = ops.pull_main(path)
            if outcome == "pulled":
                self.writer.worktree_main_pulled(
                    row["id"], head)
                acts.append({
                    "action": "main_pulled",
                    "path": path, "pulled": True,
                    "head": head})
            elif outcome == "conflict":
                standing = ", ".join(account)
                if row["beneath_conflict"] != standing:
                    self.writer.worktree_merge_conflicted(
                        row["id"], standing)
                acts.append({
                    "action": "merge_conflict",
                    "path": path, "head": head,
                    "files": account})
            else:
                acts.append({
                    "action": "merge_deferred",
                    "path": path, "head": head,
                    "refusal": (account[0] if account
                                else "git refused the merge")})
        return acts

    def cycle(self, repo: str, now: float) -> dict:
        """One pool cycle: reap the takes whose course
        stands finished on its own record (GR #3191:
        its worker's finish — the linked Job's, or
        the recorded worker's where the Job link never
        stood, GR #2790 — with no worker in its tree
        and its phases complete) — by the release act, stand the pool
        back at its configured size, take the
        merge-beneath turn for the flagged taken rows
        (GR #2361, slice 5 — on the fill's fresh refs,
        before the prep), and take the queue's prep
        turn for the taken rows standing at a phase
        boundary — the act the deployment's runner
        stands on its interval.

        The cycle's transaction discipline stands at
        its end, in WakeReread's boundary form
        (GR #2210's discipline, carried here by
        GR #2048's cure): the cycle's writes commit
        per act through the writer, and the boundary
        commit below closes what the cycle leaves
        standing — the tail read after its last
        inside commit, and the whole read of a cycle
        that wrote nothing. The form this cures: the
        cycle ended on its standing read and nothing
        closed the transaction that read opened, so
        the fill's session stood idle in transaction
        across the runner's whole interval, its share
        locks on the queue standing with it — the
        standing holder the schema adoption's
        exclusive asks starved behind, cycle after
        cycle, while every other reader's span was
        its act's span. A cycle that fails closes by
        the runner's rollback, as it always has; the
        boundary commit runs only on the completion
        path, exactly as the consumers' boundary
        does."""
        # The pool's standing connection carries its
        # name (GR #1692, domainconn's form): the
        # cycle is the standing form's act — the
        # runner stands on it, the command acts read
        # state and never cycle — so the naming
        # stands here, only where the name does not
        # already.
        from .domainconn import connection_name, name_connection

        if connection_name(self.db) != "pool":
            name_connection(self.db, "pool")
        repo = self._record_name(repo)
        self.config.repo(repo)
        reaped: list[dict] = []
        refused: list[dict] = []
        for row in self.state(repo):
            if row["state"] == "taken" and row["job_finished"]:
                try:
                    reaped.append(self.release(
                        repo, now, path=row["path"]))
                except PoolRefusal as refusal:
                    refused.append({"path": row["path"],
                                    "refusal": str(refusal)})
        prepared = self.prepare(repo, now)
        beneath_turns = self.pull_main_beneath(repo, now)
        main_pulled = [a for a in beneath_turns
                       if a["action"] == "main_pulled"]
        merge_conflict = [a for a in beneath_turns
                          if a["action"] == "merge_conflict"]
        merge_deferred = [a for a in beneath_turns
                          if a["action"] == "merge_deferred"]
        prep_turns = self.phase_prep(repo, now)
        phase_prepped = [a for a in prep_turns
                         if a["action"] == "phase_prepped"]
        cut_refused = [a for a in prep_turns
                       if a["action"] == "cut_refused"]
        session_refused = [a for a in prep_turns
                           if a["action"] == "session_refused"]
        routing_refused = [a for a in prep_turns
                           if a["action"] == "routing_refused"]
        result = {
            "repo": repo, "reaped": reaped,
            "refused": refused, "prepared": prepared,
            "main_pulled": main_pulled,
            "merge_conflict": merge_conflict,
            "merge_deferred": merge_deferred,
            "phase_prepped": phase_prepped,
            "cut_refused": cut_refused,
            "session_refused": session_refused,
            "routing_refused": routing_refused,
            "standing": self.state(repo),
        }
        self.db.commit()
        return result

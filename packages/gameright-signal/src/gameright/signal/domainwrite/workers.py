from __future__ import annotations

"""**The per-surface writers** land the Surface Adapter's
and Monitor's derivations (GR #1723, GR #1724) and the
runtime adapter's lifecycle vocabulary — reported and
observed alike, one writer for the one vocabulary — as
writes on ``workers`` and ``work_records``:

- ``worker.started`` stands the worker's row open (its
  parent joined by name where the event names one) and
  opens the Job — a work_records row — where the event
  names an issue the domain tracks; a start naming no
  tracked issue opens no Job, because the Job's item is
  a foreign key, not a string. The started event's own
  moment is the Job's natural key with its worker and
  issue: a redelivered start opens nothing twice.
- The desk join (GR #1817): where a started event
  names no parent, the worker's parent is derived
  from the event's own ``sub_contact`` — the fold's
  derivation carried into the writer — joining a row
  already standing under the desk's name; the
  derivation mints no root and guesses no parent, and
  it runs at the worker's close as well, so a seat
  that landed parentless joins its desk when its
  finish lands. The flat emission form carries no
  parent field, and a desk join that depends on a
  field one standing form cannot carry seats no
  worker that form brings.

- The worker's standing door (GR #2011): the door
  stated on its open lifecycle rides the row, in
  the design of record's form — an event stating a
  door sets it; a duplicate start on the same open
  lifecycle stating nothing keeps the standing the
  lifecycle already carries; a fresh lifecycle
  states its own, and its silence is its own. The
  close clears it beside the item: a door on a
  closed lifecycle is history, and no standing read
  states it. The statement is the lifecycle's own —
  never a derivation, as the board's grouping rule
  bars one.

- The worker's declared assignment (GR #3026, the
  SQL Design desk's ruled form): the step-set the
  assigning side stated at seating, and the
  routing's name beside it where the assignment
  was made by naming one, ride the row in the
  door's own fold — a stated assignment takes the
  row; an unstated start keeps the standing where
  the row stands open and states the null form
  where the row stood closed; the close clears
  both beside the door. The notation is the
  declared assignment — what the worker is
  supposed to be doing — stated by the assigning
  side alone: the worker never writes its own, and
  nothing derives it from the GR #1079 phase, the
  worker's self-stated current step inside the
  assignment.

- The private sphere's gate (GR #2793) stands ahead
  of every landing in this module, in the write's
  own transaction: a started event carrying the
  dispatch's private standing records the mark in
  the layer (``privatemarks``) under every name the
  record states and lands nothing else; any event
  under a marked name lands nothing. The launcher's
  terminal write (``worker_close``) takes the same
  gate by name.
"""
from .. import domainwake
from ..statevocabulary import desk_name
from .payload import _field, _ts
from .upsert import ensure_worker, repository_for_ref
from .documents import issue_id_for


class WorkerWrites:
    def worker_event(self, event) -> list[str]:
        """One lifecycle event from a surface's
        derivation (the Monitor's, the Adapter's, the
        runtime adapter's — reported or observed, the one
        vocabulary), written: the worker's row, its Job,
        its flag stops. Returns the writes performed."""
        handler = {
            "worker.started": self._worker_started,
            "worker.finished": self._worker_closed,
            "worker.departed": self._worker_closed,
            "worker.died": self._worker_closed,
            "worker.flag_stopped": self._worker_flag_stopped,
            "worker.flag_cleared": self._worker_flag_cleared,
        }.get(_field(event, "type"))
        if handler is None:
            return []
        return self._transact(lambda: self._gated(event, handler))

    def _gated(self, event, handler) -> list[str]:
        """The private sphere's gate (GR #2793), standing
        in the write's own transaction ahead of every
        worker landing: a started event carrying the
        dispatch's private standing records the mark in
        the layer — under the worker's name and the
        agent id its refs state, the two names the
        ingestion paths key differently — and lands
        nothing else, no row and no Job; and any event
        under a name a mark already stands on lands
        nothing, whatever its kind. The mark is read in
        this transaction, so the mark and the landing
        it refuses never stand in a torn order."""
        from ..privatemarks import is_marked, record_mark

        name = str(_field(event, "worker") or "")
        if not name:
            return handler(event)
        refs = _field(event, "refs") or {}
        if (_field(event, "type") == "worker.started"
                and refs.get("private")):
            names = [name]
            agent_id = str(refs.get("agent_id") or "")
            if agent_id and agent_id != name:
                names.append(agent_id)
            landed = record_mark(
                self.db, names,
                float(_field(event, "occurred_at") or 0.0),
                str(_field(event, "sub_contact") or ""))
            return ["worker.private_marked"] if landed else []
        if is_marked(self.db, name):
            return []
        return handler(event)

    def _worker_issue(self, event) -> int | None:
        """The domain issue one worker event names, or
        None: the refs' issue_ref ("Repo#N", or "#N"
        under the event's repo), resolved to the row the
        GitHub ingress wrote. An untracked issue resolves
        to nothing — the Job's item is a foreign key, not
        a string."""
        refs = _field(event, "refs") or {}
        ref = str(refs.get("issue_ref") or "")
        repo = str(_field(event, "repo") or "")
        number = 0
        if "#" in ref:
            head, _, tail = ref.rpartition("#")
            if head:
                repo = head
            if tail.isdigit():
                number = int(tail)
        elif ref.isdigit():
            number = int(ref)
        if not number and isinstance(refs.get("issue"), int):
            number = int(refs["issue"])
        if not repo or not number:
            return None
        repo_id = self._repository_id(repo)
        if repo_id is None:
            return None
        return issue_id_for(self.db, repo_id, number)

    def _repository_id(self, repo: str) -> int | None:
        """The repository row one worker event's repo
        string names, or None — the record's own
        resolution for a reference's head
        (:func:`repository_for_ref`, GR #3180): a full
        "owner/name" stands or is created under its
        stated full name; a bare name — the short ref
        form the emissions carry ("GameRight#2143") —
        resolves to the standing row of that name, and
        to nothing where none stands, the GR #2143
        lesson the shared form carries (an upsert on
        the bare name partitions it as an owner with
        an empty name and mints a row no issue stands
        under). The hand-rolled name read this
        replaces picked the first row of the name —
        a tolerance that stood only while a malformed
        second partition could stand beside the
        canonical row; the fold retired the partition
        and the resolution refuses a name that
        matches several."""
        return repository_for_ref(self.db, repo)

    def _parent_id(self, event, name: str) -> int | None:
        """The worker's parent, as one event states it: the
        refs' parent reference first — the explicit
        statement, joined by name (and minted where it
        stands nowhere, as the wrapper's word) — and where
        the event names none, the desk derived from its
        sub_contact (:meth:`_desk_parent_id`). Neither
        stands, no parent: the worker lands as its own
        root, as it landed before the derivation stood."""
        refs = _field(event, "refs") or {}
        parent = str(refs.get("parent") or "")
        if parent and parent != name:
            return ensure_worker(self.db, parent)
        return self._desk_parent_id(event, name)

    def _desk_parent_id(self, event, name: str) -> int | None:
        """The worker's desk root, derived from the event's
        own ``sub_contact`` where the event names no parent
        of its own (GR #1817): the event's sub_contact
        first, a stamp in a retired name read as the
        standing name through ``desk_name`` (the served
        state's vocabulary, ``statevocabulary``).
        The flat emission form carries no parent field;
        every publication carries its desk, and the desk
        join must not depend on the field one standing
        form cannot carry.

        The join is to a row already standing under the
        canonicalized name, and to no other: the derivation
        mints no root and guesses no parent. A sub_contact
        naming no standing row — a serve-stamped publisher
        identity with no root under it, a desk with no
        root yet — derives nothing, and the worker lands
        parentless as it landed before this cure, the gap
        standing named on GR #1817's face."""
        desk = desk_name(str(_field(event, "sub_contact") or ""))
        if not desk or desk == name:
            return None
        row = self.db.execute(
            "SELECT id FROM workers WHERE name = %s ORDER BY id LIMIT 1",
            (desk,),
        ).fetchone()
        return int(row[0]) if row is not None else None

    def _worker_started(self, event) -> list[str]:
        name = str(_field(event, "worker") or "")
        if not name:
            return []
        refs = _field(event, "refs") or {}
        parent_id = self._parent_id(event, name)
        row = self.db.execute(
            "SELECT id, standing, door, assignment_steps,"
            " assignment_routing FROM workers"
            " WHERE name = %s ORDER BY id LIMIT 1",
            (name,),
        ).fetchone()
        item = str(refs.get("issue_ref") or _field(event, "label") or "")
        stated = str(_field(event, "door") or "")
        steps = str(_field(event, "assignment_steps") or "")
        routing = str(_field(event, "assignment_routing") or "")
        if row is None:
            worker_id = int(self.db.execute(
                "INSERT INTO workers"
                " (name, standing, current_item, parent_id, door,"
                " assignment_steps, assignment_routing)"
                " VALUES (%s, 'open', %s, %s, %s, %s, %s) RETURNING id",
                (name, item or None, parent_id, stated,
                 steps or None, routing or None),
            ).fetchone()[0])
        else:
            worker_id = int(row[0])
            # The standing door, in the fold's rule:
            # a stated door takes the row; an unstated
            # start keeps the standing where the row
            # stands open (the same lifecycle
            # continuing), and states the empty form
            # where the row stood closed — a fresh
            # lifecycle states its own, and the closed
            # one's door is history.
            door = stated or (
                str(row[2] or "") if row[1] == "open" else "")
            # The declared assignment, in the same
            # fold: a stated step-set takes the row
            # with the routing stated beside it (a
            # restated assignment restates both, so a
            # set assigned without a routing clears a
            # standing name); an unstated start keeps
            # the standing pair where the row stands
            # open, and states the null form where the
            # row stood closed.
            if steps:
                keep_steps, keep_routing = steps, routing or None
            elif row[1] == "open":
                keep_steps, keep_routing = row[3], row[4]
            else:
                keep_steps, keep_routing = None, None
            self.db.execute(
                "UPDATE workers SET standing = 'open', current_item = %s,"
                " door = %s, assignment_steps = %s,"
                " assignment_routing = %s,"
                " parent_id = COALESCE(parent_id, %s) WHERE id = %s",
                (item or None, door, keep_steps, keep_routing,
                 parent_id, worker_id),
            )
        writes = ["worker.opened"]
        self._note("workers", worker_id, name)
        issue_id = self._worker_issue(event)
        if issue_id is not None:
            started = _ts(float(_field(event, "occurred_at") or 0.0))
            standing = self.db.execute(
                "SELECT id FROM work_records WHERE worker_id = %s"
                " AND issue_id = %s AND started_at = %s",
                (worker_id, issue_id, started),
            ).fetchone()
            if standing is None:
                job_id = int(self.db.execute(
                    "INSERT INTO work_records"
                    " (worker_id, issue_id, desk, door, started_at)"
                    " VALUES (%s, %s, %s, %s, %s) RETURNING id",
                    (worker_id, issue_id,
                     str(_field(event, "sub_contact") or ""),
                     str(_field(event, "door") or ""), started),
                ).fetchone()[0])
                self._note("work_records", job_id, name)
                writes.append("work_record.opened")
        return writes

    def _worker_closed(self, event) -> list[str]:
        name = str(_field(event, "worker") or "")
        if not name:
            return []
        # The row as it stands before this finish's
        # ensure (GR #2135): whether it stood, and the
        # item it carries — the finish's write-whole
        # reads both, and the ensure below would mint
        # the row (the noticing's specimen: a finish
        # closing a row the finish itself created) and
        # the update after it would clear the item
        # before either could be read.
        standing = self.db.execute(
            "SELECT current_item FROM workers WHERE name = %s"
            " ORDER BY id LIMIT 1",
            (name,),
        ).fetchone()
        stood = standing is not None
        current_item = standing[0] if standing else None
        worker_id = ensure_worker(self.db, name)
        self.db.execute(
            "UPDATE workers SET standing = 'finished', current_item = NULL,"
            " door = '', assignment_steps = NULL,"
            " assignment_routing = NULL,"
            " parent_id = COALESCE(parent_id, %s) WHERE id = %s",
            (self._parent_id(event, name), worker_id),
        )
        writes = ["worker.finished"]
        self._note("workers", worker_id, name)
        refs = _field(event, "refs") or {}
        kind = str(_field(event, "type"))
        outcome = {"worker.finished": "finished",
                   "worker.departed": "departed",
                   "worker.died": "died"}[kind]
        at = float(_field(event, "occurred_at") or 0.0)
        writes.extend(self._close_job(
            worker_id, name, self._worker_issue(event), outcome, at,
            str(refs.get("proof_ref") or ""),
            desk=str(_field(event, "sub_contact") or ""),
            door=str(_field(event, "door") or ""),
            current_item=current_item, stood=stood))
        writes.extend(self._claims_cleared_at_close(worker_id, name, at))
        if kind == "worker.died":
            # The wake surface's stopped class (GR
            # #1855): a reported death lands the died
            # standing here, and its wake row lands in
            # the same transaction.
            wake_id = domainwake.record_wake(
                self.db, domainwake.KIND_WORKER_STOPPED,
                f"{name} stands died",
                worker_id=worker_id,
                refs={"form": "reported",
                      "door": str(_field(event, "door") or "")})
            self._note_wake(wake_id, name)
            writes.append("wake.worker-stopped")
        return writes

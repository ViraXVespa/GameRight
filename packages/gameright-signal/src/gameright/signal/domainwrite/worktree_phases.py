from __future__ import annotations


class WorktreePhaseWrites:
    """The phase choreography's write acts (GR #2361,
    slice 2 of the worktree queue's full form): the
    three flags on a taken ``worktree_queue`` row —
    ``ready``, ``in_use``, ``job_phase`` — moved by
    the acts the design names, each act one
    transaction whose commit fires the item's NOTIFY
    on the domain channel (the write side's standing
    ``_note``), so a worker waiting on a flag change
    is woken by the change itself and nothing polls.

    The take writes the flags' start (``ready`` at
    phase 0 — the binding acts in ``worktrees.py``
    and the draw's statement). What stands here is
    the course that follows: a worker enters a tree
    that stands ready, advances the phase as its work
    progresses within the phase, and exits at the
    phase boundary — the exit clearing ``in_use`` and
    ``ready`` and incrementing ``job_phase`` in the
    same act. The queue's prep act then stands
    ``ready`` again for the phase the row now names,
    once the queue has prepped the tree (the pool's
    turn, ``domainpool``'s cycle). An act whose
    precondition does not stand writes nothing and
    returns the named miss, in the write side's
    standing form: the flags move only in their
    designed order, and a caller reads why its act
    did not stand. The row's declared ``role``
    (slice 3, the protocol cutting) stands beside the
    flags: the take writes the first phase's, and an
    exit that states the next phase's role writes it
    in the boundary's own act. The merge-beneath
    record (slice 5) stands here beside the phase
    acts, as the pool's pull turn is the cycle's own
    act: the take writes the flag, and the pull's
    outcomes write the row's beneath_head and
    beneath_conflict through the two acts at this
    class's end — each one transaction firing the
    item's NOTIFY, each naming its miss where the
    row, the take, or the flag does not stand. The
    routing variable (slice 6) stands here in the
    same form: where a row carries a declared
    routing, the queue's prep act stands the derived
    phase's role on the row in the prep's own act —
    ``worktree_phase_prepared`` writes the role it
    is handed beside ``ready`` — and the course's
    completion act (``worktree_routing_measured``)
    writes the finishing worker's stated token cost
    onto the routing measure's record against the
    course's row and its Job."""

    def _taken_phase_row(self, course: str):
        """The taken row standing under a course's
        name, with its flags — the binding re-keys its
        row to the course, so a course names its item
        the way the dispatch's read-back finds it."""
        return self.db.execute(
            "SELECT id, path, ready, in_use, job_phase"
            " FROM worktree_queue"
            " WHERE name = %s AND state = 'taken'"
            " ORDER BY taken_at DESC LIMIT 1",
            (str(course),),
        ).fetchone()

    def worktree_phase_entered(self, course: str) -> list[str]:
        """A worker stands in the tree: ``in_use``
        0 → 1, gated on the tree standing ready and
        unheld — a worker starts up on the ``ready``
        flag's change, per the design's workflow."""

        def act() -> list[str]:
            row = self._taken_phase_row(course)
            if row is None:
                return ["worktree.phase_no_take"]
            if int(row[2]) != 1:
                return ["worktree.phase_not_ready"]
            if int(row[3]) != 0:
                return ["worktree.phase_in_use"]
            self.db.execute(
                "UPDATE worktree_queue SET in_use = 1"
                " WHERE id = %s",
                (int(row[0]),),
            )
            self._note("worktree_queue", int(row[0]), str(row[1]))
            return ["worktree.phase_entered"]

        return self._transact(act)

    def worktree_phase_advanced(self, course: str) -> list[str]:
        """The worker advances ``job_phase`` within
        its phase — the design's U → I → P progression
        — the flags otherwise untouched: a change of
        the job's place, fired on the item's NOTIFY
        like every flag change."""

        def act() -> list[str]:
            row = self._taken_phase_row(course)
            if row is None:
                return ["worktree.phase_no_take"]
            if int(row[3]) != 1:
                return ["worktree.phase_not_in_use"]
            self.db.execute(
                "UPDATE worktree_queue"
                " SET job_phase = job_phase + 1 WHERE id = %s",
                (int(row[0]),),
            )
            self._note("worktree_queue", int(row[0]), str(row[1]))
            return ["worktree.phase_advanced"]

        return self._transact(act)

    def worktree_phase_exited(self, course: str,
                              next_role: str = "") -> list[str]:
        """The phase boundary: the terminating
        worker's exit clears ``in_use`` and ``ready``
        and increments ``job_phase`` in one act — the
        design's sentence as one update, its NOTIFY
        the wake the queue's prep turn and the next
        worker's wait both stand on. Where the exit
        states the role the next phase runs under
        (GR #2361, slice 3, the protocol cutting), the
        statement stands on the row in the same act:
        the boundary is where the next phase's
        declaration is made, and the queue's prep turn
        cuts to the role the row then carries. Unstated,
        the standing role carries — a one-role job
        never restates it."""

        def act() -> list[str]:
            row = self._taken_phase_row(course)
            if row is None:
                return ["worktree.phase_no_take"]
            if int(row[3]) != 1:
                return ["worktree.phase_not_in_use"]
            if next_role:
                self.db.execute(
                    "UPDATE worktree_queue SET in_use = 0,"
                    " ready = 0, job_phase = job_phase + 1,"
                    " role = %s"
                    " WHERE id = %s",
                    (str(next_role), int(row[0])),
                )
            else:
                self.db.execute(
                    "UPDATE worktree_queue SET in_use = 0,"
                    " ready = 0, job_phase = job_phase + 1"
                    " WHERE id = %s",
                    (int(row[0]),),
                )
            self._note("worktree_queue", int(row[0]), str(row[1]))
            return ["worktree.phase_exited"]

        return self._transact(act)

    def worktree_phase_prepared(self, row_id: int,
                                role: str = "") -> list[str]:
        """The queue's prep act for one item: the row
        stands at a boundary (taken, ``ready`` 0,
        ``in_use`` 0) and the queue has prepped its
        tree for the phase ``job_phase`` names, so
        ``ready`` stands 1 again and the NOTIFY wakes
        the worker waiting on it. The pool's prep turn
        calls it by row — the queue works its rows,
        where a worker names its course. Where the
        turn hands the act the phase's role (GR #2361,
        slice 6: the role the row's declared routing
        derives for the standing phase), the role
        stands on the row in the same act — the
        boundary's role statement, made by the queue
        from the declared routing. Unhanded, the
        standing role carries, exactly as before."""

        def act() -> list[str]:
            row = self.db.execute(
                "SELECT id, path, state, ready, in_use"
                " FROM worktree_queue WHERE id = %s",
                (int(row_id),),
            ).fetchone()
            if row is None:
                return ["worktree.phase_no_row"]
            if str(row[2]) != "taken" or int(row[3]) != 0 \
                    or int(row[4]) != 0:
                return ["worktree.phase_not_at_boundary"]
            if role:
                self.db.execute(
                    "UPDATE worktree_queue SET ready = 1,"
                    " role = %s"
                    " WHERE id = %s",
                    (str(role), int(row[0])),
                )
            else:
                self.db.execute(
                    "UPDATE worktree_queue SET ready = 1"
                    " WHERE id = %s",
                    (int(row[0]),),
                )
            self._note("worktree_queue", int(row[0]), str(row[1]))
            return ["worktree.phase_prepared"]

        return self._transact(act)

    def worktree_routing_measured(
            self, course: str,
            token_cost: int | None = None,
            kinds: dict | None = None,
            unit: str | None = None) -> list[str]:
        """The course's completion act (GR #2361,
        slice 6, the routing variable; the token
        kinds and unit grain GR #3059, on the shape
        verdicted at GR #3056): the finishing worker
        states its course's measure, and the measure
        stands on the routing measure's record — one
        row against the course's queue row and its
        Job, under the routing the row carries — in
        one transaction firing the item's NOTIFY.

        The statement's forms: a total (the standing
        form — the carrier for a report stated only
        as a total), the four kinds as their own
        figures (cached_input, input, output,
        reasoning — each stated only where the
        surface reports it, an unstated kind standing
        null on the row, never zero, and cached
        never derived from or summed into input), or
        both. With ``unit`` named, the row stands at
        that unit's grain (its letter, checked
        against the ten); without it, the row is the
        routing grain's. A statement carrying no
        figure at all records nothing and names
        itself. The measure is by routing: a course
        under no declared routing accumulates none,
        and the miss names it. One course completes
        once at each grain it states: a measure
        already standing at the stated grain returns
        its standing and writes nothing — a restated
        measure records nothing twice."""

        def act() -> list[str]:
            row = self.db.execute(
                "SELECT id, path, routing, job_id"
                " FROM worktree_queue"
                " WHERE name = %s AND state = 'taken'"
                " ORDER BY taken_at DESC LIMIT 1",
                (str(course),),
            ).fetchone()
            if row is None:
                return ["worktree.routing_no_take"]
            figures = {
                "cached_input_tokens": None,
                "input_tokens": None,
                "output_tokens": None,
                "reasoning_tokens": None,
            }
            for key, column in (
                    ("cached_input", "cached_input_tokens"),
                    ("input", "input_tokens"),
                    ("output", "output_tokens"),
                    ("reasoning", "reasoning_tokens")):
                if kinds and kinds.get(key) is not None:
                    figures[column] = int(kinds[key])
            stated = [token_cost, *figures.values()]
            if any(v is not None and v < 0 for v in stated):
                return ["worktree.routing_bad_cost"]
            if unit is not None and str(unit) not in (
                    "D", "U", "C", "T", "A", "P", "E", "R",
                    "I", "G"):
                return ["worktree.routing_bad_unit"]
            if all(v is None for v in stated):
                return ["worktree.routing_no_measure"]
            routing = str(row[2] or "")
            if not routing:
                return ["worktree.routing_undeclared"]
            if unit is None:
                standing = self.db.execute(
                    "SELECT id FROM routing_measures"
                    " WHERE worktree_queue_id = %s"
                    " AND unit IS NULL",
                    (int(row[0]),),
                ).fetchone()
            else:
                standing = self.db.execute(
                    "SELECT id FROM routing_measures"
                    " WHERE worktree_queue_id = %s"
                    " AND unit = %s",
                    (int(row[0]), str(unit)),
                ).fetchone()
            if standing is not None:
                return ["worktree.routing_measure_standing"]
            self.db.execute(
                "INSERT INTO routing_measures"
                " (routing, worktree_queue_id, job_id,"
                " unit, token_cost, cached_input_tokens,"
                " input_tokens, output_tokens,"
                " reasoning_tokens)"
                " VALUES (%s, %s, %s, %s, %s, %s, %s,"
                " %s, %s)",
                (routing, int(row[0]),
                 int(row[3]) if row[3] is not None else None,
                 str(unit) if unit is not None else None,
                 int(token_cost)
                 if token_cost is not None else None,
                 figures["cached_input_tokens"],
                 figures["input_tokens"],
                 figures["output_tokens"],
                 figures["reasoning_tokens"]),
            )
            self._note("worktree_queue", int(row[0]), str(row[1]))
            return ["worktree.routing_measured"]

        return self._transact(act)

    def _merge_row(self, row_id: int):
        """The row a merge-beneath write act names,
        with its state and flag — the acts judge the
        row by id, as the prep act does."""
        return self.db.execute(
            "SELECT id, path, state, merge_beneath"
            " FROM worktree_queue WHERE id = %s",
            (int(row_id),),
        ).fetchone()

    def worktree_main_pulled(self, row_id: int,
                             head: str) -> list[str]:
        """The queue pulled origin/main beneath the
        job (or recorded the head as standing
        beneath): ``beneath_head`` stands at the head
        and any standing conflict's account clears —
        the ground the worker now stands on is the
        recorded one. The act fires the item's
        NOTIFY: the worker learns of moved ground
        from the queue, in the act."""

        def act() -> list[str]:
            row = self._merge_row(row_id)
            if row is None:
                return ["worktree.merge_no_row"]
            if str(row[2]) != "taken":
                return ["worktree.merge_not_taken"]
            if int(row[3]) != 1:
                return ["worktree.merge_not_flagged"]
            self.db.execute(
                "UPDATE worktree_queue SET beneath_head = %s,"
                " beneath_conflict = '' WHERE id = %s",
                (str(head), int(row[0])),
            )
            self._note("worktree_queue", int(row[0]), str(row[1]))
            return ["worktree.main_pulled"]

        return self._transact(act)

    def worktree_merge_conflicted(self, row_id: int,
                                  account: str) -> list[str]:
        """A main merge beneath the job conflicted:
        the pull was aborted, the tree stands as it
        stood, and the conflict's account (the
        conflicted paths) stands on the row until a
        pull or the worker's own resolving merge
        clears it. The act fires the item's NOTIFY —
        the worker is informed a conflict has
        appeared, in the act."""

        def act() -> list[str]:
            row = self._merge_row(row_id)
            if row is None:
                return ["worktree.merge_no_row"]
            if str(row[2]) != "taken":
                return ["worktree.merge_not_taken"]
            if int(row[3]) != 1:
                return ["worktree.merge_not_flagged"]
            self.db.execute(
                "UPDATE worktree_queue SET beneath_conflict = %s"
                " WHERE id = %s",
                (str(account), int(row[0])),
            )
            self._note("worktree_queue", int(row[0]), str(row[1]))
            return ["worktree.merge_conflict"]

        return self._transact(act)

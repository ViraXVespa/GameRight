from __future__ import annotations

"""The wake disposal consumer (GR #2179): disposal
re-derived on observation.

The wake lifecycle's standing defect, priced by the
reported-vs-observed pattern census (GR #2165):
disposal keyed on a consuming act — the discharge
write's transaction, the refill cycle's draw read,
the course consumer's crank — and every other class
had main as its designated consumer, disposing by
hand in retriage, with no listener standing on the
wake channel for main at all. The pile grew past the
disposal that stood: hundreds of rows whose grounds
the layer itself could already observe as passed —
a card closed, a pull request merged, a seat since
filled — waiting for an act that was never going to
be about them.

This consumer is the census's first cure ground, in
the CourseConsumer's form: it stands on the wake
channel (a new row wakes it) and the domain channel
(a ground passes through writes that fire no wake —
a plain close, a merge, a claim movement), and each
cycle re-reads the undisposed pile whole, the rows
as the ground. For each row of a covered class whose
ground the layer observes as passed, it disposes the
row **no-act, the passed ground as its stated
reason**, through :func:`domainwake.dispose_wake`.
A ground passes in one sense only: the act the wake
summoned can no longer be taken on its subject, read
from the subject's standing state — never from
inference about anyone's attention. Rows whose
grounds still stand, and rows of the class whose
consumption the layer cannot observe, are left
exactly as they stand.

The grounds, per class:

- ``blocker-card`` — its card stands closed; or, in
  the blocked-by form, its blocking card stands
  closed (a closed blocker blocks nothing) or the
  relation stands cleared; or, in the entry form,
  its card stands claimed (the seating the wake
  existed to summon has happened) or no longer
  stands in the class it entered carrying — judged
  on the record the entry stands on: the field
  record for a field-entered row (GR #3187), the
  labels for a label-entered row of the standing
  population.
- ``outside-pr`` — its pull request stands merged
  or closed.
- ``worker-stopped`` — the stop it announced has
  ended on the layer's own record: its relay entry
  stands answered, its flag stop stands cleared, or
  its worker's row stands finished. The class's
  clearance form (GR #2245) and revival form
  (GR #2253) end on their own ground: the hold they
  announced stands released — the seat observed
  acting since its clearance — or the worker's row
  stands finished, by the same clause below. (The
  routing split by species changes nothing here:
  disposal keys on the ground passing, whoever
  consumes.)
- ``standing-condition`` — its instance no longer
  stands in ``standing_conditions``. The
  ``stale-course`` instances are the course
  consumer's own and are never judged here.
- ``grouping-discharged`` — its umbrella stands
  closed: no draw can take the grouping, and no
  refill occasion will dispose the row. The class's
  standing consumer remains the refill cycle; this
  ground is beside it, for the rows no cycle will
  ever reach.
- ``principal-comment`` — one narrow ground only:
  its card stands closed, no act on it remaining
  for the comment to inform. On an open card the
  layer holds no observation of the comment's
  consumption — that record is main's side of the
  surface (GR #1855's last hop, which never stood) —
  and those rows wait for main's hand, as today.
  Named here so the class's remainder is a stated
  bound, not a silent one.

The disposition discipline stands untouched: acted
stays for a consuming act, and a row this consumer
ends is no-act with its reason read from the layer.
A row another consumer ends between this cycle's
read and its write stands as that consumer ended
it — counted, never fought over.

**The seam with the routing re-derivation** (the
wake-routing ledger, GR #2165): two classes are
not judged here at all. ``seat-unrefilled`` and
``claim-refused`` **retire as wake classes** — the
first into the refill loop's own deliveries record
(GR #1855's founding clause: the class stood only
until the loop closed the course, and the loop
stands closed), the second into the refusal record
its chain writes, which its readers read as a
record. Retired classes leave the pile by the
route change, not by disposal: their standing rows
are the route change's to clear, in its own build
behind this one, and this consumer leaves them
exactly as they stand. The classes that remain
re-point to their owning desks under the same
ledger; disposal is indifferent to the routing —
it keys on the ground passing, whoever consumes.
"""
from .. import domainwake
from .notices import DOMAIN, WakeReread
from .results import DisposalResult, ObservedDisposal


class WakeDisposalConsumer(WakeReread):
    """The undisposed pile's consumer: a wake on
    either channel, a re-read of the standing rows,
    and a no-act disposition for every row whose
    ground the layer observes as passed."""

    CHANNELS = (domainwake.WAKE_CHANNEL, DOMAIN)

    CONNECTION_NAME = "consumer-disposal"

    def _act(self, notices, dead):
        # The grain is the row (GR #2867): the pile is
        # enumerated under a read that commits first,
        # and each row's judgment reads and its
        # disposition run in that row's own transaction
        # — the atomic unit this consumer's own design
        # already tolerates, since a row ended between
        # read and write stands counted, never fought
        # over. The form this replaces held the whole
        # pile in one transaction: a resting cycle's
        # share locks then stood against the layer's
        # adoption for the pass's whole span, and the
        # adoption's bound expired against it (the
        # disposal specimen on GR #2867's face). The
        # older defect the one-transaction form itself
        # cured (GR #2240 — a cycle that disposed
        # nothing left its judgments' reads standing
        # with no commit at all) cannot return here:
        # the enumeration read commits before the first
        # row's act, every row's transaction closes its
        # reads with its writes, and the framework's
        # boundary closes the tail.
        result = DisposalResult(dead_letters=list(dead))
        rows = self._rows(
            "SELECT id, kind, subject, issue_id,"
            " pull_request_id, worker_id, relay_id, refs,"
            " entered_at FROM wake_entries"
            " WHERE disposition IS NULL ORDER BY id")
        self.db.commit()
        for row in rows:
            self._transact(
                lambda row=row: self._dispose_row(result, row))
        return result

    def _dispose_row(self, result, row):
        """One row's act, in its own transaction: the
        ground judged from the layer and, where it
        stands passed, the no-act disposition written
        against it."""
        reason = self._passed_ground(row)
        if reason is None:
            result.standing += 1
            return
        try:
            domainwake.dispose_wake_in(
                self.db, int(row["id"]), "no-act",
                reason=reason)
        except domainwake.WakeRefusal:
            # A consuming act ended the row between
            # the read and the write: its record
            # stands as that act ended it.
            result.already_ended += 1
            return
        result.disposed.append(ObservedDisposal(
            int(row["id"]), str(row["kind"]),
            str(row["subject"]), reason))

    # -- the grounds --

    def _passed_ground(self, row):
        judge = {
            domainwake.KIND_BLOCKER_CARD: self._blocker_card,
            domainwake.KIND_OUTSIDE_PR: self._outside_pr,
            domainwake.KIND_WORKER_STOPPED:
                self._worker_stopped,
            domainwake.KIND_STANDING_CONDITION:
                self._standing_condition,
            domainwake.KIND_GROUPING_DISCHARGED:
                self._grouping_discharged,
            domainwake.KIND_PRINCIPAL_COMMENT:
                self._principal_comment,
        }.get(str(row["kind"]))
        return judge(row) if judge is not None else None

    def _issue(self, issue_id):
        if issue_id is None:
            return None
        return self._row(
            "SELECT i.state, i.blocked_by, i.claimed_by,"
            " holder.name AS claimed_name,"
            " r.owner || '/' || r.name AS repo, i.number"
            " FROM issues i"
            " JOIN repositories r ON r.id = i.repository_id"
            " LEFT JOIN workers holder"
            " ON holder.id = i.claimed_by"
            " WHERE i.id = %s",
            (int(issue_id),))

    @staticmethod
    def _ref(issue):
        return f"{issue['repo']}#{issue['number']}"

    def _blocker_card(self, row):
        issue = self._issue(row["issue_id"])
        if issue is None:
            return None
        ref = self._ref(issue)
        refs = row["refs"] or {}
        if refs.get("surface") == (
                "github issue_dependencies blocked_by_added"):
            if issue["state"] == "closed":
                return (f"its card {ref} stands closed — "
                        "the wait it announced has ended")
            if issue["blocked_by"] is None:
                return (f"its card {ref} no longer stands "
                        "blocked — the relation the wake "
                        "announced stands cleared")
            blocker = self._row(
                "SELECT b.state FROM issues b"
                " JOIN repositories r"
                " ON r.id = b.repository_id"
                " WHERE r.owner || '/' || r.name = %s"
                " AND b.number = %s",
                (str(refs.get("blocked_by_repo", "")),
                 int(refs.get("blocked_by_number", 0))))
            if blocker is not None \
                    and blocker["state"] == "closed":
                blocker_ref = (
                    f"{refs.get('blocked_by_repo')}"
                    f"#{refs.get('blocked_by_number')}")
                return (f"the card it stood blocked by, "
                        f"{blocker_ref}, stands closed — a "
                        "closed blocker blocks nothing, and "
                        "the wait the wake announced has "
                        "ended")
            return None
        if issue["state"] == "closed":
            return (f"its card {ref} stands closed — no "
                    "triage act remains on it")
        if issue["claimed_by"] is not None:
            return (f"its card {ref} stands claimed by "
                    f"{issue['claimed_name']} — the "
                    "seating the wake existed to summon "
                    "has happened")
        entered = [str(label)
                   for label in refs.get("entered_by") or []]
        if entered:
            field = refs.get("field")
            if field:
                # The field-entry form (GR #3187): the
                # row entered on its card's field
                # standing, and its currency is that
                # standing's — the card has left the
                # class when the field no longer stands
                # at a value it entered carrying.
                found = self._row(
                    "SELECT value FROM issue_field_values"
                    " WHERE issue_id = %s AND field = %s",
                    (int(row["issue_id"]), str(field)))
                standing = ({str(found["value"])}
                            if found else set())
                if not any(value in standing for value in entered):
                    return (f"its card {ref} no longer stands"
                            f" at {', '.join(entered)} on its"
                            f" {field} field — it has left"
                            " the class the wake announced")
            else:
                standing = {str(found["label"]) for found in self._rows(
                    "SELECT label FROM issue_labels"
                    " WHERE issue_id = %s",
                    (int(row["issue_id"]),))}
                if not any(label in standing for label in entered):
                    return (f"its card {ref} no longer carries "
                            f"{', '.join(entered)} — it has left "
                            "the class the wake announced")
        return None

    def _outside_pr(self, row):
        if row["pull_request_id"] is None:
            return None
        pr = self._row(
            "SELECT p.state,"
            " r.owner || '/' || r.name AS repo, p.number"
            " FROM pull_requests p"
            " JOIN repositories r ON r.id = p.repository_id"
            " WHERE p.id = %s",
            (int(row["pull_request_id"]),))
        if pr is None:
            return None
        if pr["state"] in ("merged", "closed"):
            return (f"its pull request {pr['repo']}"
                    f"#{pr['number']} stands {pr['state']} "
                    "— no act on it remains")
        return None

    def _worker_stopped(self, row):
        refs = row["refs"] or {}
        form = str(refs.get("form", ""))
        if form == "relay" and row["relay_id"] is not None:
            entry = self._row(
                "SELECT answered_at FROM relay_entries"
                " WHERE id = %s",
                (int(row["relay_id"]),))
            if entry is not None \
                    and entry["answered_at"] is not None:
                return ("the relay entry it announced "
                        "stands answered — the stop it "
                        "announced has ended")
        if form == "flag-stop" \
                and refs.get("flag_stop_id") is not None:
            stop = self._row(
                "SELECT cleared_at FROM flag_stops"
                " WHERE id = %s",
                (int(refs["flag_stop_id"]),))
            if stop is not None \
                    and stop["cleared_at"] is not None:
                return ("the flag stop it announced "
                        "stands cleared — the stop it "
                        "announced has ended")
        if form in ("flag-clearance", "flag-revival") \
                and refs.get("flag_stop_id") is not None \
                and row["worker_id"] is not None:
            stop = self._row(
                "SELECT f.cleared_at, w.name FROM flag_stops f"
                " JOIN workers w ON w.id = f.worker_id"
                " WHERE f.id = %s",
                (int(refs["flag_stop_id"]),))
            if stop is not None \
                    and stop["cleared_at"] is not None:
                resumed = self._row(
                    "SELECT MIN(occurred_at) AS at"
                    " FROM surface_observations"
                    " WHERE worker = %s AND occurred_at > %s",
                    (stop["name"], stop["cleared_at"]))
                if resumed is not None \
                        and resumed["at"] is not None:
                    return ("the hold it announced stands "
                            "released — its seat stands "
                            "observed acting since its "
                            "clearance")
        if row["worker_id"] is not None:
            worker = self._row(
                "SELECT name, standing FROM workers"
                " WHERE id = %s",
                (int(row["worker_id"]),))
            if worker is not None \
                    and worker["standing"] == "finished":
                return (f"its worker {worker['name']} "
                        "stands finished — the stop it "
                        "announced has ended on the row's "
                        "own record")
        return None

    def _standing_condition(self, row):
        refs = row["refs"] or {}
        condition = refs.get("condition")
        if condition is None or condition == "stale-course":
            # The stale-course instances are the course
            # consumer's own; a row naming no instance
            # names no ground this consumer can read.
            return None
        try:
            row_id = int(refs.get("row_id"))
        except (TypeError, ValueError):
            return None
        standing = self._row(
            "SELECT 1 AS stands FROM standing_conditions"
            " WHERE condition = %s AND row_id = %s",
            (str(condition), row_id))
        if standing is None:
            return (f"the {condition} instance it "
                    "announced no longer stands in "
                    "standing_conditions — its ground has "
                    "passed")
        return None

    def _grouping_discharged(self, row):
        issue = self._issue(row["issue_id"])
        if issue is None:
            return None
        if issue["state"] == "closed":
            return (f"its grouping's umbrella "
                    f"{self._ref(issue)} stands closed — "
                    "no draw can take it, and no refill "
                    "occasion will dispose this row")
        return None

    def _principal_comment(self, row):
        issue = self._issue(row["issue_id"])
        if issue is None:
            return None
        if issue["state"] == "closed":
            return (f"its card {self._ref(issue)} stands "
                    "closed — no act on it remains for "
                    "the comment to inform")
        return None

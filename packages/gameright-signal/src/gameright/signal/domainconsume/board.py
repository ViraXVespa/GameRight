from __future__ import annotations

"""  (the table that dictates them), and a delivery is a
  row in the outbox (``deliveries`` — the schema's one
  event-shaped table, written here in the consumer's
  own transaction). The classes carried are the ones
  this layer's state can state: a claim movement
  reaches the holder's desk on a take and the owning
  desk on a release; an issue standing closed routes
  its prerequisite delivery to each dependent the
"""
import json
from .notices import BoardRouteRefused, CLAIMS, DOMAIN, WakeReread
from .results import RouteResult


class BoardRouter(WakeReread):
    """The board router in the domain layer: who a
    board event reaches, answered as queries over the
    domain tables at the wake, with a delivery standing
    as a row in the outbox.

    The router wakes on both channels. A claim movement
    routes on its own notice; an issue or pull-request
    state change routes on the domain notice naming its
    row, re-read as the standing the change left. A
    notice naming a table this layer routes nothing for
    is counted, not delivered — journaled-only by
    design, in the landed table's words."""

    CHANNELS = (DOMAIN, CLAIMS)

    CONNECTION_NAME = "consumer-router"

    # -- the derivation's reads --

    def _owning_desk(self, repository_id):
        """The desk that owns a repository, from the
        assignments table's relations: the entry naming
        the repository first, an unbound entry next; the
        root's name as the relations view states it.
        None where no relation names the repo or stands
        unbound — the caller's refusal ground."""
        row = self._row(
            """
            SELECT root_name FROM standing_relations
            WHERE repository_id = %s OR repository_id IS NULL
            ORDER BY (repository_id IS NULL), id LIMIT 1
            """,
            (repository_id,),
        )
        return row["root_name"] if row else None

    def _holder(self, issue_row):
        """The holder join for one standing issue row:
        (desk, agent) where a claim stands — the
        holder's desk read off the workers composition —
        or (owning desk, None) by the default."""
        if issue_row["claimed_by"] is not None:
            worker = self._row(
                "SELECT name, desk_name FROM standing_workers"
                " WHERE id = %s",
                (issue_row["claimed_by"],),
            )
            if worker is not None:
                return worker["desk_name"], worker["name"]
        return self._owning_desk(issue_row["repository_id"]), None

    def _issue_row(self, issue_id):
        return self._row(
            "SELECT * FROM standing_issues WHERE id = %s", (issue_id,))

    def _issue_by_ref(self, repo, number):
        owner, _, name = repo.partition("/")
        return self._row(
            "SELECT * FROM standing_issues WHERE repo_owner = %s"
            " AND repo_name = %s AND number = %s",
            (owner, name, number),
        )

    def _version(self, table, row_id):
        row = self._row(
            f"SELECT lower(sys_period) AS version FROM {table}"
            " WHERE id = %s",
            (row_id,),
        )
        return str(row["version"]) if row else ""

    # -- the outbox write --

    def _deliver(self, result, desk, kind, summary, refs):
        """Write one planned delivery as an outbox row,
        deduped against the standing undelivered row for
        the same movement. An empty desk refuses by
        name before any row is written."""
        if not str(desk or "").strip():
            raise BoardRouteRefused(
                f"the recipient derivation for {kind} on "
                f"{refs.get('issue_ref') or refs.get('pr_ref') or 'a board event'} "
                f"yielded an empty desk (join: "
                f"{refs.get('join') or 'unnamed'}) — an empty "
                f"recipient is a defect in the pass, not a "
                f"delivery; no row is written")
        standing = self._row(
            "SELECT id FROM deliveries WHERE desk = %s AND kind = %s"
            " AND delivered_at IS NULL AND refs->>'source_key' = %s",
            (desk, kind, refs.get("source_key", "")),
        )
        if standing is not None:
            result.deduped += 1
            return
        row = self._row(
            "INSERT INTO deliveries (desk, kind, summary, refs)"
            " VALUES (%s, %s, %s, %s) RETURNING id",
            (desk, kind, summary, json.dumps(refs, sort_keys=True)),
        )
        result.routed.append(int(row["id"]))

    # -- the classes --

    def _route_claim(self, result, notice):
        payload = notice.payload
        repo = str(payload.get("repo") or "")
        number = int(payload.get("number") or 0)
        worker = str(payload.get("worker") or "")
        action = str(payload.get("action") or "")
        at = payload.get("at")
        issue = self._issue_by_ref(repo, number)
        if issue is None:
            result.no_row += 1
            return
        short = repo.rsplit("/", 1)[-1]
        ref = f"{short}#{number}"
        source = f"claims:{ref}:{action}:{worker}:{at}"
        if action == "taken":
            desk, agent = self._holder(issue)
            refs = {"issue_ref": ref, "agent": agent or worker,
                    "join": "claims-derivation",
                    "source_key": source}
            self._deliver(
                result, desk, "board.claim",
                f"{ref}: claimed by {worker}", refs)
        elif action == "released":
            desk = self._owning_desk(issue["repository_id"])
            refs = {"issue_ref": ref, "agent": worker,
                    "routed": "no-holder",
                    "join": "no-holder-fallback",
                    "source_key": source}
            self._deliver(
                result, desk, "board.claim",
                f"{ref}: released by {worker}", refs)
        else:
            result.no_row += 1

    def _route_issue(self, result, notice):
        issue_id = int(notice.payload.get("id") or 0)
        issue = self._issue_row(issue_id)
        if issue is None:
            result.no_row += 1
            return
        if issue["state"] != "closed":
            # A state change that closes nothing routes
            # nothing in this layer's table: the issue's
            # movements reach their chairs through the
            # claim channel and the prerequisite class.
            result.no_row += 1
            return
        repo = f"{issue['repo_owner']}/{issue['repo_name']}"
        short = issue["repo_name"]
        closed_ref = f"{short}#{issue['number']}"
        version = self._version("issues", issue_id)
        dependents = self._rows(
            "SELECT * FROM standing_issues WHERE blocked_by = %s"
            " ORDER BY id",
            (issue_id,),
        )
        for dep in dependents:
            dep_ref = f"{short}#{dep['number']}"
            desk, agent = self._holder(dep)
            refs = {"issue_ref": dep_ref,
                    "prerequisite": closed_ref,
                    "source_key":
                        f"issues:{issue_id}:closed:{version}:{dep['id']}"}
            if agent is not None:
                refs["agent"] = agent
                refs["join"] = "claims-derivation"
            else:
                refs["routed"] = "no-holder"
                refs["join"] = "no-holder-fallback"
            self._deliver(
                result, desk, "board.prerequisite",
                f"{dep_ref}: its wait on {closed_ref} ended — "
                f"the prerequisite closed", refs)
        if not dependents:
            result.no_row += 1

    def _route_pull_request(self, result, notice):
        pr_id = int(notice.payload.get("id") or 0)
        pr = self._row(
            "SELECT * FROM standing_pull_requests WHERE id = %s",
            (pr_id,))
        if pr is None:
            result.no_row += 1
            return
        repo = f"{pr['repo_owner']}/{pr['repo_name']}"
        ref = f"{pr['repo_name']}#{pr['number']}"
        version = self._version("pull_requests", pr_id)
        source = f"pull_requests:{pr_id}:{pr['state']}:{version}"
        if pr["state"] == "merged" and pr["worker_id"] is not None:
            worker = self._row(
                "SELECT name, desk_name FROM standing_workers"
                " WHERE id = %s",
                (pr["worker_id"],),
            )
            if worker is not None:
                self._deliver(
                    result, worker["desk_name"], "board.pr",
                    f"{ref}: merged",
                    {"pr_ref": ref, "agent": worker["name"],
                     "join": "claims-derivation",
                     "source_key": source})
                return
        desk = self._owning_desk(pr["repository_id"])
        refs = {"pr_ref": ref, "join": "owning-desk",
                "source_key": source}
        if pr["state"] == "merged":
            refs["routed"] = "no-holder"
            refs["join"] = "no-holder-fallback"
        self._deliver(
            result, desk, "board.pr",
            f"{ref}: {pr['state']}", refs)

    # -- the cycle --

    def _act(self, notices, dead):
        # The grain is the notice (GR #2867): each
        # notice's routing runs in its own transaction,
        # so a cycle resting mid-batch holds no lock
        # past the notice it stands on. The refusal a
        # notice earns is recorded against the pass's
        # result inside its transaction's span, exactly
        # as the pass-long form recorded it.
        result = RouteResult(dead_letters=list(dead))
        for notice in notices:
            self._transact(
                lambda notice=notice: self._route(result, notice))
        return result

    def _route(self, result, notice):
        """One notice's routing, in its own transaction:
        the class the notice names, dispatched; a
        refused route recorded, not raised."""
        try:
            if notice.channel == CLAIMS:
                self._route_claim(result, notice)
            elif notice.payload.get("table") == "issues":
                self._route_issue(result, notice)
            elif notice.payload.get("table") == "pull_requests":
                self._route_pull_request(result, notice)
            else:
                result.no_row += 1
        except BoardRouteRefused as refusal:
            result.refusals.append(str(refusal))

from __future__ import annotations
from ..envelope import Event, format_ts, make_event
from .vocabulary import ORCHESTRATOR, PRINCIPAL


class RouterGpu:
    def _on_gpu_job_started(self, event: Event, now: float) -> None:
        self._gpu_idle_signaled = False
        self._emit("gpu.started", ORCHESTRATOR,
                   f"GPU tenant: job {event.refs.get('job_id')} started "
                   f"({event.refs.get('issue') or ''}, {format_ts(event.occurred_at)})",
                   dict(event.refs), event.type, event.occurred_at, now)

    def _on_gpu_job_finished(self, event: Event, now: float) -> None:
        self._after_gpu_finish(event, now, failed=False)

    def _on_gpu_job_failed(self, event: Event, now: float) -> None:
        self._emit("gpu.finished", ORCHESTRATOR,
                   f"Queue job {event.refs.get('job_id')} FAILED — a queue defect, signaled at once "
                   f"({format_ts(now)})",
                   dict(event.refs), event.type, event.occurred_at, now)
        self._after_gpu_finish(event, now, failed=True)

    def _after_gpu_finish(self, event: Event, now: float, *, failed: bool) -> None:
        self._gpu_finish_at = event.occurred_at
        # The vacancy is signaled by this finish; a tenant-idle edge
        # for the same vacancy (same poll batch) must not signal it
        # a second time.
        self._gpu_idle_signaled = True
        # The successor, in order of authority: the feeder's own
        # staged-next, carried on the terminal event by the adapter
        # of record; then this deployment's desk-staged productive
        # work (staged for the channel, not yet in the feeder).
        staged_next = event.refs.get("staged_next")
        desk_staged = [j for j in self.staging_provider() if j.kind == "productive"]
        if staged_next:
            self._emit("gpu.finished", ORCHESTRATOR,
                       f"GPU job {event.refs.get('job_id')} {'failed' if failed else 'finished'}; "
                       f"next productive job staged in the feeder: {staged_next} — submission "
                       f"packet prepared (notify-only) ({format_ts(now)})",
                       {**event.refs, "next_job": staged_next}, event.type, event.occurred_at, now,
                       packet={"action": "submit_queue_job", "job": staged_next})
        elif desk_staged:
            nxt = desk_staged[0]
            self._emit("gpu.finished", ORCHESTRATOR,
                       f"GPU job {event.refs.get('job_id')} {'failed' if failed else 'finished'}; "
                       f"next productive job desk-staged: {nxt.id} ({nxt.issue_ref}) — submission "
                       f"packet prepared (notify-only) ({format_ts(now)})",
                       {**event.refs, "next_job": nxt.id}, event.type, event.occurred_at, now,
                       packet={"action": "submit_queue_job", "job": nxt.id, "issue_ref": nxt.issue_ref})
        else:
            owner = event.refs.get("staging_owner")
            naming = (f"staging owner: {owner}"
                      if owner else
                      "no staging owner stands named on the event")
            self._emit("gpu.finished", ORCHESTRATOR,
                       f"GPU job {event.refs.get('job_id')} {'failed' if failed else 'finished'} and NO "
                       f"productive successor is staged — the channel is about to idle; "
                       f"{naming} ({format_ts(now)})",
                       dict(event.refs), event.type, event.occurred_at, now)

    def _on_gpu_job_repeating(self, event: Event, now: float) -> None:
        self._emit("gpu.finished", ORCHESTRATOR,
                   f"Queue job {event.refs.get('job_id')} is running again after a "
                   f"{event.refs.get('prior_result_status')} finish — the restart-loop wedge, "
                   f"a queue defect ({format_ts(now)})",
                   dict(event.refs), event.type, event.occurred_at, now)

    def _on_gpu_tenant_idle(self, event: Event, now: float) -> None:
        if self._gpu_idle_signaled:
            return  # this vacancy was already signaled by its finish
        self._gpu_idle_signaled = True
        staged = [j for j in self.staging_provider() if j.kind == "productive"]
        owner = event.refs.get("staging_owner")
        naming = (f" Productive work stands desk-staged ({staged[0].issue_ref}) — submit it."
                  if staged else
                  (f" No productive successor is staged; staging owner: {owner}."
                   if owner else
                   " No productive successor is staged."))
        self._emit("gpu.finished", ORCHESTRATOR,
                   f"GPU tenant idle: no job running, none pending, none staged.{naming} "
                   f"({format_ts(now)})",
                   dict(event.refs), event.type, event.occurred_at, now)

    def _on_gpu_tenant_verification_only(self, event: Event, now: float) -> None:
        self._emit("gpu.queued", ORCHESTRATOR,
                   f"GPU tenant busy only with verification (job {event.refs.get('tenant_job')}) "
                   f"while productive work waits ({event.refs.get('waiting_issue') or event.refs.get('waiting_job')}) "
                   f"— the ordering problem, named while it stands ({format_ts(now)})",
                   dict(event.refs), event.type, event.occurred_at, now)

    def _on_gate_changed(self, event: Event, now: float) -> None:
        # Two carriers share this type: the registry adapter (a
        # gate's state changed: refs gate/from/to) and the GitHub
        # adapter (a gate label changed on an issue's face).
        if "to" in event.refs:
            to = event.refs.get("to")
            receivers = ORCHESTRATOR
            summary = (f"Gate {event.refs.get('gate')} {event.refs.get('from')} → {to} "
                       f"({format_ts(event.occurred_at)} via the registry)")
            if to == "released":
                receivers = PRINCIPAL
                summary += " — held work whose gate this was can move on its on-gate-release trigger."
            self._emit("gate.changed", receivers, summary, dict(event.refs), event.type, event.occurred_at, now)
            return
        self._emit("gate.changed", ORCHESTRATOR,
                   f"Gate label changed on {event.repo}#{event.refs.get('issue')}: "
                   f"{event.summary} ({format_ts(event.occurred_at)} via {event.ingress})",
                   dict(event.refs), event.type, event.occurred_at, now)

    def _on_flag_raised(self, event: Event, now: float) -> None:
        if event.refs.get("principal_flag"):
            self._flag_age_signaled.setdefault(str(event.refs.get("flag")), set())
            self._emit("flag", self.flag_receiver,
                       f"The Author's flag {event.refs.get('flag')} raised on "
                       f"{event.refs.get('subject')} ({format_ts(event.occurred_at)}) — ingestion starts now",
                       dict(event.refs), event.type, event.occurred_at, now)

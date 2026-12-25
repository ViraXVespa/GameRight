from __future__ import annotations
from .desks import HOUSE_DESKS, _SHADE_STEPS
from .lifecycle import gpu_channel
from .vocabulary import norm_type, ts_ms, type_class


class FoldFinish:
    # -- the standing-state post-pass ------------------------------
    @staticmethod
    def _item_board_closed(item: dict | None) -> bool:
        if item is None:
            return False
        if item.get("pr_state") in ("merged", "closed"):
            return True
        work = item.get("work_latest")
        return bool(work and norm_type(work.get("type")) == "issue closed")

    def _job_item_stands(self, item: dict) -> bool:
        key = str(item.get("key") or "")
        job_key = key[4:] if key.startswith("job:") else key
        job = self.gpu_jobs.get(job_key)
        if job is not None:
            return job.get("status") in ("queued", "running")
        latest = item.get("latest") or {}
        return type_class(latest.get("type")) != "terminal"

    def finish(self) -> None:
        for w in self.workers.values():
            w["items"] = []
        for item in self.items.values():
            if item["worker"] and item["desk"]:
                w = self._worker_of(item["desk"], item["worker"])
                w["items"].append(item)
                if not w["last"] or \
                        item["latest"]["occurred_at"] > w["last"]:
                    w["last"] = item["latest"]["occurred_at"]
        # The open set: a worker stands only while its work is
        # in hand — a started lifecycle its finished has not
        # matched, or a queue job still open. The standing is
        # kept in two kinds (GR #1365): a desk worker's — a
        # lifecycle the desk's own movement opened (a ref-less
        # lifecycle, or one keyed by an item that is not a
        # queue job) — and a job holder's, whose standing
        # comes only from queue jobs (the queue adapter's
        # events carry the job's submitter as their worker:
        # the feeder, a machinery job, a seat's spill — job
        # identities, not desk seats). The header's count is
        # the desk workers alone; the record keeps the two
        # sets distinct so no consumer re-folds them.
        for w in self.workers.values():
            w["open"] = False
            w["job_holder"] = False
            w["open_item"] = None
            w["stated_phase"] = ""
            w["stated_door"] = ""
            w["readonly"] = False
            w["flag_stop"] = None
            open_item = None
            open_at = -1.0
            phase_at = -1.0
            door_at = -1.0
            ro_at = -1.0
            desk_open = False
            job_open = False
            for lk, lc in w["lifecycles"].items():
                if lc["last"] != "worker started":
                    continue
                it = self.items.get(lk)
                if self._item_board_closed(it):
                    continue
                if not lk or it is None or it["kind"] != "job":
                    desk_open = True
                elif not self._job_item_stands(it):
                    continue
                else:
                    job_open = True
                w["open"] = True
                if lc["phase"] and lc["at"] >= phase_at:
                    phase_at = lc["at"]
                    w["stated_phase"] = lc["phase"]
                if lc["door"] and lc["at"] >= door_at:
                    door_at = lc["at"]
                    w["stated_door"] = lc["door"]
                # The worker's read-only standing (GR
                # #1455), in the phase's own form: the
                # newest open lifecycle's standing stands —
                # a standing on a closed lifecycle is
                # history, as a phase there is.
                if lc["at"] >= ro_at:
                    ro_at = lc["at"]
                    w["readonly"] = bool(lc.get("readonly"))
                if it is not None and \
                        ts_ms(it["latest"]["occurred_at"]) >= open_at:
                    open_at = ts_ms(it["latest"]["occurred_at"])
                    open_item = it
                elif open_item is None:
                    open_item = it
                # The flag stop (GR #1693): the newest stop
                # standing on an open lifecycle is the
                # worker's standing stop. A stop on a closed
                # lifecycle is history, as a phase there is.
                flag = lc.get("flag")
                if flag is not None and (
                        w["flag_stop"] is None
                        or (flag.get("at") or 0)
                        >= (w["flag_stop"].get("at") or 0)):
                    w["flag_stop"] = flag
            if w["flag_stop"] is None:
                # The loose stop: a stop whose seat's start
                # never landed stands on the worker itself,
                # open or not — not working, not vanished.
                w["flag_stop"] = w.get("flag_loose")
            for item in w["items"]:
                if item["kind"] == "job" and self._job_item_stands(item):
                    w["open"] = True
                    job_open = True
                    if ts_ms(item["latest"]["occurred_at"]) >= open_at:
                        open_at = ts_ms(item["latest"]["occurred_at"])
                        open_item = item
            w["job_holder"] = bool(w["open"] and job_open
                                   and not desk_open)
            w["open_item"] = open_item
        # The population's complement (GR #1436): a name
        # outside the declared population stands as a desk
        # only on a desk worker's standing — a worker
        # carrying a lifecycle, the desk's own movement's
        # form (GR #1323's automatic presence: a foreign
        # desk present from its activity). A name carried
        # by no worker at all, or only by job holders —
        # machinery, whose standing is the chain's, and
        # specimens — keys no desk: its workers keep their
        # records under their own name and stand in no
        # desk's list, and its name leaves the desk set
        # here, before the shades are dealt.
        for name in [n for n in self.desks
                     if n not in HOUSE_DESKS]:
            if not any(w["lifecycles"]
                       for w in self.desks[name]["workers"]):
                del self.desks[name]
        for d in self.desks.values():
            for i, w in enumerate(d["workers"]):
                w["shade"] = _SHADE_STEPS[i % len(_SHADE_STEPS)]
            for w in d["workers"]:
                if w["last"] and (not d["last"] or w["last"] > d["last"]):
                    d["last"] = w["last"]
        # The channel's standing read is the same derivation
        # the standing rows report (gpu_channel).
        tenant, staged, rest, held = gpu_channel(
            self.gpu_jobs, self.gpu_read)
        self.gpu = {"jobs": self.gpu_jobs, "tenant": tenant,
                    "staged": staged, "idle": self.gpu_idle,
                    "rest": rest, "held": held}

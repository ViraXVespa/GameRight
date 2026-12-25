from __future__ import annotations
from .vocabulary import TRACKED_FIRING_OUTCOMES, _COMMENTS, _WORKER_CLOSE, norm_type, ts_ms
from .desks import _short_repo, desk_for, item_ref, item_title
from .lifecycle import note_gpu


class FoldAdd:
    # -- one event -------------------------------------------------
    def add(self, e: dict) -> None:
        self.gpu_idle, self.gpu_read = note_gpu(
            self.gpu_jobs, self.gpu_alias,
            self.gpu_idle, self.gpu_read, e)
        # The triggers' evidence rides the same pass — the
        # failure population only (GR #1728): a successful
        # firing's receipt stands in the journal as history
        # and is not folded; the tracked evidence is the
        # failed firings, the actionable ones.
        if norm_type(e.get("type")) == "trigger fired" and \
                (e.get("refs") or {}).get("trigger"):
            refs = e["refs"]
            outcome = refs.get("outcome") or "delivered"
            if outcome in TRACKED_FIRING_OUTCOMES:
                self.fired.append({
                    "key": refs["trigger"], "repo": e.get("repo") or "",
                    "at": e.get("occurred_at"),
                    "outcome": outcome,
                    "detail": refs.get("detail") or ""})
        # A repo's latest-delivery evidence counts only events
        # a delivery derived (GR #1514): the intake's own
        # receipts carry the webhook ingress too, and a refusal
        # receipt read as a delivery makes a refused delivery
        # stand in the fold as a movement — the receipt stands
        # in the fired evidence above as what it is, and never
        # here.
        if e.get("ingress") == "github-webhook" and \
                norm_type(e.get("type")) != "trigger fired":
            short = _short_repo(e.get("repo") or "")
            ms = ts_ms(e.get("occurred_at"))
            if ms and (short not in self.webhooks or
                       ms >= ts_ms(self.webhooks[short])):
                self.webhooks[short] = e.get("occurred_at")
        if e.get("provenance") == "reported":
            ms = ts_ms(e.get("occurred_at"))
            if ms and (self.reported is None or
                       ms >= ts_ms(self.reported)):
                self.reported = e.get("occurred_at")
        # A direction event is the principal's word, not
        # movement of any item: it folds into no item's state,
        # no desk, and no worker. A facepalm event (#1377,
        # retired whole by #1566 — its kind, its reader, and
        # its page carriage are gone) is named here still
        # because the standing journal's own record carries
        # its past events, and they fold into nothing either:
        # this exclusion is the record's reading rule, not a
        # standing part of the chain.
        if norm_type(e.get("type")) in (
                "principal directed", "principal facepalm"):
            return
        ref = item_ref(e)
        desk = desk_for(e, ref)
        item = None
        if ref is not None:
            item = self.items.get(ref["key"])
            if item is None:
                item = {"key": ref["key"], "repo": ref["repo"],
                        "number": ref["number"], "kind": ref["kind"],
                        "url": ref["url"] or "",
                        "title": ref["title"] or "",
                        "latest": None, "work_latest": None,
                        "pr_state": "", "desk": None, "worker": None,
                        "line": "", "line_source": "",
                        "job_started_min": None}
                self.items[ref["key"]] = item
            item["latest"] = e
            if ref["kind"] == "pr":
                pn = norm_type(e.get("type"))
                if pn in ("pr opened", "pr updated"):
                    item["pr_state"] = "in review"
                elif pn == "pr merged":
                    item["pr_state"] = "merged"
                elif pn == "pr closed":
                    item["pr_state"] = "closed"
            if e.get("line"):
                item["line"] = e["line"]
                item["line_source"] = e.get("line_source") or ""
            if norm_type(e.get("type")) not in _COMMENTS:
                item["work_latest"] = e
            if not item["title"]:
                item["title"] = item_title(e)
            if ref["repo"] and not item["repo"]:
                item["repo"] = ref["repo"]
            if ref["url"] and not item["url"]:
                item["url"] = ref["url"]
            if norm_type(e.get("type")) == "job started":
                at = ts_ms(e.get("occurred_at"))
                if item["job_started_min"] is None or \
                        at < item["job_started_min"]:
                    item["job_started_min"] = at
            if norm_type(e.get("type")) == "claim released":
                item["worker"] = None
            elif e.get("worker"):
                item["worker"] = e["worker"]
            if desk and (e.get("worker") or not item["worker"]):
                item["desk"] = desk
        if desk:
            d = self._desk_of(desk)
            if not d["last"] or e.get("occurred_at") > d["last"]:
                d["last"] = e.get("occurred_at")
        if e.get("worker") and desk:
            w = self._worker_of(desk, e["worker"])
            w["direct"].append(e)
            if e.get("ingress") == "runtime":
                w["runtime_seen"] = True
            n = norm_type(e.get("type"))
            if n in ("worker heartbeat missed", "worker died"):
                w["runtime_dead"] = True
            if not w["last"] or e.get("occurred_at") > w["last"]:
                w["last"] = e.get("occurred_at")
            if n == "worker started" or n in _WORKER_CLOSE:
                self._lifecycle(w, ref, e, n)
            if n in ("worker flag stopped", "worker flag cleared"):
                self._flag(w, ref, e, n)

    def _flag(self, w: dict, ref: dict | None, e: dict, n: str) -> None:
        # The flag stop (GR #1693): a stop lands on the
        # lifecycle it interrupted — the one its item keys,
        # with the lifecycle matching's own adoption of a
        # standing ref-less lifecycle, or, carrying no item,
        # the standing lifecycle with the latest movement.
        # A stop whose seat carries no standing lifecycle at
        # all stands loose on the worker: the start never
        # landed, which is the silence this state exists to
        # name, not a reason to drop the stop. A second stop
        # over a standing one replaces it — the record names
        # the stop the seat stands under now. A clearance
        # closes the worker's stop whole, on whichever
        # lifecycle carries it.
        lifecycles = w["lifecycles"]
        lk = ref["key"] if ref else ""
        if lk and "" in lifecycles:
            loose = lifecycles[""]
            if loose["last"] == "worker started" and lk not in lifecycles:
                lifecycles[lk] = loose
                del lifecycles[""]
        if n == "worker flag cleared":
            for lc in lifecycles.values():
                lc.pop("flag", None)
            w["flag_loose"] = None
            return
        refs = e.get("refs") or {}
        flag = {"species": str(refs.get("species") or ""),
                "act": str(refs.get("act_blocked") or ""),
                "tree": str(refs.get("tree") or ""),
                "at": e.get("occurred_at")}
        target = lifecycles.get(lk) if lk else None
        if target is None or target["last"] != "worker started":
            target = None
            target_at = -1.0
            for lc in lifecycles.values():
                if lc["last"] == "worker started" and lc["at"] >= target_at:
                    target, target_at = lc, lc["at"]
        if target is not None:
            target["flag"] = flag
        else:
            w["flag_loose"] = flag

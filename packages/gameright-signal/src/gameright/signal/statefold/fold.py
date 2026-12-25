from __future__ import annotations
from .desks import HOUSE_DESKS, desk_name, desk_style
from .fold_add import FoldAdd
from .fold_finish import FoldFinish
from .fold_lifecycle import FoldLifecycle


class Fold(FoldAdd, FoldFinish, FoldLifecycle):
    """The page's fold, run host-side over served events in
    the page's own order (occurred_at, then seq). ``add``
    carries one event; ``finish`` runs the standing-state
    post-pass (the open set, the shades, the channel's read)
    and is idempotent, so a series snapshot may finish the
    same fold at each sample and read the counts."""

    def __init__(self) -> None:
        self.items: dict[str, dict] = {}
        # The desks stand seeded from the declared
        # population (GR #1436): every desk of the house
        # stands in the fold from its construction, working
        # or not, and no event keys another.
        self.desks: dict[str, dict] = {
            name: {"name": name, "style": desk_style(name),
                   "workers": [], "last": None}
            for name in HOUSE_DESKS}
        self.workers: dict[str, dict] = {}
        self.gpu_jobs: dict[str, dict] = {}
        self.gpu_alias: dict[str, str] = {}
        self.gpu_idle: dict | None = None
        self.gpu_read: dict | None = None
        self.gpu: dict = {"jobs": self.gpu_jobs, "tenant": None,
                          "staged": [], "idle": None,
                          "rest": True, "held": False}
        # The triggers' evidence (#1173/#1246), accumulated in
        # the fold's own pass: the failed firing events (the
        # tracked population, GR #1728), the latest webhook
        # delivery per repo, the latest reported event
        # (the emit route's payload evidence).
        self.fired: list[dict] = []
        self.webhooks: dict[str, object] = {}
        self.reported = None

    # -- the fold's own constructors ------------------------------
    def _desk_of(self, name: str) -> dict:
        desk = self.desks.get(name)
        if desk is None:
            desk = {"name": name, "style": desk_style(name),
                    "workers": [], "last": None}
            self.desks[name] = desk
        return desk

    def _worker_of(self, desk_name: str, worker_name: str) -> dict:
        key = desk_name + "|" + worker_name
        worker = self.workers.get(key)
        if worker is None:
            worker = {"key": key, "desk": desk_name,
                      "name": worker_name, "items": [], "direct": [],
                      "last": None, "shade": 0, "lifecycles": {},
                      "open": False, "open_item": None,
                      "stated_phase": "", "stated_door": "",
                      "readonly": False,
                      "runtime_dead": False, "runtime_seen": False,
                      "flag_loose": None, "flag_stop": None}
            self.workers[key] = worker
            self._desk_of(desk_name)["workers"].append(worker)
        return worker


    # -- reads over the finished fold -------------------------------
    def counts(self) -> dict:
        """The monitors' counts as the page's countsAt reads
        them from a finished fold: the desks are the house's
        declared population (GR #1436) — every desk of the
        house stands, working or not — plus any foreign
        desk standing on its workers' lifecycles (GR #1323),
        so the count is the desk set the record carries and
        the drawing reads the same set — beside the open
        set of desk workers and the open
        job holders (GR #1365): the header's worker count
        is the desk workers alone, and the two sets stand
        distinct in the record. The worker figures read the
        fold's workers whole, a desk's list or none: a
        worker under a name the population does not carry
        counts as it stands, it simply stands in no desk.
        These are the structural counts; the standing
        record's stale aging (the workers a silence has
        aged out of the running figure, GR #1365) and its
        flag-stop figure (the workers a flag has stopped
        out of the running figure, GR #1693) are applied
        over them at build_record, the record's own tense
        — the series and the point read keep this form."""
        workers = sum(1 for w in self.workers.values()
                      if w["open"] and not w["job_holder"])
        holders = sum(1 for w in self.workers.values()
                      if w["open"] and w["job_holder"])
        return {"desks": len(self.desks), "workers": workers,
                "jobHolders": holders}

    def trigger_evidence(self) -> dict:
        """The triggers' latest records in the page's own
        evidence shape: the failed firings (the tracked
        population, GR #1728), the latest webhook delivery per
        short repo, the latest reported event — the three
        payload evidences triggerFiring reads."""
        return {"fired": list(self.fired),
                "webhooks": dict(self.webhooks),
                "reported": self.reported}

"""The state fold (GR #1260): the journal's host computes the
standing state the signal page renders, and serves the state —
not the whole journal.

The page's question (the Author, 2026-12-18 17:33 CST: "Why
do you need all of the events?") and her diagnosis (17:36 CST:
the monitor widgets were set for forever instead of the past
10 minutes or so, until expanded) named the shape: everything
the page renders is current state (the latest standing record
per subject) or a bounded aggregate (the movement figures'
hour and day, the monitors' series) — nothing renders the
event stream itself beyond the travellers a movement rides in
on. So the fold that used to run in the page over the whole
24-hour window runs here, on the host that holds the journal,
and the page's first answer is the fold's output: desks, the
open set of workers with their standing records, the GPU
tenant and staged jobs, the triggers' latest records, the
standing items, the figures, and the monitors' default series
(the last 10 minutes, 41 points at 15-second spacing).
Expansion reaches the standing 24-hour window on demand as
computed points (97 at 15-minute spacing) plus a point query
for the scrub's exact read — points and counts, never events.
Staying current costs a patch: the subjects whose standing
record changed since the reader's cursor, the removals, the
fresh figures and series, and the small transient list (the
new movements themselves, for the travellers).

This module is a faithful port of the page's fold (the
generated page in tools/showcase.py) — the same lifecycle
matching (#1222), the same GPU aliasing (#1179), the same
desk naming and shades, the same open set — run over the
served events (``served_event`` below is the one served
shape: the envelope's fields with the line derivation's
fields standing in place of the stored authored field).
The parity fixture in the test suites holds the two folds
to the same output on the same corpus, view by view, so a
divergence fails loudly instead of drifting.

The legacy whole-feed life stands in publish.py untouched:
an endpoint that does not serve this state form is read by
the page in Batch A's staged/delta form, exactly as before.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone

from .envelope import Event
from .lines import served_fields

STATE_ENVELOPE = "signaling-state/1"

#: The firing outcomes the standing triggers evidence tracks
#: (GR #1728, the receipts rule): the failed ones — refused
#: (the firing could not run or was refused) and failed (the
#: firing ran and errored). A successful firing's receipt
#: (delivered, quiet, latched — and a receipt naming no
#: outcome, which reads as delivered) stands in the journal
#: as history and folds into no standing evidence: the
#: tracked population is the actionable one. The state
#: view's fired leg carries the same pair in its own form.
TRACKED_FIRING_OUTCOMES = frozenset({"refused", "failed"})

# The monitors' derived windows (the derivation on #1260's
# face): the default series reads the last 10 minutes — 41
# points at 15-second spacing, the span the page's own code
# already padded a young window to — and the expansion reads
# the standing 24-hour window as 97 points at 15-minute
# spacing.
DEFAULT_SERIES_SPAN_MS = 10 * 60 * 1000
DEFAULT_SERIES_POINTS = 41
LONG_SERIES_SPAN_MS = 24 * 60 * 60 * 1000
LONG_SERIES_POINTS = 97

FIG_HOUR_MS = 60 * 60 * 1000
FIG_DAY_MS = 24 * FIG_HOUR_MS

#: The stale age (GR #1365): an open desk worker whose last
#: movement stands more than this many seconds behind the
#: record's head moment — the latest movement the folded
#: window carries — no longer counts as running. It stands
#: in the record marked stale, visibly aged on the page,
#: and the counts carry it beside the running figure
#: (``workersStale``), never inside it. The weighing: the
#: longest silence a live seat in the journal has shown
#: between its own movements is some forty minutes
#: (measured over the 2026-12-19 window, seat by seat);
#: two hours stands three times that, and the witness
#: finding's entries stood nine to eleven hours. A shorter
#: age would age real work mid-flight; a longer one repeats
#: the finding. The age is the count's backstop, not a
#: verdict on the seat: the workerset family's flag (GR
#: #1285, its grace minutes with the runtime's own record
#: behind it) remains the reconciliation path for the entry
#: itself, and a movement landing on a stale worker un-ages
#: it in the next record — the mark is a read of the
#: present, never a sentence on the past.
STALE_AGE_SECONDS = 7200.0
#: The movement figures' counted kinds, in the page's own
#: order (FIG_KINDS in the page): each entry is the list of
#: normalized types the figure counts.
FIG_KIND_TYPES = (
    ("issue opened",),
    ("pr opened",),
    ("pr merged",),
    ("worker started",),
    ("worker finished",),
)


def served_event(event: Event, seq: int | None = None) -> dict:
    """One event as a served item: the envelope's fields, with
    the derivation's viewer-line fields standing in place of
    the stored authored field. An item that carries a line
    carries ``line`` and ``line_source``; an item that carries
    none carries neither — the stored envelope's bare ``line``
    field (the authored input, empty for most events) is an
    intake shape, not a served one. Where the serving read
    knows the event's journal sequence it rides as ``seq`` —
    the cursor the delta gather stands on (GR #1223); a read
    that cannot name one (the tail route's shape is its own)
    serves none."""
    data = event.to_dict()
    fields = served_fields(event)
    if fields:
        data.update(fields)
    else:
        data.pop("line", None)
    if not data.get("label"):
        data.pop("label", None)
    if not data.get("phase"):
        data.pop("phase", None)
    if not data.get("door"):
        data.pop("door", None)
    if seq is not None:
        data["seq"] = seq
    return data


# ------------------------------------------------------------------
# The page's helpers, ported. Each mirrors its namesake in the
# generated page exactly; the parity fixture is the contract
# that they stay mirrors.
# ------------------------------------------------------------------

def ts_ms(value) -> float:
    """The page's tsMs: epoch seconds become milliseconds; an
    ISO string parses; an unparseable value is 0."""
    if isinstance(value, bool):
        return 0.0
    if isinstance(value, (int, float)):
        return float(value) * 1000.0
    if isinstance(value, str):
        text = value.strip()
        try:
            parsed = datetime.fromisoformat(
                text.replace("Z", "+00:00") if text.endswith("Z") else text)
        except ValueError:
            return 0.0
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.timestamp() * 1000.0
    return 0.0


def norm_type(t) -> str:
    """The page's normType: lowercased, dot/underscore runs
    become spaces, and a leading "gpu " (the channel's prefix,
    not the movement's) reads past."""
    n = re.sub(r"[._]+", " ", str(t or "").lower()).strip()
    if n.startswith("gpu "):
        n = n[4:]
    return n


_MOVING = {"claim taken", "worker started", "pr opened",
           "pr updated", "job started", "issue opened",
           "issue reopened", "author commented",
           "principal commented", "comment created"}
_WAITING = {"job queued", "pr green", "gate changed",
            "question deadline", "stall"}
_BLOCKED = {"ci red", "pr ci red", "pr conflicted",
            "worker died", "flag raised", "duplicate detected",
            "proofless closure", "system unhealthy",
            "worker flag stopped"}
_TERMINAL = {"pr merged", "pr closed", "worker finished",
             "worker departed",
             "job finished", "job failed", "job retracted",
             "issue closed"}
#: A departure closes the same lifecycle a finish closes.
#: The stored kind stays ``worker departed``.
_WORKER_CLOSE = frozenset({"worker finished", "worker departed"})
_COMMENTS = {"comment created", "author commented",
             "principal commented"}


def type_class(t) -> str:
    n = norm_type(t)
    if n in _MOVING:
        return "move"
    if n in _WAITING:
        return "wait"
    if n in _BLOCKED:
        return "blocked"
    if n in _TERMINAL:
        return "terminal"
    if n == "claim released":
        return "released"
    return "move"


_DESK_TABLE = (
    (re.compile(r"orchestrator|main", re.IGNORECASE),
     "Orchestrator", 45, 72, 46, "circle"),
    (re.compile(r"depthdriver|\bhq\b", re.IGNORECASE),
     "DepthDriver", 18, 82, 46, "square"),
    (re.compile(r"gameright", re.IGNORECASE),
     "GameRight", 152, 52, 40, "square"),
    (re.compile(r"whatdwellsbelow|wdb", re.IGNORECASE),
     "WhatDwellsBelow", 252, 45, 62, "square"),
    (re.compile(r"market", re.IGNORECASE),
     "Marketing", 332, 52, 52, "square"),
    (re.compile(r"critic", re.IGNORECASE),
     "The Critic", 210, 62, 48, "square"),
    (re.compile(r"street", re.IGNORECASE),
     "Man on the Street", 220, 10, 62, "square"),
    (re.compile(r"grok", re.IGNORECASE),
     "Grok", 184, 72, 36, "square"),
)
_SPARE_HUES = (96, 282, 24, 198, 348, 130)
_SHADE_STEPS = (58, 42, 68, 32, 50, 74)
_PHASES = ("gather", "understand", "implement", "prove")

_REPO_DESKS = {
    "DepthDriver": "DepthDriver",
    "GameRight": "GameRight",
    "WhatDwellsBelow": "WhatDwellsBelow",
}

#: The desk names the record carried before the naming rule
#: (GR #1367): the desks' names are their repos' names, and
#: "HQ"/"hub" retire. The journal is append-only — historical
#: events keep the stamps their sources wrote — so the fold
#: reads a retired stamp as the standing name, and one desk
#: never stands as two. "Orchestrator" is the same seam from
#: the other side: the root's desk is Main Chat, and an
#: emission keyed by the root's role name folds to it.
_DESK_ALIASES = {
    "DepthDriver HQ": "DepthDriver",
    "WDB hub": "WhatDwellsBelow",
    "WhatDwellsBelow hub": "WhatDwellsBelow",
    "Orchestrator": "Main Chat",
}

#: The house's desks (GR #1436): the desks with chats in
#: the house, as the reader's census stands them. The
#: population is declared, never derived — a desk stands
#: in the record because it exists, not because the
#: window's activity happened to name it. A name the
#: population does not carry stands as a desk only on a
#: desk worker's standing (GR #1323's automatic presence,
#: applied in the fold's finish): machinery and specimen
#: names, carried by no lifecycle, key no desk at all —
#: their workers fold under their own name and stand in
#: no desk's list. A new desk joins the house by joining
#: this declaration.
HOUSE_DESKS = (
    "Main Chat", "DepthDriver", "GameRight", "WhatDwellsBelow",
    "Marketing", "Cutter", "The Critic", "Man on the Street",
    "Isekai",
)


def desk_name(name):
    """A desk name as the fold keeps it: a retired stamp
    read as its standing name, any other name as written."""
    if not name:
        return name
    return _DESK_ALIASES.get(name, name)


def desk_style(name: str) -> dict:
    """The page's deskStyle: the naming table's colour and
    shape for a desk, or a spare hue by the name's hash for a
    desk the table does not know."""
    for i, (pattern, label, h, s, l, shape) in enumerate(_DESK_TABLE):
        if pattern.search(name):
            return {"label": label, "h": h, "s": s, "l": l,
                    "shape": shape, "ord": i}
    hashed = 0
    for ch in name:
        hashed = (hashed * 31 + ord(ch)) & 0xFFFFFFFF
    return {"label": name, "h": _SPARE_HUES[hashed % len(_SPARE_HUES)],
            "s": 45, "l": 48, "shape": "square", "ord": len(_DESK_TABLE)}


def _short_repo(repo) -> str:
    s = str(repo or "")
    return s.rsplit("/", 1)[-1] if "/" in s else s


def _repo_desk(repo):
    return _REPO_DESKS.get(_short_repo(repo))


def _js_parse_int(text) -> int | None:
    """JS parseInt over a string: the leading integer, or
    None where no digits lead (NaN)."""
    match = re.match(r"\s*[+-]?\d+", str(text))
    if not match:
        return None
    try:
        return int(match.group(0))
    except ValueError:
        return None


def item_ref(e: dict) -> dict | None:
    """The page's itemRef: an event's item, read from the
    envelope's refs in the shapes the journal's adapters
    serve — a queue job by its job_id (keyed by its feeder
    entry where a movement carries one, #1179), a worker
    emission's issue_ref, a GitHub PR or issue by number."""
    r = e.get("refs") or {}
    if r.get("job_id"):
        issue = r.get("issue")
        has_ref = isinstance(issue, str) and issue.find("#") > 0
        iss = issue.split("#")[0] if has_ref else ""
        inum = _js_parse_int(issue.split("#")[1]) if has_ref else None
        return {"kind": "job",
                "key": "job:" + str(r.get("feeder_entry") or r["job_id"]),
                "repo": iss, "number": inum if inum else None,
                "url": "", "title": r.get("job_title") or ""}
    issue_ref = r.get("issue_ref")
    if isinstance(issue_ref, str) and issue_ref.find("#") > 0:
        repo = issue_ref.split("#")[0]
        number = _js_parse_int(issue_ref.split("#")[1])
        if repo and number:
            return {"kind": "issue", "key": f"{repo}#{number}",
                    "repo": repo, "number": number,
                    "url": ("https://github.com/ViraXVespa/" + repo +
                            "/issues/" + str(number)), "title": ""}
    pr = r.get("pr")
    if isinstance(pr, (int, float)) and not isinstance(pr, bool):
        repo = _short_repo(e.get("repo"))
        return {"kind": "pr", "key": f"{repo}#{pr}", "repo": repo,
                "number": pr, "url": r.get("url") or "", "title": ""}
    issue_num = r.get("issue")
    if isinstance(issue_num, (int, float)) and not isinstance(issue_num, bool):
        repo = _short_repo(e.get("repo"))
        return {"kind": "issue", "key": f"{repo}#{issue_num}",
                "repo": repo, "number": issue_num,
                "url": r.get("url") or "", "title": ""}
    return None


_TITLE_HEAD = re.compile(r"^(Issue|PR) #\d+ ")
_TITLE_OPENED = re.compile(r"^[^ ]+#\d+ (PR |Issue )?opened: (.+)$")


def item_title(e: dict) -> str:
    """The page's itemTitle: the item's name from the movement
    that opened it — a headed summary's tail, or the webhook
    adapter's opening form's tail."""
    s = str(e.get("summary") or "")
    if _TITLE_HEAD.match(s) and " — " in s:
        return s[s.index(" — ") + 3:]
    opened = _TITLE_OPENED.match(s)
    if opened:
        return opened.group(2)
    return ""


def desk_for(e: dict, ref: dict | None):
    """The page's deskFor: the event's own sub_contact first,
    then the repo its refs or its repo field names. A stamp
    in a retired name reads as the standing name (GR #1367),
    so history and fresh emissions keep one desk."""
    if e.get("sub_contact"):
        return desk_name(e["sub_contact"])
    if ref and ref.get("repo"):
        return _repo_desk(ref["repo"])
    if e.get("repo"):
        return _repo_desk(e["repo"])
    iss = (e.get("refs") or {}).get("issue")
    if isinstance(iss, str) and iss.find("#") > 0:
        return _repo_desk(iss.split("#")[0])
    return None


# ------------------------------------------------------------------
# The fold itself.
# ------------------------------------------------------------------

class LifecycleBook:
    """One worker's lifecycles under the fold's matching
    (#1222), kept as a standalone book (GR #1419).

    The fold's ``_lifecycle`` is the same rules over its own
    worker record; this book is those rules with no fold
    around them, for a reader that holds one worker's
    movements and must judge the next one in the act — the
    publish intake judging a finish against the starts the
    journal already holds. ``apply`` carries one movement
    (its item key — ``""`` for a ref-less movement — its
    normalized kind, and its moment) and returns the
    movement's reading: the key it landed on, and for a
    finish, whether a start stood open under the key it
    landed on at its moment, and the form of its failure
    where none stood:

    - ``mis-keyed`` — a start stands open under another key:
      the finish was keyed away from its own start.
    - ``duplicate`` — the key's lifecycle already finished:
      a second finish for a closed lifecycle.
    - ``orphan`` — no lifecycle stands under the key at all.

    The adoption rules are the fold's: a keyed movement
    adopts a standing ref-less lifecycle, and a ref-less
    finish closes the worker's latest standing lifecycle.
    """

    def __init__(self) -> None:
        self.lifecycles: dict[str, dict] = {}

    def apply(self, lk: str, n: str, at: float) -> dict:
        lifecycles = self.lifecycles
        if lk and "" in lifecycles:
            loose = lifecycles[""]
            if loose["last"] == "worker started" and lk not in lifecycles:
                lifecycles[lk] = loose
                del lifecycles[""]
            elif loose["last"] == "worker started" and \
                    n in _WORKER_CLOSE and \
                    lifecycles.get(lk, {}).get("last") != "worker started":
                lk = ""
        if not lk and n in _WORKER_CLOSE:
            standing_key = None
            standing_at = -1.0
            for key, lc in lifecycles.items():
                if lc["last"] == "worker started" and lc["at"] >= standing_at:
                    standing_key, standing_at = key, lc["at"]
            if standing_key is not None:
                lk = standing_key
        prev = lifecycles.get(lk)
        standing = None
        form = None
        if n in _WORKER_CLOSE:
            standing = prev is not None and prev["last"] == "worker started"
            if not standing:
                if any(lc["last"] == "worker started"
                       for lc in lifecycles.values()):
                    form = "mis-keyed"
                elif prev is not None:
                    form = "duplicate"
                else:
                    form = "orphan"
        if prev is None or at >= prev["at"]:
            started_at = prev["startedAt"] if prev else None
            segment_at = prev["segmentAt"] if prev else None
            if n == "worker started":
                if prev is None or prev["last"] in _WORKER_CLOSE:
                    started_at, segment_at = at, at
                else:
                    started_at = started_at if (
                        started_at is not None and started_at < at) else at
                    segment_at = at
            lifecycles[lk] = {
                "last": n, "at": at, "startedAt": started_at,
                "segmentAt": segment_at,
                "phase": prev["phase"] if prev else "",
                "door": prev["door"] if prev else "",
            }
        return {"key": lk, "standing_start": standing, "form": form}

    def open_keys(self) -> list[str]:
        """The keys whose lifecycle stands open in this book."""
        return [k for k, lc in self.lifecycles.items()
                if lc["last"] == "worker started"]


def note_gpu(jobs: dict, alias: dict, idle, read, e: dict):
    """One event's GPU step, the fold's own.

    ``jobs`` and ``alias`` are mutated. The returned idle
    and queue read are what stand after the event. An event
    that is not ``gpu.*`` leaves them unchanged.
    """
    raw_type = str(e.get("type") or "").replace("_", ".")
    if not raw_type.startswith("gpu."):
        return idle, read
    gr = e.get("refs") or {}
    gn = norm_type(e.get("type"))
    if gn == "tenant idle":
        idle = e
    if gn in ("queue unreadable", "queue readable"):
        nxt = {"state": "unreadable"
               if gn == "queue unreadable" else "readable",
               "at": e.get("occurred_at"),
               "summary": e.get("summary") or ""}
        if read is None or ts_ms(nxt["at"]) >= ts_ms(read.get("at")):
            read = nxt
    if gr.get("job_id"):
        _apply_gpu_job(jobs, alias, e, gr)
    return idle, read


def _apply_gpu_job(jobs: dict, alias: dict, e: dict, gr: dict) -> None:
    # One feeder entry is one work across the queue's
    # surfaces (#1179): the entry id is the work's key
    # wherever a movement carries it; an alias learned
    # late moves a job first keyed by its job id onto
    # its entry, field by field.
    jkey = gr.get("feeder_entry") or \
        alias.get(gr["job_id"]) or gr["job_id"]
    if gr.get("feeder_entry"):
        alias[gr["job_id"]] = gr["feeder_entry"]
        if gr["job_id"] != jkey and gr["job_id"] in jobs:
            first = jobs.pop(gr["job_id"])
            if jkey not in jobs:
                jobs[jkey] = first
            else:
                keep = jobs[jkey]
                for k in ("queuedAt", "startedAt", "endedAt"):
                    if keep[k] is None:
                        keep[k] = first[k]
                if first["status"] == "ended" or (
                        first["status"] == "running" and
                        keep["status"] == "queued"):
                    keep["status"] = first["status"]
    job = jobs.get(jkey)
    if job is None:
        job = {"id": jkey, "title": gr.get("job_title") or gr["job_id"],
               "cls": gr.get("job_class") or "",
               "issue": gr.get("issue") or "", "status": "queued",
               "queuedAt": None, "startedAt": None, "endedAt": None,
               "stagedNext": None,
               "feederEntry": gr.get("feeder_entry") or None}
        jobs[jkey] = job
    gn = norm_type(e.get("type"))
    if gr.get("job_title"):
        job["title"] = gr["job_title"]
    if gr.get("job_class"):
        job["cls"] = gr["job_class"]
    if gr.get("issue"):
        job["issue"] = gr["issue"]
    if gr.get("feeder_entry"):
        job["feederEntry"] = gr["feeder_entry"]
    if gr.get("staged_next"):
        job["stagedNext"] = gr["staged_next"]
    if gn == "job queued" and job["status"] == "queued":
        if not job["queuedAt"]:
            job["queuedAt"] = ts_ms(e.get("occurred_at"))
        if gr.get("queue_surface") == "done":
            job["status"] = "finished"
    elif gn == "job started":
        job["status"] = "running"
        job["startedAt"] = ts_ms(e.get("occurred_at"))
    elif gn in ("job finished", "job failed", "job retracted"):
        job["status"] = ("finished" if gn == "job finished"
                         else "failed" if gn == "job failed"
                         else "retracted")
        job["endedAt"] = ts_ms(e.get("occurred_at"))


def gpu_channel(jobs: dict, read) -> tuple:
    """finish()'s channel read over the jobs map.

    The tenant is the running job whose start no finish has
    matched, the latest start winning. Staged jobs are the
    queued set plus the tenant's staged-next where it
    resolves to a job the map carries. An unreadable queue
    read clears the tenant and the staged set and claims
    neither rest nor held.
    """
    tenant = None
    for j in jobs.values():
        if j["status"] == "running" and (
                tenant is None or
                (j["startedAt"] or 0) > (tenant["startedAt"] or 0)):
            tenant = j
    staged = [j for j in jobs.values() if j["status"] == "queued"]
    if tenant is not None and tenant["stagedNext"]:
        for j in jobs.values():
            if (j["id"] == tenant["stagedNext"] or
                    j["feederEntry"] == tenant["stagedNext"]) and \
                    j["status"] != "running" and \
                    all(j is not s for s in staged):
                staged.append(j)
    staged.sort(key=lambda j: j["queuedAt"] or 0)
    if read is not None and read.get("state") == "unreadable":
        return None, [], False, False
    rest = tenant is None and not staged
    held = tenant is None and bool(staged)
    return tenant, staged, rest, held


def gpu_section(jobs: dict, idle, read) -> dict:
    """The page's gpu record from a stepped channel.

    The tenant and the staged jobs are named by their map
    key, not the job's own id field: an alias learned late
    moves a job onto its feeder entry's key while the job's
    id stands as it was first keyed (#1179).
    """
    tenant, staged, rest, held = gpu_channel(jobs, read)
    key_of = {id(job): key for key, job in jobs.items()}
    return {
        "jobs": {key: dict(job) for key, job in jobs.items()},
        "tenant": key_of[id(tenant)] if tenant else None,
        "staged": [key_of[id(job)] for job in staged],
        "idle": ({"occurred_at": idle.get("occurred_at"),
                  "summary": idle.get("summary") or ""}
                 if idle is not None else None),
        "rest": rest,
        "held": held,
        "queueRead": read,
    }


class Fold:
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

    def _lifecycle(self, w: dict, ref: dict | None, e: dict, n: str) -> None:
        # The lifecycle matching (#1222), the worker's own, in
        # time order: an event carrying an item adopts a
        # standing ref-less lifecycle; a finished carrying no
        # item closes the worker's standing lifecycle; a
        # finished whose item stands closed while a ref-less
        # lifecycle stands open closes that one.
        # A flag stop standing loose (GR #1693 — a stop whose
        # seat's start never landed) ends with the seat's next
        # lifecycle movement: a start is the resumption it
        # proves, a close the end it closes. A stop carried on
        # a lifecycle itself ends the same way — the rebuild
        # below carries no flag forward, so a started or a
        # close on a stopped lifecycle leaves the stop behind
        # as the history it is.
        w["flag_loose"] = None
        lifecycles = w["lifecycles"]
        lk = ref["key"] if ref else ""
        at = ts_ms(e.get("occurred_at"))
        if lk and "" in lifecycles:
            loose = lifecycles[""]
            if loose["last"] == "worker started" and lk not in lifecycles:
                lifecycles[lk] = loose
                del lifecycles[""]
            elif loose["last"] == "worker started" and \
                    n in _WORKER_CLOSE and \
                    lifecycles.get(lk, {}).get("last") != "worker started":
                lk = ""
        if not lk and n in _WORKER_CLOSE:
            standing_key = None
            standing_at = -1.0
            for key, lc in lifecycles.items():
                if lc["last"] == "worker started" and lc["at"] >= standing_at:
                    standing_key, standing_at = key, lc["at"]
            if standing_key is not None:
                lk = standing_key
        prev = lifecycles.get(lk)
        if prev is None or at >= prev["at"]:
            started_at = prev["startedAt"] if prev else None
            segment_at = prev["segmentAt"] if prev else None
            if n == "worker started":
                if prev is None or prev["last"] in _WORKER_CLOSE:
                    started_at, segment_at = at, at
                else:
                    started_at = started_at if (
                        started_at is not None and started_at < at) else at
                    segment_at = at
            # The worker's read-only standing (GR #1455,
            # carrying the marking GR #1453 put on the
            # started event's refs): a started that states
            # it sets it; a duplicate started on the same
            # lifecycle stating nothing keeps the standing
            # the lifecycle already carries — the two forms
            # of one start do not all carry the ref; a fresh
            # lifecycle states its own, and its silence is a
            # write worker, never an inherited standing.
            if n == "worker started":
                if (e.get("refs") or {}).get("readonly"):
                    readonly = True
                elif prev is not None and \
                        prev["last"] == "worker started":
                    readonly = bool(prev.get("readonly"))
                else:
                    readonly = False
            else:
                readonly = bool(prev.get("readonly")) if prev else False
            lifecycles[lk] = {
                "last": n, "at": at, "startedAt": started_at,
                "segmentAt": segment_at,
                "phase": e.get("phase") if e.get("phase") in _PHASES
                         else (prev["phase"] if prev else ""),
                "door": str(e["door"]) if e.get("door")
                        else (prev["door"] if prev else ""),
                "readonly": readonly,
            }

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


# ------------------------------------------------------------------
# Serialization: the fold's output in the fold's own vocabulary,
# as keyed records the page rebuilds its maps from. The fields
# the page used to compute from a worker's direct event list
# (its face, its reference scan, its sort start, whether its
# own movement runs past its start) are computed here, where
# the list stands, and carried as fields — the derivations
# themselves are the page's, ported beside the fold above.
# ------------------------------------------------------------------

_SCAFFOLD_LABEL = re.compile(r"^TASK\s*\([^)]*\)\s*:?\s*$", re.IGNORECASE)
_TURN_STATES = {"nothing_to_do"}


def _mini(event: dict | None) -> dict | None:
    """An item's standing movement as the page reads it: its
    type and its moment — the only fields of latest /
    workLatest any view consumes."""
    if event is None:
        return None
    return {"type": event.get("type"),
            "occurred_at": event.get("occurred_at")}


def _worker_start(w: dict):
    """The page's workerStart: the earliest standing
    started's moment from the worker's lifecycles, or its
    open job's start, else None."""
    start = None
    for lc in w["lifecycles"].values():
        if lc["last"] == "worker started" and lc["startedAt"] and \
                (start is None or lc["startedAt"] < start):
            start = lc["startedAt"]
    if start is not None:
        return start
    cur = w["open_item"] if w["open"] else None
    if cur is not None and cur["kind"] == "job":
        return cur["job_started_min"]
    return None


def _worker_sort_start(w: dict) -> float:
    """The page's workerSortStart: any lifecycle's earliest
    stated start, else the first direct movement's moment,
    else 0 — a place derived from identity, never arrival."""
    start = None
    for lc in w["lifecycles"].values():
        if lc["startedAt"] and (start is None or lc["startedAt"] < start):
            start = lc["startedAt"]
    if start is not None:
        return start
    if w["direct"]:
        return ts_ms(w["direct"][0].get("occurred_at"))
    return 0.0


def _worker_scan_ref(w: dict) -> str:
    """The reference scan of workerRef: the newest reference
    the worker's own movements carry, read backwards — a
    desk-emitted lifecycle names its issue in refs, and that
    is the record's own word for the work."""
    for e in reversed(w["direct"]):
        r = item_ref(e)
        if r is not None and r["kind"] != "job" and r["repo"] and \
                r["number"] is not None:
            return f"{r['repo']} #{r['number']}"
    return ""


def _worker_face(w: dict) -> dict:
    """The direct-derived fields of the page's workerFace:
    the newest stated label (a scaffolding label refused, as
    the face refuses it), the newest authored-or-derived
    line, the newest real activity (a turn-state is an
    absence, never an act), the newest screen text with its
    status and moment, and the last movement's moment. The
    face's item-dependent half (its name, its line fallback)
    stays the page's, run over the standing records."""
    label = ""
    line = ""
    activity = ""
    screen = ""
    screen_status = ""
    screen_at = 0.0
    last_move = None
    last_move_ms = 0.0
    for e in w["direct"]:
        if e.get("label") and not _SCAFFOLD_LABEL.match(
                str(e["label"]).strip()):
            label = e["label"]
        if e.get("line"):
            line = e["line"]
        at = ts_ms(e.get("occurred_at"))
        if at > last_move_ms:
            last_move_ms = at
            last_move = e.get("occurred_at")
        n = norm_type(e.get("type"))
        if n == "worker activity" and \
                str(e.get("summary") or "").strip() not in _TURN_STATES:
            activity = e.get("summary") or ""
        if n == "worker screen":
            screen = e.get("summary") or ""
            screen_status = (e.get("refs") or {}).get("screen_status") or ""
            screen_at = at
    return {"label": label, "line": line, "activity": activity,
            "screen": screen, "screenStatus": screen_status,
            "screenAt": screen_at, "lastMove": last_move}


def _worker_record(w: dict) -> dict:
    start = _worker_start(w)
    past_start = False
    if start is not None:
        past_start = any(
            ts_ms(e.get("occurred_at")) > start and
            norm_type(e.get("type")) != "worker started"
            for e in w["direct"])
    return {
        "key": w["key"], "desk": w["desk"], "name": w["name"],
        "shade": w["shade"], "open": w["open"],
        "jobHolder": w["job_holder"],
        "readonly": w["readonly"],
        "flagStop": w.get("flag_stop"),
        "runtimeDead": bool(w.get("runtime_dead")),
        "runtimeSeen": bool(w.get("runtime_seen")),
        "stale": False, "staleSince": None,
        "openItem": w["open_item"]["key"] if w["open_item"] else None,
        "statedPhase": w["stated_phase"], "statedDoor": w["stated_door"],
        "lifecycles": {lk: dict(lc) for lk, lc in w["lifecycles"].items()},
        "last": w["last"],
        "items": [item["key"] for item in w["items"]],
        "face": _worker_face(w),
        "scanRef": _worker_scan_ref(w),
        "sortStart": _worker_sort_start(w),
        "directPastStart": past_start,
    }


def _item_record(item: dict) -> dict:
    return {
        "key": item["key"], "repo": item["repo"],
        "number": item["number"], "kind": item["kind"],
        "url": item["url"], "title": item["title"],
        "latest": _mini(item["latest"]),
        "workLatest": _mini(item["work_latest"]),
        "prState": item["pr_state"], "desk": item["desk"],
        "worker": item["worker"], "line": item["line"],
        "lineSource": item["line_source"],
        "jobStartedAt": item["job_started_min"],
    }


def _gpu_record(fold: Fold) -> dict:
    return gpu_section(fold.gpu_jobs, fold.gpu_idle, fold.gpu_read)


def serialize_subjects(fold: Fold) -> dict:
    """The state record's subjects: items, workers, desks and
    the GPU channel, keyed as the page's maps are keyed."""
    return {
        "items": {key: _item_record(item)
                  for key, item in fold.items.items()},
        "workers": {key: _worker_record(w)
                    for key, w in fold.workers.items()},
        "desks": {name: {"name": d["name"], "style": d["style"],
                         "workers": [w["key"] for w in d["workers"]],
                         "last": d["last"]}
                  for name, d in fold.desks.items()},
        "gpu": _gpu_record(fold),
    }


# ------------------------------------------------------------------
# The bounded aggregates: the figures and the monitors' series.
# ------------------------------------------------------------------

def figures(ordered: list[dict], now_ms: float) -> dict:
    """The movement figures' counts (#1081) over the window:
    per counted kind, the last hour's count and the last
    day's — the page's movementFigures counting, with the
    window choice and the rate left to the page's own words."""
    hour = [0] * len(FIG_KIND_TYPES)
    day = [0] * len(FIG_KIND_TYPES)
    for e in ordered:
        n = norm_type(e.get("type"))
        age = now_ms - ts_ms(e.get("occurred_at"))
        for i, types in enumerate(FIG_KIND_TYPES):
            if n in types:
                if age <= FIG_HOUR_MS:
                    hour[i] += 1
                if age <= FIG_DAY_MS:
                    day[i] += 1
    return {"types": [list(types) for types in FIG_KIND_TYPES],
            "hour": hour, "day": day}


def users_at(samples: list, t_ms: float):
    """The Users count as observed at a moment: the last
    sample at or before it, else the first sample — the
    page's usersAt over the endpoint's own read samples
    (each /feed and /state read notes its viewer count)."""
    if not samples:
        return 0
    value = samples[0][1]
    for at, v in samples:
        if at * 1000.0 <= t_ms:
            value = v
        else:
            break
    return value


def _series(ordered: list[dict], times: list[float],
            samples: list) -> dict:
    """The monitors' series over the given sample times: one
    incremental fold, finished at each sample, counting the
    prefix as the page's countsAt folds it — the same fold,
    so the chart and the scene cannot disagree."""
    fold = Fold()
    pts = []
    index = 0
    for t in times:
        while index < len(ordered) and \
                ts_ms(ordered[index].get("occurred_at")) <= t:
            fold.add(ordered[index])
            index += 1
        fold.finish()
        counts = fold.counts()
        pts.append({"t": t, "desks": counts["desks"],
                    "workers": counts["workers"],
                    "users": users_at(samples, t)})
    return {"t0": times[0], "t1": times[-1], "pts": pts}


def default_series(ordered: list[dict], now_ms: float,
                   samples: list) -> dict:
    """The monitors' default window: the last 10 minutes
    ending at the serve, 41 points at 15-second spacing."""
    step = DEFAULT_SERIES_SPAN_MS / (DEFAULT_SERIES_POINTS - 1)
    times = [now_ms - DEFAULT_SERIES_SPAN_MS + i * step
             for i in range(DEFAULT_SERIES_POINTS)]
    return _series(ordered, times, samples)


def long_series(ordered: list[dict], now_ms: float,
                samples: list) -> dict:
    """The expansion's reach: the standing 24-hour window as
    97 computed points at 15-minute spacing — points and
    counts, never events."""
    step = LONG_SERIES_SPAN_MS / (LONG_SERIES_POINTS - 1)
    times = [now_ms - LONG_SERIES_SPAN_MS + i * step
             for i in range(LONG_SERIES_POINTS)]
    return _series(ordered, times, samples)


def point_counts(ordered: list[dict], t_ms: float) -> dict:
    """The scrub's exact read: the counts as they stood at
    one moment, folded from the journal at that moment.
    The read's shape is the two figures it has always
    carried — the standing desks and the desk workers;
    the record's counts carry the job holders beside
    them, and the point read is not that record."""
    fold = Fold()
    for e in ordered:
        if ts_ms(e.get("occurred_at")) <= t_ms:
            fold.add(e)
    fold.finish()
    counts = fold.counts()
    return {"desks": counts["desks"], "workers": counts["workers"]}


# ------------------------------------------------------------------
# The record, and the patch between two records.
# ------------------------------------------------------------------

def order_events(pairs: list) -> list[dict]:
    """(seq, Event) pairs to served dicts in the page's fold
    order: occurred_at, then seq (the order mergeEvents
    stands the page's held set in)."""
    served = [served_event(event, seq) for seq, event in pairs]
    served.sort(key=lambda e: (ts_ms(e.get("occurred_at")),
                               e.get("seq") or 0))
    return served


def _apply_stale(record: dict, ordered: list[dict]) -> None:
    """The stale aging (GR #1365), applied to a built
    record: an open desk worker whose last movement stands
    more than STALE_AGE_SECONDS behind the folded window's
    head moment is marked stale (``stale``, with
    ``staleSince`` its last movement) and leaves the counts'
    worker figure for the ``workersStale`` figure beside
    it. The head moment is the corpus's own latest movement,
    so the mark is a function of the record's contents —
    the same in every form that builds the record over the
    same window. The series and the point read keep the
    structural counts (they answer for a moment, not for
    the present); the aging is the standing record's tense,
    and theirs alone."""
    if not ordered:
        record["counts"]["workersStale"] = 0
        return
    head = max(ts_ms(e.get("occurred_at")) for e in ordered) / 1000.0
    stale = 0
    for w in record["workers"].values():
        if not w.get("open") or w.get("jobHolder"):
            continue
        if w.get("flagStop"):
            # A stopped worker never ages stale (GR #1693):
            # its silence is the named state on its record,
            # not an absence — the stop explains it, and the
            # stale figure counts only the unexplained.
            continue
        if w.get("last") is None:
            continue
        silent = head - ts_ms(w["last"]) / 1000.0 > STALE_AGE_SECONDS
        if w.get("runtimeDead") or \
                (not w.get("runtimeSeen") and silent):
            w["stale"] = True
            w["staleSince"] = w["last"]
            stale += 1
    record["counts"]["workers"] -= stale
    record["counts"]["workersStale"] = stale


def _apply_flag_stops(record: dict) -> None:
    """The flag-stop figure (GR #1693), applied to a built
    record beside the stale aging: an open desk worker
    standing stopped on a flag is not working — its stop is
    a named state on its record — and it is not vanished
    either, so it leaves the counts' worker figure for the
    ``workersFlagStopped`` figure beside it, the way a stale
    worker leaves for ``workersStale``. Like the aging, this
    is the standing record's tense: the series and the point
    read keep the structural counts. A stopped worker never
    also counts as stale (the aging above skips it): one
    worker, one explanation."""
    stopped = 0
    for w in record["workers"].values():
        if w.get("open") and not w.get("jobHolder") \
                and w.get("flagStop"):
            stopped += 1
    record["counts"]["workers"] -= stopped
    record["counts"]["workersFlagStopped"] = stopped


def journal_evidence(ordered: list[dict], total: int | None = None) -> dict:
    """The journal's own intake over the window (GR #1515):
    how much landed, how much of it in the head's trailing
    hour, the latest entry, and the kinds' counts, largest
    first — the account the journal node's face reads, in
    the shape the page's own journalEvidence folds from the
    feed, so the node's state is one fold's output under
    either life. The hour is the corpus's own head's, as
    the stale aging reads it: a function of the record's
    contents, the same in every form that builds the
    record over the same window."""
    if not ordered:
        return {"total": total if total is not None else 0,
                "window": 0, "lastHour": 0, "latest": None,
                "kinds": []}
    head = ordered[-1]
    head_ms = ts_ms(head.get("occurred_at"))
    kinds: dict = {}
    last_hour = 0
    for e in ordered:
        n = norm_type(e.get("type"))
        kinds[n] = kinds.get(n, 0) + 1
        if ts_ms(e.get("occurred_at")) >= head_ms - 3_600_000:
            last_hour += 1
    top = sorted(kinds.items(),
                 key=lambda kv: (-kv[1], kv[0]))[:6]
    return {"total": total if total is not None else len(ordered),
            "window": len(ordered), "lastHour": last_hour,
            "latest": {"type": norm_type(head.get("type")),
                       "at": head.get("occurred_at")},
            "kinds": [{"type": t, "count": c} for t, c in top]}


def build_record(pairs: list, *, now: float, samples: list,
                 subjects_only: bool = False,
                 journal_total: int | None = None) -> dict:
    """The standing state over (seq, Event) pairs: the
    subjects, the triggers' evidence, the counts, the
    journal's own intake — and, unless subjects_only, the
    figures and the default series. ``now`` is the serve's
    moment (epoch seconds); the figures and the series
    read to it."""
    ordered = order_events(pairs)
    fold = Fold()
    for e in ordered:
        fold.add(e)
    fold.finish()
    record = serialize_subjects(fold)
    record["triggers"] = fold.trigger_evidence()
    record["counts"] = fold.counts()
    _apply_flag_stops(record)
    _apply_stale(record, ordered)
    record["windowEvents"] = len(ordered)
    record["journal"] = journal_evidence(ordered, journal_total)
    if not subjects_only:
        now_ms = now * 1000.0
        record["figures"] = figures(ordered, now_ms)
        record["series"] = default_series(ordered, now_ms, samples)
    return record


def bounded_triggers(triggers: dict) -> dict:
    """The triggers' evidence bounded to what any reader
    reads: the latest tracked firing per trigger and repo
    (the only firing the page's fold ever reads —
    triggerFiring takes the latest of a row's firings and
    nothing else), with the webhook and reported reads
    carried whole, as the small scalars they are. The input
    is not mutated; the carried firings are the record's own
    objects."""
    triggers = dict(triggers or {})
    latest: dict = {}
    for f in triggers.get("fired") or []:
        slot = (f.get("key") or "", f.get("repo") or "")
        if slot not in latest or \
                (f.get("at") or 0) >= (latest[slot].get("at") or 0):
            latest[slot] = f
    triggers["fired"] = sorted(
        latest.values(), key=lambda f: f.get("at") or 0)
    return triggers


def diff_records(old: dict, new: dict) -> tuple[dict, dict]:
    """The patch between two state records: the subjects
    whose standing record changed (carried whole), the keys
    that stood in the old record and stand no longer, and
    the triggers' evidence where it moved — bounded to the
    latest firing per trigger and repo (GR #1497): the
    evidence's whole history is the full record's to carry,
    and a patch that re-shipped it on every firing shipped
    the fold, not the delta — the page's read of the
    evidence is the latest firing per row, so the bounded
    form is the whole of what the patch's reader consumes.
    The figures, the counts and the series are not diffed
    — a patch carries them fresh, whole, as the small
    aggregates they are."""
    subjects: dict = {}
    removals: dict = {}
    for section in ("items", "workers", "desks"):
        before = old.get(section) or {}
        after = new.get(section) or {}
        changed = {key: value for key, value in after.items()
                   if before.get(key) != value}
        gone = [key for key in before if key not in after]
        if changed:
            subjects[section] = changed
        if gone:
            removals[section] = gone
    if old.get("gpu") != new.get("gpu"):
        subjects["gpu"] = new["gpu"]
    if old.get("triggers") != new.get("triggers"):
        subjects["triggers"] = bounded_triggers(new["triggers"])
    return subjects, removals


# ------------------------------------------------------------------
# The bounded initial record (GR #1354): the first paint's
# slice of the standing state, derived from the whole record
# — never computed from the journal on its own, so the paint
# and the record it previews cannot disagree about the
# present. The Author's bar (2026-12-19, verbatim): "The
# initial view should be like... 0.5 seconds. Tops." The
# whole record costs a fold over the window and grows with
# the journal; the bounded record is sized by the present —
# the desks, the open set of workers with their standing
# records whole, the items those workers hold (plus the
# desk-level items still standing open, the counts' second
# clause), the GPU channel whole, the triggers' latest
# firing per trigger and repo (the only firing the page's
# fold ever reads), and the small aggregates whole (the
# counts, the figures, the default series, the window's
# event count). What it leaves behind — finished workers,
# closed items, the firings' history — arrives with the
# whole record behind the paint, over the standing forms.
# The SQL form (stateview.py's signal_bounded) derives the
# same slice from the standing record it is handed; the
# parity fixture held the two derivations to the same
# output while the view form stood (retired, GR #1656).
# ------------------------------------------------------------------

def bounded_record(record: dict) -> dict:
    """The initial view's record: ``record`` bounded to the
    present set, as derived above. The input is not mutated;
    the carried subjects are the record's own objects."""
    workers_all = record.get("workers") or {}
    open_workers = {key: w for key, w in workers_all.items()
                    if w.get("open")}
    items_all = record.get("items") or {}
    keep: set = set()
    for w in open_workers.values():
        keep.update(w.get("items") or [])
    for key, item in items_all.items():
        if item.get("worker") or not item.get("desk"):
            continue
        work = item.get("workLatest")
        if work and type_class(work.get("type")) in (
                "move", "wait", "blocked"):
            keep.add(key)
    items = {key: items_all[key] for key in items_all
             if key in keep}
    desks = {}
    for name, d in (record.get("desks") or {}).items():
        desks[name] = {**d, "workers": [
            key for key in d.get("workers") or []
            if key in open_workers]}
    bounded = dict(record)
    bounded["items"] = items
    bounded["workers"] = open_workers
    bounded["desks"] = desks
    bounded["triggers"] = bounded_triggers(record.get("triggers"))
    return bounded

"""Shared helpers for the signaling fit suite, part 1 (issue #1942)."""
from __future__ import annotations
import json
import time
import unittest
from pathlib import Path


try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover - environment without the browser
    sync_playwright = None

from signalingfitfeeds_a import CORS  # noqa: F401
from signalingfitfeeds_i import PREPARED_DOCUMENT, _page_html  # noqa: F401



HOUSE_DESKS = [
    "Main Chat", "DepthDriver", "GameRight", "WhatDwellsBelow",
    "Marketing", "Cutter", "The Critic", "Man on the Street",
    "Isekai",
]

DESK_ALIASES = {
    "DepthDriver HQ": "DepthDriver",
    "WDB hub": "WhatDwellsBelow",
    "WhatDwellsBelow hub": "WhatDwellsBelow",
    "Orchestrator": "Main Chat",
}

QUIET_SECONDS = 7200


def _ts(value) -> float:
    """An event's moment as epoch seconds: the fixtures
    state epoch seconds or ISO strings."""
    if isinstance(value, (int, float)):
        return float(value)
    from datetime import datetime
    return datetime.fromisoformat(
        str(value).replace("Z", "+00:00")).timestamp()


def _iso(seconds: float) -> str:
    from datetime import datetime, timezone
    return datetime.fromtimestamp(
        seconds, timezone.utc).isoformat()


def _document_from_feed(feed: dict) -> dict:
    """The prepared domain document stating a fixture
    feed's facts in the record's rows (GR #2894).

    The fit suite's fixtures state their worlds as journal
    events, the retired feed life's input. The page's
    standing lives read the read layer's document, so the
    kit states each fixture's events as the document the
    layer would serve for the same world: the declared
    desk population as desk rows (the house's nine, in
    their declared order, with any further desk a worker's
    lifecycle names standing after them), a worker row per
    seat (its desk, its current item, its door, its last
    movement, its stale standing aged by the one quiet age
    the page and the layer share), an issue row per opened
    or held item (its claim stated by its holder), a pull
    request row per PR event, a queue row per GPU job (one
    row per job, however many surfaces keyed it), a flag
    stop row per stop, a work record per finish, and the
    figures the events carry. Every row is stated from the
    events' own facts, in the shapes the read layer's
    views state (standing_scene_workers, the Board's issue
    and pull-request panels, standing_queue_lanes,
    standing_work_window) — the translation derives
    nothing the layer would not state.
    """
    events = sorted(feed.get("events", []),
                    key=lambda e: _ts(e.get("occurred_at", 0)))
    served = _ts(feed.get("served_at") or time.time())

    def desk_of(name):
        return DESK_ALIASES.get(name, name) if name else None

    def repo_parts(ref, repo_field=None):
        raw = repo_field or ""
        if "/" in raw:
            owner, name = raw.rsplit("/", 1)
            return owner, name
        if raw:
            return "ViraXVespa", raw
        if ref and "#" in ref:
            return "ViraXVespa", ref.rsplit("#", 1)[0]
        return "ViraXVespa", ""

    def item_ref(e):
        refs = e.get("refs") or {}
        return refs.get("issue_ref") or refs.get("issue")

    # Desks: the declared population first, then any desk a
    # worker's lifecycle names that the population does not
    # carry (GR #1323's automatic presence).
    desk_names = list(HOUSE_DESKS)
    import re
    for e in events:
        if re.sub(r"[._]+", " ", str(e.get("type", ""))).strip(
                ).lower().startswith("worker"):
            name = desk_of(e.get("sub_contact"))
            if name and name not in desk_names:
                desk_names.append(name)
    desk_ids = {}
    worker_rows = []
    for name in desk_names:
        wid = len(worker_rows) + 1
        desk_ids[name] = wid
        worker_rows.append({
            "id": wid, "desk_id": wid, "desk_name": name,
            "kind": "desk", "level": 0, "name": name,
            "parent_id": None, "standing": "open",
            "current_item": None})

    # Workers: one row per seat a lifecycle names.
    seats: dict = {}
    seat_order: list = []

    def seat(e):
        name = e.get("worker")
        if not name:
            return None
        desk = desk_of(e.get("sub_contact"))
        key = (desk, name)
        if key not in seats:
            seats[key] = {
                "name": name, "desk": desk, "standing": None,
                "current_item": None, "door": None, "last": 0.0,
                "started_at": None, "line": None,
                "line_source": None, "readonly": False,
                "phase": None}
            seat_order.append(key)
        return seats[key]

    issues: dict = {}
    pulls: dict = {}
    queue: dict = {}
    stops: list = []
    records: list = []
    facepalms = 0

    def issue_row(ref, repo_field=None):
        if not ref or "#" not in str(ref):
            return None
        name_part, _, num = str(ref).rpartition("#")
        owner, rname = repo_parts(ref, repo_field)
        key = (rname, int(num))
        if key not in issues:
            issues[key] = {
                "number": int(num), "repo_name": rname,
                "repo_owner": owner, "title": "",
                "state": "open", "is_claimed": False,
                "claimed_by": None, "claimed_by_name": None,
                "claimed_by_desk_name": None,
                "claimed_at": None}
        return issues[key]

    import re

    def norm(kind) -> str:
        return re.sub(r"[._]+", " ", str(kind)).strip().lower()

    for e in events:
        kind = norm(e.get("type", ""))
        at = _ts(e.get("occurred_at", 0))
        refs = e.get("refs") or {}
        if kind == "worker started":
            s = seat(e)
            if s is None:
                continue
            s["standing"] = "open"
            s["started_at"] = at
            ref = item_ref(e)
            if ref:
                s["current_item"] = ref
                row = issue_row(ref, e.get("repo"))
                if row is not None:
                    row["is_claimed"] = True
                    row["claimed_by_name"] = s["name"]
                    row["claimed_by_desk_name"] = s["desk"]
                    row["claimed_at"] = _iso(at)
            if e.get("door"):
                s["door"] = e["door"]
            if e.get("phase"):
                s["phase"] = e["phase"]
            if e.get("line"):
                s["line"] = e["line"]
                s["line_source"] = e.get("line_source")
            if refs.get("readonly"):
                s["readonly"] = True
            s["last"] = max(s["last"], at)
        elif kind in ("worker finished", "worker orphan finish"):
            s = seat(e)
            if s is None:
                continue
            s["standing"] = "finished"
            s["last"] = max(s["last"], at)
            ref = item_ref(e) or s["current_item"]
            if ref:
                row = issue_row(ref, e.get("repo"))
                records.append({
                    "worker": s, "ref": ref, "row": row,
                    "started_at": s["started_at"],
                    "finished_at": at,
                    "outcome": "finished",
                    "proof": refs.get("proof")})
            s["current_item"] = None
        elif kind == "worker activity":
            s = seat(e)
            if s is not None:
                s["last"] = max(s["last"], at)
        elif kind == "worker flag stopped":
            s = seat(e)
            if s is not None:
                s["last"] = max(s["last"], at)
                stops.append({
                    "worker": s, "species": refs.get("species")
                    or e.get("species") or "approval",
                    "act": refs.get("act") or e.get("act") or "",
                    "tree": refs.get("tree") or e.get("tree")
                    or "", "stopped_at": at})
        elif kind == "issue opened":
            ref = item_ref(e)
            if ref is None and refs.get("issue") is not None:
                ref = f"{e.get('repo', '')}#{refs['issue']}"
            row = issue_row(ref, e.get("repo"))
            if row is not None:
                summary = e.get("summary") or ""
                marker = "Issue opened: "
                if marker in summary:
                    row["title"] = summary.split(marker, 1)[1]
                elif refs.get("title"):
                    row["title"] = refs["title"]
        elif kind == "issue closed":
            ref = item_ref(e)
            row = issue_row(ref, e.get("repo"))
            if row is not None:
                row["state"] = "closed"
        elif kind in ("pr opened", "pr merged", "pr closed"):
            num = refs.get("pr")
            if num is None:
                continue
            owner, rname = repo_parts(None, e.get("repo"))
            key = (rname, int(num))
            row = pulls.setdefault(key, {
                "number": int(num), "repo_name": rname,
                "repo_owner": owner, "title": "",
                "state": "open", "head": "", "checks": {},
                "worker_name": None})
            summary = e.get("summary") or ""
            marker = "PR opened: "
            if marker in summary:
                row["title"] = summary.split(marker, 1)[1]
            if kind == "pr merged":
                row["state"] = "merged"
            elif kind == "pr closed":
                row["state"] = "closed"
            if e.get("worker"):
                row["worker_name"] = e["worker"]
        elif kind in ("gpu job queued", "gpu job started",
                      "job started"):
            entry = refs.get("feeder_entry") or refs.get(
                "job_id")
            if entry is None:
                continue
            q = queue.setdefault(entry, {
                "queue": "gpu", "state": "queued",
                "worker_name": None, "kind": None,
                "started_at": None, "queued_at": at,
                "issue_number": None})
            q["queued_at"] = min(q["queued_at"], at)
            if refs.get("job_class"):
                q["kind"] = refs["job_class"]
            issue_ref = refs.get("issue")
            if issue_ref and "#" in str(issue_ref):
                q["issue_number"] = int(
                    str(issue_ref).rpartition("#")[2])
            if kind in ("gpu job started", "job started"):
                q["state"] = "started"
                q["started_at"] = at
                if e.get("worker"):
                    q["worker_name"] = e["worker"]
            elif e.get("worker") and not q["worker_name"]:
                q["worker_name"] = e["worker"]
        elif kind == "principal facepalm":
            facepalms += 1

    seat_ids = {}
    for key in seat_order:
        s = seats[key]
        wid = len(worker_rows) + 1
        seat_ids[key] = wid
        stale = (s["standing"] == "open" and s["last"] and
                 served - s["last"] >= QUIET_SECONDS)
        worker_rows.append({
            "id": wid,
            "desk_id": desk_ids.get(s["desk"]),
            "desk_name": s["desk"], "kind": "", "level": 1,
            "name": s["name"],
            "parent_id": desk_ids.get(s["desk"]),
            "standing": s["standing"] or "open",
            "current_item": s["current_item"],
            "door": s["door"],
            "last_movement": _iso(s["last"]) if s["last"]
            else None,
            "stale": True if stale else None,
            "stale_since": _iso(s["last"]) if stale else None,
            "quiet_kind": None, "quiet_object": None})
    for row in issues.values():
        if row["claimed_by_name"]:
            for key in seat_order:
                s = seats[key]
                if (s["name"] == row["claimed_by_name"] and
                        s["desk"] == row["claimed_by_desk_name"]):
                    row["claimed_by"] = seat_ids[key]
                    break
    issue_rows = []
    issue_ids = {}
    for (rname, num), row in sorted(
            issues.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        iid = len(issue_rows) + 1
        issue_ids[(rname, num)] = iid
        issue_rows.append({
            "id": iid, "number": num, "repo_name": rname,
            "repo_owner": row["repo_owner"],
            "repository_id": 1, "state": row["state"],
            "title": row["title"], "labels": [],
            "milestone": None, "is_claimed": row["is_claimed"],
            "claimed_by": row["claimed_by"],
            "claimed_by_name": row["claimed_by_name"],
            "claimed_by_desk_name": row["claimed_by_desk_name"],
            "claimed_at": row["claimed_at"],
            "blocked_by": None, "can_claim": False})
    pull_rows = []
    for (rname, num), row in sorted(
            pulls.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        pull_rows.append({
            "id": len(pull_rows) + 1, "number": num,
            "repo_name": rname, "repo_owner": row["repo_owner"],
            "repository_id": 1, "state": row["state"],
            "title": row["title"], "head": row["head"],
            "checks": row["checks"], "worker_id": None,
            "worker_name": row["worker_name"]})
    queue_rows = []
    for entry, q in queue.items():
        queue_rows.append({
            "id": len(queue_rows) + 1, "queue": q["queue"],
            "state": q["state"],
            "worker_name": q["worker_name"], "kind": q["kind"],
            "started_at": _iso(q["started_at"])
            if q["started_at"] else None,
            "issue_number": q["issue_number"]})
    stop_rows = []
    for stop in stops:
        key = (stop["worker"]["desk"], stop["worker"]["name"])
        stop_rows.append({
            "id": len(stop_rows) + 1,
            "worker_id": seat_ids.get(key),
            "worker_name": stop["worker"]["name"],
            "species": stop["species"], "act": stop["act"],
            "tree": stop["tree"],
            "stopped_at": _iso(stop["stopped_at"]),
            "cleared_at": None, "open": True})
    record_rows = []
    for rec in records:
        s = rec["worker"]
        rname = rec["ref"].rpartition("#")[0]
        record_rows.append({
            "id": len(record_rows) + 1,
            "worker_id": seat_ids.get((s["desk"], s["name"])),
            "worker_name": s["name"], "desk": s["desk"],
            "door": s["door"],
            "issue_id": issue_ids.get(
                (rname, int(rec["ref"].rpartition("#")[2]))),
            "number": int(rec["ref"].rpartition("#")[2]),
            "repo_name": rname, "repo_owner": "ViraXVespa",
            "title": rec["row"]["title"] if rec["row"] else "",
            "started_at": _iso(rec["started_at"])
            if rec["started_at"] else None,
            "finished_at": _iso(rec["finished_at"]),
            "outcome": rec["outcome"], "proof": rec["proof"],
            "pull_request_id": None})
    state = {
        "workers": worker_rows,
        "issues": issue_rows,
        "pull_requests": pull_rows,
        "queue": queue_rows,
        "flag_stops": stop_rows,
        "work_records": record_rows,
        "triggers": [],
        "figures": {"facepalm": facepalms},
        "relations": [],
        "resources": {},
    }
    return {
        "presentation": {"form": "build", "generation": 1,
                         "keys": ["apply"],
                         "refreshed_at": _iso(served)},
        "state": state,
        "served_at": served,
        "viewers": feed.get("viewers", 1),
        "series": {"t0": (served - 600) * 1000,
                   "t1": served * 1000, "pts": []},
    }


class SignalingFitKitA:
    @classmethod
    def setUpClass(cls) -> None:
        cls._pw = sync_playwright().start()
        try:
            cls._browser = cls._pw.chromium.launch(args=["--no-sandbox"])
        except Exception as exc:  # no browser stands here
            cls._pw.stop()
            raise unittest.SkipTest(
                f"no browser stands on this machine ({exc}) — the fit "
                "assertion runs wherever a browser stands") from exc
        cls._html = _page_html()

    @classmethod
    def tearDownClass(cls) -> None:
        cls._browser.close()
        cls._pw.stop()

    def _open(self, feed_holder: dict, width: int = 360, height: int = 800,
              url: str | None = None, dsf: float | None = None):
        """Open the page against an endpoint that answers
        the state route with the prepared domain document
        stating the holder's fixture feed (GR #2894): the
        kit's fixtures state their worlds as journal events,
        and the translation (_document_from_feed) states
        them as the document the read layer would serve for
        the same world, translated at request time so a
        test's mid-course change of the holder's feed
        carries. The feed route answers 410, the standing
        serve's own answer for the retired route — a page
        that asked it would stand visibly unconnected, as
        the cured page never does."""
        page_kwargs: dict = {"viewport": {"width": width,
                                           "height": height}}
        if dsf is not None:
            page_kwargs["device_scale_factor"] = dsf
        page = self._browser.new_page(**page_kwargs)
        page.route("**/*", lambda r: r.abort())

        def state_route(route):
            route.fulfill(
                status=200, content_type="application/json",
                headers=CORS,
                body=json.dumps(
                    _document_from_feed(feed_holder["feed"])))

        def feed_route(route):
            route.fulfill(status=410, content_type="text/plain",
                          headers=CORS, body="gone")

        def github_route(route):
            route.fulfill(status=200, content_type="application/json",
                          headers=CORS, body="{}")

        page.route("**/state**", state_route)
        page.route("**/feed**", feed_route)
        page.route("https://api.github.com/**", github_route)
        if url is not None:
            # The page opened at its own URL — the form the
            # livestream specimens need, since they open the
            # page at a URL carrying the `livestream` query
            # parameter and judge that it enables nothing
            # (issues #1168, #1449).
            def doc_route(route):
                route.fulfill(status=200, content_type="text/html",
                              body=self._html)

            page.route("http://signaling.test/**", doc_route)
            page.goto(url)
        else:
            page.set_content(self._html)
        page.wait_for_selector("#tree [data-node]", timeout=15000)
        # The fit's transform transition settles before any
        # rendered box is measured.
        page.wait_for_timeout(700)
        return page

    def _fit_facts(self, page) -> dict:
        return page.evaluate("""() => {
          const box = document.getElementById('tree');
          const br = box.getBoundingClientRect();
          const nodes = [...document.querySelectorAll('#tree [data-node]')];
          let outside = 0;
          for (const n of nodes) {
            const r = n.getBoundingClientRect();
            if (r.left < br.left - 1.5 || r.right > br.right + 1.5 ||
                r.top < br.top - 1.5 || r.bottom > br.bottom + 1.5) {
              outside++;
            }
          }
          return {
            scrollW: box.scrollWidth, clientW: box.clientWidth,
            scrollH: box.scrollHeight, clientH: box.clientHeight,
            scale: treeFit.s, nodes: nodes.length, outside,
            docW: document.documentElement.scrollWidth,
            winW: window.innerWidth
          };
        }""")

    def _stack_rows(self, page) -> dict:
        return page.evaluate("""() => {
          const nodes = [...nodeById.values()];
          const desk = nodes.find(
            n => n.id === 'desk:GameRight');
          const workers = nodes.filter(n => n.kind === 'worker')
            .map(n => ({ id: n.id, x: n.x, y: n.y }));
          const rows = [];
          for (const w of workers) {
            const row = rows.find(r => Math.abs(r.y - w.y) < 2);
            if (row) row.members.push(w); else rows.push({y: w.y, members: [w]});
          }
          rows.sort((a, b) => a.y - b.y);
          for (const r of rows) r.members.sort((a, b) => a.x - b.x);
          return {
            axis: desk.x,
            rows: rows.map(r => ({
              size: r.members.length,
              meanX: r.members.reduce((s, m) => s + m.x, 0) / r.members.length,
              order: r.members.map(m => m.id)
            })),
            readingOrder: rows.flatMap(r => r.members.map(m => m.id))
          };
        }""")

    def _desk_places(self, page) -> dict:
        return page.evaluate("""() => {
          const out = {};
          for (const n of nodeById.values()) {
            if (n.kind === 'desk') out[n.id] = { x: n.x, y: n.y };
          }
          return out;
        }""")

    def _panel_facts(self, page) -> dict:
        return page.evaluate("""() => {
          const panel = document.getElementById('monitorpanel');
          const visible = e => !!e && e.getBoundingClientRect().height > 0;
          const counts = {};
          for (const stat of document.querySelectorAll(
              '#monitorsrow .mstat')) {
            counts[stat.dataset.monitor] =
              stat.querySelector('.mcount').textContent;
          }
          const exp = document.querySelector('.monitor.expanded');
          const ident = document.querySelector(
            '#monitorwidgets .mwidget.identity');
          const sel = document.querySelector(
            '#monitorsrow .monitor.selected');
          const openPage = [...document.querySelectorAll(
            '.panelpage')].find(p => !p.hidden);
          return {
            panelHidden: panel.hidden,
            panelVisible: visible(panel),
            counts,
            figures: document.querySelectorAll(
              '#figstrip .widget').length,
            figuresVisible: visible(
              document.getElementById('figstrip')),
            expanded: exp ? exp.dataset.monitor : null,
            selected: sel ? sel.dataset.monitor : null,
            openPanel: openPage
              ? openPage.id.replace('panel-', '') : null,
            identity: ident ? ident.dataset.identity : null
          };
        }""")

    def _figures(self, page) -> dict:
        return page.evaluate("""() => {
          const out = {};
          for (const w of document.querySelectorAll(
              '#figstrip .widget')) {
            out[w.querySelector('span').textContent] =
              w.querySelector('b').textContent;
          }
          return out;
        }""")

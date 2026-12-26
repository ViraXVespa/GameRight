from signalingfitfeeds_a import *  # noqa: F401,F403


def _record_projection(events: list) -> dict:
    """The state record projected into the page fold's own
    shape, for the fold-level parity read: the same fields
    the browser-side projection reads off fold(), computed
    from the record the host's fold serialized."""
    statefold = _statefold()
    from gameright.signal.envelope import Event
    pairs = [(e["seq"], Event.from_dict(e)) for e in events]
    rec = statefold.build_record(pairs, now=0, samples=[],
                                 subjects_only=True)
    items = {}
    for key, i in rec["items"].items():
        items[key] = {
            "repo": i["repo"], "number": i["number"],
            "kind": i["kind"], "title": i["title"],
            "prState": i["prState"], "desk": i["desk"],
            "worker": i["worker"], "line": i["line"],
            "lineSource": i["lineSource"],
            "latest": i["latest"]["type"] if i["latest"] else None,
            "latestAt": (i["latest"]["occurred_at"] * 1000
                         if i["latest"] else None),
            "workLatest": (i["workLatest"]["type"]
                           if i["workLatest"] else None),
        }

    def prs_of(w):
        # workerPrs, over the record: the PRs the fold ties
        # to the worker's work in hand.
        cur = None
        if w["open"] and w["openItem"]:
            cur = rec["items"].get(w["openItem"])
        out = []
        for item in rec["items"].values():
            if item["kind"] != "pr":
                continue
            tied = item["worker"] and item["worker"] == w["name"]
            if not tied and cur and item["key"] == cur["key"]:
                tied = True
            if not tied and cur and cur["kind"] != "job" and \
                    item["repo"] == cur["repo"] and \
                    cur["number"] is not None:
                import re as _re
                names = _re.compile(
                    r"(?:#|issue )" + str(cur["number"]) + r"(\D|$)")
                if names.search(item["title"] or ""):
                    tied = True
            if tied:
                out.append(item)
        out.sort(key=lambda i: -(i["latest"]["occurred_at"]
                                 if i["latest"] else 0))
        return out[:3]

    def phase_of(w):
        # workerPhase, over the record.
        if w["statedPhase"]:
            return {"phase": w["statedPhase"], "source": "stated"}
        if not w["open"]:
            return None
        for pr in prs_of(w):
            if pr["prState"] not in ("merged", "closed"):
                return {"phase": "prove", "source": "derived"}
        start = None
        for lc in w["lifecycles"].values():
            if lc["last"] == "worker started" and lc["startedAt"] and \
                    (start is None or lc["startedAt"] < start):
                start = lc["startedAt"]
        if start is None and w["openItem"]:
            cur = rec["items"].get(w["openItem"])
            if cur and cur["kind"] == "job":
                start = cur["jobStartedAt"]
        if start is not None and w["directPastStart"]:
            return {"phase": "implement", "source": "derived"}
        return {"phase": "gather", "source": "derived"}

    workers = {}
    for key, w in rec["workers"].items():
        face = dict(w["face"])
        # workerFace's item half: the current item, else the
        # newest the worker carries; the line falls back to
        # the item's, and the reference is the record's own.
        item = None
        if w["open"] and w["openItem"]:
            item = rec["items"].get(w["openItem"])
        if item is None and w["items"]:
            item = max((rec["items"][k] for k in w["items"]),
                       key=lambda i: i["latest"]["occurred_at"])
        line = face["line"] or (item["line"] if item else "")
        cur = rec["items"].get(w["openItem"]) \
            if (w["open"] and w["openItem"]) else None
        if cur is not None and cur["repo"] and \
                cur["number"] is not None:
            ref = f"{cur['repo']} #{cur['number']}"
        else:
            ref = w["scanRef"]
        workers[key] = {
            "open": w["open"], "jobHolder": w["jobHolder"],
            "readonly": w["readonly"],
            "stale": w["stale"], "staleSince": w["staleSince"],
            "statedPhase": w["statedPhase"],
            "statedDoor": w["statedDoor"], "shade": w["shade"],
            "openItem": w["openItem"], "last": w["last"],
            "lifecycles": w["lifecycles"], "items": w["items"],
            "face": {"label": face["label"], "line": line,
                     "activity": face["activity"],
                     "screen": face["screen"]
                     if face["screen"] and
                     (time.time() * 1000 - face["screenAt"]
                      <= 15 * 60 * 1000) else "",
                     "screenStatus": face["screenStatus"]
                     if face["screen"] and
                     (time.time() * 1000 - face["screenAt"]
                      <= 15 * 60 * 1000) else "",
                     "lastMove": face["lastMove"]},
            "ref": ref, "sortStart": w["sortStart"],
            "phase": phase_of(w),
        }
    desks = {name: {"workers": d["workers"], "last": d["last"]}
             for name, d in rec["desks"].items()}
    jobs = {key: {f: job[f] for f in (
        "id", "title", "cls", "issue", "status", "queuedAt",
        "startedAt", "endedAt", "stagedNext", "feederEntry")}
        for key, job in rec["gpu"]["jobs"].items()}
    tenant = rec["gpu"]["tenant"]
    return {
        "items": items, "workers": workers, "desks": desks,
        "jobs": jobs,
        "tenant": jobs[tenant]["id"] if tenant else None,
        "staged": [jobs[k]["id"] for k in rec["gpu"]["staged"]],
        "rest": rec["gpu"]["rest"], "held": rec["gpu"]["held"],
    }

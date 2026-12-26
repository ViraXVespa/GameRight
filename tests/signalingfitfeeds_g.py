from signalingfitfeeds_a import *  # noqa: F401,F403


def _state_answer(holder: dict, query: dict) -> dict:
    """One state answer over the holder's journal, computed
    by the host fold itself — the same code the endpoint
    runs (publish.py's route is its thin wrapper, held by
    the signal package's own route suite). The holder's
    events are the journal in seq order; its served_at is
    the answer's clock."""
    statefold = _statefold()
    from gameright.signal.envelope import Event
    pairs = [(e["seq"], Event.from_dict(e)) for e in holder["events"]]
    now = holder["served_at"]
    samples = [(now - 3600, 1), (now, 1)]
    head = pairs[-1][0] if pairs else 0
    if query.get("initial", [None])[0] is not None:
        # The bounded initial (GR #1354), as the endpoint
        # serves it on its local path: the fold's record
        # bounded to the present set and marked initial —
        # never the whole record unmarked (GR #1522).
        record = statefold.build_record(pairs, now=now,
                                        samples=samples)
        return {"envelope": "signaling-state/1", "served_at": now,
                "viewers": 1, "latest": head, "initial": True,
                "state": statefold.bounded_record(record)}
    if query.get("series", [None])[0] == "long":
        ordered = statefold.order_events(pairs)
        return {"envelope": "signaling-state/1", "served_at": now,
                "viewers": 1, "latest": head, "users_from": now - 3600,
                "series": statefold.long_series(
                    ordered, now * 1000, samples)}
    if "at" in query:
        at = float(query["at"][0])
        ordered = statefold.order_events(pairs)
        counts = statefold.point_counts(ordered, at * 1000)
        return {"envelope": "signaling-state/1", "served_at": now,
                "viewers": 1, "latest": head, "at": at, **counts}
    if "from_seq" in query:
        cursor = int(query["from_seq"][0])
        if holder.get("force_reset"):
            # One unusable patch (GR #1511): the cursor sits
            # outside the retained window. The answer is a
            # reset body, not a patch the page can apply.
            holder["force_reset"] = False
            record = statefold.build_record(
                pairs, now=now, samples=samples)
            return {"envelope": "signaling-state/1",
                    "served_at": now, "viewers": 1,
                    "latest": head, "reset": True,
                    "from": cursor, "to": head,
                    "state": record}
        new = statefold.build_record(pairs, now=now, samples=samples)
        old = statefold.build_record(
            [p for p in pairs if p[0] <= cursor],
            now=now, samples=[], subjects_only=True)
        subjects, removals = statefold.diff_records(old, new)
        transients = [statefold.served_event(event, seq)
                      for seq, event in pairs if seq > cursor]
        transients.sort(key=lambda e: (
            statefold.ts_ms(e["occurred_at"]), e["seq"]))
        answer = {"envelope": "signaling-state/1",
                  "served_at": now,
                  "viewers": 1, "latest": head, "patch": True,
                  "from": cursor, "to": head, "subjects": subjects,
                  "removals": removals, "figures": new["figures"],
                  "counts": new["counts"], "series": new["series"],
                  "windowEvents": new["windowEvents"],
                  "journal": new["journal"],
                  "transients": transients}
        if "view_scope" in holder:
            answer["view_scope"] = holder["view_scope"]
        return answer
    record = statefold.build_record(pairs, now=now, samples=samples)
    if holder.get("gap_workers"):
        # GR #1478's specimen shape: the record the page
        # holds stands with a gap in its subjects — the
        # named workers stand in the counts but not in the
        # subjects the scene is drawn from. The counts are
        # the state's and stay whole.
        gap = set(holder["gap_workers"])
        record["workers"] = {
            k: w for k, w in record["workers"].items()
            if k not in gap}
        for d in record["desks"].values():
            d["workers"] = [k for k in d["workers"]
                            if k not in gap]
    if "staffing" in holder:
        # GR #1351's seat-account specimen shape: the
        # staged record carries the staffing section in
        # the form GR #1550's supply leg will serve it —
        # the page reads the section where it stands.
        record["staffing"] = holder["staffing"]
    answer = {"envelope": "signaling-state/1", "served_at": now,
              "viewers": 1, "latest": head, "state": record}
    if "view_scope" in holder:
        # The endpoint serves the scope on every answer
        # (GR #1323); a holder carrying one stands for a
        # scoped deployment.
        answer["view_scope"] = holder["view_scope"]
    return answer

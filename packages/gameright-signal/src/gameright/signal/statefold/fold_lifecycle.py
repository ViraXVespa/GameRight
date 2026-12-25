from __future__ import annotations
from .desks import _PHASES
from .vocabulary import _WORKER_CLOSE, ts_ms


class FoldLifecycle:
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

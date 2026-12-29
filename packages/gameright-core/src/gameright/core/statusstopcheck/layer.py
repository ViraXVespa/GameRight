from __future__ import annotations
import json
import urllib.error
import urllib.request
from .claims import Reads, _verdict


def _serve_state(reads: Reads) -> tuple[dict | None, str]:
    """(the composition, its source) for the rows
    leg: the handed rows read where one stands,
    else the serve's composed state fetched from
    the serve base the run resolved. (None, the
    ground) when neither read can be taken."""
    if reads.rows_doc is not None:
        return reads.rows_doc, reads.rows_source
    if reads.rows_problem:
        return None, reads.rows_problem
    if not reads.serve:
        return None, (
            "no serve read was handed and no serve "
            "base stands resolved — the status config "
            "names no claims_domain leg and --serve "
            "names none"
        )
    url = reads.serve.rstrip("/") + "/state"
    try:
        with urllib.request.urlopen(url, timeout=30) as response:
            doc = json.loads(response.read().decode("utf-8"))
    except (OSError, ValueError, urllib.error.URLError) as exc:
        return None, f"the serve at {url} cannot be read: {exc}"
    if not isinstance(doc, dict):
        return None, f"the serve at {url} answered no composition"
    return doc, f"the serve at {url}"


def check_rows(claim: dict, reads: Reads) -> dict:
    """One rows claim: in the serve's composed state,
    no worker row stands open and carrying work
    whose seat's finish stands recorded in the same
    composition — a row standing open past its
    seat's observed end (GR #1950/#1951's species)."""
    doc, source = _serve_state(reads)
    if doc is None:
        return _verdict("unverified", note=source)
    state = doc.get("state")
    if not isinstance(state, dict):
        return _verdict(
            "unverified",
            note=f"{source} carries no state composition "
            "this read can judge",
        )
    workers = state.get("workers")
    records = state.get("work_records")
    if not isinstance(workers, list) or not isinstance(records, list):
        return _verdict(
            "unverified",
            note=f"{source} carries no workers or "
            "work-records half this read can judge",
        )
    finished: dict[str, str] = {}
    for record in records:
        if not isinstance(record, dict):
            continue
        if record.get("outcome") == "finished":
            name = str(record.get("worker_name") or "")
            if name:
                finished[name] = str(record.get("finished_at") or "")
    defects: list[tuple[str, str]] = []
    for row in workers:
        if not isinstance(row, dict):
            continue
        if row.get("standing") != "open":
            continue
        item = row.get("current_item")
        if not item:
            continue
        name = str(row.get("name") or "")
        if name in finished:
            defects.append(
                (
                    "row-past-end",
                    f"worker {name!r} stands open "
                    f"carrying {item}, while its seat's "
                    f"finish stands recorded in the "
                    f"same composition (finished "
                    f"{finished[name]}) — the row stands "
                    "open past its seat's observed end",
                )
            )
    if defects:
        return _verdict("defective", defects)
    return _verdict(
        "stands",
        note=(
            f"no open row in {source} carries work "
            "past its seat's recorded finish, over "
            f"{len(workers)} row(s)"
        ),
    )


_LIVE_STATES = ("standing", "taken")


def check_queues(claim: dict, reads: Reads) -> dict:
    """One queues claim over the desk queue's handed
    rows: the parked items the claim names stand
    held or finished — none standing in a live
    state — and, under the whole-lane form, every
    held row standing in the lane stands declared
    in the claim's held list."""
    if reads.queue_rows is None:
        return _verdict(
            "unverified",
            note=reads.queue_problem
            or (
                "no queue read was handed — the leg "
                "reads the layer's own list act handed "
                "to the run (--queue-read), and none "
                "stands"
            ),
        )
    desk = str(claim.get("desk") or "")
    rows = [
        row
        for row in reads.queue_rows
        if isinstance(row, dict)
        and (not desk or str(row.get("desk") or "") == desk)
    ]
    defects: list[tuple[str, str]] = []
    if claim.get("whole"):
        declared = {str(i) for i in claim.get("held") or []}
        for row in rows:
            state = str(row.get("state") or "")
            if state == "finished":
                continue
            if state in _LIVE_STATES:
                defects.append(
                    (
                        "live-work-in-stood-down-lane",
                        f"queue row #{row.get('id')} "
                        f"stands {state} in the stood-"
                        f"down lane: {row.get('item')}",
                    )
                )
            elif state == "held" and str(row.get("id")) not in declared:
                defects.append(
                    (
                        "undeclared-staging",
                        f"queue row #{row.get('id')} "
                        "stands held in the lane and "
                        "the claim's held list does not "
                        f"declare it: {row.get('item')}",
                    )
                )
        if defects:
            return _verdict("defective", defects)
        return _verdict(
            "stands",
            note=(
                f"the lane's standing rows in "
                f"{reads.queue_source} are the claim's "
                "declared staging, none live"
            ),
        )
    by_id = {str(row.get("id")): row for row in rows}
    for raw_id in claim.get("ids") or []:
        row = by_id.get(str(raw_id))
        if row is None:
            defects.append(
                (
                    "staging-not-standing",
                    f"the claim names parked item "
                    f"#{raw_id} and the queue read "
                    "carries no such row for the lane",
                )
            )
            continue
        state = str(row.get("state") or "")
        if state in _LIVE_STATES:
            defects.append(
                (
                    "live-work-in-stood-down-lane",
                    f"parked item #{raw_id} stands "
                    f"{state} — live work in a stood-"
                    f"down lane: {row.get('item')}",
                )
            )
    if defects:
        return _verdict("defective", defects)
    return _verdict(
        "stands",
        note=(
            f"every parked item the claim names stands "
            f"held or finished in {reads.queue_source}"
        ),
    )

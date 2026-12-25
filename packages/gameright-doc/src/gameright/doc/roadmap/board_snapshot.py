from __future__ import annotations
import json
from pathlib import Path
from .. import roadmap_rows
from .model import Roadmap
from .evidence import _cite_label


def _prediction_json(pred) -> dict | None:
    """One recorded prediction as snapshot JSON — or None,
    the prediction the issue does not carry, which the
    snapshot records as faithfully as a carried one."""
    if pred is None:
        return None
    return {
        "kind": pred.kind,
        "slug": pred.slug,
        "satellites": list(pred.satellites),
        "reason": pred.reason,
        "source": pred.source,
    }


def _prediction_from_json(raw) -> "roadmap_rows.Prediction | None":
    """A snapshot's prediction entry back into its record —
    None for a recorded absence, and None for an entry in no
    readable shape (which then reads as an absence, the same
    degradation a view that cannot be read produces live)."""
    if raw is None:
        return None
    if not isinstance(raw, dict):
        return None
    return roadmap_rows.Prediction(
        kind=str(raw.get("kind") or ""),
        slug=str(raw.get("slug") or ""),
        satellites=tuple(
            str(s) for s in raw.get("satellites") or []
        ),
        reason=str(raw.get("reason") or ""),
        source=str(raw.get("source") or ""),
    )


def _board_snapshot_text(
    repo: str,
    records: dict[int, dict],
    extras: dict | None = None,
) -> str:
    """The board snapshot's JSON: one board read, held still —
    the repo, every read issue's record (state, labels, title,
    milestone) under its number, and — since issue #1676 —
    the read's other two legs under the same stillness: each
    cited issue's recorded prediction (the row evidence's
    body-and-comments read, distilled) and the closing-PR map
    (or null, when that read did not run). A snapshot holding
    only the records is a partial read to a derivation that
    needs all three, and the reader names it so."""
    data: dict = {
        "repo": repo,
        "records": {
            str(num): {
                "state": rec["state"],
                "labels": sorted(rec["labels"]),
                "title": rec["title"],
                "milestone": rec["milestone"],
            }
            for num, rec in sorted(records.items())
        },
    }
    if extras is not None:
        data["evidence"] = {
            str(num): _prediction_json(pred)
            for num, pred in sorted(extras["predictions"].items())
        }
        prs = extras["closing_prs"]
        data["closing_prs"] = (
            None
            if prs is None
            else {
                str(num): [pr_num, list(files)]
                for num, (pr_num, files) in sorted(prs.items())
            }
        )
    return json.dumps(data, indent=1, sort_keys=True) + "\n"


def _read_board_snapshot(
    rm: Roadmap, path: str,
) -> tuple[dict[int, dict] | None, str, str, dict | None]:
    """(records, repo, "", the evidence bundle) read from a
    board snapshot file instead of the live board — or
    (None, "", reason, None) when the snapshot cannot stand
    as a whole read. The snapshot is one earlier live read,
    captured by `--board-records-out`; standing on it is what
    lets a run's repeated derivations (the auto-render's two
    passes) read the ONE board the run started from, so a
    board that moves mid-run is the next run's news rather
    than a render that cannot settle (issue #1257). The
    bundle is the read's other two legs — every cited
    issue's recorded prediction and the closing-PR map —
    held under the same stillness since issue #1676, when
    the census found those legs re-read live on every pass
    and costing nearly the whole board read a second time.
    A cited issue the snapshot carries no record or no
    evidence for degrades the derivation exactly as a
    partial live read does: a partial read is no read,
    named."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        return None, "", (
            f"the board snapshot at {path} could not be read "
            "as JSON — it is not a snapshot `--board-records-out` "
            "wrote, or it is not there"
        ), None
    if not isinstance(data, dict) or not isinstance(
        data.get("records"), dict
    ):
        return None, "", (
            f"the board snapshot at {path} carries no records "
            "object — it is not a snapshot `--board-records-out` "
            "wrote"
        ), None
    repo = str(data.get("repo") or "")
    records: dict[int, dict] = {}
    for key, rec in data["records"].items():
        if not isinstance(rec, dict):
            continue
        try:
            num = int(key)
        except (TypeError, ValueError):
            continue
        labels = rec.get("labels") or []
        records[num] = {
            "state": str(rec.get("state") or ""),
            "labels": {
                str(name) for name in labels if isinstance(name, str)
            },
            "title": str(rec.get("title") or ""),
            "milestone": str(rec.get("milestone") or ""),
        }
    missing = [
        it for it in rm.items
        if any(num not in records for num in it.cited_issues)
    ]
    if missing:
        names = ", ".join(
            f"item {it.id} ({_cite_label(it)})" for it in missing
        )
        return None, "", (
            f"the board snapshot at {path} carries no record "
            f"for the issue(s) cited by {names} — a snapshot "
            "stands for the board it read, and a citation "
            "outside it is a partial read"
        ), None
    if "evidence" not in data or "closing_prs" not in data:
        return None, "", (
            f"the board snapshot at {path} carries no row "
            "evidence and no closing-PR read — it was captured "
            "before those legs joined the one board read "
            "(issue #1676), so it cannot stand for a whole "
            "derivation. Capture it again with "
            "`--board-records-out`."
        ), None
    evidence_raw = data["evidence"]
    if not isinstance(evidence_raw, dict):
        return None, "", (
            f"the board snapshot at {path} carries its row "
            "evidence in no readable shape — it is not a "
            "snapshot `--board-records-out` wrote"
        ), None
    predictions: dict[int, roadmap_rows.Prediction | None] = {}
    for key, raw in evidence_raw.items():
        try:
            num = int(key)
        except (TypeError, ValueError):
            continue
        predictions[num] = _prediction_from_json(raw)
    missing_evidence = [
        it for it in rm.items
        if any(num not in predictions for num in it.cited_issues)
    ]
    if missing_evidence:
        names = ", ".join(
            f"item {it.id} ({_cite_label(it)})"
            for it in missing_evidence
        )
        return None, "", (
            f"the board snapshot at {path} carries no row "
            f"evidence for the issue(s) cited by {names} — a "
            "snapshot stands for the board it read, and a "
            "citation outside it is a partial read"
        ), None
    prs_raw = data["closing_prs"]
    closing_prs: dict[int, tuple[int, list[str]]] | None = None
    if isinstance(prs_raw, dict):
        closing_prs = {}
        for key, entry in prs_raw.items():
            try:
                num = int(key)
            except (TypeError, ValueError):
                continue
            if (
                isinstance(entry, list) and len(entry) == 2
                and isinstance(entry[0], int)
                and isinstance(entry[1], list)
            ):
                closing_prs[num] = (
                    entry[0],
                    [str(p) for p in entry[1]],
                )
    bundle = {"predictions": predictions, "closing_prs": closing_prs}
    return records, repo, "", bundle

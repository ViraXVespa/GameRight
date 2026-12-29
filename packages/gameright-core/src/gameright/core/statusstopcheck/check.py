from __future__ import annotations
import json
from datetime import datetime, timezone
from pathlib import Path
from .. import statuspacket
from ..found import Found, _root
from ..statusreport import _resolve
from .claims import Reads, check_classify, check_gates
from .layer import check_queues, check_rows
from .record import RECORD_REL, parse_record
from .route import check_route
from .section import compute_section, section_lines, unverified_section


_CHECKS = {
    "gates": check_gates,
    "classify": check_classify,
    "rows": check_rows,
    "queues": check_queues,
    "route": check_route,
}


def _judge(
    entries: list[dict],
    record_path: Path,
    default_tree: Path,
    *,
    tree_override: Path | None,
    serve: str,
    rows_doc: dict | None,
    rows_source: str,
    rows_problem: str,
    queue_rows: list | None,
    queue_source: str,
    queue_problem: str,
    surfaces: list[Path],
) -> list[dict]:
    """Judge every well-shaped claim in the record
    against the live reads, attaching each claim's
    verdict. A claim carrying shape defects is not
    judged — the section names them malformed."""
    for entry in entries:
        if tree_override is not None:
            tree = tree_override
        elif entry["tree"]:
            tree = (record_path.parent / entry["tree"]).resolve()
        else:
            tree = default_tree
        reads = Reads(
            tree=tree,
            serve=serve,
            rows_doc=rows_doc,
            rows_source=rows_source,
            rows_problem=rows_problem,
            queue_rows=queue_rows,
            queue_source=queue_source,
            queue_problem=queue_problem,
            surfaces=surfaces,
        )
        for claim in entry["claims"]:
            if claim["defects"]:
                continue
            raw = claim["raw"]
            claim["verdict"] = _CHECKS[raw["class"]](raw, reads)
    return entries


def run_stop_check(
    record_path: Path,
    default_tree: Path,
    *,
    tree_override: Path | None = None,
    serve: str = "",
    rows_doc: dict | None = None,
    rows_source: str = "",
    rows_problem: str = "",
    queue_rows: list | None = None,
    queue_source: str = "",
    queue_problem: str = "",
    surfaces: tuple[Path, ...] = (),
    now: datetime | None = None,
) -> tuple[Found, dict]:
    """(Found, section) for one check over one
    stand-down record. A record that is not a file,
    cannot be read as UTF-8 text, or does not parse
    as JSON is ``unverified`` with the problem named
    — never an empty pass. Nothing is written; the
    run fails on any state but sound."""
    moment = now if now is not None else datetime.now(timezone.utc)
    record = str(record_path)
    if not record_path.is_file():
        section = unverified_section(
            record, "the path is not a file", moment
        )
    else:
        try:
            text = record_path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            section = unverified_section(
                record,
                "the file cannot be read as UTF-8 text",
                moment,
            )
        else:
            try:
                data = json.loads(text)
            except ValueError as exc:
                section = unverified_section(
                    record, f"the file is not JSON: {exc}", moment
                )
            else:
                entries = _judge(
                    parse_record(data),
                    record_path,
                    default_tree,
                    tree_override=tree_override,
                    serve=serve,
                    rows_doc=rows_doc,
                    rows_source=rows_source,
                    rows_problem=rows_problem,
                    queue_rows=queue_rows,
                    queue_source=queue_source,
                    queue_problem=queue_problem,
                    surfaces=list(surfaces),
                )
                section = compute_section(entries, record, moment)
    counts = section["counts"]
    lines = [
        f"stop check over {section['record']} "
        f"({counts['stand_downs']} stand-down(s), "
        f"{counts['claims']} claim(s): {counts['stands']} "
        f"standing, {counts['defects']} defect(s), "
        f"{counts['unverified']} unverified)",
    ]
    lines.extend(section_lines(section))
    lines.append(f"provenance: {section['provenance']}.")
    status = "PASS" if section["state"] == "sound" else "FAIL"
    fields = {
        "state": section["state"],
        "stand_downs": counts["stand_downs"],
        "claims": counts["claims"],
        "stands": counts["stands"],
        "defects": counts["defects"],
        "unverified": counts["unverified"],
        "record": section["record"],
    }
    return Found(lines=lines, status=status, fields=fields), section


def _handed_json(path_text: str, kind: str):
    """(value, source, problem) for one handed read
    file: its parsed JSON and the source line that
    names it, or the problem that stands in its
    place — a handed read that cannot be read makes
    its leg unverified on that ground, never a
    silent fall-through to another read."""
    path = Path(path_text).expanduser()
    try:
        value = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        return None, "", f"the handed {kind} read at {path} cannot be read: {exc}"
    return value, f"the handed {kind} read at {path}", ""


def _refusal(ctx, lines: list[str], error: str) -> tuple[str, dict]:
    ctx.out.extend(lines)
    return "FAIL", {"error": error}


def stop_check(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status stop-check``."""
    args = ctx.args
    rows_doc, rows_source, rows_problem = None, "", ""
    queue_rows, queue_source, queue_problem = None, "", ""
    if str(getattr(args, "rows_read", "") or ""):
        rows_doc, rows_source, rows_problem = _handed_json(
            str(args.rows_read), "rows"
        )
        if not isinstance(rows_doc, dict):
            rows_doc, rows_problem = None, (
                rows_problem
                or "the handed rows read is not a composition"
            )
    if str(getattr(args, "queue_read", "") or ""):
        value, queue_source, queue_problem = _handed_json(
            str(args.queue_read), "queue"
        )
        if isinstance(value, dict):
            value = value.get("rows")
        if isinstance(value, list):
            queue_rows = value
        elif not queue_problem:
            queue_problem = (
                "the handed queue read carries no rows list"
            )
    surfaces = tuple(
        Path(text).expanduser()
        for text in (getattr(args, "surface", None) or [])
    )
    tree_override = None
    if str(getattr(args, "tree", "") or ""):
        tree_override = Path(str(args.tree)).expanduser()
    serve = str(getattr(args, "serve", "") or "")
    record_arg = str(getattr(args, "record", "") or "")
    root = _root(ctx)
    if record_arg:
        found, _section = run_stop_check(
            Path(record_arg).expanduser(),
            root,
            tree_override=tree_override,
            serve=serve,
            rows_doc=rows_doc,
            rows_source=rows_source,
            rows_problem=rows_problem,
            queue_rows=queue_rows,
            queue_source=queue_source,
            queue_problem=queue_problem,
            surfaces=surfaces,
        )
        ctx.out.extend(found.lines)
        return found.status, dict(found.fields)
    config, problems = statuspacket.load_config(root)
    if problems:
        return _refusal(
            ctx,
            problems + ["The check did not run."],
            "bad-config",
        )
    requester = str(
        getattr(args, "requester", "")
        or statuspacket.DEFAULT_REQUESTER
    )
    watch = statuspacket.resolve_watch(config, requester, None, "", "")
    if not serve:
        serve = str((watch.claims_domain or {}).get("url") or "")
    declared = watch.stand_downs or RECORD_REL
    found, _section = run_stop_check(
        _resolve(root, declared),
        root,
        tree_override=tree_override,
        serve=serve,
        rows_doc=rows_doc,
        rows_source=rows_source,
        rows_problem=rows_problem,
        queue_rows=queue_rows,
        queue_source=queue_source,
        queue_problem=queue_problem,
        surfaces=surfaces,
    )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)

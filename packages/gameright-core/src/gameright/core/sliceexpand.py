"""Context packet from the session-plan index: ``gameright
slice expand`` — Approach first, then core bodies, then
candidates.

The demo's ``slice.py expand`` (``plan_expand.py``), carried
into GameRight (issue #1334), with the packet hygiene the
house's test of the improvised substitute directed
(GR #1347, Function 2 — ``gameright look context``'s discipline
named as this command's): the packet's sources are declared —
they are the index, nothing else is read into it; bodies are
bounded by a hard cap, and what the cap leaves out is listed
with the way to open it, never silently dropped; an item that
no longer resolves is named in the packet as UNRESOLVED and
fails the run, never smoothed over. The demo's default budget
(2,000,000 characters — a cap that could not bind) is not
carried: the default here is 60,000 characters of pasted
bodies, a session artefact's size, with --budget to move it.

    gameright slice expand                 packet into this run's summary
    gameright slice expand --check         resolve every core and candidate item; write nothing; FAIL lists the bad ones
    gameright slice expand --out session-context.md   write the packet file (slice open does this before launch)
    gameright slice expand --only K2,C3    just those items' bodies (open a candidate on demand)

Kept sections that are still the seed placeholder are omitted.
Where the card's identity names a flow run (``run:``), the
packet carries the run record's step states as the Latest
results' standing source (GR #1347's third named input: the
flow's own records are the kept heads' content source) — cited
from ``flow-runs/<id>/record.json``, never copied into the
card; a named run with no record standing is named as absent,
not treated as an error.
"""
from __future__ import annotations

from pathlib import Path

from . import sliceindex as si
from .found import Found, _fail, _pass, _root

PLAN = "session-plan.md"
BUDGET = 60_000  # characters of pasted core bodies before the rest are listed, not pasted
_TRUST = "Check this against the core bodies. If they disagree, trust the code and `gameright slice adjust approach`, then edit."


def load(root: Path) -> si.Index | None:
    path = root / PLAN
    if not path.is_file():
        return None
    gathered = si.split_plan(path.read_text(encoding="utf-8-sig", errors="replace"))[1]
    if not gathered:
        return None
    return si.parse(gathered)


def check(root: Path, idx: si.Index) -> list[str]:
    bad = [f"{it.id} {it.kind} `{it.ref}`: {err}" for it in idx.items if (err := si.resolve(root, it)[0])]
    bad += [f"{it.id}: candidate without a condition" for it in idx.items if not it.core and not it.note]
    if not any(it.core for it in idx.items):
        bad.append("the index has no core items")
    return bad


def _sections(head: str) -> list[tuple[str, str]]:
    lines = head.splitlines()
    idxs = [i for i, ln in enumerate(lines) if ln.startswith("## ")]
    out: list[tuple[str, str]] = []
    for n, i in enumerate(idxs):
        end = idxs[n + 1] if n + 1 < len(idxs) else len(lines)
        out.append((lines[i].strip(), "\n".join(lines[i + 1:end]).strip()))
    return out


def _plan_notes(root: Path) -> list[str]:
    """Real kept sections, Approach first. Seed placeholders are omitted (they are not notes)."""
    from .sliceplan import KEPT_HEADS

    path = root / PLAN
    head = path.read_text(encoding="utf-8-sig", errors="replace").split(si.MARKER, 1)[0]
    skip = {body.strip() for _, body in KEPT_HEADS}
    real = [(t, b) for t, b in _sections(head) if b.strip() and b.strip() not in skip]
    ordered = [s for s in real if s[0] == "## Approach"] + [s for s in real if s[0] != "## Approach"]
    if not ordered:
        return []
    lines = ["## Plan", ""]
    for title, body in ordered:
        lines += [f"### {title[3:].strip()}", "", body.strip(), ""]
        if title == "## Approach":
            lines += [_TRUST, ""]
    return lines


def _flow_run_lines(root: Path, idx: si.Index) -> list[str]:
    """The flow run record's step states, when the card's
    identity names a run — the kept record the flow produced,
    cited as the Latest results' source. Absent records and
    unreadable ones are named, never an error."""
    run = idx.get("run")
    if not run:
        return []
    from .flowrun import read_record

    record, problem = read_record(root, run)
    if problem:
        return ["## Flow run", "", f"run {run}: its record cannot be read — {problem}", ""]
    if record is None:
        return ["## Flow run", "", f"run {run}: no record stands under flow-runs/{run}/.", ""]
    lines = ["## Flow run", "", f"run {run} — the run record's step states "
             "(the Latest results' standing source):", ""]
    steps = record.get("steps") or []
    if not steps:
        lines += ["(no steps recorded yet)", ""]
    for entry in steps:
        detail = str(entry.get("detail") or "")
        if len(detail) > 160:
            detail = detail[:157] + "..."
        lines.append(f"- {entry.get('step')}: {entry.get('state')}" + (f" — {detail}" if detail else ""))
    lines.append("")
    return lines


def _body(root: Path, it: si.Item) -> list[str]:
    err, lines = si.resolve(root, it)
    note = f" - {it.note}" if it.note else ""
    loc = f" {lines[0]}" if lines and lines[0].startswith("(L") else ""
    head = f"#### {it.id} {it.kind} `{it.ref}`{note}{loc}".rstrip()
    rest = lines[1:] if lines and lines[0].startswith("(L") else lines
    if err:
        return [head, f"UNRESOLVED: {err}", ""]
    fence = it.kind in ("func", "file") or (it.kind == "doc" and not it.ref.split("#")[0].endswith(".md"))
    return [head] + (["```"] + rest + ["```"] if fence else rest) + [""]


def packet(root: Path, idx: si.Index, only: list[str], budget: int) -> tuple[str, list[str]]:
    """(packet text, ids listed but not pasted because of the budget)."""
    out = ["# Session context (generated by `gameright slice expand`; do not edit, change the index with `gameright slice adjust`)", ""]
    if not only:
        out += _plan_notes(root)
        out += _flow_run_lines(root, idx)
    out += [f"- {k}: {v}" for k, v in idx.identity] + [""]
    skipped: list[str] = []
    picked = [idx.find(t) for t in only] if only else [it for it in idx.items if it.core]
    missing = [t for t, it in zip(only, picked) if it is None] if only else []
    used = 0
    out += ["## Core" if not only else "## Requested", ""]
    for it in [p for p in picked if p is not None]:
        body = _body(root, it)
        size = sum(len(x) + 1 for x in body)
        if used + size > budget and used:
            skipped.append(it.id)
            out += [f"#### {it.id} {it.kind} `{it.ref}` - over budget, open with `gameright slice expand --only {it.id}`", ""]
            continue
        used += size
        out += body
    out += [f"UNKNOWN id/ref: {t}" for t in missing]
    if not only:
        cands = [it for it in idx.items if not it.core]
        out += ["## Candidates (open with `gameright slice expand --only ID` when the condition holds)", ""]
        out += [f"- {it.id} {it.kind} `{it.ref}` - when: {it.note}" for it in cands] or ["(none)"]
        out += ["", "## Card", "", idx.card or "(no card)"]
    return "\n".join(out).rstrip() + "\n", skipped


def build_expand(
    root: Path,
    check_only: bool,
    out_rel: str,
    only: list[str],
    budget: int,
    all_out: bool = False,
) -> Found:
    idx = load(root)
    if idx is None:
        return _fail(["no session-plan.md index here; `gameright slice plan` writes the seed first"],
                     error="no-plan")
    if check_only:
        bad = check(root, idx)
        body = bad if bad else [f"index ok: {len(idx.items)} items resolve"]
        fields = {"check": True, "unresolved": len(bad)}
        return _fail(body, **fields) if bad else _pass(body, **fields)
    text, skipped = packet(root, idx, only, budget)
    status_fail = "UNRESOLVED:" in text or "UNKNOWN id/ref:" in text
    target_rel = out_rel if out_rel else ("" if (only or all_out) else "session-context.md")
    if target_rel:
        (root / target_rel).write_text(text, encoding="utf-8")
    pkt_lines = text.splitlines()
    fields = {"packet_lines": len(pkt_lines), "skipped": len(skipped),
              "chars": len(text), "wrote": target_rel or None}
    if all_out or only:
        return _fail(pkt_lines, **fields) if status_fail else _pass(pkt_lines, **fields)
    summary = [
        f"packet: wrote {target_rel} ({len(pkt_lines)} lines, {len(text)} chars, {len(skipped)} skipped).",
        "Pass --all to print the full packet to stdout, or --only ID to open one item.",
    ]
    if skipped:
        summary.append("over budget: " + ", ".join(skipped))
    if status_fail:
        bad_lines = [ln for ln in pkt_lines if "UNRESOLVED:" in ln or "UNKNOWN id/ref:" in ln]
        summary.extend(bad_lines)
        return _fail(summary, **fields)
    return _pass(summary, **fields)


def expand(ctx) -> tuple[str, dict]:
    """Handler for gameright slice expand."""
    args = ctx.args
    only = [t.strip() for t in str(getattr(args, "only", "") or "").split(",") if t.strip()]
    found = build_expand(
        _root(ctx), bool(getattr(args, "check", False)), str(getattr(args, "out", "") or ""),
        only, int(getattr(args, "budget", BUDGET) or BUDGET),
        bool(getattr(args, "all", False)),
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields

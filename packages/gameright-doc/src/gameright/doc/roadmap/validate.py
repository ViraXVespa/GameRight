from __future__ import annotations
from datetime import date
from .constants import DATE_RE, ID_RE, MID_RE, MODES, STATUSES
from .model import Roadmap
from .model_citations import prose_citation_problems


# ---------------------------------------------------------------------------
# validation and derived state
# ---------------------------------------------------------------------------


def _valid_date(value: str) -> bool:
    if not DATE_RE.fullmatch(value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _group_extras_problems(out: list[str], kind: str, entry) -> None:
    if entry.stretch and entry.stretch.strip().lower() not in ("true", "false"):
        out.append(
            f"{kind} {entry.id}: `stretch:` is {entry.stretch!r}; "
            "true or false is expected"
        )
    if entry.by and not _valid_date(entry.by):
        out.append(
            f"{kind} {entry.id}: `by:` is {entry.by!r}; "
            "a date as YYYY-MM-DD is expected"
        )


def roadmap_problems(rm: Roadmap) -> list[str]:
    """Every way the parsed roadmap breaks the format's own rules."""
    out: list[str] = []
    if rm.mode_value and rm.mode_value not in MODES:
        out.append(
            f"`mode:` is {rm.mode_value!r}; must be one of "
            f"{', '.join(MODES)}"
        )
    for key in ("start", "deadline"):
        value = getattr(rm, key)
        if value and not _valid_date(value):
            out.append(
                f"`{key}:` is {value!r}; a date as YYYY-MM-DD is expected"
            )
    if rm.mode == "milestones" and rm.pillars:
        out.append(
            "the roadmap declares a `pillars:` section in milestone "
            "mode — pillars are the groups of pillar mode, and model "
            "v3 is one shape or the other; remove the section, or "
            "convert the roadmap to `mode: pillars`"
        )
    if rm.mode == "pillars" and rm.milestones:
        out.append(
            "the roadmap declares a `milestones:` section in pillar "
            "mode — pillar mode has no milestone layer; move each "
            "milestone's items to name their pillar with `pillar:`, "
            "or set `mode: milestones`"
        )
    seen: set[str] = set()
    for p in rm.pillars:
        if p.id in seen:
            out.append(f"pillar {p.id} is declared twice")
        seen.add(p.id)
        if not MID_RE.match(p.id):
            out.append(f"pillar {p.id}: id must be letters, digits, dashes")
        if not p.title:
            out.append(f"pillar {p.id} has no title")
        _group_extras_problems(out, "pillar", p)
    seen = set()
    for m in rm.milestones:
        if m.id in seen:
            out.append(f"milestone {m.id} is declared twice")
        seen.add(m.id)
        if not m.title:
            out.append(f"milestone {m.id} has no title")
        if m.pillar:
            out.append(
                f"milestone {m.id} carries `pillar: {m.pillar}` — the "
                "#118 layered shape was retired in roadmap model v3: "
                "a roadmap is milestone-mode or pillar-mode, never "
                "both. To keep milestones, drop the `pillar:` fields "
                "(and the `pillars:` section); to work by pillars, "
                "set `mode: pillars` and give the items `pillar:` "
                "fields directly"
            )
        _group_extras_problems(out, "milestone", m)
    seen_items: set[str] = set()
    seen_issues: dict[int, str] = {}
    for it in rm.items:
        where = f"item {it.id or '(no id)'}"
        if not it.id:
            out.append("an item has no `id:` field")
        elif not ID_RE.match(it.id):
            out.append(f"{where}: id must be a lowercase kebab id")
        elif it.id in seen_items:
            out.append(f"item {it.id} is declared twice")
        seen_items.add(it.id)
        if it.issue:
            nums: list[int] = []
            bad = False
            for part in it.issue.split(","):
                part = part.strip()
                if not part.isdigit() or int(part) < 1:
                    bad = True
                    break
                nums.append(int(part))
            if bad:
                out.append(
                    f"{where}: `issue:` is {it.issue!r}; an issue number "
                    "or comma-separated issue numbers are expected "
                    "(e.g. `issue: 119` or `issue: 119, 120`)"
                )
            else:
                for num in nums:
                    if num in seen_issues:
                        out.append(
                            f"{where}: issue #{num} is also named by item "
                            f"{seen_issues[num]}; the tie is one item per issue"
                        )
                    else:
                        seen_issues[num] = it.id
        if not it.title:
            out.append(f"{where}: `title:` is empty")
        if rm.mode == "pillars":
            if it.milestone:
                out.append(
                    f"{where} names `milestone: {it.milestone}` in "
                    "pillar mode — items join pillars here; use "
                    "`pillar:`, or convert the roadmap to milestone mode"
                )
            if it.pillar and rm.pillar_by_id(it.pillar) is None:
                out.append(f"{where}: pillar {it.pillar} is not declared")
        else:
            if it.pillar:
                out.append(
                    f"{where} names `pillar: {it.pillar}` in milestone "
                    "mode — items join milestones here; use "
                    "`milestone:`, or convert the roadmap to pillar mode"
                )
            if it.milestone and rm.milestone_by_id(it.milestone) is None:
                out.append(f"{where}: milestone {it.milestone} is not declared")
        if it.stretch and it.stretch.strip().lower() not in ("true", "false"):
            out.append(
                f"{where}: `stretch:` is {it.stretch!r}; "
                "true or false is expected"
            )
        if it.status not in STATUSES:
            out.append(
                f"{where}: `status:` is {it.fields.get('status')!r}; "
                f"must be one of {', '.join(STATUSES)}"
            )
    return out


def citation_problems(rm: Roadmap) -> list[str]:
    """The #260 citation rule, enforced by `check` (not by the
    format validation above, so the edit commands stay usable on a
    roadmap that still has items to cite): every item either cites
    the GitHub issue(s) it tracks — its state derives from the
    board — or is marked `manual:` with the reason its state is
    kept by hand. An item with neither has no source of truth for
    its state, which is how a roadmap freezes while work lands.
    Citations count by every shape the collector reads — the
    `issue:` field and "also cites" prose clauses (#268) — and a
    citation-shaped clause it cannot consume is itself a problem:
    derivation must never read part of a citation as the whole.
    The `ahead:` stated evidence (#757) is judged here too: a mark
    with no stated evidence text, and a mark on an item citing no
    issue, both leave the item's state without the source the
    mark claims to be."""
    out: list[str] = []
    for it in rm.items:
        where = f"item {it.id or '(no id)'}"
        out += prose_citation_problems(it)
        if "ahead" in it.fields and not it.ahead.strip():
            out.append(
                f"{where} is marked `ahead:` with no stated evidence "
                "— the marker must state the evidence the item's "
                "ahead state rests on"
            )
        elif it.ahead and not it.cited_issues:
            out.append(
                f"{where} is marked `ahead:` but cites no issue "
                "— the mark states a state ahead of the "
                "board's derivation over the item's cited "
                "issues, and an item citing none has no "
                "derivation to stand ahead of: cite the "
                "issue(s) it tracks (`issue:`), or mark it "
                "`manual:` if its state is kept by hand"
            )
        if "manual" in it.fields and not it.manual.strip():
            out.append(
                f"{where} is marked `manual:` with no reason — the "
                "marker must state why the item is kept by hand"
            )
        elif it.cited_issues and it.manual:
            out.append(
                f"{where} cites issue(s) and is marked `manual:` — "
                "the two state sources fight; cite the issue(s) or "
                "mark it manual, not both"
            )
        elif not it.cited_issues and not it.manual:
            out.append(
                f"{where} cites no issue and is not marked `manual:` "
                "— its state has no source of truth: name the "
                "issue(s) it tracks (`issue:`), or mark it `manual:` "
                "with the reason it is kept by hand"
            )
    return out

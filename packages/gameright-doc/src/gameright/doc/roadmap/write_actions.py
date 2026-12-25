from __future__ import annotations
from pathlib import Path
from .. import docio
from gameright.core.found import (
    Found,
    _action_result,
    _content_line,
    _fail,
    _folded_block,
    _gh,
    _gh_json,
    _gh_on_path,
    _git,
    _missing_root,
    _pass,
    github_stand_down,
    read_only_stand_down,
    read_routes,
)
from gameright.core.doclayout import tree_path
from .constants import ID_RE, ROADMAP_REL, STATUSES, _Refused
from .model import Roadmap
from .edits import _append_section, _insert_at, _item_block, _stretch_opt
from .edits_fields import _set_field, _shift_positions
from .parser import parse_roadmap
from .validate import roadmap_problems


# ---------------------------------------------------------------------------
# loading
# ---------------------------------------------------------------------------


def _load(root: Path) -> tuple[Path, docio.TextFile, Roadmap]:
    path = tree_path(root, ROADMAP_REL)
    try:
        before = docio.read_text(path)
    except (OSError, UnicodeDecodeError):
        raise _Refused(
            f"{ROADMAP_REL} is not readable UTF-8 text; refusing to act on it."
        ) from None
    return path, before, parse_roadmap(before.text)


def _problems_found(problems: list[str], rm: Roadmap) -> Found:
    lines = [f"{len(problems)} roadmap problem(s):"] + [f"- {p}" for p in problems]
    return _fail(lines, milestones=len(rm.milestones), items=len(rm.items),
                 problems=len(problems))


def _require_valid(rm: Roadmap) -> None:
    problems = roadmap_problems(rm)
    if problems:
        raise _Refused(
            "the roadmap has problems; refusing to edit it until they are "
            "fixed (`gameright doc roadmap check` lists them): "
            + "; ".join(problems)
        )


def _issue_value(raw: str) -> str:
    """A --issue value, canonical: one issue number or a
    comma-separated list of them, each >= 1, none repeated."""
    nums: list[int] = []
    for part in raw.split(","):
        part = part.strip()
        if not part.isdigit() or int(part) < 1:
            raise _Refused(
                f"--issue is {raw!r}; an issue number or comma-separated "
                "issue numbers are expected (e.g. --issue 119 or "
                "--issue 119,120)."
            )
        if int(part) in nums:
            raise _Refused(f"--issue is {raw!r}; issue #{int(part)} repeats.")
        nums.append(int(part))
    return ", ".join(str(n) for n in nums)


def _do_add(root: Path, opts: dict) -> Found:
    iid = str(opts.get("id") or "")
    title = str(opts.get("title") or "")
    mid = str(opts.get("milestone") or "")
    pid = str(opts.get("pillar") or "")
    issue = str(opts.get("issue") or "")
    manual = str(opts.get("manual") or "")
    ahead = str(opts.get("ahead") or "")
    needs = str(opts.get("needs") or "")
    group = str(opts.get("group") or "")
    want = str(opts.get("want") or "")
    stretch = _stretch_opt(opts.get("stretch")) or ""
    if not ID_RE.match(iid):
        raise _Refused(f"{iid or '(no id)'} must be a new lowercase kebab id (letters, digits, dashes).")
    if not title:
        raise _Refused("add needs --title.")
    if issue:
        issue = _issue_value(issue)
    path, before, rm = _load(root)
    _require_valid(rm)
    if rm.item_by_id(iid) is not None:
        raise _Refused(f"item {iid} already exists; pick a new id or set it.")
    if rm.mode == "pillars":
        if mid:
            raise _Refused(
                "this roadmap is in pillar mode, which has no "
                "milestones; name the item's pillar with --pillar."
            )
        if pid and rm.pillar_by_id(pid) is None:
            known = ", ".join(p.id for p in rm.pillars) or "none"
            raise _Refused(f"pillar {pid} is not declared; pillars: {known}.")
        gid, gfield = pid, "pillar"
    else:
        if pid:
            raise _Refused(
                "this roadmap is in milestone mode; items join "
                "milestones — name the item's milestone with "
                "--milestone (pillars are the groups of pillar mode)."
            )
        if mid and rm.milestone_by_id(mid) is None:
            known = ", ".join(m.id for m in rm.milestones) or "none"
            raise _Refused(f"milestone {mid} is not declared; milestones: {known}.")
        gid, gfield = mid, "milestone"
    if issue:
        wanted = {int(p) for p in issue.split(", ")}
        if any(wanted & set(it.issues) for it in rm.items):
            raise _Refused(
                f"issue #{issue} is already named by another item; "
                "the tie is one item per issue."
            )
    lines = before.text.split("\n")
    block = _item_block(
        iid, title, mid if rm.mode == "milestones" else "",
        pid if rm.mode == "pillars" else "", issue, needs, group,
        stretch, want, manual=manual, ahead=ahead,
    )
    at = _insert_at(rm, rm.items, "items")
    if at is None:
        _append_section(lines, "items:", block)
    else:
        lines[at:at] = block
    docio.write_text(path, "\n".join(lines), eol=before.eol, bom=before.bom)
    if gid:
        return _pass([f"{ROADMAP_REL}: item {iid} added to {gid} (planned)"], id=iid, changed=1)
    return _pass(
        [
            f"{ROADMAP_REL}: item {iid} added to the holding pen (planned) — "
            f"no {gfield} yet; assign one with "
            f"`gameright doc roadmap set --id {iid} --{gfield} <id>`."
        ],
        id=iid, changed=1,
    )


def _do_set(root: Path, opts: dict) -> Found:
    iid = str(opts.get("id") or "")
    path, before, rm = _load(root)
    _require_valid(rm)
    item = rm.item_by_id(iid)
    if item is None:
        known = ", ".join(it.id for it in rm.items) or "none"
        raise _Refused(f"no item {iid or '(none named)'}; items: {known}.")
    changes: list[tuple[str, str | None]] = []
    for key in (
        "status", "milestone", "pillar", "issue", "manual", "ahead",
        "title", "needs", "group", "stretch", "want",
    ):
        val = opts.get(key)
        if val is None:
            continue
        if key == "stretch":
            canon = _stretch_opt(val)
            changes.append((key, canon or None))
            continue
        val = str(val)
        if key == "status" and val not in STATUSES:
            raise _Refused(f"--status must be one of {', '.join(STATUSES)}.")
        if key == "issue" and val == "":
            changes.append((key, None))
            continue
        if key == "issue":
            val = _issue_value(val)
            wanted = {int(p) for p in val.split(", ")}
            holder = next(
                (it for it in rm.items
                 if it.id != iid and wanted & set(it.issues)),
                None,
            )
            if holder is not None:
                raise _Refused(
                    f"issue #{val} is already named by item {holder.id}; "
                    "the tie is one item per issue."
                )
            changes.append((key, val))
            continue
        if key in ("milestone", "pillar"):
            if rm.mode == "pillars" and key == "milestone":
                raise _Refused(
                    "this roadmap is in pillar mode, which has no "
                    "milestones; move the item with --pillar."
                )
            if rm.mode == "milestones" and key == "pillar":
                raise _Refused(
                    "this roadmap is in milestone mode; move the item "
                    "with --milestone (pillars are the groups of "
                    "pillar mode)."
                )
            if val == "":
                # An empty group flag deliberately moves the item
                # into the holding pen.
                changes.append((key, None))
                continue
            lookup = rm.pillar_by_id if key == "pillar" else rm.milestone_by_id
            if lookup(val) is None:
                known = ", ".join(g.id for g in rm.groups()) or "none"
                raise _Refused(f"{key} {val} is not declared; {key}s: {known}.")
            changes.append((key, val))
            continue
        if key == "title" and not val.strip():
            raise _Refused("--title cannot be empty.")
        if key in ("needs", "group", "want", "manual", "ahead") and val == "":
            changes.append((key, None))
        else:
            changes.append((key, val))
    if not changes:
        raise _Refused(
            "set needs --status, --milestone, --pillar, --issue, "
            "--manual, --ahead, --title, --needs, --group, "
            "--stretch, or --want."
        )
    lines = before.text.split("\n")
    changed: list[str] = []
    for key, val in changes:
        did, splice = _set_field(lines, item, key, val)
        if splice is not None:
            _shift_positions(rm, splice[0], splice[1], item)
        if did:
            changed.append(key if val is not None else f"{key} (cleared)")
    if changed:
        docio.write_text(path, "\n".join(lines), eol=before.eol, bom=before.bom)
    note = ", ".join(changed) or "no change"
    return _pass([f"{ROADMAP_REL}: item {iid}: {note}"], id=iid,
                 changed=len(changed))

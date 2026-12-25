from __future__ import annotations
import re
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
from .model import Item
from .constants import ROADMAP_REL
from .edits import _append_section, _insert_at, _item_block
from .issues_axes import _citation_what, _whole_citations
from .board_claims import _claimed_by_citation
from .board_read import _group_label_prefix, _read_universe, _universe_info
from .write_actions import _load, _require_valid
from .edits_fields import _set_field, _shift_positions


def _sync_info(lines: list[str], repo: str = "") -> Found:
    return _universe_info(
        lines, repo, changed=0, pulled=0, imported=0, conflicts=0
    )


def _issue_item_id(title: str, num: int, taken: set[str]) -> str:
    """A new item id for an imported issue: the title slugified to
    the kebab shape item ids take, disambiguated with the issue
    number when the slug is taken (or all the title offers)."""
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    if len(slug) > 60:
        slug = slug[:60].rstrip("-")
    if not slug:
        slug = f"issue-{num}"
    candidate = slug
    step = 1
    while candidate in taken:
        step += 1
        suffix = f"-{num}" if step == 2 else f"-{num}-{step - 1}"
        candidate = slug + suffix
    return candidate


def _do_sync(root: Path, opts: dict) -> Found:
    """`sync`: pull GitHub state into the source. The one roadmap
    action that writes based on GitHub state — it only ever READS
    GitHub (the drift read's `gh` discipline) and writes the local
    source, through the same in-place edit machinery as add/set."""
    path, before, rm = _load(root)
    _require_valid(rm)
    dry_run = bool(opts.get("dry_run"))
    got = _read_universe(
        root, rm, opts, "sync", "; nothing was written", _sync_info
    )
    if isinstance(got, Found):
        return got
    repo, known, unreadable = got
    prefix = _group_label_prefix(rm)
    noun = rm.group_noun
    claimed_any = _claimed_by_citation(rm.items)
    if not known and not unreadable:
        # The #64 rule, as in the drift read: nothing was read, so
        # there is nothing a PASS could honestly claim.
        return _sync_info([
            f"nothing to pull on {repo}: no issue carries a "
            f"{prefix}<id> label and no roadmap item names an issue. "
            "The sync changed nothing."
        ], repo)
    # Status pull: a closed linked issue moves its item to done —
    # for an item citing several issues, only when ALL of them
    # have closed (the derivation rule: done means the whole
    # citation is closed — the `issue:` field's numbers and the
    # "also cites" prose alike). The reverse — an open cited
    # issue under a done item — is a conflict for a human, never
    # a silent flip back.
    pulls: list[Item] = []
    conflicts: list[str] = []
    for it, cited, states in _whole_citations(rm, known, unreadable):
        if all(s == "CLOSED" for s in states) and it.status != "done":
            pulls.append(it)
        elif it.status == "done" and any(s != "CLOSED" for s in states):
            open_num = next(
                n for n in cited if known[n]["state"] != "CLOSED"
            )
            conflicts.append(
                f"item {it.id} is done but issue #{open_num} is open — "
                "close the issue, or move the item back "
                "(sync never flips a done item back)"
            )
    for it in unreadable:
        what = _citation_what(it)
        conflicts.append(
            f"item {it.id} names {what}, which could not "
            f"be read on {repo} — left unchanged"
        )
    # Holding-pen import: a labelled issue no item claims — by
    # field or by prose citation — becomes a new pen item. Its
    # group label is reported as the suggested assignment; sync
    # never assigns a group itself.
    declared = {g.id for g in rm.groups()}
    imports: list[tuple[int, dict, list[str]]] = []
    for num in sorted(known):
        if num in claimed_any:
            continue
        rec = known[num]
        glabels = sorted(
            name for name in rec["labels"] if name.startswith(prefix)
        )
        if glabels:
            imports.append((num, rec, glabels))
    lines = before.text.split("\n")
    applied: list[str] = []
    for it in pulls:
        did, splice = _set_field(lines, it, "status", "done")
        if splice is not None:
            _shift_positions(rm, splice[0], splice[1], it)
        if did:
            if len(it.cited_issues) == 1:
                evidence = f"(issue #{it.cited_issues[0]} is closed)"
            else:
                cited = ", ".join(f"#{n}" for n in it.cited_issues)
                evidence = f"(issues {cited} are closed)"
            applied.append(
                f"item {it.id}: status {it.status} -> done {evidence}"
            )
    taken = {it.id for it in rm.items}
    for num, rec, glabels in imports:
        title = rec["title"].strip() or f"Issue #{num}"
        iid = _issue_item_id(title, num, taken)
        taken.add(iid)
        status = "done" if rec["state"] == "CLOSED" else "planned"
        block = _item_block(iid, title, "", "", str(num), "", "", "", "")
        at = _insert_at(rm, rm.items, "items")
        if at is None:
            before_len = len(lines)
            _append_section(lines, "items:", block)
            start = len(lines) - len(block)
            rm.section_lines["items"] = next(
                i for i in range(before_len, len(lines))
                if lines[i] == "items:"
            )
        else:
            lines[at:at] = block
            _shift_positions(rm, at - 1, len(block), None)
            start = at
        # The imported item, recorded on the threaded model with
        # the spans the block's four lines (id, title, issue,
        # status) parse to — the next import's insert point and a
        # status pull on this item both read them (#312).
        imported = Item(
            fields={
                "id": iid, "title": title, "issue": str(num),
                "status": "planned",
            },
            spans={
                "id": (start, start),
                "title": (start + 1, start + 1),
                "issue": (start + 2, start + 2),
                "status": (start + 3, start + 3),
            },
            start=start, end=start + len(block) - 1,
        )
        rm.items.append(imported)
        rm._note_item_added(imported)
        if status == "done":
            _did, splice = _set_field(lines, imported, "status", "done")
            if splice is not None:
                _shift_positions(rm, splice[0], splice[1], imported)
        suggest: list[str] = []
        for lab in glabels:
            gid = lab[len(prefix):]
            if gid in declared:
                suggest.append(f"suggested assignment: {noun} {gid} (label {lab})")
            else:
                suggest.append(
                    f"carries {lab}, a {noun} the roadmap does not declare"
                )
        applied.append(
            f"issue #{num} ({title}) imported into the holding pen as "
            f"item {iid} ({status}); " + "; ".join(suggest)
        )
    fields = {
        "repo": repo, "issues": len(known), "changed": len(applied),
        "pulled": len(pulls), "imported": len(imports),
        "conflicts": len(conflicts), "dry_run": dry_run,
    }
    out: list[str] = []
    if dry_run:
        if applied:
            out.append(
                f"sync dry run against {repo}: {len(applied)} change(s) "
                "would be made (nothing was written):"
            )
        else:
            out.append(
                f"sync dry run against {repo}: the roadmap is already "
                "in sync — nothing would change"
            )
    elif applied:
        docio.write_text(path, "\n".join(lines), eol=before.eol, bom=before.bom)
        out.append(
            f"roadmap sync against {repo}: {len(applied)} change(s) "
            f"written to {ROADMAP_REL}:"
        )
    else:
        out.append(
            f"roadmap already in sync with {repo}: {len(known)} "
            "issue(s) read, nothing to pull or import"
        )
    out += [f"- {line}" for line in applied]
    if applied and not dry_run:
        out.append(
            "run `gameright doc roadmap render` to refresh the "
            "rendered surfaces"
        )
    if conflicts:
        out.append(
            f"{len(conflicts)} conflict(s) for a human "
            "(sync reports these; it never resolves them):"
        )
        out += [f"- {line}" for line in conflicts]
    return _pass(out, **fields)

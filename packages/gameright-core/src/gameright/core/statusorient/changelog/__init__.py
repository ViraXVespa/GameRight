from __future__ import annotations
from pathlib import Path
from ..changelog import (
    _base_pool,
    _derivation_scope,
    _discover_base_ref,
    base_from,
    chain_head,
    derive_version,
    git_tags,
)
from ..changelogpool import EntryError, load_entries, read_mode
from ..rulings import ruling_line, rulings_section


CHANGELOG_REL = "CHANGELOG.md"


CHANGELOG_DIR_REL = "changelog"


UNRELEASED_REL = "changelog/unreleased"


MODE_REL = "changelog/mode"


def _changelog_section(root: Path) -> dict:
    changelog_dir = root / CHANGELOG_DIR_REL
    changelog_file = root / CHANGELOG_REL
    if not changelog_file.is_file() and not changelog_dir.is_dir():
        return {"state": "undeclared"}
    section: dict = {"state": "read", "problems": []}
    mode, mode_problem = read_mode(changelog_dir)
    section["mode"] = mode
    section["mode_source"] = (
        MODE_REL if (changelog_dir / "mode").is_file()
        else "the default (no changelog/mode stands)"
    )
    if mode_problem:
        section["problems"].append(mode_problem)
    entries, entry_problems = load_entries(
        root / UNRELEASED_REL, mode, require_kind=False
    )
    section["pending"] = [
        {
            "name": entry.name,
            "label": (
                str(entry.label)
                if entry.label is not None
                else "unassigned (versionless working entry; the "
                "landing step assigns its number)"
            ),
            "bump": entry.bump,
            "ship": entry.ship,
        }
        for entry in entries
    ]
    section["pending_count"] = len(entries)
    section["problems"].extend(entry_problems)
    text = ""
    if changelog_file.is_file():
        try:
            text = changelog_file.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            section["problems"].append(
                f"CHANGELOG.md cannot be read as UTF-8 text ({exc})"
            )
    # The derived figure states the label the next entry
    # must carry, so it reads the chain the way `next` and the
    # change check read it (#783): anchored to the discovered
    # base ref's pool, through the same batched base read, when
    # a base stands — never from this tree's pool alone while
    # the chain also stands at a remote. The pending list above
    # stays this tree's own pool, a fact about this tree; the
    # derivation's pool is the union the scope line names. A
    # remote with no discoverable base is an unreadable state
    # for the figure: it is named as a problem, not served from
    # the partial pool.
    base_ref, standalone, anchor_problem = _discover_base_ref(root)
    derive_entries = entries
    derive_text = text
    derive_problems = list(entry_problems)
    if anchor_problem:
        section["problems"].append(anchor_problem)
        derive_problems.append(anchor_problem)
    elif base_ref is not None:
        try:
            _names, base_entries, base_text, base_problems = _base_pool(
                root, base_ref
            )
        except EntryError as exc:
            section["problems"].append(str(exc))
            derive_problems.append(str(exc))
        else:
            section["problems"].extend(base_problems)
            derive_problems.extend(base_problems)
            standing = {entry.name for entry in base_entries}
            derive_entries = [
                *base_entries,
                *[e for e in entries if e.name not in standing],
            ]
            derive_text = base_text
            section["base_ref"] = base_ref
    base = None
    try:
        base, base_source = base_from(git_tags(root), derive_text)
    except EntryError as exc:
        section["problems"].append(str(exc))
    if base is not None:
        section["current"] = str(base)
        section["current_source"] = (
            f"{base_source} at {base_ref}" if base_ref is not None
            else base_source
        )
        section["chain_head"] = str(chain_head(base, derive_entries))
        # The derived figure is served only over a pool and
        # a mode that both read clean: deriving from a
        # partial pool would fabricate the label the next
        # entry must carry.
        if not derive_problems and not mode_problem:
            derived = derive_version(base, derive_entries, mode)
            section["derived"] = (
                str(derived) if derived is not None else None
            )
        else:
            section["derived"] = None
    section["scope"] = _derivation_scope(mode, base_ref, standalone)
    section["sources"] = [CHANGELOG_REL, UNRELEASED_REL + "/", MODE_REL]
    if base_ref is not None:
        section["sources"].append(f"{base_ref}:{CHANGELOG_REL}")
    if section["problems"]:
        section["state"] = "unreadable"
    return section


def _changelog_lines(section: dict) -> list[str]:
    if section["state"] == "undeclared":
        return [
            "changelog: no CHANGELOG.md and no changelog/ "
            "stand in this tree — no version line is served, "
            "and none is invented."
        ]
    if section["state"] == "unreadable":
        lines = ["changelog: the declared sources could not be read:"]
        lines.extend(f"- {p}" for p in section["problems"])
        return lines
    lines = [
        f"version: the current line is {section['current']} "
        f"(base from {section['current_source']})",
        f"changelog: mode {section['mode']} (declared by "
        f"{section['mode_source']}); {section['pending_count']} "
        f"entr{'y' if section['pending_count'] == 1 else 'ies'} "
        f"pending in {UNRELEASED_REL}/",
    ]
    if section["derived"] is not None:
        if section["mode"] == "pooled":
            lines.append(
                f"the pool derives {section['derived']} — name "
                f"the next entry {section['derived']}-<slug>.md "
                f"in {UNRELEASED_REL}/, carrying the label every "
                "pending entry carries"
            )
        elif section["mode"] == "weekly":
            lines.append(
                f"the pool derives {section['derived']} — the "
                "chain's end; the next entry takes its landing "
                "week's next count at landing"
            )
        else:
            lines.append(
                f"the pool derives {section['derived']} — the "
                "chain's end, which the next entry renumbers"
            )
    elif section["mode"] == "pooled":
        lines.append(
            "the pool is empty, so no next label is derived: "
            f"the next entry's label is the current line "
            f"{section['current']} raised by its own bump"
        )
    elif section["mode"] == "weekly":
        lines.append(
            "the pool is empty, so no next label is derived: "
            "the next entry's label is its landing week's "
            "first count, assigned at landing"
        )
    else:
        lines.append(
            f"the chain stands at {section['chain_head']}: a "
            "new entry's label is the chain head raised by "
            "its own bump"
        )
    lines.append(f"  {section['scope']}")
    return lines


def _rulings_lines(section: dict) -> list[str]:
    if section["state"] == "undeclared":
        return [
            "rulings: no design/rulings.jsonl stands in this "
            "tree — no decision record is served, and none "
            "is invented."
        ]
    if section["state"] == "unreadable":
        lines = ["rulings: the declared record could not be read:"]
        lines.extend(f"- {p}" for p in section["problems"])
        return lines
    counts = section["counts"]
    query = section["query"]
    if query["paths"] or query["surfaces"]:
        scope = ", ".join(query["paths"] + query["surfaces"])
        head = (
            f"rulings: {len(section['governing'])} standing "
            f"ruling(s) govern {scope} "
            f"({section['source']}), ranked most specific "
            "first, newest within a tie:"
        )
    else:
        head = (
            f"rulings: {len(section['governing'])} standing "
            f"ruling(s) govern this tree "
            f"({section['source']}), ranked most specific "
            "first, newest within a tie:"
        )
    lines = [head]
    by_id = {r["id"]: r for r in section["governing"]}
    lines.extend(ruling_line(by_id[i]) for i in section["served"])
    if section["overflow"]:
        lines.append(
            f"  {len(section['overflow'])} more standing "
            f"ruling(s) stand beyond the briefing budget of "
            f"{section['budget_bytes']} bytes, named, never "
            f"silently cut: {', '.join(section['overflow'])} — "
            "narrow the point of work with --path / --surface "
            "to bring them into the briefing."
        )
    standing_elsewhere = counts["standing"] - len(section["governing"])
    if standing_elsewhere > 0:
        lines.append(
            f"  {standing_elsewhere} standing ruling(s) govern "
            "other paths and surfaces, not this point of work."
        )
    if counts["proposed"]:
        lines.append(
            f"  {counts['proposed']} proposed ruling(s) govern "
            "nothing until they are stood."
        )
    if counts["retired"] or counts["superseded"]:
        lines.append(
            f"  the record also carries {counts['retired']} "
            f"retired and {counts['superseded']} superseded "
            "ruling(s); they govern nothing, and their why "
            "and chains stand in the record."
        )
    for due in section["review_due"]:
        lines.append(
            f"  review due: [{due['id']}] — {due['reason']}."
        )
    if section["movement"] == "unavailable" and any(
        r["paths"] for r in section["governing"]
    ):
        lines.append(
            "  the movement read behind review stands "
            "unavailable (no git history could be read), so "
            "no ruling is cleared of review by movement — "
            "the absence is named, not read as stillness."
        )
    return lines

"""``gameright doc tunable``: the numbers layer in ``design/tunables*.md``.

A game tree's tunables docs are curated markdown tables — one row per
number, a Key cell and a Live cell — and the demo's rule was absolute:
*do not open the whole file to change one number.* Its
``docs.py tunable`` read and patched single rows; this is that doc
layer rebuilt on the registry:

    get    print the row(s) matching a key or alias
    set    patch one row's Live cell (exactly one match, or refuse)
    add    insert a row after an existing key's row, other cells `-`
    list   every row: file, line, key, Live value, section
    diff   drift check: one key, two different Live values = FAIL

The row grammar is the demo's (tunables_lib): tables under ``## ``
section headings, the Key column found by its header (``key`` or
``parameter``), the Live column by its header (``live`` or
``live default``, else the second column); a key cell's backticked
tokens and slash-separated parts are its aliases, and lookup tries
exact alias, then substring, then token-set match. Writes preserve
the file's BOM and line endings, and ``set`` with the value already
in place is a skip.

What is NOT ported, deliberately: the demo's code side — ``set KEY
VALUE`` also rewriting GDScript defaults in
``scripts/data/balance/vars_*.gd``, slider rows in schema files,
``range`` edits to the shared enemy stat row, and a ``diff`` against
code and sliders. Those formats are the game repo's own balance
system (the audit classifies tunables' code half as this-repo data
formats, married to files only the demo has), so they stay with the
game repos; this command owns the doc layer every game repo shares.
``diff`` here therefore checks the docs against *each other*: the
same key defined twice with different Live values is drift, in
exactly the spirit of the demo's prove-time diff.

Which files take part is the tree's own declaration, discovered by
filename alone: ``design/tunables.md`` is the ``main`` system, and
every ``design/tunables-<system>.md`` declares a system named by its
suffix — nothing else (routes, an index, a shipped list) is
consulted, so a tree's fifth tunables file is read like any other.
``--system`` names one of the systems the tree declares; naming one
it does not refuse in plain words rather than read nothing.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from . import docio
from gameright.core.found import Found, _missing_root, _root

MAIN_FILE = "tunables.md"
# The demo's systems keep their shipped relative order in a merged
# read (the old hardcoded list read combat, then world, then
# economy — not alphabetical); any further system a tree declares
# sorts after them, suffix-alphabetical, so a merged read over a
# demo-shaped tree is byte-for-byte the read it has always been.
PREFERRED_ORDER = ("combat", "world", "economy")
ACTIONS = ("get", "set", "add", "list", "diff")
KEY_RE = re.compile(r"`([^`]+)`")
SLASH_RE = re.compile(r"\s*/\s*")
LIST_SHOWN = 40


class _Refused(Exception):
    """A plain-words refusal: the handler turns it into a FAIL result."""


def _fail(lines: list[str], **fields: object) -> Found:
    return Found(lines=lines, status="FAIL", fields=fields)


def _pass(lines: list[str], **fields: object) -> Found:
    return Found(lines=lines, status="PASS", fields=fields)


@dataclass
class Hit:
    key_cell: str
    live_cell: str
    aliases: list[str]
    section: str
    index: int  # 0-based line index in its file
    live_col: int
    n_cols: int


def _cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def _aliases(key_cell: str) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()

    def add(raw: str) -> None:
        token = raw.strip().strip("`")
        if not token:
            return
        if token.lower() not in seen:
            seen.add(token.lower())
            out.append(token)

    for tick in KEY_RE.findall(key_cell):
        add(tick)
        for part in SLASH_RE.split(tick):
            add(part)
    plain = KEY_RE.sub(r"\1", key_cell)
    for part in SLASH_RE.split(plain):
        add(part)
    add(key_cell)
    return out


def parse_hits(text: str) -> list[Hit]:
    """Every tunables row in a doc's text, in file order."""
    hits: list[Hit] = []
    section = ""
    headers: list[str] | None = None
    live_col, key_col = 1, 0
    for i, line in enumerate(text.split("\n")):
        if line.startswith("## "):
            section = line[3:].strip()
            headers = None
            continue
        if not line.startswith("|"):
            headers = None
            continue
        cells = _cells(line)
        if not cells or set(cells[0]) <= set("-: "):
            continue
        low = [c.lower() for c in cells]
        if "key" in low or "parameter" in low:
            headers = low
            key_col = low.index("key") if "key" in low else low.index("parameter")
            if "live default" in low:
                live_col = low.index("live default")
            elif "live" in low:
                live_col = low.index("live")
            else:
                live_col = min(1, len(cells) - 1)
            continue
        if headers is None or key_col >= len(cells) or live_col >= len(cells):
            continue
        hits.append(
            Hit(
                key_cell=cells[key_col],
                live_cell=cells[live_col],
                aliases=_aliases(cells[key_col]),
                section=section,
                index=i,
                live_col=live_col,
                n_cols=len(cells),
            )
        )
    return hits


def _norm(token: str) -> str:
    return token.strip().strip("`").lower()


def find_hits(hits: list[Hit], needle: str) -> list[Hit]:
    """Exact alias match, then substring, then token-set (the demo's order)."""
    want = _norm(needle)
    if not want:
        return []
    exact = [h for h in hits if any(_norm(a) == want for a in h.aliases)]
    if exact:
        return exact
    sub = [h for h in hits if any(want in _norm(a) or _norm(a) in want for a in h.aliases)]
    if sub:
        return sub
    toks = {t.rstrip("s") for t in re.split(r"[^a-z0-9]+", needle.lower()) if t}
    return [
        h
        for h in hits
        if toks and any(toks <= {t.rstrip("s") for t in re.split(r"[^a-z0-9]+", a.lower()) if t} for a in h.aliases)
    ]


def set_live_cell(line: str, live_col: int, value: str) -> str:
    """One table row with its Live cell replaced (line ending untouched)."""
    cells = _cells(line)
    while len(cells) <= live_col:
        cells.append("")
    cells[live_col] = value
    return "| " + " | ".join(cells) + " |"


def insert_row(lines: list[str], after: Hit, key_cell: str, live: str) -> list[str]:
    """A new row after ``after`` in the same table; other cells are `-`."""
    cells = ["-"] * after.n_cols
    cells[0] = key_cell
    cells[after.live_col] = live
    row = "| " + " | ".join(cells) + " |"
    return lines[: after.index + 1] + [row] + lines[after.index + 1:]


def _system_of(name: str) -> str | None:
    """The system a tunables file name declares, or None:
    ``tunables.md`` is ``main``; ``tunables-<system>.md`` declares
    ``<system>`` (an empty suffix declares nothing)."""
    if name == MAIN_FILE:
        return "main"
    if name.startswith("tunables-") and name.endswith(".md"):
        return name[len("tunables-") : -len(".md")] or None
    return None


def discover_systems(root: Path) -> list[tuple[str, str]]:
    """(system, file name) for every tunables doc the tree declares,
    in merged-read order: ``tunables.md`` first, then the demo's
    systems in their shipped order, then any other declared system
    suffix-alphabetical.

    Discovery is by filename alone — a name in ``design/`` declares
    its system whether or not routes or any other file mentions it.
    File names in a directory are unique and the name→system mapping
    is one-to-one, so no system can be declared twice."""
    design = root / "design"
    found: dict[str, str] = {}
    if design.is_dir():
        for entry in design.iterdir():
            system = _system_of(entry.name)
            if system is not None:
                found[system] = entry.name
    ordered: list[tuple[str, str]] = []
    if "main" in found:
        ordered.append(("main", found.pop("main")))
    for system in PREFERRED_ORDER:
        if system in found:
            ordered.append((system, found.pop(system)))
    for system in sorted(found):
        ordered.append((system, found[system]))
    return ordered


def _files_for(root: Path, system: str) -> tuple[list[str], str]:
    """(file names to read in order, the anchor name for messages).

    With ``--system``, exactly that system's file — and the system
    must be one the tree declares: an undeclared system refuses in
    plain words naming the declared ones, never a silent empty read
    over a vocabulary the caller invented (#64). Without it, every
    discovered file in merged-read order, anchored on
    ``tunables.md`` (the name the absent-tree messages have always
    used)."""
    declared = discover_systems(root)
    if system:
        for name_sys, fname in declared:
            if name_sys == system:
                return [fname], fname
        if declared:
            names = ", ".join(f"{s} (design/{f})" for s, f in declared)
            raise _Refused(
                f"--system {system!r} matches no tunables file under {root}: "
                f"this tree's tunables systems are {names}. "
                "A system is the suffix of its design/tunables-<system>.md file; "
                "design/tunables.md is 'main'."
            )
        raise _Refused(
            f"--system {system!r} matches no tunables file under {root}: "
            "this tree declares no tunables systems — it has no design/tunables*.md files."
        )
    return [fname for _s, fname in declared], MAIN_FILE


def _read_docs(
    root: Path, names: list[str]
) -> tuple[list[tuple[Path, str]], list[tuple[Path, str]]]:
    """((path, text) for every named doc that reads, (path, detail)
    for every one that exists but cannot be read as UTF-8 text).

    A tunables file that is present but unreadable — bad bytes, or a
    folder sitting at the file's path — must never be silently read
    as an empty table: one stray byte used to wipe a whole valid
    table from list's view and make diff report "no drift" over data
    it never read (round-19 audit F1). Absent files are not in
    either list; absence keeps the guide's INFO posture, and
    ``doc code-map check`` FAILing plainly on an unreadable map is
    the model for the unreadable side."""
    docs: list[tuple[Path, str]] = []
    unreadable: list[tuple[Path, str]] = []
    for name in names:
        path = root / "design" / name
        if path.is_file():
            try:
                docs.append((path, docio.read_text(path).text))
            except (OSError, UnicodeDecodeError) as exc:
                unreadable.append((path, str(exc)))
        elif path.exists():
            unreadable.append((path, "it is a folder, not a file"))
    return docs, unreadable


def _unreadable_found(root: Path, unreadable: list[tuple[Path, str]], **fields: object) -> Found:
    lines = [
        f"{_rel(root, path)} is not readable UTF-8 text: {detail}"
        for path, detail in unreadable
    ]
    lines.append(
        "A tunables doc is a hand-authored markdown file; re-save it as UTF-8 and try again. "
        "Its rows were not read, so no verdict was issued over them."
    )
    return _fail(lines, error="unreadable-tunables", **fields)


def _find(
    root: Path, key: str, names: list[str]
) -> tuple[list[tuple[Path, Hit]], bool, list[tuple[Path, str]]]:
    """((path, hit) for every row matching key, whether any named file
    exists, the present-but-unreadable docs)."""
    docs, unreadable = _read_docs(root, names)
    found: list[tuple[Path, Hit]] = []
    for path, text in docs:
        found += [(path, h) for h in find_hits(parse_hits(text), key)]
    return found, _any_exists(root, names), unreadable


def _all_rows(
    root: Path, names: list[str]
) -> tuple[list[tuple[Path, Hit]], bool, list[tuple[Path, str]]]:
    docs, unreadable = _read_docs(root, names)
    rows: list[tuple[Path, Hit]] = []
    for path, text in docs:
        rows += [(path, h) for h in parse_hits(text)]
    return rows, _any_exists(root, names), unreadable


def _any_exists(root: Path, names: list[str]) -> bool:
    """The tunables layer is present when any discovered file is a
    file — a tree whose only tunables doc is tunables-ai.md has a
    numbers layer, whatever tunables.md's absence says."""
    return any((root / "design" / name).is_file() for name in names)


def _no_tunables(anchor: str, root: Path, **fields: object) -> Found:
    """The read actions' answer when the tree carries no tunables doc:
    the adoption guide's state table promises "no rows to read" for an
    absent design/tunables*.md, so list/get/diff degrade to a
    plain-words INFO with zero rows. The write actions (set/add) keep
    refusing — there is no row to write to."""
    return Found(
        lines=[f"no design/{anchor} under {root} — no tunables rows to read."],
        fields=fields,
    )


def _rel(root: Path, path: Path) -> str:
    return f"design/{path.name}" if path.parent.name == "design" else str(path)


def _format_hit(root: Path, path: Path, hit: Hit) -> list[str]:
    return [
        f"{_rel(root, path)}:{hit.index + 1}  {hit.key_cell} = {hit.live_cell}  [{hit.section}]",
        f"  aliases: {', '.join(hit.aliases)}",
    ]


def build_tunable(root: Path, action: str, opts: dict) -> Found:
    """Run one tunable action against ``root``; refusals become FAIL results."""
    if not root.is_dir():
        return _missing_root(root, "a tunables tree")
    try:
        return _dispatch(root, action, opts)
    except (_Refused, docio.WriteError) as exc:
        return _fail([str(exc)], action=action, changed=0)


def _dispatch(root: Path, action: str, opts: dict) -> Found:
    system = str(opts.get("system") or "")
    names, anchor = _files_for(root, system)
    key = str(opts.get("key") or "")
    dry = bool(opts.get("dry_run"))

    if action == "list":
        rows, exists, unreadable = _all_rows(root, names)
        if unreadable:
            return _unreadable_found(root, unreadable, rows=len(rows), total=len(rows))
        if not exists:
            return _no_tunables(anchor, root, rows=0, total=0)
        shown = rows
        if key:
            want = key.lower()
            shown = [(p, h) for p, h in rows if any(want in a.lower() for a in h.aliases)]
        lines = [f"# tunables under {root} ({len(shown)} of {len(rows)} row(s))"]
        for path, hit in shown[:LIST_SHOWN]:
            lines.append(f"{_rel(root, path)}:{hit.index + 1}  {hit.key_cell} = {hit.live_cell}  [{hit.section}]")
        if len(shown) > LIST_SHOWN:
            lines.append(f"... and {len(shown) - LIST_SHOWN} more row(s); narrow with --key or --system")
        return _pass(lines, rows=len(shown), total=len(rows))

    if action == "diff":
        rows, exists, unreadable = _all_rows(root, names)
        if unreadable:
            return _unreadable_found(root, unreadable, rows=len(rows), conflicts=0)
        if not exists:
            return _no_tunables(anchor, root, rows=0, conflicts=0)
        by_key: dict[str, list[tuple[Path, Hit]]] = {}
        for path, hit in rows:
            by_key.setdefault(_norm(hit.key_cell), []).append((path, hit))
        conflicts: list[str] = []
        for norm_key, group in sorted(by_key.items()):
            lives = {h.live_cell for _p, h in group}
            if len(group) > 1 and len(lives) > 1:
                where = ", ".join(f"{_rel(root, p)}:{h.index + 1} = {h.live_cell}" for p, h in group)
                conflicts.append(f"drift: `{norm_key}` has {len(lives)} different Live values — {where}")
        if conflicts:
            lines = [f"{len(conflicts)} tunable conflict(s) under {root}:"] + [f"- {c}" for c in conflicts]
            return _fail(lines, rows=len(rows), conflicts=len(conflicts))
        dupes = sum(1 for g in by_key.values() if len(g) > 1)
        return _pass(
            [f"tunables agree: {len(rows)} row(s), {len(by_key)} key(s), {dupes} consistent duplicate(s), no drift"],
            rows=len(rows), conflicts=0,
        )

    # get / set / add all name a key.
    if not key:
        raise _Refused(f"tunable {action}: pass --key (example: `gameright doc tunable {action} --key move_speed`).")

    if action == "get":
        found, exists, unreadable = _find(root, key, names)
        if unreadable:
            return _unreadable_found(root, unreadable, matches=len(found))
        if not exists:
            return _no_tunables(anchor, root, matches=0)
        if not found:
            return _fail(
                [f"no tunable row matches {key!r}; --key matches a name or alias in design/tunables*.md (try a shorter fragment)"],
                matches=0,
            )
        lines = [f"# tunable {key}: {len(found)} match(es)"]
        if bool(opts.get("verbose")):
            for path, hit in found:
                lines += _format_hit(root, path, hit)
        else:
            for path, hit in found:
                lines.append(f"{_rel(root, path)}:{hit.index + 1}  {hit.key_cell} = {hit.live_cell}  [{hit.section}]")
        return _pass(lines, matches=len(found))

    if action == "set":
        value = opts.get("set")
        if value is None:
            raise _Refused("tunable set: pass --set with the new Live cell text.")
        value = str(value)
        found, exists, unreadable = _find(root, key, names)
        if unreadable:
            path, detail = unreadable[0]
            raise _Refused(
                f"{_rel(root, path)} is not readable UTF-8 text: {detail} "
                "Its rows cannot be counted, so no match is safe to patch. Nothing was written."
            )
        if not exists:
            raise _Refused(f"no design/{anchor} under {root} — this tree has no tunables doc layer.")
        if len(found) != 1:
            where = ", ".join(f"{_rel(root, p)} [{h.section}]" for p, h in found) or "nowhere"
            raise _Refused(
                f"tunable set needs exactly one row for {key!r}; found {len(found)} ({where}). "
                "Name the row exactly, or narrow with --system."
            )
        path, hit = found[0]
        if hit.live_cell == value:
            return _pass([f"skip {_rel(root, path)}:{hit.index + 1} (Live already {value})"], matches=1, changed=0, dry_run=dry)
        before = docio.read_text(path)
        lines = before.text.split("\n")
        lines[hit.index] = set_live_cell(lines[hit.index], hit.live_col, value)
        report = [
            f"{_rel(root, path)}:{hit.index + 1}  {hit.key_cell}: Live {hit.live_cell} -> {value}  [{hit.section}]",
        ]
        if dry:
            report.append("dry run: nothing written")
        else:
            docio.write_text(path, "\n".join(lines), eol=before.eol, bom=before.bom)
            report.append(f"wrote {_rel(root, path)}")
        return _pass(report, matches=1, changed=1, dry_run=dry)

    if action == "add":
        value = opts.get("set")
        after_key = str(opts.get("after") or "")
        if value is None:
            raise _Refused("tunable add: pass --set with the new row's Live cell text.")
        if not after_key:
            raise _Refused("tunable add: pass --after with the key of the row to insert below.")
        existing, exists, unreadable = _find(root, key, names)
        if unreadable:
            path, detail = unreadable[0]
            raise _Refused(
                f"{_rel(root, path)} is not readable UTF-8 text: {detail} "
                "Its rows cannot be counted, so no match is safe to patch. Nothing was written."
            )
        if not exists:
            raise _Refused(f"no design/{anchor} under {root} — this tree has no tunables doc layer.")
        if existing:
            where = ", ".join(f"{_rel(root, p)}:{_h.index + 1}" for p, _h in existing)
            return _pass([f"skip: a row for {key!r} already exists ({where})"], matches=len(existing), changed=0, dry_run=dry)
        anchors, _, anchor_unreadable = _find(root, after_key, names)
        if anchor_unreadable:
            path, detail = anchor_unreadable[0]
            raise _Refused(
                f"{_rel(root, path)} is not readable UTF-8 text: {detail} "
                "Its rows cannot be counted, so no anchor is safe to use. Nothing was written."
            )
        if len(anchors) != 1:
            raise _Refused(f"tunable add needs exactly one anchor row for {after_key!r}; found {len(anchors)}.")
        path, hit = anchors[0]
        before = docio.read_text(path)
        lines = insert_row(before.text.split("\n"), hit, f"`{key}`", str(value))
        report = [
            f"{_rel(root, path)}: new row `{key}` = {value} after line {hit.index + 1} [{hit.section}]; other cells are `-` — fill them with `gameright doc patch replace`",
        ]
        if dry:
            report.append("dry run: nothing written")
        else:
            docio.write_text(path, "\n".join(lines), eol=before.eol, bom=before.bom)
            report.append(f"wrote {_rel(root, path)}")
        return _pass(report, matches=0, changed=1, dry_run=dry)

    return _fail([f"unknown tunable action {action!r} (one of {', '.join(ACTIONS)})."], action=action, changed=0)


# --------------------------------------------------------------------------
# handler — thin registry adapter
# --------------------------------------------------------------------------


def tunable(ctx) -> tuple[str, dict]:
    args = ctx.args
    opts = {
        name: getattr(args, name, None)
        for name in ("key", "set", "after", "system", "verbose", "dry_run")
    }
    found = build_tunable(_root(ctx), str(getattr(args, "action", "") or ""), opts)
    ctx.out.extend(found.lines)
    return found.status, {"action": str(getattr(args, "action", "") or ""), **found.fields}

from __future__ import annotations
import difflib
import json
from collections import Counter


def _union_baseline(ours: str, theirs: str) -> str | None:
    """The union of two banked baseline versions: every
    entry either side carries, at the larger banked
    size, with both sides' raise records — so the
    landing re-derivation starts from everything any
    landing measured, and a raise beyond that is the
    refusal #661 names. None when either side is not
    the baseline shape (a list of path/bytes entries):
    the merge then judges it a content conflict."""
    try:
        left, right = json.loads(ours), json.loads(theirs)
    except json.JSONDecodeError:
        return None
    if not isinstance(left, list) or not isinstance(right, list):
        return None
    merged: dict[str, dict] = {}
    for side in (left, right):
        for entry in side:
            if not isinstance(entry, dict) or "path" not in entry or "bytes" not in entry:
                return None
            standing = merged.get(entry["path"])
            if standing is None:
                merged[entry["path"]] = {
                    "path": entry["path"],
                    "bytes": entry["bytes"],
                    "raises": list(entry.get("raises") or []),
                }
                continue
            standing["bytes"] = max(standing["bytes"], entry["bytes"])
            seen = {(r.get("from"), r.get("to"), r.get("issue")) for r in standing["raises"]}
            for record in entry.get("raises") or []:
                key = (record.get("from"), record.get("to"), record.get("issue"))
                if key not in seen:
                    standing["raises"].append(record)
                    seen.add(key)
    rows = [merged[path] for path in sorted(merged)]
    return json.dumps(rows, indent=1) + "\n"


def _map_row(line: str) -> tuple[str, str] | None:
    """One code-map row line, read minimally (the map's
    own parser lives in gameright-doc, which core cannot
    import): (system, the row's text outside its ticks) —
    the authored prose the union judges by — or None for
    any other line (prose, the header, the separator)."""
    stripped = line.strip()
    if not stripped.startswith("|"):
        return None
    cells = [cell.strip() for cell in stripped.strip("|").split("|")]
    if len(cells) < 2 or not cells[0] or cells[0].lower() == "system":
        return None
    if all(set(cell) <= set("-: ") for cell in cells):
        return None
    prose = "".join(
        part for i, part in enumerate(cells[1].split("`")) if i % 2 == 0
    )
    return cells[0], " ".join(prose.split())


def _union_map_text(ours: str, theirs: str) -> str | None:
    """The union of two conflicting code-map versions
    (issue #734): ours' text, with the rows only theirs
    carries appended after ours' last row — sound only
    when everything outside the ticks agrees: the
    non-row lines identical, and every shared row's
    prose outside its ticks the same on both sides. The
    ticks themselves are not judged here at all — the
    landing sync re-derives them over the merged tree,
    which is what makes the union safe. None when the
    authored text differs: the merge then judges it a
    content conflict, like any other prose collision."""
    def split(text: str):
        lines = text.split("\n")
        rows: dict[str, tuple[int, str]] = {}
        for i, line in enumerate(lines):
            row = _map_row(line)
            if row is not None:
                rows[row[0]] = (i, row[1])
        return lines, rows

    o_lines, o_rows = split(ours)
    t_lines, t_rows = split(theirs)
    o_rest = [line for i, line in enumerate(o_lines) if i not in {i for i, _ in o_rows.values()}]
    t_rest = [line for i, line in enumerate(t_lines) if i not in {i for i, _ in t_rows.values()}]
    if o_rest != t_rest:
        return None
    for system, (_i, prose) in t_rows.items():
        if system in o_rows and o_rows[system][1] != prose:
            return None
    extra = [t_lines[t_rows[system][0]] for system in t_rows if system not in o_rows]
    if not extra:
        return ours
    if not o_rows:
        return None
    last = max(i for i, _ in o_rows.values())
    return "\n".join(o_lines[: last + 1] + extra + o_lines[last + 1:])


def _union_rows_text(base: str | None, ours: str, theirs: str) -> str | None:
    """The append-only union of two conflicting versions
    of a benchmark rows file (issue #739): ours' lines,
    with theirs' appended lines standing after them —
    sound only when both sides are the base's lines plus
    lines appended after them, the shape every recorder's
    add produces. A row both sides appended (the same run
    recorded by two batches) stands once, at ours'
    position. None when either side rewrote a standing
    row — the file is then authored content in dispute,
    not an append-only union, and the merge judges it a
    content conflict. An add/add conflict has no base:
    the empty base, and the same rule."""
    base_lines = base.splitlines() if base else []
    ours_lines = ours.splitlines()
    theirs_lines = theirs.splitlines()
    if ours_lines[: len(base_lines)] != base_lines:
        return None
    if theirs_lines[: len(base_lines)] != base_lines:
        return None
    merged = list(ours_lines)
    seen = set(ours_lines)
    for line in theirs_lines[len(base_lines):]:
        if line not in seen:
            merged.append(line)
            seen.add(line)
    return "\n".join(merged) + "\n"


def _append_insertions(base_line: str, side_line: str) -> dict | None:
    """One side's insertions into a line, by base
    position — sound only when the side is the base
    line with text inserted and nothing else: every
    base character standing, in order, none deleted
    or replaced. None when the side rewrote the line:
    its text is then authored content in dispute, not
    an append."""
    matcher = difflib.SequenceMatcher(
        a=base_line, b=side_line, autojunk=False)
    found: dict[int, str] = {}
    for tag, i1, _i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        if tag != "insert":
            return None
        found[i1] = found.get(i1, "") + side_line[j1:j2]
    return found


def _union_appended_line(base_line: str, ours_line: str,
                         theirs_line: str) -> str | None:
    """The fold of one line both sides appended to
    (GR #2966): the base line with both sides'
    insertions composed — ours' first at a position
    both sides took, an insertion both sides made
    standing once. None when either side is not the
    base line plus insertions (see
    :func:`_append_insertions`)."""
    ours_ins = _append_insertions(base_line, ours_line)
    theirs_ins = _append_insertions(base_line, theirs_line)
    if ours_ins is None or theirs_ins is None:
        return None
    out: list[str] = []
    for pos in range(len(base_line) + 1):
        ours_text = ours_ins.get(pos)
        theirs_text = theirs_ins.get(pos)
        if ours_text:
            out.append(ours_text)
        if theirs_text and theirs_text != ours_text:
            out.append(theirs_text)
        if pos < len(base_line):
            out.append(base_line[pos])
    return "".join(out)


def _line_hunks(base_lines: list[str],
                side_lines: list[str]) -> list[tuple[int, int, list[str]]]:
    """One side's edits over the base's lines, as
    (base start, base end, the side's lines) hunks —
    an insertion stands as a hunk of zero base width
    at its position."""
    matcher = difflib.SequenceMatcher(
        a=base_lines, b=side_lines, autojunk=False)
    return [
        (i1, i2, side_lines[j1:j2])
        for tag, i1, i2, j1, j2 in matcher.get_opcodes()
        if tag != "equal"
    ]


def _hunks_overlap(a: tuple[int, int, list[str]],
                   b: tuple[int, int, list[str]]) -> bool:
    """Whether two hunks over the base's lines cannot
    simply both apply: their base ranges cross, or an
    insertion falls strictly inside the other's
    range, or both insert at the one position. An
    insertion at a range's edge composes with it —
    the inserted lines stand outside the range's own
    lines, before its first or after its last."""
    a_start, a_end, _ = a
    b_start, b_end, _ = b
    if a_start == a_end and b_start == b_end:
        return a_start == b_start
    if a_start == a_end:
        return b_start < a_start < b_end
    if b_start == b_end:
        return a_start < b_start < a_end
    return a_start < b_end and b_start < a_end


def _union_append_text(base: str, ours: str,
                       theirs: str) -> str | None:
    """The append union of two conflicting versions
    of a text both sides grew from one base (GR
    #2966 — the code map's rows, where two landings
    append to the one row): each side's edits over
    the base's lines compose where they do not cross;
    a line both sides changed must stand on each side
    as the base line with insertions only, and folds
    by :func:`_union_appended_line`; a line both
    sides appended whole stands once. None when the
    sides dispute a line — one rewrote or removed
    what the other touched, or their edits cross in a
    shape no append reading settles: the text is then
    authored content in dispute, and the merge judges
    it a content conflict."""
    base_lines = base.splitlines()
    plan = list(_line_hunks(base_lines, ours.splitlines()))
    for hunk in _line_hunks(base_lines, theirs.splitlines()):
        crossed = [standing for standing in plan
                   if _hunks_overlap(standing, hunk)]
        if not crossed:
            plan.append(hunk)
            continue
        if len(crossed) > 1:
            return None
        standing = crossed[0]
        if standing[:2] != hunk[:2]:
            return None
        start, end, lines = standing
        if lines == hunk[2]:
            continue
        if start == end:
            # Two insertions at the one position: ours'
            # lines stand, theirs' lines they do not
            # already carry follow them.
            extra = [line for line in hunk[2]
                     if line not in lines]
            plan[plan.index(standing)] = (
                start, end, lines + extra)
            continue
        if end - start == 1 and len(lines) == 1 \
                and len(hunk[2]) == 1:
            folded = _union_appended_line(
                base_lines[start], lines[0], hunk[2][0])
            if folded is None:
                return None
            plan[plan.index(standing)] = (
                start, end, [folded])
            continue
        return None
    plan.sort(key=lambda hunk: (hunk[0], hunk[1]))
    merged: list[str] = []
    pos = 0
    for start, end, lines in plan:
        merged.extend(base_lines[pos:start])
        merged.extend(lines)
        pos = end
    merged.extend(base_lines[pos:])
    text = "\n".join(merged)
    if ours.endswith("\n"):
        text += "\n"
    return text


def _ledger_canon(record: dict) -> str:
    return json.dumps(record, sort_keys=True)


def _append_ledger_records_text(text: str, records: list[dict]) -> str | None:
    """Append records to a standing ledger's text (issue
    #760), in core's own hand — the append the prove
    side's assembly performs, which core cannot import:
    each new record is serialized on its own and
    inserted before the closing bracket, so the
    standing records' bytes are history and stand
    untouched. None when the text's tail is not the
    shape the append expects."""
    stripped = text.rstrip()
    try:
        if json.loads(text) == []:
            body = json.dumps(records, indent=2, ensure_ascii=False)
            return body + "\n"
    except json.JSONDecodeError:
        return None
    if not stripped.endswith("]"):
        return None
    head = stripped[: stripped.rfind("]")].rstrip()
    if not head.endswith("}"):
        return None
    chunks = []
    for record in records:
        rendered = json.dumps(record, indent=2, ensure_ascii=False)
        chunks.append(
            ",\n" + "\n".join("  " + line for line in rendered.splitlines())
        )
    return head + "".join(chunks) + "\n]\n"


def _union_ledger_text(ours: str, theirs: str) -> str | None:
    """The union of two conflicting growth-ledger
    versions (issue #760): ours' text standing verbatim,
    with the records only theirs carries appended after
    them — the ledger is append-only, so two landings'
    records never disagree, they accumulate. A record
    both sides carry stands once, at ours' position.
    None when either side is not a JSON list of records:
    the merge then judges it a content conflict, like
    any other authored shape in dispute."""
    try:
        left, right = json.loads(ours), json.loads(theirs)
    except json.JSONDecodeError:
        return None
    if not isinstance(left, list) or not isinstance(right, list):
        return None
    if not all(isinstance(r, dict) for r in left + right):
        return None
    remaining = Counter(_ledger_canon(r) for r in left)
    extra: list[dict] = []
    for record in right:
        canon = _ledger_canon(record)
        if remaining[canon] > 0:
            remaining[canon] -= 1
        else:
            extra.append(record)
    if not extra:
        return ours
    return _append_ledger_records_text(ours, extra)

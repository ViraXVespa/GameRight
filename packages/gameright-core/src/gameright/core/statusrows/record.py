from __future__ import annotations
import re


CODEMAP_REL = "design/code-map.md"


_PREDICTED_RE = re.compile(r"^Row \(predicted\):\s*(\S+)\s*$")


_SATELLITES_RE = re.compile(r"^Satellites:\s*(.+?)\s*$")


_NONE_RE = re.compile(r"^Row: none\s+—\s*(.+?)\s*$")


_NONE_HYPHEN_RE = re.compile(r"^Row: none\s+-\s*(.+?)\s*$")


def slugify(system: str) -> str:
    """A code-map system name in slug form: the name
    before any ` — ` description, lowercased, every run
    of non-alphanumerics collapsed to one hyphen — the
    form roadmap_rows.slugify derives."""
    name = system.split(" — ", 1)[0].strip().lower()
    return re.sub(r"[^a-z0-9]+", "-", name).strip("-")


def _parse_record(lines: list[str], start: int) -> dict | None:
    """The record beginning at `lines[start]`, or None
    when that line opens no record. A predicted
    record's satellites stand on the line immediately
    after."""
    line = lines[start]
    m = _PREDICTED_RE.match(line)
    if m:
        satellites: tuple[str, ...] = ()
        if start + 1 < len(lines):
            sm = _SATELLITES_RE.match(lines[start + 1])
            if sm:
                satellites = tuple(
                    s.strip()
                    for s in sm.group(1).split(",")
                    if s.strip()
                )
        return {
            "kind": "row",
            "slug": m.group(1),
            "satellites": satellites,
            "reason": "",
        }
    m = _NONE_RE.match(line) or _NONE_HYPHEN_RE.match(line)
    if m:
        return {
            "kind": "none",
            "slug": "",
            "satellites": (),
            "reason": m.group(1),
        }
    return None


def parse_record(text: object) -> dict | None:
    """The first derivation record standing in a text
    (an issue body or one comment), or None when it
    carries none. The record is found by its opening
    line, wherever the surrounding template prose
    puts it."""
    if not isinstance(text, str) or not text:
        return None
    lines = text.splitlines()
    for i in range(len(lines)):
        rec = _parse_record(lines, i)
        if rec is not None:
            return rec
    return None


def find_record(body: object, comments: list) -> dict | None:
    """An issue's derivation record, under the family's
    precedence: the BODY's record wins (the birth
    form); otherwise the first comment carrying one.
    The source is named on the result (``body`` or
    ``comment``) — a rendered line never has to guess
    where the record came from."""
    rec = parse_record(body)
    if rec is not None:
        rec["source"] = "body"
        return rec
    for comment in comments:
        rec = parse_record(comment)
        if rec is not None:
            rec["source"] = "comment"
            return rec
    return None


def parse_vocabulary(text: object) -> set[str] | None:
    """The row slugs a board's design/code-map.md
    declares: the systems table's first cells, in slug
    form — the vocabulary roadmap_rows.row_slugs
    derives from codemap's rows. None when the text
    carries no systems table (a header naming System
    and Live) or no row under it: a map the check
    cannot read a vocabulary from is a map it does not
    judge against."""
    if not isinstance(text, str) or not text:
        return None
    slugs: set[str] = set()
    seen_header = False
    for line in text.splitlines():
        if not line.lstrip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 2:
            continue
        left, right = cells[0], cells[1]
        if left.lower() == "system" and "live" in right.lower():
            seen_header = True
            continue
        if not seen_header:
            continue
        if not left or set(left.replace("-", "")) == set():
            continue
        slug = slugify(left)
        if slug:
            slugs.add(slug)
    return slugs or None


def issue_entry(
    number: int,
    body: object,
    comments: list,
    label_names: list,
    vocabulary: set[str] | None,
) -> dict:
    """One open issue's row evidence and its drift
    findings: its derivation record (the family's
    precedence), its `row:` label slugs, and one
    finding per named mismatch — each a ``kind`` and
    a plain-words ``detail`` naming the remedy. An
    issue with neither record nor label is out of
    scope and earns no findings."""
    labels = sorted(
        {
            name[4:]
            for name in label_names
            if isinstance(name, str)
            and name.startswith("row:")
            and len(name) > 4
        }
    )
    comment_bodies = [
        c.get("body") for c in comments if isinstance(c, dict)
    ]
    record = find_record(body, comment_bodies)
    findings: list[dict] = []

    def add(kind: str, detail: str) -> None:
        findings.append({"kind": kind, "detail": detail})

    if len(labels) > 1:
        add(
            "multi-label",
            f"carries {len(labels)} row: labels "
            f"({', '.join('row:' + slug for slug in labels)}) — "
            "the cache holds one primary row, and no rule "
            "in the derivation picks between two: drop all "
            "but the record's row, or correct the record",
        )
    if record is None:
        if labels:
            carried = ", ".join("row:" + slug for slug in labels)
            add(
                "label-without-record",
                f"carries {carried} but no derivation "
                "record stands on its body or comments — the "
                "label is a cache of the record, not a "
                "source: record the row (`Row (predicted): "
                "…`), or drop the label",
            )
    elif record["kind"] == "row":
        slug = record["slug"]
        if not labels:
            add(
                "record-without-label",
                f"its derivation record "
                f"({record['source']}) names {slug} but no "
                "row: label stands — the cache is missing, "
                f"and a desk filtering by row:{slug} never "
                f"sees this issue: apply row:{slug}, or "
                "correct the record",
            )
        elif len(labels) == 1 and labels[0] != slug:
            add(
                "disagreement",
                f"carries row:{labels[0]} but its "
                f"derivation record ({record['source']}) "
                f"names {slug} — the label is a cache of "
                "the record and the two disagree: relabel "
                "to match the record, or correct the record",
            )
    else:  # the record says Row: none
        if len(labels) == 1:
            add(
                "disagreement",
                f"carries row:{labels[0]} but its "
                f"derivation record ({record['source']}) "
                f"says Row: none — {record['reason']} — the "
                "label is a cache of the record and the two "
                "disagree: drop the label, or correct the "
                "record",
            )
    if vocabulary is not None:
        if record is not None and record["kind"] == "row":
            if record["slug"] not in vocabulary:
                add(
                    "undeclared",
                    f"its derivation record names row "
                    f"{record['slug']}, which "
                    "design/code-map.md does not declare — "
                    "correct the record, or add the system "
                    "to the map",
                )
        for slug in labels:
            if slug not in vocabulary:
                add(
                    "undeclared",
                    f"carries row:{slug}, which "
                    "design/code-map.md does not declare — "
                    "relabel it to a declared row, or add "
                    "the system to the map",
                )
    in_scope = record is not None or bool(labels)
    return {
        "issue": number,
        "record": record,
        "labels": labels,
        "findings": findings,
        "in_scope": in_scope,
    }

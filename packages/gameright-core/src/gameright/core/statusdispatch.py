"""Dispatch records: the brief rendered from a record
whose quote must resolve (incorporation slice 2,
issue #531; the programme is #526, design §2.2).

Main's dispatches that carry the Author's direction get
a machine-readable record *before* the brief exists:
one entry per dispatch in the coordination project's
changelog-shaped store (``dispatch.d/``, declared in
that project's routes and code map in slice 0), carrying

- ``authority:`` — her words, **verbatim**, as the
  entry's blockquote, plus a citation that resolves:
  a GitHub issue or comment URL, or a ``file:`` citation
  into the watching tree (the open-decisions register
  is cited this way, as the file it is);
- ``target:`` — the desk or worker dispatched to;
- ``date:`` — the dispatch's date;
- ``gates:`` — the gates consulted, each with the
  state recorded at dispatch time;
- the scope — main's gloss, under its own ``## Scope``
  heading, labelled as main's and never fused with
  the quote.

Two ops guard the surface:

- ``status dispatch`` renders the brief from one
  entry — quote first, gloss labelled, in the
  sourced-or-refuse pattern the status report set.
  The render **refuses** on a quote that does not
  resolve verbatim against its cited source: no
  dispatch goes out carrying words attributed to her
  that are not hers. An entry that carries no ruling
  of hers — ``authority: none — main's own direction``
  — renders with that fact labelled on the brief's
  face, so a desk can see when it works from her words
  and when from main's.
- ``status dispatch-check`` verifies the whole store:
  every entry's shape, every quote's resolution, and
  the gates half — every gate an entry names exists
  in the approval-gates registry, and a gate an entry
  claims stood RELEASED while the registry reads it
  otherwise is a **gate-state-conflict** defect (the
  design's named case). A gate released *since* the
  dispatch is a note on the record, not a defect:
  the entry told the truth at its date.

What the check cannot see, named in the design and
named here: the coverage half of design §2.2(c) —
dispatches main actually sent, compared against
entries recorded — reads the runtime's submission
records, which are not a substrate this package reads
anywhere (the family reads boards through ``gh`` and
files on disk; coupling the harness to the runtime's
internal store is refused as a joint). The store-side
half stands: the render path is the only brief the
op produces, and it produces none without an entry
whose quote resolves. The sent-side comparison is
recorded on #531 as the deferred joint, for the
cadence layer that can read both sides.

The verdict classes follow the family: an entry
missing a carried field, or carrying a quote under
an authority of none, is **malformed**; a citation
with no quote under it is **missing-quote**; a quote
with no citation is **uncited-quote**; a citation in
no resolvable form is **unresolvable-citation**; a
quote the cited source does not carry character for
character is **unresolved-quote**. A store or a cited
source that cannot be read leaves the run
**unverified** — never a pass over a store the check
did not read, and never a brief from a source the
render did not read. A store directory that carries
no entries and no declaration is format drift (the
family's no-vacuous-pass rule); a store that carries
its declaration (its README, naming the store) and no
entries yet is the store's honest birth state — new
programmes only, nothing retrofitted — and the
verdict says exactly that instead of claiming
entries were verified.

The store path resolves in order: ``--store PATH``
→ the ``dispatch:`` path setting in design/status.yaml
(layered top-level / profile exactly like ``gates:``)
→ ``dispatch.d`` at the watching tree's root. With
``--store`` given, the store is the run's only
subject: the registry defaults to the ``gates.md``
beside the store's tree unless ``--registry`` names
it, and the config is not loaded at all — the
gates-check rule, that an unrelated config problem
must not block the read.

MCP classification (see ``gameright.core.mcp.ACCESS``):
both ops are **read** — the render prints to the
caller's output and writes nothing; the check reads
the store, the registry and the cited sources, and
writes nothing either.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path

from . import statusgates, statuspacket
from .found import Found, _root
from .statuspacket import _gh_json, _iso
from .statusreport import _resolve

STORE_REL = "dispatch.d"
STORE_README = "README.md"
STORE_MARKER = "dispatch store"
REGISTRY_STATES = statusgates.STATES

_TITLE_RE = re.compile(r"^#\s+(.+?)\s*$")
_FIELD_RE = re.compile(r"^-\s+\*\*(.+?):\*\*\s*(.*)$")
_HEADING_RE = re.compile(r"^##\s+(.+?)\s*$")
_DATE_SHAPE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_GATE_PAIR_RE = re.compile(r"(G-[A-Za-z0-9-]+)\s+([A-Za-z]+)")
_COMMENT_URL_RE = re.compile(
    r"^https://github\.com/([^/\s]+)/([^/\s]+)/"
    r"(?:issues|pull)/(\d+)#issuecomment-(\d+)$"
)
_ISSUE_URL_RE = re.compile(
    r"^https://github\.com/([^/\s]+)/([^/\s]+)/issues/(\d+)$"
)
_PULL_URL_RE = re.compile(
    r"^https://github\.com/([^/\s]+)/([^/\s]+)/pull/(\d+)$"
)
_FILE_CITE_RE = re.compile(
    r"^file:(.+?)(?:#L(\d+)(?:-L(\d+))?)?$"
)

CHECK_PROVENANCE = (
    "the dispatch store read from {path} at {at}; every "
    "quote resolved against its cited source in this "
    "run, and every named gate compared with the "
    "approval-gates registry read in this run — the "
    "store is verified, never edited"
)
RENDER_PROVENANCE = (
    "rendered from {path} at {at}; the quote resolved "
    "against its cited source in this run"
)
RENDER_REFUSAL_PROVENANCE = (
    "the entry read from {path} at {at}; no brief "
    "stands from this run"
)


# ---------------------------------------------------------------------------
# the parse — pure over an entry's text.
# ---------------------------------------------------------------------------


def parse_citation(raw: str) -> dict | None:
    """A citation in a resolvable form, or None. The
    forms: a GitHub issue/PR comment URL, a GitHub
    issue or PR URL (the body is the source), or a
    ``file:`` citation — a path in the watching tree,
    with an optional ``#L<a>`` / ``#L<a>-L<b>`` span."""
    text = raw.strip()
    match = _COMMENT_URL_RE.match(text)
    if match:
        return {
            "kind": "comment",
            "owner": match.group(1),
            "repo": match.group(2),
            "comment": match.group(4),
            "raw": text,
        }
    match = _ISSUE_URL_RE.match(text)
    if match:
        return {
            "kind": "issue",
            "owner": match.group(1),
            "repo": match.group(2),
            "number": match.group(3),
            "raw": text,
        }
    match = _PULL_URL_RE.match(text)
    if match:
        return {
            "kind": "pull",
            "owner": match.group(1),
            "repo": match.group(2),
            "number": match.group(3),
            "raw": text,
        }
    match = _FILE_CITE_RE.match(text)
    if match:
        return {
            "kind": "file",
            "path": match.group(1),
            "span": (
                int(match.group(2)),
                int(match.group(3) or match.group(2)),
            )
            if match.group(2)
            else None,
            "raw": text,
        }
    return None


def parse_entry(name: str, text: str) -> dict:
    """One dispatch entry, in the store's grammar.
    Judgement about sources and the registry lives in
    the run below; this reads the shape: the title,
    the Authority field (a citation, or the own-
    direction form), the verbatim blockquote under it,
    Target, Date, the Gates field's (id, state) pairs,
    the Scope section's prose, and the shape defects
    the entry carries on its face."""
    entry: dict = {
        "name": name,
        "title": "",
        "authority": None,
        "own_direction": False,
        "quote": None,
        "target": None,
        "date": None,
        "gates": [],
        "gates_raw": None,
        "scope": None,
        "defects": [],
    }
    lines = text.splitlines()
    fields: dict[str, str] = {}
    last_key: str | None = None
    quote_lines: list[str] = []
    quote_done = False
    scope_lines: list[str] = []
    in_scope = False
    for line in lines:
        if not entry["title"]:
            title = _TITLE_RE.match(line)
            if title and not line.startswith("##"):
                entry["title"] = title.group(1)
                continue
        heading = _HEADING_RE.match(line)
        if heading:
            in_scope = "scope" in heading.group(1).lower()
            last_key = None
            continue
        if in_scope:
            scope_lines.append(line)
            continue
        if line.startswith(">"):
            if not quote_done:
                content = line[1:]
                if content.startswith(" "):
                    content = content[1:]
                quote_lines.append(content)
            last_key = None
            continue
        if quote_lines:
            quote_done = True
        field = _FIELD_RE.match(line)
        if field:
            label, rest = field.group(1).strip(), field.group(2).strip()
            key = label.lower()
            fields[key] = rest
            last_key = key
            continue
        stripped = line.strip()
        if stripped and last_key:
            fields[last_key] = f"{fields[last_key]} {stripped}".strip()
        else:
            last_key = None
    if quote_lines:
        while quote_lines and not quote_lines[-1].strip():
            quote_lines.pop()
        entry["quote"] = "\n".join(quote_lines)
    scope = "\n".join(scope_lines).strip()
    entry["scope"] = scope or None

    defects: list[str] = []
    if not entry["title"]:
        defects.append("carries no title (a `# …` heading)")
    authority = fields.get("authority")
    if authority is None:
        defects.append("carries no Authority field")
    elif authority.strip().lower().startswith("none"):
        entry["own_direction"] = True
        if entry["quote"]:
            defects.append(
                "carries a verbatim quote under an Authority of "
                "none — a quote stands under a citation or not "
                "at all"
            )
    else:
        entry["authority"] = authority.strip()
    entry["target"] = fields.get("target") or None
    if not entry["target"]:
        defects.append("carries no Target field")
    entry["date"] = fields.get("date") or None
    if not entry["date"]:
        defects.append("carries no Date field")
    elif not _DATE_SHAPE_RE.match(entry["date"].strip()):
        defects.append(
            f"its Date field reads {entry['date']!r}, "
            "not a YYYY-MM-DD date"
        )
    else:
        entry["date"] = entry["date"].strip()
    gates_raw = fields.get("gates")
    entry["gates_raw"] = gates_raw
    if gates_raw is None:
        defects.append("carries no Gates field")
    elif gates_raw.strip().lower() != "none":
        pairs = _GATE_PAIR_RE.findall(gates_raw)
        if not pairs:
            defects.append(
                "its Gates field names no gate in the "
                "G-N STATE shape (or the word none)"
            )
        for gate_id, word in pairs:
            state = word.upper()
            if state not in REGISTRY_STATES:
                defects.append(
                    f"records gate {gate_id} in state "
                    f"{word!r}, which is not in the registry's "
                    "vocabulary (WAITING, RELEASED, PARKED)"
                )
            entry["gates"].append({"id": gate_id, "state": state})
    if not entry["scope"]:
        defects.append(
            "carries no Scope section — the gloss field: "
            "main's words for the work, under their own "
            "heading, labelled as main's"
        )
    entry["defects"] = [
        {"kind": "malformed", "detail": detail} for detail in defects
    ]
    return entry


# ---------------------------------------------------------------------------
# source resolution — the one IO seam besides the
# store and registry reads. A citation's text, or a
# problem in plain words.
# ---------------------------------------------------------------------------


def _fetch_source(citation: dict, root: Path) -> tuple[str | None, str | None]:
    """(text, problem) for one citation. The text is
    the source the quote must be found in, character
    for character: a comment or issue body as ``gh``
    returns it, or a file's text (the named span when
    the citation names one). A source that cannot be
    read is a problem, never an empty text."""
    kind = citation["kind"]
    if kind == "comment":
        data = _gh_json(
            "api",
            f"repos/{citation['owner']}/{citation['repo']}"
            f"/issues/comments/{citation['comment']}",
        )
    elif kind == "issue":
        data = _gh_json(
            "api",
            f"repos/{citation['owner']}/{citation['repo']}"
            f"/issues/{citation['number']}",
        )
    elif kind == "pull":
        data = _gh_json(
            "api",
            f"repos/{citation['owner']}/{citation['repo']}"
            f"/pulls/{citation['number']}",
        )
    else:  # file
        path = _resolve(root, citation["path"])
        if not path.is_file():
            return None, f"the file {citation['path']} is not in the tree"
        try:
            text = path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            return None, f"the file {citation['path']} cannot be read as UTF-8 text"
        if citation["span"]:
            first, last = citation["span"]
            sliced = text.splitlines()[first - 1 : last]
            if not sliced:
                return None, (
                    f"the span #L{first}-L{last} of "
                    f"{citation['path']} names no lines"
                )
            text = "\n".join(sliced)
        return text, None
    if not isinstance(data, dict) or not isinstance(data.get("body"), str):
        return None, "the cited GitHub source could not be read through gh"
    return data["body"], None


def resolve_entry(entry: dict, root: Path) -> None:
    """Resolve one entry's quote against its cited
    source, in place: appends the resolution defects
    (missing-quote, uncited-quote, unresolvable-
    citation, unresolved-quote) and sets
    ``unverifiable`` when the source could not be
    read. Own-direction entries resolve trivially —
    they claim no words of hers."""
    if entry["own_direction"]:
        return
    citation_raw = entry["authority"]
    quote = entry["quote"]
    if citation_raw is None:
        return  # the missing field is already a malformed defect
    citation = parse_citation(citation_raw)
    if citation is None:
        if quote:
            entry["defects"].append(
                {
                    "kind": "uncited-quote",
                    "detail": (
                        f"carries a verbatim quote, but its "
                        f"Authority field reads {citation_raw!r}, "
                        "which is no citation this check can "
                        "resolve (a GitHub issue or comment URL, "
                        "or a file: citation) — a quote that "
                        "resolves nowhere cannot be told from "
                        "an invention"
                    ),
                }
            )
        else:
            entry["defects"].append(
                {
                    "kind": "unresolvable-citation",
                    "detail": (
                        f"its Authority field reads "
                        f"{citation_raw!r}, which is no citation "
                        "this check can resolve (a GitHub issue "
                        "or comment URL, or a file: citation), "
                        "and not the own-direction form"
                    ),
                }
            )
        return
    entry["citation"] = citation
    if not quote:
        entry["defects"].append(
            {
                "kind": "missing-quote",
                "detail": (
                    "cites a source but carries no verbatim "
                    "quote under its Authority field — the "
                    "brief would carry her authority with "
                    "none of her words"
                ),
            }
        )
        return
    text, problem = _fetch_source(citation, root)
    if problem is not None:
        entry["unverifiable"] = problem
        return
    if quote not in text:
        entry["defects"].append(
            {
                "kind": "unresolved-quote",
                "detail": (
                    "its quote does not resolve: the cited "
                    "source does not carry these words "
                    "character for character"
                ),
            }
        )


# ---------------------------------------------------------------------------
# the check — the store verified, entry by entry.
# ---------------------------------------------------------------------------


def _read_registry(
    registry_path: Path,
) -> tuple[dict[str, str] | None, str | None]:
    """({gate id: state word}, problem) for the gates
    half. An unreadable registry is a problem, and the
    gates half then stands unverified — the quotes
    still resolve on their own evidence."""
    if not registry_path.is_file():
        return None, "the registry path is not a file"
    try:
        text = registry_path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return None, "the registry cannot be read as UTF-8 text"
    states = {}
    for gate in statusgates.parse_registry(text):
        states[gate["id"]] = gate["state_word"]
    return states, None


def _gate_verdicts(entry: dict, registry: dict[str, str]) -> None:
    """Compare one entry's recorded gates with the
    registry's, in place: defects for the dangerous
    directions, notes for the truthful ones."""
    for gate in entry["gates"]:
        gate_id, recorded = gate["id"], gate["state"]
        current = registry.get(gate_id)
        if current is None:
            entry["defects"].append(
                {
                    "kind": "gate-unknown",
                    "detail": (
                        f"names gate {gate_id}, which the "
                        "approval-gates registry does not carry"
                    ),
                }
            )
        elif current not in REGISTRY_STATES:
            entry.setdefault("notes", []).append(
                {
                    "kind": "gate-state-unreadable",
                    "detail": (
                        f"gate {gate_id}'s state in the registry "
                        f"reads {current!r}, outside the "
                        "vocabulary — gates-check names that "
                        "defect on the registry itself"
                    ),
                }
            )
            entry["unverifiable"] = (
                f"gate {gate_id}'s registry state is unreadable"
            )
        elif recorded == "RELEASED" and current != "RELEASED":
            entry["defects"].append(
                {
                    "kind": "gate-state-conflict",
                    "detail": (
                        f"records gate {gate_id} as RELEASED, "
                        f"but the registry reads it {current} — "
                        "a dispatch that claims a release the "
                        "registry does not record"
                    ),
                }
            )
        elif recorded in ("WAITING", "PARKED") and current == "RELEASED":
            entry.setdefault("notes", []).append(
                {
                    "kind": "gate-released-since",
                    "detail": (
                        f"recorded gate {gate_id} as {recorded} "
                        "at dispatch; the registry now reads it "
                        "RELEASED — released since, on the "
                        "registry's record"
                    ),
                }
            )


def compute_section(
    entries: list[dict],
    store: str,
    registry_problem: str | None,
    declared_empty: bool,
    moment: datetime,
) -> dict:
    """The check's section over the read store. Its
    state is ``defective`` when any entry carries a
    defect, ``unverified`` when any entry's source —
    or the registry — could not be read, and ``sound``
    otherwise. A declared store with no entries yet is
    sound at zero, and says so."""
    counts = {
        "entries": len(entries),
        "resolved": 0,
        "own_direction": 0,
        "defects": 0,
        "unverifiable": 0,
        "notes": 0,
    }
    for entry in entries:
        counts["defects"] += len(entry["defects"])
        counts["notes"] += len(entry.get("notes", []))
        if entry.get("unverifiable"):
            counts["unverifiable"] += 1
        elif entry["own_direction"]:
            counts["own_direction"] += 1
        elif not entry["defects"]:
            counts["resolved"] += 1
    if registry_problem is not None:
        counts["unverifiable"] += 1
    if counts["defects"]:
        state = "defective"
    elif counts["unverifiable"]:
        state = "unverified"
    else:
        state = "sound"
    return {
        "state": state,
        "entries": entries,
        "counts": counts,
        "store": store,
        "registry_problem": registry_problem,
        "declared_empty": declared_empty,
        "provenance": CHECK_PROVENANCE.format(
            path=store, at=_iso(moment)
        ),
    }


def unverified_section(store: str, problem: str, moment: datetime) -> dict:
    """The section for a store that could not be read:
    ``unverified``, the problem named — never an empty
    store reported as sound."""
    return {
        "state": "unverified",
        "entries": [],
        "counts": {
            "entries": 0, "resolved": 0, "own_direction": 0,
            "defects": 0, "unverifiable": 1, "notes": 0,
        },
        "store": store,
        "problem": problem,
        "registry_problem": None,
        "declared_empty": False,
        "provenance": CHECK_PROVENANCE.format(
            path=store, at=_iso(moment)
        ),
    }


_DEFECT_WORDS = {
    "malformed": "is malformed: it {detail}",
    "missing-quote": "{detail}",
    "uncited-quote": "{detail}",
    "unresolvable-citation": "{detail}",
    "unresolved-quote": "{detail}",
    "gate-unknown": "{detail}",
    "gate-state-conflict": "{detail}",
}


def section_lines(section: dict) -> list[str]:
    """The verdict in plain words: every entry named
    with its outcome, every defect named with its
    entry and its reason, every note on the record."""
    lines: list[str] = []
    if section.get("problem"):
        lines.append(
            f"Dispatch check: the store at {section['store']} "
            f"could not be read ({section['problem']}), so the "
            "dispatch records are unverified — no brief should "
            "be rendered from a store this run did not read."
        )
        return lines
    for entry in section["entries"]:
        name = entry["name"]
        title = entry["title"] or "(untitled)"
        if entry.get("unverifiable") and not entry["defects"]:
            lines.append(
                f"Dispatch check: {name} · {title} — "
                f"UNVERIFIED: {entry['unverifiable']}."
            )
        elif not entry["defects"]:
            if entry["own_direction"]:
                lines.append(
                    f"Dispatch check: {name} · {title} — "
                    "main's own direction, recorded as such; "
                    "no words of the Author's are claimed."
                )
            else:
                lines.append(
                    f"Dispatch check: {name} · {title} — its "
                    "quote resolves verbatim against its cited "
                    "source."
                )
        for defect in entry["defects"]:
            words = _DEFECT_WORDS[defect["kind"]].format(
                detail=defect["detail"]
            )
            lines.append(f"Dispatch check: {name} · {title} {words}.")
        for note in entry.get("notes", []):
            lines.append(
                f"Dispatch check: {name} · {title} — "
                f"note: {note['detail']}."
            )
    counts = section["counts"]
    if not section["entries"]:
        if section["declared_empty"]:
            lines.append(
                f"Dispatch check: the store at "
                f"{section['store']} stands declared (its "
                "README names it) and carries no entries yet "
                "— new programmes only, nothing retrofitted. "
                "No entry was verified, because none stands; "
                "that is the store's honest state, stated "
                "rather than passed over."
            )
        else:
            lines.append(
                f"Dispatch check: the store at "
                f"{section['store']} carries no entries and "
                "no declaration (a README naming the store) — "
                "the format has drifted, or this is not the "
                "store; the check cannot report a store it "
                "cannot parse."
            )
    if section["registry_problem"] is not None:
        lines.append(
            f"Dispatch check: the approval-gates registry "
            f"could not be read ({section['registry_problem']}), "
            "so the gates half of the check is unverified — "
            "the quotes above stand on their own evidence."
        )
    if section["state"] == "sound" and section["entries"]:
        verb = "stands" if counts["entries"] == 1 else "stand"
        lines.append(
            f"Dispatch check: all {counts['entries']} "
            f"{_entry_word(counts['entries'])} {verb} — "
            f"{counts['resolved']} quote(s) "
            f"resolved, {counts['own_direction']} recorded as "
            "main's own direction, no defect on the store."
        )
    elif section["state"] == "defective":
        lines.append(
            "Dispatch check: the defects above stand in the "
            "store — a brief rendered from a defective entry "
            "would carry words, or a release, the record "
            "does not hold."
        )
    elif section["state"] == "unverified" and not section.get("problem"):
        lines.append(
            "Dispatch check: the unverified reads above stand "
            "— a source this run could not read proves "
            "nothing either way, and no brief should be "
            "rendered from an entry whose quote this run "
            "did not resolve."
        )
    return lines


def run_dispatch_check(
    store_path: Path,
    registry_path: Path,
    root: Path,
    *,
    now: datetime | None = None,
) -> tuple[Found, dict]:
    """(Found, section) for one check over one store.
    Nothing is written; the run fails on any state but
    sound."""
    moment = now if now is not None else datetime.now(timezone.utc)
    store = str(store_path)
    if not store_path.is_dir():
        section = unverified_section(
            store, "the path is not a directory", moment
        )
        return _check_found(section), section
    entry_files = sorted(
        p for p in store_path.glob("*.md") if p.name != STORE_README
    )
    declared_empty = False
    entries: list[dict] = []
    if not entry_files:
        readme = store_path / STORE_README
        if readme.is_file():
            try:
                declared_empty = STORE_MARKER in (
                    readme.read_text(encoding="utf-8-sig").lower()
                )
            except (OSError, UnicodeDecodeError):
                declared_empty = False
    registry, registry_problem = _read_registry(registry_path)
    seen: set[str] = set()
    for path in entry_files:
        name = path.stem
        try:
            text = path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            entry = parse_entry(name, "")
            entry["defects"] = []
            entry["unverifiable"] = "the entry file cannot be read as UTF-8 text"
            entries.append(entry)
            continue
        entry = parse_entry(name, text)
        if name in seen:
            entry["defects"].append(
                {
                    "kind": "malformed",
                    "detail": (
                        f"the store carries two entries named "
                        f"{name} — one name must name one dispatch"
                    ),
                }
            )
        seen.add(name)
        resolve_entry(entry, root)
        if registry is not None:
            _gate_verdicts(entry, registry)
        entries.append(entry)
    section = compute_section(
        entries, store, registry_problem, declared_empty, moment
    )
    if not entries and not declared_empty:
        section["counts"]["defects"] += 1
        section["state"] = "defective"
    return _check_found(section), section


def _entry_word(count: int) -> str:
    return "entry" if count == 1 else "entries"


def _check_found(section: dict) -> Found:
    counts = section["counts"]
    lines = [
        f"dispatch check over {section['store']} "
        f"({counts['entries']} "
        f"{_entry_word(counts['entries'])}: "
        f"{counts['resolved']} resolved, "
        f"{counts['own_direction']} own-direction, "
        f"{counts['defects']} defect(s), "
        f"{counts['unverifiable']} unverified)",
    ]
    lines.extend(section_lines(section))
    lines.append(f"provenance: {section['provenance']}.")
    status = "PASS" if section["state"] == "sound" else "FAIL"
    fields = {
        "state": section["state"],
        "entries": counts["entries"],
        "resolved": counts["resolved"],
        "own_direction": counts["own_direction"],
        "defects": counts["defects"],
        "unverified": counts["unverifiable"],
        "store": section["store"],
    }
    return Found(lines=lines, status=status, fields=fields)


def dispatch_check(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status dispatch-check``.

    With ``--store`` named directly, the store is the
    run's subject: the registry defaults to the
    ``gates.md`` beside the store's tree (the store is
    the tree's ``dispatch.d``) unless ``--registry``
    names it, file citations resolve against that
    tree, and the config is not loaded — an unrelated
    config problem must not block the read, the
    gates-check rule. Without ``--store``, the store
    and registry resolve through the config exactly
    as gates-check resolves its registry."""
    args = ctx.args
    store_arg = str(getattr(args, "store", "") or "")
    registry_arg = str(getattr(args, "registry", "") or "")
    if store_arg:
        store_path = Path(store_arg).expanduser()
        root = store_path.parent
        if registry_arg:
            registry_path = Path(registry_arg).expanduser()
        else:
            registry_path = root / statusgates.REGISTRY_REL
        found, _section = run_dispatch_check(
            store_path, registry_path, root
        )
        ctx.out.extend(found.lines)
        return found.status, dict(found.fields)
    root = _root(ctx)
    config, problems = statuspacket.load_config(root)
    if problems:
        ctx.out.extend(problems + ["The check did not run."])
        return "FAIL", {"error": "bad-config"}
    requester = str(
        getattr(args, "requester", "")
        or statuspacket.DEFAULT_REQUESTER
    )
    watch = statuspacket.resolve_watch(config, requester, None, "", "")
    store_path = _resolve(root, watch.dispatch or STORE_REL)
    if registry_arg:
        registry_path = Path(registry_arg).expanduser()
        if not registry_path.is_absolute():
            registry_path = root / registry_path
    else:
        registry_path = _resolve(
            root, watch.gates or statusgates.REGISTRY_REL
        )
    found, _section = run_dispatch_check(store_path, registry_path, root)
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)


# ---------------------------------------------------------------------------
# the render — one entry, one brief, or a refusal.
# ---------------------------------------------------------------------------


def render_entry(entry: dict) -> tuple[Found, dict | None]:
    """(Found, brief) for one parsed + resolved entry.
    The brief is the lines main sends; it is None —
    and the Found a plain-words refusal — when the
    entry is defective or its quote did not resolve
    in this run. The render refuses *before* any
    brief text exists: there is no unchecked brief
    to send."""
    name = entry["name"]
    if entry["defects"]:
        first = entry["defects"][0]
        lines = [
            f"Dispatch render refused for {name}: the entry "
            f"does not stand — {first['detail']}. No brief "
            "was rendered; fix the entry, or record the "
            "dispatch as main's own direction if it carries "
            "no ruling of hers."
        ]
        return (
            Found(lines=lines, status="FAIL", fields={"entry": name}),
            None,
        )
    if entry.get("unverifiable"):
        lines = [
            f"Dispatch render refused for {name}: its cited "
            f"source could not be read ({entry['unverifiable']}), "
            "so its quote did not resolve in this run. No "
            "brief was rendered."
        ]
        return (
            Found(lines=lines, status="FAIL", fields={"entry": name}),
            None,
        )
    brief: list[str] = []
    if entry["own_direction"]:
        brief.append(
            "This dispatch carries no ruling of the Author's "
            "— it is main's own direction, recorded as such."
        )
        brief.append("")
        brief.append(f"Dispatched to: {entry['target']}")
        brief.append("")
        brief.append("Main's brief (the whole of it is main's):")
        brief.append(entry["scope"] or "")
    else:
        brief.append(f"“{entry['quote']}”")
        brief.append("")
        brief.append(f"— the Author, {entry['authority']}")
        brief.append("")
        brief.append(f"Dispatched to: {entry['target']}")
        gates = entry["gates"]
        if gates:
            named = " · ".join(
                f"{gate['id']} {gate['state']}" for gate in gates
            )
            brief.append(f"Gates consulted: {named}")
        else:
            brief.append("Gates consulted: none")
        brief.append("")
        brief.append("Main's gloss — not her words:")
        brief.append(entry["scope"] or "")
    fields = {
        "entry": name,
        "authority": "none" if entry["own_direction"] else "citation",
        "resolved": True,
    }
    return Found(lines=list(brief), status="PASS", fields=fields), {
        "brief": brief,
        "entry": entry,
    }


def run_dispatch_render(
    entry_path: Path,
    root: Path,
    *,
    now: datetime | None = None,
) -> tuple[Found, dict | None]:
    """(Found, brief) for one entry file. A file that
    cannot be read is a refusal, never an empty brief."""
    moment = now if now is not None else datetime.now(timezone.utc)
    if not entry_path.is_file():
        lines = [
            f"Dispatch render refused: {entry_path} is not a "
            "file. No brief was rendered."
        ]
        return (
            Found(
                lines=lines, status="FAIL",
                fields={"entry": entry_path.stem},
            ),
            None,
        )
    try:
        text = entry_path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        lines = [
            f"Dispatch render refused: {entry_path} cannot be "
            "read as UTF-8 text. No brief was rendered."
        ]
        return (
            Found(
                lines=lines, status="FAIL",
                fields={"entry": entry_path.stem},
            ),
            None,
        )
    entry = parse_entry(entry_path.stem, text)
    resolve_entry(entry, root)
    found, brief = render_entry(entry)
    if brief is not None:
        found.lines.append("")
        provenance = RENDER_PROVENANCE
    else:
        provenance = RENDER_REFUSAL_PROVENANCE
    found.lines.append(
        "provenance: "
        + provenance.format(path=str(entry_path), at=_iso(moment))
        + "."
    )
    return found, brief


def dispatch_render(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status dispatch``."""
    args = ctx.args
    entry_arg = str(getattr(args, "entry", "") or "")
    if not entry_arg:
        ctx.out.append(
            "Dispatch render refused: no entry was named. "
            "Name the entry file to render."
        )
        return "FAIL", {"error": "no-entry"}
    entry_path = Path(entry_arg).expanduser()
    if not entry_path.is_absolute():
        entry_path = Path.cwd() / entry_path
    # File citations resolve against the watching tree:
    # the tree that holds the store the entry stands in
    # (its grandparent, when it stands in a dispatch.d),
    # else the tree the working directory is in.
    if entry_path.parent.name == STORE_REL:
        root = entry_path.parent.parent
    else:
        root = _root(ctx)
    found, _brief = run_dispatch_render(entry_path, root)
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)

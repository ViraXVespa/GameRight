"""load-graph — routes.yaml vs the design docs it routes.

The routes half, the status vocabularies, the routes buckets,
the status-truthfulness read, and the folder-index agreement.
Split out of ``prove.py`` along the check boundaries (issue
#307); semantics unchanged.
"""
from __future__ import annotations

import re
from collections.abc import Iterator
from pathlib import Path

from gameright.core.found import (
    Found,
    _missing_root,
    _rel,
    boot_budgets,
    boot_max,
    conflicts_with,
    fetch_ban,
    read_routes,
    routes_jobs,
)

from .docssize import DOC_SKIP_PREFIXES
from gameright.core.doclayout import tree_path, under


# --------------------------------------------------------------------------
# load-graph — routes.yaml vs the design docs it routes
# --------------------------------------------------------------------------

# The doc paths a routes file can name: the design docs it routes,
# a tree's docs/ folder, and — since the two-folder split (issue
# #95) — protocol/ docs. Routes name protocol docs in their boot,
# requires, gates and indexes sections (the starter's skeleton in
# issue #139 does exactly that), and a named file is existence-
# checked whatever folder it lives in. Protocol docs are NOT
# required to be routed: the protocol index is their front door
# (docs/doc.md), so the "doc not routed" failure below stays a
# design-only rule.
_ROUTE_REF_RE = re.compile(r"(?<![\w.-])(?:[\w.-]+/)?(?:design|docs|protocol)/[\w./-]+\.md")


# --------------------------------------------------------------------------
# load-graph — the status vocabularies (issue #178)
# --------------------------------------------------------------------------
#
# docs/doc.md (issue #155) closes two vocabularies per tree, each
# declared in a folder index's status key and nowhere else: a
# design doc's *kind*, carried in its Status: header, and the
# *lifecycle* words, carried in the indexes' Status columns and
# repeated in a protocol doc's Status line. The axes stay
# separate: a header is judged against the kinds, a Status column
# or protocol Status line against the lifecycle, never the other
# axis's words. The starter's templates (issue #139) write the
# declarations in one shape — a "## Status key" section whose
# Kinds / Lifecycle paragraphs list the words as backticked spans
# with parenthesised glosses — and this section reads exactly
# that shape. A tree whose indexes declare no vocabulary for an
# axis is not judged on that axis: the check says so in a note
# line rather than inventing a default (the demo's eleven
# drifted Status strings, audit issue #141, are what an
# undeclared, unchecked vocabulary becomes).

_HEADING_RE = re.compile(r"^#{1,6}\s")
_BACKTICK_RE = re.compile(r"`([^`]+)`")
_PARENS_RE = re.compile(r"\([^()]*\)")


def _status_key_span(text: str) -> tuple[int, int] | None:
    """(start, end) line indexes of an index's ## Status key
    section — the heading line at start, running to the next
    heading of the same or higher level — or None when the index
    carries no status key. The one locator both status-key
    readers share (issue #322): a heading is read with its
    leading whitespace stripped, and the first heading whose text
    names the status key, in any case, opens the section, so the
    vocabulary check above and the truthfulness check below can
    never read different sections of the same index."""
    lines = text.splitlines()
    start = None
    level = 0
    for i, line in enumerate(lines):
        stripped = line.strip()
        match = _HEADING_RE.match(stripped)
        if match and "status key" in line.lower():
            start = i
            level = len(stripped) - len(stripped.lstrip("#"))
            break
    if start is None:
        return None
    end = len(lines)
    for i in range(start + 1, len(lines)):
        stripped = lines[i].strip()
        match = _HEADING_RE.match(stripped)
        if match and len(stripped) - len(stripped.lstrip("#")) <= level:
            end = i
            break
    return start, end


def _status_key_paragraphs(text: str) -> list[str]:
    """The paragraphs of an index's ## Status key section, wrapped
    lines joined; [] when the index carries no status key. A
    heading of any level ends the paragraph run: a heading line
    is never paragraph content."""
    span = _status_key_span(text)
    if span is None:
        return []
    start, end = span
    lines = text.splitlines()
    paragraphs: list[str] = []
    current: list[str] = []
    for line in lines[start + 1 : end]:
        if _HEADING_RE.match(line.strip()):
            break
        if line.strip():
            current.append(line.strip())
        elif current:
            paragraphs.append(" ".join(current))
            current = []
    if current:
        paragraphs.append(" ".join(current))
    return paragraphs


def _declared_words(paragraph: str) -> list[str]:
    """The backticked words a status-key paragraph declares, its
    parenthesised glosses removed first (a gloss may itself quote
    a word — the `Status:` in the Kinds lead-in is not a kind).
    The words are the list the paragraph declares: spans joined
    by list punctuation alone. The first span whose lead-in is
    prose ends the list — the protocol key's closing sentence
    names `design/README.md` as the other declaring index, and
    that cross-reference is not a fourth lifecycle word."""
    text = _PARENS_RE.sub(" ", paragraph)
    words: list[str] = []
    end = 0
    for match in _BACKTICK_RE.finditer(text):
        if words:
            separator = text[end:match.start()].strip(" ,;:")
            separator = re.sub(r"^(and|or)\b", "", separator).strip(" ,;:")
            if separator:
                break
        word = match.group(1).strip()
        if word and word not in words:
            words.append(word)
        end = match.end()
    return words


def _index_vocabulary(index_path: Path) -> tuple[list[str], list[str]]:
    """(kinds, lifecycle) declared by one folder index's status
    key; either list is empty when the index declares nothing for
    that axis. The protocol key names its lifecycle in the
    paragraph about the docs' Status lines rather than under a
    Lifecycle lead word, so that paragraph is its declaration."""
    if not index_path.is_file():
        return [], []
    text = index_path.read_text(encoding="utf-8-sig", errors="replace")
    kinds: list[str] = []
    lifecycle: list[str] = []
    for paragraph in _status_key_paragraphs(text):
        lead = paragraph.lstrip("*_ ").casefold()
        if lead.startswith("kinds"):
            kinds = _declared_words(paragraph) or kinds
        elif lead.startswith("lifecycle") or (
            "status line" in lead and "lifecycle" in lead
        ):
            lifecycle = _declared_words(paragraph) or lifecycle
    return kinds, lifecycle


def _status_header(text: str) -> str | None:
    """A doc's Status: header value, read the way the starter
    reads it: the first Status: line in the head of the doc,
    before the first section heading. The value is the word(s)
    before the " — " the protocol shape hangs its decided-by
    tail on, with any emphasis wrapping removed; None when the
    doc carries no Status line."""
    for line in text.splitlines()[:15]:
        if line.startswith("Status:"):
            value = line.split(":", 1)[1].split(" — ")[0]
            return value.strip().strip("*_`").strip()
        if line.startswith("## "):
            break
    return None


def _status_table_rows(
    text: str,
) -> Iterator[tuple[list[str], list[str] | None, int] | None]:
    """The one scan of an index's tables both Status readers
    share (issue #322). Each event is (header cells, row cells,
    Status column): a header row — one whose cells name a Status
    column — yields its cells with row cells None, a body row
    yields under the header in force, and a non-table line
    closes the table in force with a None event, so a reader
    tracking its own governing header sees the block boundary.
    The |---|---| separator row is skipped."""
    header: list[str] | None = None
    status_col: int | None = None
    in_table = False
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            if in_table:
                yield None
                in_table = False
            header = None
            status_col = None
            continue
        in_table = True
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if cells and all(cell and set(cell) <= set("-: ") for cell in cells):
            continue  # the |---|---| separator row
        found = [i for i, cell in enumerate(cells) if cell.casefold() == "status"]
        if found:
            header = cells
            status_col = found[0]
            yield header, None, status_col
            continue
        if header is not None and status_col is not None and len(cells) > status_col:
            yield header, cells, status_col


def _index_status_rows(text: str) -> list[tuple[str, str]]:
    """(doc, status) pairs from an index's tables that carry a
    Status column: every body row's Status cell, verbatim."""
    rows: list[tuple[str, str]] = []
    for event in _status_table_rows(text):
        if event is None:
            continue
        _header, cells, status_col = event
        if cells is not None:
            rows.append((cells[0], cells[status_col].strip("` ")))
    return rows


def _status_vocabulary_problems(
    root: Path, docs: list[str], referenced: set[str]
) -> tuple[list[str], list[str]]:
    """(problems, notes): the routed docs' Status headers and the
    indexes' Status columns against the vocabularies the indexes
    declare (issue #178). An axis with surfaces but no declaration
    earns a note, not a judgement. The protocol index itself is
    not Status-line-checked: it is the declaring document, and
    its own standing is its table."""
    problems: list[str] = []
    notes: list[str] = []
    kinds, design_lifecycle = _index_vocabulary(tree_path(root, 'design') / "README.md")
    _, protocol_lifecycle = _index_vocabulary(tree_path(root, 'protocol') / "README.md")

    def read(rel: str) -> str:
        return (root / rel).read_text(encoding="utf-8-sig", errors="replace")

    if kinds:
        for rel in docs:
            value = _status_header(read(rel))
            if value is None:
                problems.append(
                    f"{rel}: no Status header — design/README.md declares "
                    f"the kind vocabulary ({', '.join(kinds)}), and a "
                    "routed design doc names its kind in its Status header"
                )
            elif value not in kinds:
                problems.append(
                    f"{rel}: Status header names kind '{value}', which "
                    "design/README.md does not declare (declared kinds: "
                    f"{', '.join(kinds)})"
                )
    elif docs:
        notes.append(
            "load-graph: design/README.md declares no kind vocabulary "
            "in a status key — the design docs' Status headers are "
            "not judged"
        )

    for index_rel, lifecycle in (
        ("design/README.md", design_lifecycle),
        ("protocol/README.md", protocol_lifecycle),
    ):
        if not (root / index_rel).is_file():
            continue
        rows = _index_status_rows(read(index_rel))
        if lifecycle:
            for doc, value in rows:
                if not value:
                    problems.append(
                        f"{index_rel}: the row for {doc} names no lifecycle "
                        "status (declared lifecycle: "
                        f"{', '.join(lifecycle)})"
                    )
                elif value not in lifecycle:
                    problems.append(
                        f"{index_rel}: the row for {doc} carries lifecycle "
                        f"status '{value}', which the index's status key "
                        "does not declare (declared lifecycle: "
                        f"{', '.join(lifecycle)})"
                    )
        elif rows:
            notes.append(
                f"load-graph: {index_rel} declares no lifecycle vocabulary "
                "in a status key — its Status column is not judged"
            )

    routed_protocol = sorted(
        rel
        for rel in referenced
        if rel.startswith("protocol/")
        and rel != "protocol/README.md"
        and (root / rel).is_file()
    )
    if protocol_lifecycle:
        for rel in routed_protocol:
            value = _status_header(read(rel))
            if value is None:
                problems.append(
                    f"{rel}: no Status line — protocol/README.md declares "
                    f"the lifecycle vocabulary "
                    f"({', '.join(protocol_lifecycle)}), and a routed "
                    "protocol doc repeats its lifecycle in its Status line"
                )
            elif value not in protocol_lifecycle:
                problems.append(
                    f"{rel}: Status line names lifecycle '{value}', which "
                    "protocol/README.md does not declare (declared "
                    f"lifecycle: {', '.join(protocol_lifecycle)})"
                )
    elif routed_protocol:
        notes.append(
            "load-graph: protocol/README.md declares no lifecycle "
            "vocabulary in a status key — the routed protocol docs' "
            "Status lines are not judged"
        )
    return problems, notes
# load-graph buckets — conflicts_with / boot_max / fetch_ban /
# boot_budgets (issue #187)
# --------------------------------------------------------------------------

# The starter's routes skeleton declares three buckets —
# conflicts_with, boot_max, fetch_ban — that the demo's load-graph
# checker enforced and GameRight's, until now, did not: the
# declarations were inert schema. This section restores the demo's
# enforcement parity in GameRight's shapes (semantics transferred,
# no demo code copied — the demo is a Godot/game tree married to
# its own boot stack):
#
# - conflicts_with: an unknown source or target FAILs, and two
#   routed things declared conflicting whose trigger phrases share
#   a content token FAIL — the pair is declared un-readable-
#   together precisely because their triggers overlap.
# - boot_max: structural FAILs (a boot_max key that names no boot
#   path, a boot path with no entry, a listed doc missing from
#   the tree, an entry missing the boot doc itself or the agents
#   file), byte budgets when the tree declares boot_budgets, and
#   boot-instruct containment: a boot doc may not send its reader
#   to a doc outside its declared boot set.
# - fetch_ban: a banned phrase found in its named doc FAILs,
#   naming the phrase and the doc.
#
# Adaptations from the demo, named: the demo read trigger phrases
# for jobs from a separate job_read_when map; GameRight routes
# carry phrases only on doors (read_when) and gates (when), so a
# job's trigger tokens are its owning door's, and a doc-path ref
# takes the tokens of the doors and gates that route it. The
# demo's required boot_max entries were its own three hard-coded
# boot paths with their shared requires; GameRight requires only
# what every tree has — the boot doc itself and the agents file —
# and leaves the rest of the set to the tree. The demo's budgets
# lived in a bot-only JSON file read only in bot mode; GameRight
# declares them in routes.yaml (the boot_budgets section, see
# gameright.core.found.boot_budgets) and enforces them on every
# run. An undeclared bucket — absent or an empty {} — judges
# nothing: the buckets are à la carte like every routes section.

# The trigger-phrase stop words: function words and routing
# boilerplate that carry no topic, so two phrases sharing only
# these do not share a trigger. (The demo's read_when stop set,
# carried over as semantics.)
_TRIGGER_STOP = frozenset(
    {
        "a", "an", "and", "as", "at", "changing", "deciding", "for",
        "from", "in", "into", "is", "not", "of", "on", "or", "the",
        "to", "touching", "vs", "when", "whether", "with", "writing",
        "something", "asked", "user", "named", "live", "rules",
        "notes", "text", "copy", "feature", "system", "internals",
        "chrome", "layout", "flow", "check", "gap", "missing", "bar",
        "scale",
    }
)

_TRIGGER_TOKEN_RE = re.compile(r"[a-z0-9]+", re.I)

# A line that forbids a read is not an instruction to read: the
# demo's boot-instruct scan skipped negated lines, and so does
# the containment check below.
_NEGATE_LINE_RE = re.compile(
    r"(?i)^\s*(?:-\s*)?(?:\*\*)?(?:do not|don't|never|must not)\b"
)

# The doc paths a boot doc can cite: the routed folders, in the
# same shape _ROUTE_REF_RE existence-checks in the routes text.
_CITE_RE = re.compile(r"(?<![\w.-])(?:[\w.-]+/)?(?:design|docs|protocol)/[\w./-]+\.md")


def _stem_token(token: str) -> str:
    """A trigger token's stem: light plural folding, so 'strikes'
    and 'strike' are the same trigger (the demo's stemming)."""
    word = token.lower()
    if word.endswith("ies") and len(word) > 4:
        return word[:-3] + "y"
    if word.endswith("sses"):
        return word[:-2]
    if word.endswith("es") and len(word) > 4:
        return word[:-2]
    if word.endswith("s") and not word.endswith("ss") and len(word) > 3:
        return word[:-1]
    return word


def _phrase_tokens(phrase: str) -> set[str]:
    """The content tokens of a trigger phrase: stemmed, stop
    words and short tokens dropped."""
    tokens: set[str] = set()
    for raw in _TRIGGER_TOKEN_RE.findall(phrase or ""):
        token = _stem_token(raw)
        if token in _TRIGGER_STOP or len(token) < 3:
            continue
        tokens.add(token)
    return tokens


def _routed_paths(data: dict) -> set[str]:
    """Every doc path the routes name anywhere in their sections."""
    found: set[str] = set()

    def walk(node: object) -> None:
        if isinstance(node, str):
            if node.endswith(".md"):
                found.add(node)
        elif isinstance(node, dict):
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(data)
    return found


def _named_docs(section: object) -> dict[str, str]:
    """A name -> doc section (indexes, recipes, worker_jobs,
    skills): values are doc paths, or maps carrying a file."""
    out: dict[str, str] = {}
    if isinstance(section, dict):
        for name, value in section.items():
            if isinstance(value, str) and value.endswith(".md"):
                out[str(name)] = value
            elif isinstance(value, dict) and isinstance(value.get("file"), str):
                out[str(name)] = value["file"]
    return out


def _resolve_route_ref(data: dict, ref: str) -> tuple[str, set[str]] | None:
    """(doc, trigger tokens) for a name a bucket can cite, or None.

    A ref names a door, a job, a gate, a boot path, an entry of
    the named-doc sections (indexes / recipes / worker_jobs /
    skills), or a routed doc by its path — the demo's ref
    resolution, over GameRight's sections. Trigger tokens come
    from the phrases the routes carry: a door's read_when, a
    gate's when, a job's owning door's read_when, and for a doc
    named by path, the doors and gates that route it.
    """
    doors = data.get("doors") if isinstance(data.get("doors"), dict) else {}
    if ref in doors and isinstance(doors[ref], dict):
        spec = doors[ref]
        return str(spec.get("file") or ""), _phrase_tokens(str(spec.get("read_when") or ""))
    job_doc = ""
    job_tokens: set[str] = set()
    for spec in doors.values():
        if not isinstance(spec, dict):
            continue
        jobs, _problem = routes_jobs(spec)
        if ref in jobs:
            job_doc = str(jobs[ref])
            job_tokens |= _phrase_tokens(str(spec.get("read_when") or ""))
    if job_doc:
        return job_doc, job_tokens
    gates = data.get("gates") if isinstance(data.get("gates"), dict) else {}
    if ref in gates and isinstance(gates[ref], dict):
        spec = gates[ref]
        return str(spec.get("file") or ""), _phrase_tokens(
            str(spec.get("when") or "").replace("_", " ")
        )
    boot = data.get("boot") if isinstance(data.get("boot"), dict) else {}
    boot_paths = boot.get("paths") if isinstance(boot.get("paths"), dict) else {}
    if ref in boot_paths:
        return str(boot_paths[ref]), set()
    for key in ("indexes", "recipes", "worker_jobs", "skills"):
        named = _named_docs(data.get(key))
        if ref in named:
            return named[ref], set()
    if ref.endswith(".md") and ref in _routed_paths(data):
        tokens: set[str] = set()
        for spec in doors.values():
            if not isinstance(spec, dict):
                continue
            jobs, _problem = routes_jobs(spec)
            if spec.get("file") == ref or ref in {str(target) for target in jobs.values()}:
                tokens |= _phrase_tokens(str(spec.get("read_when") or ""))
        for spec in gates.values():
            if isinstance(spec, dict) and spec.get("file") == ref:
                tokens |= _phrase_tokens(str(spec.get("when") or "").replace("_", " "))
        return ref, tokens
    return None


def _conflict_bucket_fails(data: dict, entries: dict[str, list[str]]) -> list[str]:
    fails: list[str] = []
    resolved: dict[str, tuple[str, set[str]] | None] = {}

    def resolve(ref: str) -> tuple[str, set[str]] | None:
        if ref not in resolved:
            resolved[ref] = _resolve_route_ref(data, ref)
        return resolved[ref]

    for src, targets in sorted(entries.items()):
        src_ref = resolve(src)
        if src_ref is None:
            fails.append(
                f"conflicts_with: {src} is not a door, job, gate or "
                "routed doc in design/routes.yaml"
            )
            continue
        for dest in targets:
            dest_ref = resolve(dest)
            if dest_ref is None:
                fails.append(
                    f"conflicts_with: {src} -> {dest}: {dest} is not a "
                    "door, job, gate or routed doc in design/routes.yaml"
                )
                continue
            shared = sorted(src_ref[1] & dest_ref[1])
            if shared:
                fails.append(
                    f"conflicts_with: {src} and {dest} are declared "
                    "conflicting but share read_when tokens: "
                    + ", ".join(shared)
                )
    return fails


def _boot_citations(text: str, agents: str) -> list[str]:
    """The docs a boot doc instructs its reader to open: folder
    paths and the agents file, on lines that do not forbid the
    read."""
    found: list[str] = []
    for line in text.splitlines():
        if _NEGATE_LINE_RE.search(line):
            continue
        found.extend(_CITE_RE.findall(line))
        if agents and agents in line:
            found.append(agents)
    return found


def _missing_doc_fail(path: str) -> bool:
    """Whether a missing-doc fail for this path is the bucket's to
    report: the generic referenced-doc check above already reports
    every design/docs/protocol path named in the routes text, so
    the buckets report only the paths that check cannot see
    (root docs and other non-routed shapes)."""
    return _ROUTE_REF_RE.fullmatch(path) is None


def _boot_bucket_fails(
    root: Path,
    data: dict,
    entries: dict[str, list[str]] | None,
    budgets,
) -> list[str]:
    fails: list[str] = []
    boot = data.get("boot") if isinstance(data.get("boot"), dict) else {}
    boot_paths = boot.get("paths") if isinstance(boot.get("paths"), dict) else {}
    agents = boot.get("agents") if isinstance(boot.get("agents"), str) else ""

    boot_files: list[str] = []
    if entries is not None:
        for name in sorted(entries):
            if name not in boot_paths:
                known = ", ".join(sorted(boot_paths)) or "none declared"
                fails.append(
                    f"boot_max: {name} is not a boot path in "
                    f"design/routes.yaml (boot paths: {known})"
                )
        for name in sorted(boot_paths):
            if name not in entries:
                fails.append(f"boot_max: boot path {name} has no boot_max entry")
        # The citations a boot doc may always make: the sections
        # that stand outside any one boot read (the demo's allowed
        # set — recipes, gates, indexes, skills, the bot-job docs;
        # here worker_jobs is the bot-job analog and exempt is the
        # notes-exempt analog).
        allowed_extra: set[str] = set()
        for key in ("recipes", "indexes", "worker_jobs", "skills"):
            allowed_extra |= set(_named_docs(data.get(key)).values())
        gates = data.get("gates") if isinstance(data.get("gates"), dict) else {}
        for spec in gates.values():
            if isinstance(spec, dict) and isinstance(spec.get("file"), str):
                allowed_extra.add(spec["file"])
        exempt = data.get("exempt") if isinstance(data.get("exempt"), list) else []

        def exempted(cite: str) -> bool:
            return any(
                cite == str(entry) or (str(entry).endswith("/") and cite.startswith(str(entry)))
                for entry in exempt
            )

        for name, listed in sorted(entries.items()):
            if name not in boot_paths:
                continue
            own = str(boot_paths[name])
            for required, what in ((own, "the boot doc itself"), (agents, "the agents file")):
                if required and required not in listed:
                    fails.append(
                        f"boot_max: {name} must list {what} ({required})"
                    )
            for posix in listed:
                if posix not in boot_files:
                    boot_files.append(posix)
                if not (root / posix).is_file() and _missing_doc_fail(posix):
                    fails.append(
                        f"boot_max: {name} lists a doc that is not in "
                        f"the tree: {posix}"
                    )
            boot_doc = root / own
            if boot_doc.is_file():
                text = boot_doc.read_text(encoding="utf-8-sig", errors="replace")
                allowed = set(listed) | allowed_extra | {own}
                extra = sorted(
                    {
                        cite
                        for cite in _boot_citations(text, agents)
                        if cite != own and cite not in allowed and not exempted(cite)
                    }
                )
                if extra:
                    fails.append(
                        f"boot_max: {own} (boot path {name}) sends its "
                        "reader outside its boot_max set: " + ", ".join(extra)
                    )
    if budgets is not None:
        unbudgeted = set(budgets.unbudgeted)
        for posix, cap in sorted(budgets.files.items()):
            if posix in unbudgeted:
                continue
            path = root / posix
            if not path.is_file():
                if _missing_doc_fail(posix):
                    fails.append(
                        f"boot_budgets: the budget names a doc that is "
                        f"not in the tree: {posix}"
                    )
                continue
            size = path.stat().st_size
            if size > cap:
                fails.append(
                    f"boot file over its byte budget: {posix} is {size} "
                    f"bytes, budget {cap} (design/routes.yaml boot_budgets)"
                )
        if entries is not None:
            for posix in boot_files:
                if posix in unbudgeted or posix in budgets.files:
                    continue
                fails.append(
                    f"boot_budgets: no byte budget declared for boot "
                    f"file {posix}, and it is not in boot_budgets' "
                    "unbudgeted list"
                )
        for name, (cap, members) in sorted(budgets.sets.items()):
            total = 0
            for posix in members:
                path = root / posix
                if not path.is_file():
                    if _missing_doc_fail(posix):
                        fails.append(
                            f"boot_budgets: set {name} names a doc that "
                            f"is not in the tree: {posix}"
                        )
                    continue
                total += path.stat().st_size
            if total > cap:
                fails.append(
                    f"boot read set over its byte budget: {name} totals "
                    f"{total} bytes, budget {cap} "
                    "(design/routes.yaml boot_budgets)"
                )
    return fails


def _fetch_bucket_fails(root: Path, entries: dict[str, list[str]]) -> list[str]:
    fails: list[str] = []
    for posix, phrases in sorted(entries.items()):
        path = root / posix
        if not path.is_file():
            if _missing_doc_fail(posix):
                fails.append(f"fetch_ban: {posix} is not in the tree")
            continue
        lowered = path.read_text(encoding="utf-8-sig", errors="replace").lower()
        for phrase in dict.fromkeys(phrases):
            if phrase.lower() in lowered:
                fails.append(
                    f"fetch_ban: {posix} contains the banned phrase "
                    f"{phrase!r}"
                )
    return fails


def _bucket_fails(root: Path, data: dict) -> tuple[list[str], int]:
    """(fails, declared bucket count) for the routes buckets.

    Each accessor reports a broken declaration as a problem; a
    problem is a fail here — the declaration is the input the
    verdict stands on, so it is never silently defaulted past.
    """
    fails: list[str] = []
    declared = 0
    conflicts, problem = conflicts_with(root)
    if problem:
        fails.append(problem)
    elif conflicts is not None:
        declared += 1
        fails.extend(_conflict_bucket_fails(data, conflicts))
    boot_entries, problem = boot_max(root)
    if problem:
        fails.append(problem)
    budgets, problem = boot_budgets(root)
    if problem:
        fails.append(problem)
    if boot_entries is not None:
        declared += 1
    if budgets is not None:
        declared += 1
    if boot_entries is not None or budgets is not None:
        fails.extend(_boot_bucket_fails(root, data, boot_entries, budgets))
    bans, problem = fetch_ban(root)
    if problem:
        fails.append(problem)
    elif bans is not None:
        declared += 1
        fails.extend(_fetch_bucket_fails(root, bans))
    return fails, declared


# --------------------------------------------------------------------------
# load-graph status truthfulness — declared lifecycle vs the doc's
# own Decided record (issue #181)
# --------------------------------------------------------------------------

# Audit #140's residual ("what neither got right" #1): no check
# compared a doc's DECLARED lifecycle against its CONTENTS, so a
# tree could carry dozens of docs whose index row or Status line
# read not-started over bodies recording settled decisions, and
# every tool keyed on the lifecycle misfiled them. #178 (in
# flight) validates the vocabulary itself; this section validates
# the one contradiction that is mechanically decidable: the
# declaration says not-started, the doc's own record says ruled.
#
# The settled-decision signal is deliberately narrow — the shape
# the prescription and the starter's templates actually produce
# (docs/doc.md, gameright.core.starter._protocol_doc): a
# ``## Decided`` section carrying a dated ruling as a list item,
# ``- <YYYY-MM-DD> — <the decision, and who made it>``. A section
# entry counts as a ruling only when it is a list item carrying a
# real digit date and no <angle-bracket> placeholder text. That
# is what "filled in" means for the template's own form: the
# unfilled form carries the placeholder ``<YYYY-MM-DD>``, which
# has no digit date and is bracketed, so a starter-laid tree
# passes as laid. A doc merely DISCUSSING options — prose, an
# open-questions list, an undated or placeholder Decided entry —
# carries no ruling and is never flagged: the check flags a
# contradiction between two machine-visible records, not a vibe.
# A design choice recorded only in free prose is the owner's to
# promote into the Decided record; until then there is no second
# signal to contradict the first.
#
# The lifecycle is judged against the tree's OWN declared
# vocabulary: the closed set the folder indexes declare in their
# Status keys (#155 — the words are the adopter's to choose).
# Which declared word means not-started is read off a small
# closed lexicon of not-started spellings (the demo era's
# ``not started`` and the shipped vocabulary's ``open`` among
# them) intersected with the declared set — the check never
# invents a word the tree does not use, and a tree whose
# declared vocabulary contains no not-started word (or declares
# no vocabulary at all) gives the check nothing to judge: it
# degrades silently, exactly as the undeclared routes buckets
# do, rather than passing vacuously over an invented default.
#
# Where the declaration lives follows docs/doc.md: a design
# doc's lifecycle is its row in the design index's
# Doc | Covers | Status tables; a protocol doc's is its row in
# the protocol index and, repeated, its own Status line (a
# design doc's Status line carries its KIND, a separate axis,
# so it is never read as a lifecycle here). A value outside the
# declared vocabulary is #178's drift to fail, not this check's
# to guess at, so only declared words are judged.
#
# Severity is FAIL, matching #178's treatment of a drifted
# Status: a declaration that contradicts the record is the same
# class of lie, and the dated-entry-plus-no-placeholder bar
# keeps the false-positive surface at the template's own fill-in
# line — a doc is flagged only when its author has written a
# dated ruling into the prescribed record and left the earliest
# lifecycle word standing over it.

# The closed lexicon of not-started spellings: a declared
# lifecycle word in this set is the vocabulary's not-started
# state. Deliberately tight — words that can mean merely
# unfinished-but-underway (draft, wip) are not in it, because a
# doc in build may honestly carry rulings; these cannot.
_NOT_STARTED_WORDS = frozenset(
    {"open", "not started", "not-started", "unstarted", "queued"}
)

_DECIDED_HEADING_RE = re.compile(r"^(#{1,6})\s+Decided\b", re.I)
_HEADING_RE = re.compile(r"^(#{1,6})\s")
_STATUS_LINE_RE = re.compile(r"^Status:\s*(.+?)\s*$")
_DATE_RE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
_PLACEHOLDER_RE = re.compile(r"<[^>]+>")
_LIST_ITEM_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+(.*\S)\s*$")
_BACKTICK_RE = re.compile(r"`([^`]+)`")


def _norm_word(text: str) -> str:
    """A lifecycle word normalised for comparison: lowercased,
    punctuation at the edges stripped, whitespace collapsed."""
    word = re.sub(r"\s+", " ", text.strip().lower())
    return word.strip("`'\".,;:()[]")


def _status_key_section(text: str) -> str:
    """The index's Status key section: from its heading to the
    next heading of the same or higher level. An index with no
    such heading declares no vocabulary this check can find.
    The section is located by _status_key_span, the locator the
    vocabulary check's paragraph reader also uses (issue #322)."""
    span = _status_key_span(text)
    if span is None:
        return ""
    start, end = span
    return "\n".join(text.splitlines()[start:end])


def _declared_vocabulary(index_text: str) -> set[str]:
    """The closed lifecycle vocabulary an index declares: the
    backticked words of its Status key. The key also names the
    kind axis's words; they are collected too and simply never
    intersect the not-started lexicon or a Status column value
    this check judges — the axes stay separate by construction,
    since only a lifecycle column / protocol Status line is ever
    compared against the set."""
    section = _status_key_section(index_text)
    return {_norm_word(word) for word in _BACKTICK_RE.findall(section)} - {""}


def _index_lifecycle_rows(index_text: str) -> dict[str, str]:
    """Doc -> lifecycle word from an index's Doc | ... | Status
    tables. Only rows whose Status cell is a single declared
    shape are returned; the caller intersects with the declared
    vocabulary, so a drifted cell is never judged here. The rows
    come from _status_table_rows, the scan the vocabulary check's
    row reader also uses (issue #322). The governing header is
    the last one that named a Doc column beside its Status
    column: a header-shaped row inside a table's body (a body
    row whose Status cell reads "status", say) re-aims the scan
    but does not re-aim this reading, and the scan's None marker
    ends the table in force."""
    rows: dict[str, str] = {}
    governing: tuple[int, int] | None = None
    for event in _status_table_rows(index_text):
        if event is None:
            governing = None
            continue
        header, cells, status_col = event
        lowered = [cell.lower() for cell in header]
        if "doc" in lowered:
            governing = (lowered.index("doc"), status_col)
        if cells is None or governing is None:
            continue
        doc_col, status_col = governing
        if len(cells) > max(doc_col, status_col) and not set(cells[doc_col]) <= set("-: "):
            doc = cells[doc_col].strip("`").strip()
            rows[doc] = _norm_word(cells[status_col])
    return rows


def _status_line_word(text: str, vocabulary: set[str]) -> str | None:
    """The lifecycle word a protocol doc's own Status line
    carries, or None: the longest declared word the line's value
    starts with (``open — decided by …``), searched in the doc's
    head where the prescribed shape puts the line."""
    for line in text.splitlines()[:12]:
        match = _STATUS_LINE_RE.match(line)
        if not match:
            continue
        value = _norm_word(match.group(1))
        best = None
        for word in vocabulary:
            if value == word or value.startswith(word + " ") or value.startswith(word + "—") or value.startswith(word + ","):
                if best is None or len(word) > len(best):
                    best = word
        return best
    return None


def _decided_rulings(text: str) -> list[str]:
    """The settled-decision records a doc carries: dated,
    placeholder-free list entries under a ``## Decided``
    heading, as the entry texts (the date included)."""
    lines = text.splitlines()
    rulings: list[str] = []
    i = 0
    while i < len(lines):
        heading = _DECIDED_HEADING_RE.match(lines[i])
        if not heading:
            i += 1
            continue
        level = len(heading.group(1))
        i += 1
        while i < len(lines):
            inner = _HEADING_RE.match(lines[i])
            if inner and len(inner.group(1)) <= level:
                break
            item = _LIST_ITEM_RE.match(lines[i])
            if item:
                entry = item.group(1)
                if _DATE_RE.search(entry) and not _PLACEHOLDER_RE.search(entry):
                    rulings.append(entry)
            i += 1
    return rulings


def _status_truth_fails(root: Path) -> list[str]:
    """The status-truthfulness fails: docs declared not-started
    (by an index row, or a protocol doc's own Status line) whose
    bodies carry settled-decision records. No declared
    not-started word, no judgement — an empty list, silently."""
    declarations: dict[str, list[tuple[str, str]]] = {}

    def declare(rel: str, word: str, source: str) -> None:
        declarations.setdefault(rel, []).append((word, source))

    vocabularies: dict[str, set[str]] = {}
    for folder in ("design", "protocol"):
        index = root / folder / "README.md"
        if not index.is_file():
            continue
        text = index.read_text(encoding="utf-8-sig", errors="replace")
        vocabulary = _declared_vocabulary(text)
        vocabularies[folder] = vocabulary
        not_started = vocabulary & _NOT_STARTED_WORDS
        if not not_started:
            continue
        for doc, word in _index_lifecycle_rows(text).items():
            if word in not_started and doc.endswith(".md"):
                declare(doc, word, f"{folder}/README.md index row")

    protocol_vocab = vocabularies.get("protocol") or vocabularies.get("design") or set()
    not_started = protocol_vocab & _NOT_STARTED_WORDS
    protocol_dir = tree_path(root, 'protocol')
    if not_started and protocol_dir.is_dir():
        for path in sorted(protocol_dir.rglob("*.md")):
            rel = _rel(root, path)
            text = path.read_text(encoding="utf-8-sig", errors="replace")
            word = _status_line_word(text, protocol_vocab)
            if word in not_started:
                declare(rel, word, "its Status line")

    fails: list[str] = []
    for rel in sorted(declarations):
        path = root / rel
        if not path.is_file():
            continue  # a dangling row is the index checks' finding, not this one's
        rulings = _decided_rulings(
            path.read_text(encoding="utf-8-sig", errors="replace")
        )
        if not rulings:
            continue
        word, source = declarations[rel][0]
        first = rulings[0]
        date = _DATE_RE.search(first)
        fails.append(
            f"status truthfulness: {rel} is declared {word} "
            f"({source}) but its Decided record carries a settled "
            f"decision dated {date.group(0) if date else ''}: "
            f"{first[:120]} — a doc resting on a ruling is not "
            f"{word}; move its lifecycle on, or the record does "
            "not belong in it"
        )
    return fails


def load_graph(root: Path) -> Found:
    """Routes vs docs: routed docs exist; design docs are routed;
    and where the folder indexes declare the status vocabularies,
    the routed docs' Status headers and the indexes' Status
    columns use only the declared words (issue #178)."""
    if not root.is_dir():
        return _missing_root(root, "routes")
    routes_path = tree_path(root, 'design') / "routes.yaml"
    if not routes_path.exists():
        return Found(
            lines=[
                f"No routes file at design/routes.yaml under {root}.",
                "Load-graph checks a tree whose design docs are routed from "
                "design/routes.yaml (the game repos carry one; this tools "
                "repo does not).",
            ],
            fields={"found": 0},
        )
    docs: list[str] = []
    design_dir = tree_path(root, 'design')
    if design_dir.is_dir():
        for path in sorted(design_dir.rglob("*.md")):
            rel = _rel(root, path)
            if not under(root, rel, *DOC_SKIP_PREFIXES):
                docs.append(rel)
    if not routes_path.is_file():
        return Found(
            lines=[
                "load-graph: design/routes.yaml is not a file",
                "FAIL\tdesign/routes.yaml is a directory, not a file: "
                "no routes were read",
            ],
            status="FAIL",
            fields={"doors": 0, "jobs": 0, "docs": len(docs), "problems": 1},
        )
    data, problem = read_routes(routes_path)
    if problem:
        # A present-but-unreadable routes file is a problem in its own
        # right: the cross-checks below would run over an empty map and
        # either pass vacuously (a doc-less tree) or name only the
        # symptom (unrouted docs), never the unreadable root cause.
        return Found(
            lines=[
                "load-graph: design/routes.yaml could not be read",
                f"FAIL\t{problem}",
            ],
            status="FAIL",
            fields={"doors": 0, "jobs": 0, "docs": len(docs), "problems": 1},
        )
    text = routes_path.read_text(encoding="utf-8-sig", errors="replace")
    doors = data.get("doors") if isinstance(data.get("doors"), dict) else {}
    gates = data.get("gates") if isinstance(data.get("gates"), dict) else {}

    fails: list[str] = []
    door_files: dict[str, str] = {}
    for name, spec in sorted(doors.items()):
        if isinstance(spec, dict) and spec.get("file"):
            target = str(spec["file"])
            if target in door_files:
                fails.append(f"duplicate door file: {target} ({door_files[target]}, {name})")
            door_files[target] = name

    referenced = set(_ROUTE_REF_RE.findall(text))
    for rel in sorted(referenced):
        if not (root / rel).is_file():
            fails.append(f"routes names a doc that is not in the tree: {rel}")

    for rel in docs:
        if rel not in referenced:
            fails.append(f"design doc not routed in routes.yaml: {rel}")

    index_lines: list[str] = []
    index_rows = 0
    indexes = 0
    for folder in _INDEX_FOLDERS:
        lines_i, fails_i, rows_i, present = _index_agreement(root, folder)
        index_lines += lines_i
        fails += fails_i
        index_rows += rows_i
        if present:
            indexes += 1

    job_count = 0
    for name, spec in sorted(doors.items()):
        jobs, problem = routes_jobs(spec)
        if problem:
            fails.append(f"door {name}: {problem}")
        job_count += len(jobs)
    bucket_fails, bucket_count = _bucket_fails(root, data)
    fails.extend(bucket_fails)
    vocab_problems, vocab_notes = _status_vocabulary_problems(
        root, docs, referenced
    )
    fails += vocab_problems
    truth_fails = _status_truth_fails(root)
    fails.extend(truth_fails)
    from .bootcheck import check_boot_ownership
    fails.extend(check_boot_ownership(root, data))
    lines = [
        f"load-graph: {len(doors)} doors, {job_count} jobs, {len(gates)} gates, "
        f"{len(docs)} design docs, {bucket_count} routes buckets declared"
    ]
    lines += vocab_notes
    lines += index_lines
    lines += [f"FAIL\t{fail}" for fail in fails]
    if not fails:
        lines.append("every routed doc exists and every design doc is routed")
        if indexes:
            lines.append("every index row resolves and every indexed folder's docs carry a row")
    return Found(
        lines=lines,
        status="FAIL" if fails else "PASS",
        fields={
            "doors": len(doors),
            "jobs": job_count,
            "docs": len(docs),
            "buckets": bucket_count,
            "untruthful": len(truth_fails),
            "problems": len(fails),
            "indexes": indexes,
            "index_rows": index_rows,
        },
    )


# --------------------------------------------------------------------------
# index agreement — the folder indexes vs the filesystem (issue #179)
# --------------------------------------------------------------------------

# The two folder indexes the design system prescribes (docs/doc.md):
# design/README.md and protocol/README.md. The routes half of their
# agreement has been checked since the beginning (above); the tables
# themselves were not — a renamed or deleted doc left a dangling row
# every check passed, and a doc added without a row was invisible to
# the index's readers (audit #140, "what neither got right" #2).
# load-graph owns this half because it already reads the routes and
# index surface of the same system.
_INDEX_FOLDERS = ("design", "protocol")

# The exempt buckets, shared with the routes rule above (and with
# the starter's corpus rule): task files belong to the task command,
# refs are per-task evidence, changelog notes belong to the
# changelog scheme — none of them is the folder index's business,
# so no second exemption list is invented here.
_INDEX_EXEMPT_BUCKETS = ("changelog", "refs", "tasks")

# A path named in an index cell: a foldered path to a file, a bare
# doc filename, or a folder path ending in a slash.
_INDEX_REF_RE = re.compile(
    r"(?:[\w.\-]+/)+[\w.\-]+\.[\w]+"
    r"|[\w.\-]+\.(?:md|yaml|yml)"
    r"|(?:[\w.\-]+/)+"
)
_INDEX_LINK_RE = re.compile(r"\]\(([^)\s]+)\)")


def _index_tables(text: str) -> list[tuple[list[str], list[list[str]]]]:
    """The markdown tables in a file: (headers, rows) per table."""
    tables: list[list[str]] = []
    block: list[str] = []
    for line in text.splitlines() + [""]:
        if line.lstrip().startswith("|"):
            block.append(line.strip())
        elif block:
            tables.append(block)
            block = []
    out: list[tuple[list[str], list[list[str]]]] = []
    for block in tables:
        rows = [
            [cell.strip() for cell in line.strip("|").split("|")]
            for line in block
        ]
        if len(rows) < 2:
            continue
        headers, body = rows[0], rows[1:]
        if body and all(
            cell and set(cell) <= set("-: ") and "-" in cell for cell in body[0]
        ):
            body = body[1:]
        out.append((headers, body))
    return out


def _index_ref(cell: str) -> str | None:
    """The tree path an index cell names, or None when the cell
    names no single file: prose names nothing, and a wildcard
    (``protocol/*.md``) or placeholder (``design/tasks/<id>.md``)
    is a pattern, not one row's claim on one doc."""
    if "<" in cell or "*" in cell:
        return None
    link = _INDEX_LINK_RE.search(cell)
    if link:
        return link.group(1).strip("` ")
    match = _INDEX_REF_RE.search(cell.replace("`", " "))
    return match.group(0) if match else None


def _index_ref_column(headers: list[str]) -> int | None:
    """Which column of a table names the docs it governs, or None
    when the table is not an index table. The Doc tables (``Doc |
    What it is``, ``Doc | Covers | Status``) govern; the design
    index's topic lookup (``When … | File``) names its docs too, so
    it counts for agreement. The index's other tables — a status
    key, the protocol index's authored/generated classification —
    name vocabulary and provenance, not the folder's docs, and are
    not this check's business."""
    lowered = [header.strip().lower() for header in headers]
    if "doc" in lowered:
        return lowered.index("doc")
    if len(lowered) == 2 and lowered[1] == "file":
        return 1
    return None


def _resolve_index_ref(root: Path, folder: str, ref: str) -> str | None:
    """Resolve an index cell's path to a tree-relative path, or
    None when nothing it names is in the tree. A cell may spell
    its path from the tree root (``design/overview.md``; the
    protocol index's ``AGENTS.md`` row) or from its own folder (a
    bare ``overview.md``); both spellings are tried, root first."""
    candidates = [ref]
    if "/" not in ref.rstrip("/"):
        candidates.append(f"{folder}/{ref}")
    for candidate in candidates:
        target = root / candidate
        if ref.endswith("/"):
            if target.is_dir():
                return candidate.rstrip("/")
        elif target.is_file():
            return candidate
    return None


def _index_agreement(
    root: Path, folder: str
) -> tuple[list[str], list[str], int, bool]:
    """One folder's index vs its files: (lines, fails, rows, present).

    Every governing row's Doc cell must resolve to a real file, and
    every doc the folder carries must carry a row. A doc rowed
    twice in one table fails as a duplicate — one table claiming a
    doc twice leaves its Covers/Status ambiguous, the code-map's
    duplicate discipline — while the same doc named by two
    different tables (a foundation table and the topic lookup) is
    the prescribed shape, not a conflict. A folder with no index
    degrades to a plain line, not a failure: the surfaces are
    à la carte, so an unadopted index is a fact to state, never a
    violation, and never a vacuous PASS over an empty universe."""
    index_rel = f"{folder}/README.md"
    folder_path = root / folder
    if not folder_path.is_dir():
        return [], [], 0, False
    index_path = folder_path / "README.md"
    if not index_path.exists():
        return (
            [
                f"index {index_rel}: not present — the {folder} index "
                "is not adopted here, so its agreement is not checked"
            ],
            [],
            0,
            False,
        )
    if not index_path.is_file():
        return (
            [],
            [f"index {index_rel} is a directory, not a file: no index rows were read"],
            0,
            False,
        )
    text = index_path.read_text(encoding="utf-8-sig", errors="replace")
    covered: set[str] = set()
    covered_dirs: list[str] = []
    fails: list[str] = []
    row_count = 0
    for headers, rows in _index_tables(text):
        column = _index_ref_column(headers)
        if column is None:
            continue
        seen: dict[str, int] = {}
        for row in rows:
            if column >= len(row):
                continue
            ref = _index_ref(row[column])
            if ref is None:
                continue
            row_count += 1
            resolved = _resolve_index_ref(root, folder, ref)
            seen[resolved or ref] = seen.get(resolved or ref, 0) + 1
            if resolved is None:
                fails.append(
                    f"index row in {index_rel} names a doc that is "
                    f"not in the tree: {ref}"
                )
            elif ref.endswith("/"):
                covered_dirs.append(resolved)
            else:
                covered.add(resolved)
        for target, count in sorted(seen.items()):
            if count > 1:
                fails.append(
                    f"index row in {index_rel} names {target} {count} "
                    "times in one table: one row per doc"
                )
    exempt = tuple(f"{folder}/{bucket}/" for bucket in _INDEX_EXEMPT_BUCKETS)
    docs: list[str] = []
    for path in sorted(folder_path.rglob("*.md")):
        rel = _rel(root, path)
        if path.name == "README.md":
            # An index itself — this folder's, or a subfolder's own
            # front door — is the naming system, not a doc it names.
            continue
        if rel.startswith(exempt):
            continue
        docs.append(rel)
    for rel in docs:
        if rel in covered or any(
            rel == folder_row or rel.startswith(folder_row + "/")
            for folder_row in covered_dirs
        ):
            continue
        fails.append(f"doc carries no row in {index_rel}: {rel}")
    return [f"index {index_rel}: {row_count} rows, {len(docs)} docs"], fails, row_count, True

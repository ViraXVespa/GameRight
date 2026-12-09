"""``gameright doc new``: scaffold one design or protocol doc.

Adding one doc to an adopted tree is a three-file transaction —
the doc file with its prescribed header, a door (design) or gate
(protocol) entry in ``design/routes.yaml``, and a row in the
folder index — kept in agreement by hand, with the checkers
policing the drift afterwards (audit #141, Finding 6; issue
#180). This command performs the whole transaction in one go,
in the posture of the house's other generators (``doc task
new``, ``setup starter``):

- every refusal is plain words, checked before anything is
  written — the name is taken (as a file, a route, or an index
  row), the kind or lifecycle is outside the vocabulary the
  tree's own index declares, the folder is not adopted (no
  index: ``setup starter`` is the way in, named in the refusal),
  the routes file cannot be read, or there is no table or
  section the new entry belongs in;
- the three legs are composed in memory first, then written
  doc, routes, index; a write that fails mid-transaction is
  reported with exactly which legs landed — nothing is silently
  half-done, and a refused run writes nothing at all;
- the run finishes by running ``prove load-graph`` over its own
  work, the way ``setup starter`` finishes: a routing failure
  that names the new doc fails the run, while a failure the
  tree already had is reported as the tree's, not the
  scaffold's.

The shapes are the prescription's (docs/doc.md, issue #155)
and the starter's templates: a design doc carries its *kind*
in its Status header, judged against the kinds the design
index's status key declares, and routes through a door whose
``read_when`` is the caller's trigger phrases — the same
phrases head its row in the index's Topics table. A protocol
doc carries its *lifecycle* in its Status line and its index
row's Status cell, judged against the lifecycles the protocol
index's status key declares, and routes through a gate whose
``when`` is the trigger phrases slugified (the starter's gate
shape); its kind, when the caller names one, is stated at the
head of its Covers line, where the protocol index's own key
says a protocol doc's kind lives. A lifecycle the caller does
not name defaults to ``open`` when the tree declares it — a
new doc is nobody's settled law yet — and the run refuses
rather than invent a word when it does not.
"""
from __future__ import annotations

import io
import re
import tempfile
from pathlib import Path

from . import docio
from gameright.core.found import Found, _missing_root, _root, read_routes

DESIGN = "design"
PROTOCOL = "protocol"
ROUTES_REL = "design/routes.yaml"
INDEX_REL = {DESIGN: "design/README.md", PROTOCOL: "protocol/README.md"}
KEBAB_RE = re.compile(r"[a-z0-9][a-z0-9-]*$")
# The words a caller-supplied cell or quoted scalar cannot carry:
# a pipe breaks the index tables, a double quote breaks the
# routes subset parser's quoted scalars, a newline breaks both.
_UNSAFE = ('|', '"', "\n")


class _Refused(Exception):
    """A plain-words refusal: the handler turns it into a FAIL result."""


def _fail(lines: list[str], **fields: object) -> Found:
    return Found(lines=lines, status="FAIL", fields=fields)


def _pass(lines: list[str], **fields: object) -> Found:
    return Found(lines=lines, status="PASS", fields=fields)


def _title(slug: str) -> str:
    return slug.replace("-", " ").capitalize()


def _slug_when(phrases: str) -> str:
    """Trigger phrases as a gate's ``when`` key: the starter's
    gates carry slugified phrases (``starting_or_resuming_work``)."""
    return re.sub(r"[^a-z0-9]+", "_", phrases.lower()).strip("_")


# ---------------------------------------------------------------------------
# the declared vocabularies — the folder index's status key is the source
# ---------------------------------------------------------------------------


def _status_key_section(text: str) -> str:
    """The index's ``## Status key`` section, or '' when it has none."""
    lines = text.split("\n")
    start = next(
        (i for i, ln in enumerate(lines) if ln.strip().lower().startswith("## status key")),
        None,
    )
    if start is None:
        return ""
    end = next(
        (i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")),
        len(lines),
    )
    return "\n".join(lines[start + 1:end])


def _paragraphs(section: str) -> list[str]:
    return [p for p in re.split(r"\n\s*\n", section) if p.strip()]


def _words(paragraph: str) -> list[str]:
    """The backticked vocabulary words of one status-key paragraph.

    Header names cited in backticks (``Status:``) are not words of
    the vocabulary; the ':' suffix is what marks them."""
    out: list[str] = []
    for token in re.findall(r"`([^`]+)`", paragraph):
        word = token.strip()
        if word and not word.endswith(":") and word not in out:
            out.append(word)
    return out


def declared_vocabularies(index_text: str) -> tuple[list[str], list[str]]:
    """(kinds, lifecycles) the index's status key declares.

    Kinds come from the paragraph that opens with the word
    "Kinds"; lifecycles from the paragraph that opens with
    "Lifecycle" or, in the protocol index's phrasing, the one
    that calls the lifecycle set a closed set. An index that
    declares a set nowhere yields an empty list for it — the
    caller refuses rather than inventing a default (issue
    #178's rule: no vacuous pass, no invented default)."""
    section = _status_key_section(index_text)
    kinds: list[str] = []
    lifecycles: list[str] = []
    for para in _paragraphs(section):
        flat = " ".join(para.split())
        if not kinds and flat.startswith("Kinds"):
            kinds = _words(para)
        if not lifecycles and (
            flat.startswith("Lifecycle")
            or ("lifecycle" in flat and "closed set" in flat)
        ):
            lifecycles = _words(para)
    return kinds, lifecycles


# ---------------------------------------------------------------------------
# the routes edit — a block entry appended to the doors / gates section
# ---------------------------------------------------------------------------


def _section_insert_at(lines: list[str], key: str) -> int | None:
    """Where a new entry for the top-level ``key:`` block goes.

    The line index just past the block's last entry line, or
    None when the file has no such block. Entries are the
    block's indented, non-blank lines; trailing blanks and
    top-level comments belong to whatever follows, so the new
    entry lands before them. A ``key:`` carrying an inline
    value (``doors: {}``) is not a block the scaffold extends —
    that shape is the caller's to rewrite first."""
    head = None
    for i, line in enumerate(lines):
        if line.strip() == f"{key}:" and not line.startswith((" ", "\t")):
            head = i
            break
        if line.startswith(f"{key}:") and not line.startswith((" ", "\t")):
            return -1  # an inline value, not a block
    if head is None:
        return None
    at = head + 1
    for i in range(head + 1, len(lines)):
        line = lines[i]
        if not line.strip():
            continue
        if line.startswith((" ", "\t")):
            at = i + 1
            continue
        break  # the next top-level entry or comment ends the block
    return at


def _routes_with_entry(text: str, key: str, entry_lines: list[str], rel: str) -> str:
    lines = text.split("\n")
    at = _section_insert_at(lines, key)
    if at is None:
        raise _Refused(
            f"{ROUTES_REL} has no {key}: section to add the entry to; "
            f"add one (the starter's skeleton carries one), or route "
            f"{rel} by hand."
        )
    if at < 0:
        raise _Refused(
            f"{ROUTES_REL} declares {key}: as an inline value, not a "
            "block; rewrite it as a block mapping (the starter's "
            "shape) before scaffolding into it."
        )
    return "\n".join(lines[:at] + entry_lines + lines[at:])


# ---------------------------------------------------------------------------
# the index edit — one row appended to the table the doc belongs in
# ---------------------------------------------------------------------------


def _tables(lines: list[str]) -> list[tuple[int, int, list[str]]]:
    """(first, last, header cells) per markdown table in the lines.

    first/last are the line indexes of the header and the final
    row; a table is a run of ``|`` lines whose second line is a
    separator row."""
    out: list[tuple[int, int, list[str]]] = []
    i = 0
    while i < len(lines):
        if lines[i].startswith("|") and i + 1 < len(lines) and re.match(
            r"^\|[\s:|-]+\|$", lines[i + 1].strip()
        ):
            j = i + 1
            while j + 1 < len(lines) and lines[j + 1].startswith("|"):
                j += 1
            cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
            out.append((i, j, cells))
            i = j + 1
        else:
            i += 1
    return out


def _pick_table(text: str, folder: str, rel: str) -> tuple[list[str], int, str]:
    """(index lines, last-row line index, table kind) for the
    table the new doc's row belongs in.

    A design doc's row belongs in the index's Topics table (the
    When → File table the starter lays down); a design index
    kept in the prescription's per-area shape (Doc | Covers |
    Status) takes the row in a table of that shape instead. A
    protocol doc's row belongs in its index's Doc | Covers |
    Status table. No such table, no scaffold — the refusal
    names what was looked for."""
    lines = text.split("\n")
    tables = _tables(lines)
    index_rel = INDEX_REL[folder]
    if folder == DESIGN:
        # The Topics table: the one under a Topics heading, else
        # any table whose last header cell is File.
        heading_at = None
        for i, line in enumerate(lines):
            if line.startswith("## ") and "topic" in line.lower():
                heading_at = i
                break
        if heading_at is not None:
            for first, last, _cells in tables:
                if first > heading_at:
                    return lines, last, "topics"
        for first, last, cells in tables:
            if cells and cells[-1].lower() == "file":
                return lines, last, "topics"
    for first, last, cells in tables:
        if [c.lower() for c in cells] == ["doc", "covers", "status"]:
            return lines, last, "status"
    wanted = (
        "a Topics table (When → File) or a Doc | Covers | Status table"
        if folder == DESIGN
        else "a Doc | Covers | Status table"
    )
    raise _Refused(
        f"{index_rel} has no {wanted} to add {rel}'s row to; "
        "the index is the folder's front door, so mend it first "
        "(the starter lays the tables down)."
    )


def _index_names(index_text: str, rel: str) -> bool:
    """Whether any table row in the index already names ``rel``."""
    for line in index_text.split("\n"):
        if not line.startswith("|"):
            continue
        cells = [c.strip().strip("`") for c in line.strip().strip("|").split("|")]
        if rel in cells:
            return True
    return False


# ---------------------------------------------------------------------------
# the doc templates — the starter's shapes, mirrored
# ---------------------------------------------------------------------------


def _design_doc(title: str, kind: str, read_when: str) -> str:
    """A design doc with the prescribed header: kind in the
    Status line, the Read when trigger, a prompt body."""
    return (
        f"# {title}\n"
        "\n"
        f"Status: {kind}\n"
        f"Read when: {read_when}\n"
        "\n"
        f"<{title} in plain words: what it settles and why it "
        "exists — the owner replaces this prompt with the real "
        "content. An unmade owner decision stays an open "
        "question in this doc, never an agent-filled "
        "assumption.>\n"
    )


def _protocol_doc(title: str, lifecycle: str, read_when: str) -> str:
    """A protocol doc in the prescribed shape (docs/doc.md):
    title, Status line carrying the lifecycle, Read when,
    plain-words body, and the Decided record the doc rests on.
    The Status line's owner/date prompts are the starter's own —
    the tree's start-here task already tells the owner to
    replace them as each doc is adopted."""
    return (
        f"# {title}\n"
        "\n"
        f"Status: {lifecycle} — decided by <the project owner>, <YYYY-MM-DD>\n"
        f"Read when: {read_when}\n"
        "\n"
        f"<{title} in plain words: what it governs and how — "
        "the owner replaces this prompt with the real "
        "content.>\n"
        "\n"
        "## Decided\n"
        "\n"
        "- <YYYY-MM-DD> — <the decision this doc rests on, and who "
        "made it. Delete this section if the doc rests on no dated "
        "owner decision.>\n"
    )


# ---------------------------------------------------------------------------
# the finishing check — prove load-graph over the scaffold's own work
# ---------------------------------------------------------------------------


def _run_cli(argv: list[str]) -> tuple[int, list[str]]:
    """Dispatch one command through the CLI itself — the path a
    user takes — with its output captured. Mirrors the starter's
    helper of the same name: the buffer is the stream, the log
    root is a throwaway temp dir."""
    from gameright.core import cli

    buffer = io.StringIO()
    with tempfile.TemporaryDirectory(prefix="gameright-scaffold-") as logs:
        try:
            code = cli.main(argv, stream=buffer, log_root=Path(logs))
        except SystemExit:
            code = 2
    lines = [line for line in buffer.getvalue().splitlines() if line.strip()]
    return code, lines


def _prove_available() -> bool:
    try:
        from gameright.core.registry import load_registry

        return any(c.id == "prove load-graph" for c in load_registry().commands())
    except Exception:
        return False


# ---------------------------------------------------------------------------
# the build
# ---------------------------------------------------------------------------


def build_new(root: Path, opts: dict) -> Found:
    """Scaffold one doc under ``root``; refusals become FAIL results."""
    if not root.is_dir():
        return _missing_root(root, "a design/protocol tree")
    try:
        return _scaffold(root, opts)
    except _Refused as exc:
        return _fail([str(exc)], changed=0)


def _scaffold(root: Path, opts: dict) -> Found:
    name = str(opts.get("name") or "")
    folder = str(opts.get("folder") or DESIGN)
    dry = bool(opts.get("dry_run"))
    if folder not in (DESIGN, PROTOCOL):
        raise _Refused(f"--folder {folder!r} must be design or protocol.")
    if not KEBAB_RE.match(name):
        raise _Refused(
            f"{name or '(no name)'} must be a lowercase kebab name "
            "(letters, digits, dashes); it names the file "
            f"{folder}/<name>.md and its routes entry."
        )
    if name == "readme":
        raise _Refused(
            f"{folder}/README.md is the folder's index itself; "
            "pick another name."
        )
    for label, value in (
        ("--read-when", str(opts.get("read_when") or "")),
        ("--covers", str(opts.get("covers") or "")),
        ("--title", str(opts.get("title") or "")),
    ):
        if any(mark in value for mark in _UNSAFE):
            raise _Refused(
                f"{label} {value!r} cannot carry a '|', a double "
                "quote or a newline: it lands in an index table "
                "cell or a quoted routes scalar, where those "
                "break the shape."
            )
    rel = f"{folder}/{name}.md"
    title = str(opts.get("title") or "") or _title(name)
    index_rel = INDEX_REL[folder]

    # ---- the folder must be adopted, and its files readable --------
    index_path = root / index_rel
    if not index_path.is_file():
        raise _Refused(
            f"no {index_rel} under {root}: the {folder}/ folder is "
            "not adopted here, and a scaffold does not half-create "
            "a folder system. `gameright setup starter` lays the "
            "design/protocol system down; scaffold into it after."
        )
    routes_path = root / ROUTES_REL
    if not routes_path.is_file():
        raise _Refused(
            f"no {ROUTES_REL} under {root}: there is no routing "
            "file for the new doc's entry to join. `gameright "
            "setup starter` lays the design/protocol system down; "
            "scaffold into it after."
        )
    try:
        index_file = docio.read_text(index_path)
    except (OSError, UnicodeDecodeError):
        raise _Refused(f"{index_rel} is not readable UTF-8 text; refusing to edit it.") from None
    routes_data, problem = read_routes(routes_path)
    if problem:
        raise _Refused(problem)
    assert routes_data is not None
    try:
        routes_file = docio.read_text(routes_path)
    except (OSError, UnicodeDecodeError):
        raise _Refused(f"{ROUTES_REL} is not readable UTF-8 text; refusing to edit it.") from None

    # ---- the name must be free on every leg -------------------------
    taken: list[str] = []
    if (root / rel).is_file():
        taken.append(f"the file {rel} already exists")
    if rel in routes_file.text:
        taken.append(f"{ROUTES_REL} already names {rel}")
    entry_key = name if folder == DESIGN else name.replace("-", "_")
    section = routes_data.get("doors" if folder == DESIGN else "gates")
    if isinstance(section, dict) and entry_key in section:
        taken.append(f"{ROUTES_REL} already has a {'door' if folder == DESIGN else 'gate'} named {entry_key}")
    if _index_names(index_file.text, rel):
        taken.append(f"{index_rel} already carries a row for {rel}")
    if taken:
        raise _Refused(
            f"cannot scaffold {rel}: {'; '.join(taken)}. "
            "Pick a new name, or update the existing doc in place."
        )

    # ---- the vocabularies are the tree's own ------------------------
    kinds, lifecycles = declared_vocabularies(index_file.text)
    kind = str(opts.get("kind") or "")
    lifecycle = str(opts.get("lifecycle") or "")
    if folder == DESIGN:
        if not kinds:
            raise _Refused(
                f"{index_rel} declares no kind vocabulary in its "
                "status key, so there is no declared word for the "
                "new doc's Status header; declare the kinds there "
                "first (the starter's key is the shape)."
            )
        if kind and kind not in kinds:
            raise _Refused(
                f"--kind {kind!r} is not one of the kinds "
                f"{index_rel} declares ({', '.join(kinds)}); pick "
                "a declared one, or amend the status key first if "
                "a new kind is deliberate."
            )
        if not kind:
            if "current plan" in kinds:
                kind = "current plan"
            else:
                raise _Refused(
                    "no --kind given and this tree declares no "
                    f"'current plan' kind to default to (it "
                    f"declares: {', '.join(kinds)}); name one "
                    "with --kind."
                )
    else:
        if not lifecycles:
            raise _Refused(
                f"{index_rel} declares no lifecycle vocabulary in "
                "its status key, so there is no declared word for "
                "the new doc's Status line; declare the lifecycle "
                "set there first (the starter's key is the shape)."
            )
        if lifecycle and lifecycle not in lifecycles:
            raise _Refused(
                f"--lifecycle {lifecycle!r} is not one of the "
                f"lifecycles {index_rel} declares "
                f"({', '.join(lifecycles)}); pick a declared one, "
                "or amend the status key first if a new word is "
                "deliberate."
            )
        if not lifecycle:
            if "open" in lifecycles:
                lifecycle = "open"
            else:
                raise _Refused(
                    "no --lifecycle given and this tree declares "
                    f"no 'open' lifecycle to default to (it "
                    f"declares: {', '.join(lifecycles)}); name "
                    "one with --lifecycle."
                )

    # ---- compose the three legs in memory ---------------------------
    read_when = str(opts.get("read_when") or "")
    read_when_text = read_when or (
        f"<the triggers for {title} — the owner replaces these "
        "with the real ones>"
    )
    if folder == DESIGN:
        doc_text = _design_doc(title, kind, read_when_text)
        entry = [
            f"  {name}:",
            f"    file: {rel}",
            f'    read_when: "{read_when_text}"',
            "    jobs: {}",
        ]
        routes_text = _routes_with_entry(routes_file.text, "doors", entry, rel)
    else:
        doc_text = _protocol_doc(title, lifecycle, read_when_text)
        when = _slug_when(read_when) if read_when else entry_key
        entry = [
            f"  {entry_key}:",
            f"    file: {rel}",
            f"    when: {when}",
        ]
        routes_text = _routes_with_entry(routes_file.text, "gates", entry, rel)

    covers = str(opts.get("covers") or "")
    index_lines, insert_at, table = _pick_table(index_file.text, folder, rel)
    if folder == DESIGN and lifecycle:
        # A supplied lifecycle is judged against the declared set
        # whichever table takes the row; the Topics row simply
        # has no cell to record it in.
        if not lifecycles:
            raise _Refused(
                f"--lifecycle {lifecycle!r} cannot be judged: "
                f"{index_rel} declares no lifecycle vocabulary "
                "in its status key; declare the set there first, "
                "or drop --lifecycle."
            )
        if lifecycle not in lifecycles:
            raise _Refused(
                f"--lifecycle {lifecycle!r} is not one of the "
                f"lifecycles {index_rel} declares "
                f"({', '.join(lifecycles)}); pick a declared one."
            )
    if folder == DESIGN and table == "topics":
        row = f"| {read_when_text} | {rel} |"
    elif folder == DESIGN:
        if not lifecycle:
            if "open" in lifecycles:
                lifecycle = "open"
            else:
                raise _Refused(
                    "the index row needs a lifecycle and none was "
                    "given; this tree declares no 'open' lifecycle "
                    f"to default to (it declares: "
                    f"{', '.join(lifecycles) or 'none'}); name one "
                    "with --lifecycle."
                )
        row = f"| {rel} | {covers or read_when_text} | {lifecycle} |"
    else:
        if not covers:
            covers = (
                f"<{title}: the {kind} — what it covers, in plain "
                "words; the owner replaces this>"
                if kind
                else f"<what {title} covers — the owner replaces this>"
            )
        row = f"| {rel} | {covers} | {lifecycle} |"
    index_text = "\n".join(
        index_lines[: insert_at + 1] + [row] + index_lines[insert_at + 1:]
    )

    legs = [
        (rel, root / rel, doc_text, None),
        (ROUTES_REL, routes_path, routes_text, routes_file),
        (index_rel, index_path, index_text, index_file),
    ]
    lines = [
        f"{'would scaffold' if dry else 'scaffolded'} {rel}: "
        f"the doc file, the {'door' if folder == DESIGN else 'gate'} "
        f"in {ROUTES_REL}, and the row in {index_rel}"
    ]
    if dry:
        return _pass(lines, doc=rel, changed=0, dry_run=True)

    # ---- write the legs; a failure reports exactly what landed -----
    landed: list[str] = []
    try:
        for leg_rel, path, text, before in legs:
            if before is None:
                docio.write_text(path, text)
            else:
                docio.write_text(path, text, eol=before.eol, bom=before.bom)
            landed.append(leg_rel)
    except docio.WriteError as exc:
        return _fail(
            [
                f"scaffold of {rel} stopped mid-transaction: {exc}",
                "landed: " + (", ".join(landed) if landed else "nothing")
                + ". The legs are independent files; complete or "
                "remove them by hand, then re-run — a re-run "
                "refuses while any leg already names the doc.",
            ],
            doc=rel, changed=len(landed), error="write-failed",
        )

    # ---- finish by checking the routing over the new doc -----------
    fields: dict[str, object] = {"doc": rel, "changed": 1, "dry_run": False}
    if not _prove_available():
        lines.append(
            "check prove load-graph: not run — the prove toolset "
            "is not installed here; run `gameright prove "
            "load-graph` where it is."
        )
        return _pass(lines, **fields)
    code, glines = _run_cli(["prove", "load-graph", "--root", str(root)])
    result = next((ln for ln in reversed(glines) if ln.startswith("RESULT")), "(no RESULT line)")
    lines.append(f"check prove load-graph: {result}")
    if code != 0:
        naming = [ln for ln in glines if rel in ln]
        if naming:
            lines += [f"- {ln}" for ln in naming]
            lines.append(
                "the routing check fails on the new doc itself; "
                "the scaffold's legs are written — the check line "
                "above names what to fix."
            )
            return _fail(lines, **fields, error="checks-failed")
        lines.append(
            "the routing check fails on problems the tree already "
            "had — none of them names the new doc; they are the "
            "tree's to fix, not the scaffold's."
        )
    return _pass(lines, **fields)


# ---------------------------------------------------------------------------
# handler — thin registry adapter
# ---------------------------------------------------------------------------


def new(ctx) -> tuple[str, dict]:
    args = ctx.args
    opts = {
        name: getattr(args, name, None)
        for name in (
            "name", "folder", "kind", "lifecycle", "read_when",
            "covers", "title", "dry_run",
        )
    }
    found = build_new(_root(ctx), opts)
    ctx.out.extend(found.lines)
    return found.status, {**found.fields}

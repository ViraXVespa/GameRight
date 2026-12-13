"""The ``row:`` label cache, drift-checked against
its source (incorporation, issue #522).

The door/row triage adoption (2026-12-13) made the
derivation record an issue's source of truth for where
its work lives: a record whose first line is ``Row
(predicted): <system-slug>`` (with a ``Satellites:``
line where the work is cross-row), or an exception
line — ``Row: none — door:<name>``, ``Row: none —
programme``, ``Row: none — <the miss reason>``. The
``row:`` label the filing/migration pass also applies
is a filter CACHE of that record: desks filter by the
labels, the derivation reads the records, and the org
doc's law is that the two must agree, the label "fixed
on sight" when they do not. Until this check, nobody —
and no gate — compared them: in HQ's migration pass a
wrong slug (``core-store``) stood on 8 DepthDriver
issues until corrected by hand.

This check is the comparison. Over every OPEN issue
on each watched board it derives the row from the
issue's derivation record and compares it against the
issue's ``row:`` labels, naming every mismatch:

- **disagreement** — the record names a row and the
  one standing label names another; or the record
  says ``Row: none`` and a label stands.
- **record-without-label** — the record names a row
  and no ``row:`` label stands: the cache is missing,
  and a desk filtering by the label never sees the
  issue in its row.
- **label-without-record** — a ``row:`` label stands
  and no derivation record stands on the issue: a
  cache entry with no source.
- **multi-label** — more than one ``row:`` label
  stands. The derivation family's evidence read takes
  a single label and has no rule for two, so the
  ambiguity is named as its own class rather than
  resolved by inventing a precedence.
- **undeclared** — the record's slug, or a label's
  slug, is not declared by the board's own
  ``design/code-map.md``: the ``core-store`` species —
  cache and source in perfect agreement on a row the
  map does not carry. Judged only when the board's
  vocabulary was read in the same run; a board whose
  code-map cannot be read keeps its agreement verdicts
  and names its vocabulary unread instead.

The record is read under the derivation family's own
precedence, the one ``roadmap_rows.find_prediction``
(the derivation grammar's home, in gameright-doc)
applies: the BODY's record wins — the birth form —
and otherwise the first record-carrying comment, in
the order the board returns them. §3 claim comments
carry ``Row: <slug> — batch: …`` lines, but those are
the claims ledger's grammar (statusclaims reads them),
not derivation records, and they never enter this
derivation — a claim's row is a claim about a batch,
not the issue's recorded row. The record's satellites
live only in the record; the cache holds the primary
slug alone, so the comparison is primary against
label, exactly as the family's own miss report judges
it. Open issues carry no closing PR, so the family's
measured half never speaks here: prediction and label
are the two witnesses.

Issues with neither a record nor a label stand
outside the triage adoption and are counted, not
named — the system governs issues inside it. A board
that cannot be read is ``unverified``, never clean.
The check reads only: it never writes a label.
Fixing on sight stays the desks' act; the gate makes
the sighting mechanical and complete.

This check is standalone, where steps 1, 2, 3 and 5
wired their sections into the status packet: its
consumers are the desks at intake and claim time and
the hygiene sweep, its verdict is a per-issue named
list rather than a report figure, and the packet's
claims read already covers the same boards for
live-work purposes — a second full read of every open
issue's comments on three boards in every packet run
would buy a count nobody acts on at report time.
Like receipts-check (step 6) and gates-check, the
registration is the command.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status rows-check`` is a **read** — it writes
nothing and moves no watermark.
"""
from __future__ import annotations

import base64
import re
from datetime import datetime, timezone
from pathlib import Path

from . import statuspacket
from .found import Found, _root
from .statuspacket import _entries, _gh_json, _gh_on_path, _iso

CODEMAP_REL = "design/code-map.md"

_PREDICTED_RE = re.compile(r"^Row \(predicted\):\s*(\S+)\s*$")
_SATELLITES_RE = re.compile(r"^Satellites:\s*(.+?)\s*$")
_NONE_RE = re.compile(r"^Row: none\s+—\s*(.+?)\s*$")
_NONE_HYPHEN_RE = re.compile(r"^Row: none\s+-\s*(.+?)\s*$")

PROVENANCE = (
    "boards read through `gh` at {at}: open issues with "
    "their bodies, comments and labels from `gh issue "
    "list --state open --json number,body,comments,"
    "labels`; each board's row vocabulary from its "
    "design/code-map.md read through the GitHub "
    "contents API in the same run; records parsed in "
    "the derivation grammar roadmap_rows reads — the "
    "body's record first, then the first "
    "record-carrying comment"
)


# ---------------------------------------------------------------------------
# the record grammar — the same opening lines
# roadmap_rows parses, read here because gameright-core
# carries no gameright-doc dependency (statusclaims
# reads the §3 grammar in core the same way).
# ---------------------------------------------------------------------------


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


# ---------------------------------------------------------------------------
# one issue's drift findings — pure over the record,
# the labels and the vocabulary it is handed.
# ---------------------------------------------------------------------------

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


# ---------------------------------------------------------------------------
# the board reads — the family's gh seam, no new
# network surface.
# ---------------------------------------------------------------------------


def _read_board(repo: str) -> tuple[list[dict] | None, str]:
    """(issue records, problem) for one repo's open
    issues: number, body, comments and label names in
    one read. A failed read is a problem and no list —
    the check names the unknown rather than reading
    silence as a clean board."""
    if not _gh_on_path():
        return None, (
            "the GitHub CLI (`gh`) is not on PATH; the check "
            "reads boards through it. Install gh from "
            "https://cli.github.com and run `gh auth login` once"
        )
    records = _gh_json(
        "issue", "list", "--repo", repo, "--state", "open",
        "--limit", "1000", "--json",
        "number,body,comments,labels",
    )
    if not isinstance(records, list):
        return None, (
            f"could not read open issues from {repo} "
            "through `gh` (no network, or `gh` is not signed in)"
        )
    return _entries(records), ""


def _read_vocabulary(repo: str) -> tuple[set[str] | None, str]:
    """(row slugs, state) for one board's
    design/code-map.md, read through the GitHub
    contents API (the gauges check's transport for a
    committed file). State is ``read`` when a
    vocabulary was derived, ``absent`` when the board
    positively carries no code-map (its design listing
    answered without one), and ``failed`` when the
    read did not answer — absence is claimed only from
    an answer, never from a silence."""
    if not _gh_on_path():
        return None, "failed"
    blob = _gh_json("api", f"repos/{repo}/contents/{CODEMAP_REL}")
    content = blob.get("content") if isinstance(blob, dict) else None
    if isinstance(content, str) and content:
        try:
            text = base64.b64decode(content).decode("utf-8-sig")
        except (ValueError, UnicodeDecodeError):
            return None, "failed"
        vocabulary = parse_vocabulary(text)
        if vocabulary is None:
            return None, "failed"
        return vocabulary, "read"
    listing = _gh_json("api", f"repos/{repo}/contents/design")
    if isinstance(listing, list):
        names = {
            entry.get("name")
            for entry in listing
            if isinstance(entry, dict)
        }
        if "code-map.md" not in names:
            return None, "absent"
    return None, "failed"


def _board_entry(repo: str) -> dict:
    """One board's drift record: its issues judged
    against its own vocabulary, or the board marked
    unverified with the problem named."""
    records, problem = _read_board(repo)
    if records is None:
        return {
            "repo": repo,
            "verdict": "unverified",
            "issues": [],
            "vocabulary": "unread",
            "problem": problem,
        }
    vocabulary, vocab_state = _read_vocabulary(repo)
    issues: list[dict] = []
    for rec in records:
        label_names = [
            label.get("name")
            for label in rec.get("labels") or []
            if isinstance(label, dict)
        ]
        issues.append(
            issue_entry(
                rec["number"],
                rec.get("body"),
                rec.get("comments") or [],
                label_names,
                vocabulary,
            )
        )
    issues.sort(key=lambda entry: entry["issue"])
    return {
        "repo": repo,
        "verdict": "read",
        "issues": issues,
        "vocabulary": vocab_state,
        "problem": "",
    }


# ---------------------------------------------------------------------------
# the section — pure over the boards it is handed.
# ---------------------------------------------------------------------------

_KINDS = (
    "disagreement",
    "record-without-label",
    "label-without-record",
    "multi-label",
    "undeclared",
)


def compute_section(boards: list[dict], moment: datetime) -> dict:
    """The check's section over one board record per
    repo. The state is ``unverified`` when any board
    could not be read (the sweep did not cover the
    boards, so no clean verdict stands), ``drifted``
    when any finding stands on a read board, and
    ``clean`` otherwise."""
    repos: list[dict] = []
    counts = {
        "issues": 0, "in_scope": 0, "agreements": 0,
        **{kind: 0 for kind in _KINDS},
    }
    any_unread = False
    for board in boards:
        repo = board["repo"]
        if board.get("verdict") != "read":
            any_unread = True
            entry = {
                "repo": repo,
                "verdict": "unverified",
                "issues": [],
                "vocabulary": board.get("vocabulary", "unread"),
            }
            if board.get("problem"):
                entry["problem"] = board["problem"]
            repos.append(entry)
            continue
        for item in board["issues"]:
            counts["issues"] += 1
            if item["in_scope"]:
                counts["in_scope"] += 1
            if item["in_scope"] and not item["findings"]:
                counts["agreements"] += 1
            for finding in item["findings"]:
                counts[finding["kind"]] += 1
        repos.append(board)
    findings_total = sum(counts[kind] for kind in _KINDS)
    if any_unread:
        state = "unverified"
    elif findings_total:
        state = "drifted"
    else:
        state = "clean"
    return {
        "state": state,
        "repos": repos,
        "counts": counts,
        "provenance": PROVENANCE.format(at=_iso(moment)),
    }


# ---------------------------------------------------------------------------
# the section's plain-words lines.
# ---------------------------------------------------------------------------


def _display(repo: str) -> str:
    return repo.rsplit("/", 1)[-1]


def section_lines(section: dict) -> list[str]:
    """The drift report in plain words: every finding
    named with its issue, its board and its remedy;
    every read board's agreement and scope counts
    stated; an unread board named as unverified."""
    lines: list[str] = []
    for repo_entry in section["repos"]:
        repo = repo_entry["repo"]
        name = _display(repo)
        if repo_entry["verdict"] == "unverified":
            lines.append(
                f"Rows check: {repo} could not be read "
                f"({repo_entry.get('problem', '')}), so its "
                "row cache is unverified — silence is not "
                "a clean board."
            )
            continue
        issues = repo_entry["issues"]
        in_scope = [i for i in issues if i["in_scope"]]
        agreements = sum(
            1 for i in in_scope if not i["findings"]
        )
        for item in issues:
            for finding in item["findings"]:
                lines.append(
                    f"Rows check: {name} #{item['issue']} "
                    f"{finding['detail']}."
                )
        vocab = repo_entry["vocabulary"]
        if vocab == "read":
            vocab_words = "its code-map vocabulary was read"
        elif vocab == "absent":
            vocab_words = (
                "it carries no design/code-map.md, so no "
                "undeclared judgement stands for it"
            )
        else:
            vocab_words = (
                "its code-map vocabulary could not be "
                "read, so no undeclared judgement stands "
                "for it"
            )
        lines.append(
            f"Rows check: {name} — {len(issues)} open "
            f"issue(s), {len(in_scope)} inside the triage "
            f"system, {agreements} in agreement; {vocab_words}."
        )
    counts = section["counts"]
    total = sum(counts[kind] for kind in _KINDS)
    if section["state"] == "clean":
        lines.append(
            f"Rows check: every watched board's row "
            f"cache agrees with its records "
            f"({counts['in_scope']} issue(s) inside the "
            "triage system, all in agreement)."
        )
    elif section["state"] == "drifted":
        lines.append(
            f"Rows check: {total} drift finding(s) stand "
            "above — the cache and its source disagree, "
            "and a desk filtering by a label reads the "
            "cache, not the record."
        )
    else:
        lines.append(
            f"Rows check: {total} drift finding(s) stand "
            "on the boards that were read, and at least "
            "one board went unread — the sweep is "
            "incomplete, so no clean verdict stands."
        )
    return lines


# ---------------------------------------------------------------------------
# the standalone run — no packet, no watermark: the
# boards are read fresh, and the exit carries the
# verdict for the intake-time or sweep-time reader.
# ---------------------------------------------------------------------------


def run_rows_check(
    root: Path,
    *,
    requester: str = statuspacket.DEFAULT_REQUESTER,
    repos_override: list[str] | None = None,
    now: datetime | None = None,
) -> tuple[Found, dict | None]:
    """(Found, section) for one standalone check. The
    inputs are validated exactly as the report
    validates them — a config problem, an empty repo
    pool — and each refuses in plain words before any
    board is read. Nothing is written and no watermark
    moves: the watermark file is not even opened. The
    run fails on any state but clean."""
    moment = now if now is not None else datetime.now(timezone.utc)
    config, problems = statuspacket.load_config(root)
    if problems:
        return Found(
            lines=problems + ["The check did not run."],
            status="FAIL",
            fields={"requester": requester, "error": "bad-config"},
        ), None
    watch = statuspacket.resolve_watch(
        config, requester, repos_override, "", ""
    )
    if not watch.repos:
        return Found(
            lines=[
                f"no repos are configured for requester "
                f"{watch.requester!r}: pass --repo owner/name, "
                f"or name a pool in {statuspacket.CONFIG_REL}. "
                "A check over an empty pool would say nothing, "
                "so the check did not run."
            ],
            status="FAIL",
            fields={"requester": watch.requester, "error": "no-repos"},
        ), None
    boards = [_board_entry(repo) for repo in watch.repos]
    section = compute_section(boards, moment)
    counts = section["counts"]
    total = sum(counts[kind] for kind in _KINDS)
    lines = [
        f"rows check for requester {watch.requester!r} "
        f"({len(watch.repos)} repo(s), {counts['issues']} "
        f"open issue(s) read, {counts['in_scope']} inside "
        f"the triage system, {total} drift finding(s))",
    ]
    lines.extend(section_lines(section))
    lines.append(f"provenance: {section['provenance']}.")
    status = "PASS" if section["state"] == "clean" else "FAIL"
    fields = {
        "requester": watch.requester,
        "repos": len(watch.repos),
        "issues": counts["issues"],
        "in_scope": counts["in_scope"],
        "agreements": counts["agreements"],
        "disagreements": counts["disagreement"],
        "record_without_label": counts["record-without-label"],
        "label_without_record": counts["label-without-record"],
        "multi_label": counts["multi-label"],
        "undeclared": counts["undeclared"],
        "state": section["state"],
    }
    return Found(lines=lines, status=status, fields=fields), section


def rows_check(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status rows-check``."""
    found, _section = run_rows_check(
        _root(ctx),
        requester=str(
            getattr(ctx.args, "requester", "")
            or statuspacket.DEFAULT_REQUESTER
        ),
        repos_override=getattr(ctx.args, "repo", None) or None,
    )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)

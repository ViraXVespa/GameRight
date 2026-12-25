"""``gameright status issue-sort``, ``gameright
status issue-event`` and ``gameright status
issue-route``: the board-organization actors (issue
#841).

GameRight verifies board organization — rows-check
compares every open issue's ``row:`` label cache
against its derivation record, and the claims checks
read whether issues stand where the claims say they
should — and ``status dispatch`` renders briefs. It
could not APPLY organization: the fixing rows-check
names ("fixing on sight stays the desks' act") had no
actor, and no sorter/router performed the verified
organization — assigning, labelling, routing issues
to their stated homes. DepthDriver's local
``tools/issue_sort.py`` and ``tools/route.py`` are
the placeholders this module replaces, in coupled
form: three commands an adopter wires into its own
board automation (``setup ci`` generates the
workflow for a tree carrying the sorter's settings
file, ``.github/issue-sort.yml``), judging every act
through the shipped checks' own reads, so an actor
can never disagree with the gate about what an issue
needs — an act is taken only where a check would
pass it, and every act is named on the issue it
touches.

**The sorter** (``issue-sort``, the periodic pass;
``issue-event``, the same per-issue pass aimed by
one runner event) walks a repo's open issues and
performs the mechanical half of the birth rule:

- **row-cache reconciliation** — rows-check's
  mechanical remedies, applied on sight, judged
  through ``statusrows.issue_entry`` itself: a
  record standing without its label gets
  ``row:<slug>`` applied; a label disagreeing with
  the record is relabelled to the record (dropped
  where the record says ``Row: none``); a
  multi-label issue is trimmed to the record's
  row. Only where the record's slug is declared in
  the board's own ``design/code-map.md`` vocabulary
  — an undeclared row is named on the issue, never
  labelled, since the check would still fail it.
  A board whose code-map cannot be read earns no
  row acts at all: the pass names the board
  unverified, as the check does, and never acts on
  a board it cannot judge.
- **the desk default** — where the settings declare
  a ``default_desk`` and no ``desk:`` label stands,
  it is applied and named as a default in the sort
  comment, so a default is never mistaken for a
  filer's answer. Fill-only: the sorter never moves
  a standing desk label — routing moves those.
- **namings** — what only a person can cure is
  named on the issue in the sort comment, in the
  check's own words: a label with no record under
  it, an undeclared row, a multi-label issue with
  no record to trim to. The comment also carries
  the **suggested row** where one derives — from
  the settings' template defaults keyed by a
  standing label, else from the code-map ownership
  of the files the body names — with its door from
  the tree's ``design/routes.yaml`` join. A
  suggestion, never the record (the Author's
  ruling the placeholder carries): it stands until
  a person confirms it.

**The router** (``issue-route``) selects a batch on
the derived axes — row (the derivation record
first, the ``row:`` cache label second; a cache
disagreeing with the derivation is named a stale
cache, the derivation winning), door (the tree's
routes.yaml join), state (the consolidated
vocabulary derived from the labels — ``blocked``,
``needs-design-decision``, ``awaiting-verdict``,
``waiting-external``, ``claimed``, the posture
states ``audit`` and ``blind``, and buildable,
which is a derivation, never a label), desk and
needs — prints the membership first, and only under
``--execute`` performs the route, in the claims
grammar's form: a comment whose first line is
``/route``, naming the destination desk and the
selection it rode, and the ``desk:`` label moved to
the destination in the same act. Exceptions and
underived records under a row selection are named,
never silently routed.

**State.** The sorter's state lives on the board:
the labels it reconciles, and small hidden markers
inside its own comments (``gr-issue-sort:``). Only
the sorter's own (bot) comments count as its state
— a quoted marker in a person's comment is prose,
not state — so a repeat pass over an unchanged
issue posts nothing, and a ``--dry-run`` pass
changes nothing at all. The route comment carries
its own marker (``gr-issue-route:``) as its
provenance.

**Settings.** ``.github/issue-sort.yml`` is the
opt-in, as ``.github/claims-sweep.yml`` is the
claims sweep's: a flat ``key: value`` file plus one
nested block. Honoured keys: ``desks`` (the board's
desk vocabulary, comma-separated — the router's
destinations validate against it where declared),
``default_desk`` (the sorter's standing default;
optional, and with **no built-in default** in the
coupled form — the placeholder's ``pool`` is
DepthDriver's own desk, not a harness default), and
``template_rows:`` (a standing label → the row slug
the sorter suggests for it). A malformed file is a
plain-words refusal — the actors judge nothing
under settings they cannot read. The commands read
and act through the GitHub API with the run's token
(``GITHUB_TOKEN``, else ``GH_TOKEN``); the repo is
``--repo`` or ``GITHUB_REPOSITORY``.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status issue-sort``, ``status issue-event`` and
``status issue-route`` are **writes** — they post
comments and reconcile labels on the repo they
sort.
"""
from __future__ import annotations

import base64
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from . import statusrows
from .found import github_stand_down, read_only_stand_down

CONFIG_REL = ".github/issue-sort.yml"
CODEMAP_REL = "design/code-map.md"
ROUTES_REL = "design/routes.yaml"
SORT_MARK = "gr-issue-sort"
ROUTE_MARK = "gr-issue-route"
_SORT_MARKER = re.compile(
    r"<!--\s*" + SORT_MARK + r":(\w+)((?:\s+\w+=\S+)*)\s*-->"
)
_ROUTE_MARKER = re.compile(
    r"<!--\s*" + ROUTE_MARK + r":(\w+)((?:\s+\w+=\S+)*)\s*-->"
)

STATES = (
    "blocked",
    "needs-design-decision",
    "awaiting-verdict",
    "waiting-external",
    "claimed",
    "audit",
    "blind",
    "buildable",
)

_PATH_TOKEN = re.compile(r"[A-Za-z0-9_.~-]+(?:/[A-Za-z0-9_.~-]+)+")


# ---------- settings (.github/issue-sort.yml) ----------


def parse_config(text: str) -> dict:
    """Flat keys plus the one nested block,
    `template_rows:`. Comments start with #.

    Honoured flat keys are `default_desk` and
    `desks` (a comma-separated vocabulary); a
    template row's value is a row slug (spaces are
    not slugs — the coupled form states rows
    by the slugs the board's code-map declares).
    A declared default outside the declared desk
    vocabulary, or a template value that is not a
    slug, is a malformed file and raises.
    """
    cfg: dict = {"default_desk": "", "desks": [], "template_rows": {}}
    section = None
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].rstrip()
        if not line.strip():
            continue
        if line[0] not in " \t":
            key, _, val = line.partition(":")
            key, val = key.strip(), val.strip().strip("'\"")
            section = key if key == "template_rows" else None
            if key == "default_desk":
                cfg["default_desk"] = val
            elif key == "desks":
                cfg["desks"] = [
                    d.strip() for d in val.split(",") if d.strip()
                ]
        elif section == "template_rows":
            key, _, val = line.strip().partition(":")
            if key.strip() and val.strip():
                cfg["template_rows"][key.strip()] = val.strip().strip("'\"")
    if (
        cfg["default_desk"]
        and cfg["desks"]
        and cfg["default_desk"] not in cfg["desks"]
    ):
        raise ValueError(
            "issue-sort.yml: default_desk "
            f"{cfg['default_desk']!r} is not one of the declared "
            f"desks ({', '.join(cfg['desks'])})"
        )
    for label, slug in cfg["template_rows"].items():
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", slug):
            raise ValueError(
                f"issue-sort.yml: template_rows {label!r} names "
                f"{slug!r}, which is not a row slug"
            )
    return cfg


def load_config(root: Path) -> dict:
    path = root / CONFIG_REL
    return (
        parse_config(path.read_text(encoding="utf-8"))
        if path.is_file()
        else {"default_desk": "", "desks": [], "template_rows": {}}
    )


# ---------- markers (the actors' state, in their own comments) ----------


def marker(kind: str, **fields: str) -> str:
    body = "".join(f" {k}={v}" for k, v in fields.items())
    return f"<!-- {SORT_MARK}:{kind}{body} -->"


def read_marker(body: str) -> tuple[str, dict] | None:
    m = _SORT_MARKER.search(body or "")
    if not m:
        return None
    return m.group(1), dict(
        pair.split("=", 1) for pair in m.group(2).split()
    )


def is_bot(user: dict | None) -> bool:
    user = user or {}
    return user.get("type") == "Bot" or str(
        user.get("login", "")
    ).endswith("[bot]")


def _prior_sort(comments: list) -> dict | None:
    """The fields of the sorter's latest standing
    sort comment on an issue, or None. Only the
    sorter's own (bot) comments count — a quoted
    marker in a person's comment is prose."""
    prior = None
    for c in comments:
        if not isinstance(c, dict) or not is_bot(c.get("user")):
            continue
        found = read_marker(c.get("body") or "")
        if found and found[0] == "sorted":
            prior = found[1]
    return prior


# ---------- the board's tables (read through the client) ----------


def _systems_rows(text: str):
    """Yield (slug, live-cell) per row of the
    code-map's systems table — the same rows
    statusrows.parse_vocabulary reads, with the
    Live cell kept for the ownership read."""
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
        slug = statusrows.slugify(left)
        if slug:
            yield slug, right


def parse_owners(text: str) -> dict[str, list[str]]:
    """{path or dir-prefix: [row slugs]} from the
    systems table's Live cells: the backticked
    paths each row lists. A token naming a folder
    (it ends in `/`, or carries no file extension)
    stands as a directory prefix. This is the
    sorter's suggestion source only — a suggestion
    is judged loosely, where the check's own
    vocabulary read is judged exactly."""
    owners: dict[str, list[str]] = {}
    for slug, live in _systems_rows(text):
        for token in re.findall(r"`([^`]+)`", live):
            token = token.strip().removeprefix("./")
            if not token or " " in token:
                continue
            key = token.rstrip("/")
            if key and slug not in owners.setdefault(key, []):
                owners[key].append(slug)
    return owners


def parse_doors(text: str) -> tuple[dict[str, list[str]], set[str]]:
    """({door: [system names]}, {doorless system
    names}) from design/routes.yaml: the row-to-door
    join and the doorless list, in the placeholder's
    line grammar — a door is a two-space-indented
    name whose `systems:` stand in flow or block
    form under it."""
    doors: dict[str, list[str]] = {}
    current = None
    in_systems = False
    for line in text.splitlines():
        m = re.match(r"^  ([a-z0-9-]+):\s*$", line)
        if m:
            current, in_systems = m.group(1), False
            doors.setdefault(current, [])
            continue
        if current:
            m = re.match(r"^    systems:\s*\[(.*)\]\s*$", line)
            if m:
                doors[current] = [
                    s.strip()
                    for s in m.group(1).split(",")
                    if s.strip()
                ]
                in_systems = False
                continue
            if re.match(r"^    systems:", line):
                in_systems = True
                continue
        if in_systems:
            m = re.match(r"^      - (.+)$", line)
            if m:
                doors[current].append(m.group(1).strip())
            else:
                in_systems = False
    doorless: set[str] = set()
    in_block = False
    for line in text.splitlines():
        if re.match(r"^doorless_systems:\s*$", line):
            in_block = True
            continue
        if in_block:
            m = re.match(r"^  - (.+)$", line)
            if m:
                doorless.add(m.group(1).strip())
            elif line and not line.startswith((" ", "#")):
                break
    return doors, doorless


class Tables:
    """One board's derivation tables: its code-map
    vocabulary and path ownership, and its
    routes.yaml door join. `vocabulary` is None
    when the board's code-map could not be read as
    a vocabulary — the state rows-check names
    unverified, under which no row act is taken."""

    def __init__(
        self,
        vocabulary: set[str] | None,
        owners: dict[str, list[str]],
        doors: dict[str, list[str]],
        doorless: set[str],
    ):
        self.vocabulary = vocabulary
        self.owners = owners
        self.doors = doors
        self.doorless = doorless

    def owners_of(self, path: str) -> list[str]:
        out: list[str] = []
        for key, slugs in self.owners.items():
            if path == key or path.startswith(key + "/"):
                for slug in slugs:
                    if slug not in out:
                        out.append(slug)
        return out

    def doors_for(self, slug: str) -> list[str]:
        return sorted(
            door
            for door, systems in self.doors.items()
            if any(statusrows.slugify(s) == slug for s in systems)
        )

    def door_slugs(self, door: str) -> set[str]:
        return {
            statusrows.slugify(s) for s in self.doors.get(door, [])
        }

    def is_doorless(self, slug: str) -> bool:
        return any(
            statusrows.slugify(name) == slug for name in self.doorless
        )


def load_tables(gh) -> Tables:
    """The board's tables through the client: the
    code-map (contents read) for the vocabulary and
    ownership, routes.yaml for the door join. A
    routes file that does not stand leaves the join
    empty — doors are a suggestion's clause and a
    selection axis, never a row act's ground."""
    text, state = gh.contents(CODEMAP_REL)
    vocabulary = None
    owners: dict[str, list[str]] = {}
    if state == "read" and text:
        vocabulary = statusrows.parse_vocabulary(text)
        if vocabulary is not None:
            owners = parse_owners(text)
    routes_text, routes_state = gh.contents(ROUTES_REL)
    doors: dict[str, list[str]] = {}
    doorless: set[str] = set()
    if routes_state == "read" and routes_text:
        doors, doorless = parse_doors(routes_text)
    return Tables(vocabulary, owners, doors, doorless)


# ---------- derivations (the router's axes, the sorter's suggestion) ----------


def derive_state(labels: list[str]) -> str:
    """An issue's state, derived from its labels
    (the consolidated vocabulary, the Author's
    ruling 2026-12-16, carried from the
    placeholder's derivation): the state labels are
    the cross-repo spellings plus the claim's own
    `claimed` and the posture labels `audit` and
    `blind` (issues #1603, #1607 — commissioned-form
    work, an Audit investigation or a quarantined
    run, which is never build work awaiting a seat);
    an issue carrying none of them is
    buildable — a state this derivation answers by
    query, never a label anything writes. Where
    several state labels stand together, the first
    in STATES order is the operative state."""
    for state in STATES[:-1]:
        if state in labels:
            return state
    return "buildable"


def _comment_bodies(record: dict) -> list:
    comments = record.get("comments")
    if not isinstance(comments, list):
        return []
    return [c.get("body") for c in comments if isinstance(c, dict)]


def derive_row(
    record: dict, vocabulary: set[str] | None
) -> tuple[str, str | None, str | None]:
    """(kind, value, note): an issue's row
    derivation from its own record — the derivation
    record first (statusrows' precedence: the
    body's record, then the first record-carrying
    comment), then the `row:` cache label, used
    only when no record stands and only when it
    names a declared row. kind is "row" (value =
    slug), "door" (value = door name), "programme",
    "none" (value = the record's miss reason) or
    "underived". A cache disagreeing with the
    derivation is returned as the note — a stale
    cache, the derivation winning."""
    labels = [
        name[4:]
        for name in record.get("labels") or []
        if isinstance(name, str) and name.startswith("row:")
    ]
    rec = statusrows.find_record(record.get("body"), _comment_bodies(record))
    if rec is not None:
        if rec["kind"] == "row":
            slug = rec["slug"]
            note = None
            if len(labels) == 1 and labels[0] != slug:
                note = (
                    f"stale cache: label row:{labels[0]}, "
                    f"derivation row:{slug}"
                )
            return "row", slug, note
        reason = rec["reason"]
        dm = re.match(r"door:([a-z0-9-]+)", reason.lower())
        if dm:
            return "door", dm.group(1), None
        if "programme" in reason.lower():
            return "programme", None, None
        return "none", reason, None
    if len(labels) == 1:
        slug = labels[0]
        if vocabulary is None or slug in vocabulary:
            return "row", slug, None
        return (
            "underived",
            None,
            f"cache label row:{slug} names no code-map row",
        )
    if len(labels) > 1:
        return (
            "underived",
            None,
            f"carries {len(labels)} row: labels and no "
            "derivation record stands",
        )
    return (
        "underived",
        None,
        "no derivation record and no cache label",
    )


def named_paths(body: str | None) -> list[str]:
    """Slash-carrying code paths the body names, in
    first-seen order. A bare file name settles
    nothing (basenames repeat by design), so only
    tokens carrying a folder are candidates for
    the ownership read."""
    out: list[str] = []
    for tok in _PATH_TOKEN.findall(body or ""):
        tok = tok.strip("`'\"()[],;:").removeprefix("./")
        if "/" in tok and tok not in out:
            out.append(tok)
    return out


# ---------- the sorter ----------


class IssueSort:
    """The sort pass over one board. Talks to
    GitHub only through `gh`, so tests can fake it;
    judges every issue through statusrows'
    issue_entry — the rows check's own read."""

    def __init__(self, gh, cfg: dict, tables: Tables):
        self.gh, self.cfg, self.tables = gh, cfg, tables

    # -- the suggestion (only where no record stands)

    def _door_clause(self, slug: str) -> str:
        doors = self.tables.doors_for(slug)
        if doors:
            return (
                f"its door: {', '.join(doors)} (the row-to-door "
                "join in design/routes.yaml)"
            )
        if self.tables.is_doorless(slug):
            return (
                "it has no door — the row stands in routes.yaml's "
                "doorless list, so there is no door to suggest"
            )
        return "no door is recorded for it in design/routes.yaml"

    def _suggestion(self, record: dict, labels: list[str]):
        """(slug, text, sig) — the suggested row for
        an issue no derivation record stands on, or
        (None, text, sig) naming why none settles.
        Sources in the placeholder's order: the
        settings' template defaults keyed by a
        standing label, then the code-map ownership
        of the files the body names."""
        vocab = self.tables.vocabulary or set()
        for label, slug in self.cfg["template_rows"].items():
            if label in labels and slug in vocab:
                return (
                    slug,
                    f"**Suggested row: {slug}** (`row:{slug}`), "
                    f"from the `{label}` template's standing "
                    f"default in .github/issue-sort.yml; "
                    f"{self._door_clause(slug)}.",
                    slug,
                )
        owners: dict[str, list[str]] = {}
        for path in named_paths(record.get("body")):
            for slug in self.tables.owners_of(path):
                owners.setdefault(slug, []).append(path)
        if len(owners) == 1:
            slug, paths = next(iter(owners.items()))
            named = ", ".join(f"`{p}`" for p in paths)
            return (
                slug,
                f"**Suggested row: {slug}** (`row:{slug}`), "
                f"from the files the body names ({named}), owned "
                f"through the board's code-map; "
                f"{self._door_clause(slug)}.",
                slug,
            )
        if len(owners) > 1:
            named = "; ".join(sorted(owners))
            return (
                None,
                f"**Suggested row: one of {named}** — the files "
                "the body names live in more than one system, "
                "so a person confirms which row this work "
                "belongs to.",
                "multi",
            )
        return (
            None,
            "No row could be suggested: no template default "
            "applies, and the files the body names settle no "
            "system. The row awaits the judgment pass.",
            "none",
        )

    # -- the sort comment

    def _comment_text(
        self,
        sig: dict,
        applied: list[tuple[str, str]],
        named: list[str],
        suggestion_text: str | None,
    ) -> str:
        lines = [
            marker(
                "sorted",
                rec=sig["rec"],
                labels=sig["labels"],
                desk=sig["desk"],
                sugg=sig["sugg"],
            ),
            "**Sorted by the issue sorter** — the birth rule's "
            "mechanical half, applied by `gameright status "
            "issue-sort` (issue #841): the row cache follows "
            "the derivation record the rows check reads.",
        ]
        if applied:
            lines += ["", "Labels applied:"]
            lines += [
                f"- `{label}` — {src}." for label, src in applied
            ]
        if suggestion_text:
            lines += ["", suggestion_text]
        if named:
            lines += ["", "Named for a person:"]
            lines += [f"- {detail}." for detail in named]
        if suggestion_text:
            lines += [
                "",
                "A suggested row is a suggestion, not the "
                "record: it stands until a person confirms it. "
                "Confirming rows, spotting exceptions and naming "
                "gates are the judgment half of sorting, which "
                "runs when a person asks.",
            ]
        return "\n".join(lines)

    # -- one issue's pass

    def evaluate_issue(
        self, record: dict, dry_run: bool = False
    ) -> str:
        """The sorter's acts on one open issue.
        Returns the outcome words: the acts performed,
        joined with `+`, or `named` when a sort
        comment was posted without a label act, or
        `sorted` when the standing sort already
        covers the issue's state, or `clean` when
        nothing stands to do or say."""
        number = record["number"]
        labels = list(record.get("labels") or [])
        comments = record.get("comments")
        if not isinstance(comments, list):
            comments = []
        applied: list[tuple[str, str]] = []
        acts: list[str] = []
        cured: set[str] = set()
        named: list[str] = []
        suggestion_text = None
        sugg_sig = "-"
        rec_sig = "underived"
        row_labels_after: list[str] = sorted(
            name[4:] for name in labels if name.startswith("row:")
        )

        if self.tables.vocabulary is not None:
            entry = statusrows.issue_entry(
                number,
                record.get("body"),
                comments,
                labels,
                self.tables.vocabulary,
            )
            rec = entry["record"]
            if rec is not None:
                rec_sig = (
                    rec["slug"] if rec["kind"] == "row" else "none"
                )
            kinds = {f["kind"] for f in entry["findings"]}
            declared = (
                rec is not None
                and rec["kind"] == "row"
                and rec["slug"] in self.tables.vocabulary
            )
            if "record-without-label" in kinds and declared:
                slug = rec["slug"]
                if not dry_run:
                    self.gh.add_label(number, f"row:{slug}")
                applied.append(
                    (
                        f"row:{slug}",
                        f"its derivation record ({rec['source']}) "
                        f"names {slug} and no row: label stood — "
                        "the rows check's record-without-label "
                        "remedy",
                    )
                )
                acts.append("row-labelled")
                cured.add("record-without-label")
                row_labels_after = [slug]
            elif "disagreement" in kinds:
                if rec is not None and rec["kind"] == "row" and declared:
                    old = entry["labels"][0]
                    slug = rec["slug"]
                    if not dry_run:
                        self.gh.remove_label(number, f"row:{old}")
                        self.gh.add_label(number, f"row:{slug}")
                    applied.append(
                        (
                            f"row:{slug}",
                            f"relabelled from row:{old} — its "
                            f"derivation record ({rec['source']}) "
                            f"names {slug}, and the label is a "
                            "cache of the record",
                        )
                    )
                    acts.append("row-relabelled")
                    cured.add("disagreement")
                    row_labels_after = [slug]
                elif rec is not None and rec["kind"] == "none":
                    old = entry["labels"][0]
                    if not dry_run:
                        self.gh.remove_label(number, f"row:{old}")
                    applied.append(
                        (
                            f"row:{old} (removed)",
                            f"its derivation record says Row: "
                            f"none — {rec['reason']} — and the "
                            "label is a cache of the record",
                        )
                    )
                    acts.append("row-label-dropped")
                    cured.add("disagreement")
                    row_labels_after = []
            elif "multi-label" in kinds:
                if rec is not None and rec["kind"] == "row" and declared:
                    slug = rec["slug"]
                    for old in entry["labels"]:
                        if old == slug:
                            continue
                        if not dry_run:
                            self.gh.remove_label(number, f"row:{old}")
                        applied.append(
                            (
                                f"row:{old} (removed)",
                                "the cache holds one primary row, "
                                f"and its derivation record names "
                                f"{slug}",
                            )
                        )
                    if slug not in entry["labels"]:
                        if not dry_run:
                            self.gh.add_label(number, f"row:{slug}")
                        applied.append(
                            (
                                f"row:{slug}",
                                f"its derivation record "
                                f"({rec['source']}) names {slug}",
                            )
                        )
                    acts.append("row-labels-trimmed")
                    cured.add("multi-label")
                    row_labels_after = [slug]
                elif rec is not None and rec["kind"] == "none":
                    for old in entry["labels"]:
                        if not dry_run:
                            self.gh.remove_label(number, f"row:{old}")
                        applied.append(
                            (
                                f"row:{old} (removed)",
                                f"its derivation record says Row: "
                                f"none — {rec['reason']}",
                            )
                        )
                    acts.append("row-label-dropped")
                    cured.add("multi-label")
                    row_labels_after = []
            for finding in entry["findings"]:
                if finding["kind"] not in cured:
                    named.append(finding["detail"])
            if rec is None:
                _slug, suggestion_text, sugg_sig = self._suggestion(
                    record, labels
                )

        # The desk axis: the standing default fills an
        # empty axis, named as a default. The sorter
        # never moves a standing desk label.
        desk = next(
            (name[5:] for name in labels if name.startswith("desk:")),
            None,
        )
        if desk is None and self.cfg["default_desk"]:
            desk = self.cfg["default_desk"]
            if not dry_run:
                self.gh.add_label(number, f"desk:{desk}")
            applied.append(
                (
                    f"desk:{desk}",
                    "the standing default in "
                    ".github/issue-sort.yml — no desk: label "
                    "stood, and a default is named as a "
                    "default, never a filer's answer",
                )
            )
            acts.append("desk-defaulted")

        sig = {
            "rec": rec_sig,
            "labels": ",".join(row_labels_after) or "-",
            "desk": desk or "-",
            "sugg": sugg_sig,
        }
        prior = _prior_sort(comments)
        stands = bool(applied or named or suggestion_text)
        if stands and (applied or prior != sig):
            if not dry_run:
                self.gh.comment(
                    number,
                    self._comment_text(sig, applied, named, suggestion_text),
                )
            if not acts:
                acts.append("named")
        if acts:
            return "+".join(acts)
        if prior is not None and prior == sig:
            return "sorted"
        return "clean"

    # -- the passes

    def sweep(self, dry_run: bool = False) -> list[tuple[int, str]]:
        out = []
        for record in self.gh.open_issues():
            out.append(
                (record["number"], self.evaluate_issue(record, dry_run))
            )
        out.sort(key=lambda pair: pair[0])
        return out

    def handle_event(
        self, event_name: str, event: dict
    ) -> tuple[int | None, str]:
        """One event's handling: (issue number,
        outcome words). Only events that can change
        an issue's sort state reach an evaluation —
        an issue opened or edited, a comment created
        (a comment can carry the derivation record);
        the rest are ignored with their reason,
        without a board read."""
        issue = event.get("issue") or {}
        number = issue.get("number")
        if not number:
            return None, "ignored"
        if "pull_request" in issue:
            return number, "ignored (pull request)"
        action = event.get("action")
        if event_name == "issues" and action in ("opened", "edited"):
            pass
        elif event_name == "issue_comment" and action == "created":
            comment = event.get("comment") or {}
            if is_bot(comment.get("user")):
                return number, "ignored (bot)"
        else:
            return number, "ignored"
        record = self.gh.issue(number)
        if record is None:
            return number, "unread"
        if str(record.get("state", "")).lower() != "open":
            return number, "ignored (closed)"
        outcome = self.evaluate_issue(record)
        return number, (
            "no-act" if outcome in ("clean", "sorted") else outcome
        )


# ---------- the router ----------


def selection_text(sel: dict) -> str:
    parts = []
    if sel.get("row"):
        parts.append(f"row:{sel['row']}")
    if sel.get("door"):
        parts.append(f"door:{sel['door']}")
    if sel.get("state"):
        parts.append(f"state:{sel['state']}")
    if sel.get("desk"):
        parts.append(f"desk:{sel['desk']}")
    if sel.get("needs"):
        parts.append(f"needs:{sel['needs']}")
    return " + ".join(parts)


def route_comment(dest: str, via: str, sel: dict) -> str:
    """The routing statement, in the claims
    grammar's form: a `/route` block naming the
    destination and the selection it rode, with the
    router's marker as its provenance."""
    sel_text = selection_text(sel)
    return (
        "/route\n"
        f"Routed to desk:{dest} as part of the {via} batch — "
        f"selection: {sel_text}. The `desk:` label moves to "
        f"desk:{dest} in the same act (gameright status "
        f"issue-route).\n"
        f"<!-- {ROUTE_MARK}:route desk={dest} "
        f"via={via.replace(':', '-')} "
        f"selection={sel_text.replace(' ', '')} -->"
    )


class IssueRoute:
    """The batch router over one board. Talks to
    GitHub only through `gh`, so tests can fake it;
    derives every issue's axes from its record, as
    the sorter and the checks read them."""

    def __init__(self, gh, cfg: dict, tables: Tables):
        self.gh, self.cfg, self.tables = gh, cfg, tables

    def select(self, sel: dict) -> tuple[list[dict], list[str]]:
        """(members, named): the selection's
        membership, derived per issue. Every open
        issue is derived from its record; a member
        matches on every dimension the selection
        names. Non-members whose derivation the
        selection had to pass over — exceptions
        under a row selection, stale caches,
        underived records — are named, not dropped
        silently."""
        members: list[dict] = []
        named: list[str] = []
        for record in self.gh.open_issues():
            number = record["number"]
            labels = list(record.get("labels") or [])
            kind, value, note = derive_row(record, self.tables.vocabulary)
            if note:
                named.append(f"#{number}: {note}")
            state = derive_state(labels)
            desk = next(
                (name[5:] for name in labels if name.startswith("desk:")),
                None,
            )
            if sel.get("row"):
                if kind == "programme":
                    named.append(
                        f"#{number}: programme exception — "
                        "no row to select on"
                    )
                    continue
                if kind == "door":
                    named.append(
                        f"#{number}: door:{value} exception — "
                        "routes by its door, not a row"
                    )
                    continue
                if kind == "none":
                    named.append(
                        f"#{number}: its record says Row: "
                        f"none — {value}"
                    )
                    continue
                if kind == "underived":
                    continue  # named by its note, or carries none
                if value != sel["row"]:
                    continue
            if sel.get("door"):
                door_slugs = self.tables.door_slugs(sel["door"])
                if not (
                    (kind == "door" and value == sel["door"])
                    or (kind == "row" and value in door_slugs)
                ):
                    continue
            if sel.get("state") and state != sel["state"]:
                continue
            if sel.get("desk") and desk != sel["desk"]:
                continue
            if sel.get("needs") and f"needs:{sel['needs']}" not in labels:
                continue
            via = (
                f"row:{value}"
                if kind == "row"
                else f"door:{value}"
                if kind == "door"
                else kind
            )
            members.append(
                {
                    "number": number,
                    "title": record.get("title", ""),
                    "kind": kind,
                    "value": value,
                    "via": via,
                    "state": state,
                    "desk": desk,
                }
            )
        members.sort(key=lambda m: m["number"])
        return members, named

    def route(
        self, sel: dict, dest: str, execute: bool, emit=print
    ) -> tuple[list[dict], list[str]]:
        """Print the membership first; post only
        under `execute`, after the print. The route
        act per member: the /route comment, and the
        desk: label moved to the destination."""
        members, named = self.select(sel)
        lines = [
            f"selection: {selection_text(sel)} -> desk:{dest} "
            f"({'execute' if execute else 'dry run — nothing is posted'})"
        ]
        for m in members:
            lines.append(
                f"#{m['number']} via={m['via']} state={m['state']} "
                f"desk={m['desk']} — {m['title']}"
            )
        lines.append(f"membership: {len(members)} issue(s)")
        for line in named:
            lines.append(f"named: {line}")
        for line in lines:
            emit(line)
        if execute:
            for m in members:
                self.gh.comment(
                    m["number"], route_comment(dest, m["via"], sel)
                )
                if m["desk"] and m["desk"] != dest:
                    self.gh.remove_label(m["number"], f"desk:{m['desk']}")
                if m["desk"] != dest:
                    self.gh.add_label(m["number"], f"desk:{dest}")
                emit(f"routed #{m['number']} to desk:{dest}")
        return members, named


# ---------- the real GitHub client ----------


class Gh:
    """The REST client, in the claims sweep's form:
    the run's token against the API, every read
    normalized to the shapes the checks judge —
    comments carry `body` and `user`, as the
    sorter's marker read needs them."""

    def __init__(self, repo: str, token: str, api: str = "https://api.github.com"):
        self.repo, self.token, self.api = repo, token, api.rstrip("/")

    def _req(self, method: str, path: str, body: dict | None = None, params: dict | None = None):
        url = f"{self.api}{path}" + (("?" + urllib.parse.urlencode(params)) if params else "")
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(url, data=data, method=method, headers={
            "Authorization": f"Bearer {self.token}", "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28", "Content-Type": "application/json", "User-Agent": "gameright-issue-sort"})
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read()
                return (json.loads(raw) if raw else None), resp.headers
        except urllib.error.HTTPError as exc:
            if method == "DELETE" and exc.code == 404:
                return None, {}
            raise RuntimeError(f"GitHub {method} {path} failed: HTTP {exc.code} {exc.read().decode()[:300]}") from exc

    def _pages(self, path: str, params: dict | None = None) -> list:
        out, page = [], 1
        while True:
            chunk, _ = self._req("GET", path, params={**(params or {}), "per_page": 100, "page": page})
            out += chunk
            if len(chunk) < 100:
                return out
            page += 1

    @staticmethod
    def _comment(c: dict) -> dict:
        return {"user": c.get("user"), "body": c.get("body") or ""}

    @staticmethod
    def _issue(d: dict, comments: list[dict]) -> dict:
        return {"number": d["number"], "state": d["state"],
                "title": d.get("title") or "",
                "labels": [l["name"] for l in d["labels"]],
                "body": d.get("body") or "",
                "comments": comments}

    def _comments(self, n: int) -> list[dict]:
        return [self._comment(c) for c in self._pages(f"/repos/{self.repo}/issues/{n}/comments")]

    def open_issues(self) -> list[dict]:
        return [self._issue(d, self._comments(d["number"]))
                for d in self._pages(f"/repos/{self.repo}/issues", {"state": "open"})
                if "pull_request" not in d]

    def issue(self, n: int) -> dict | None:
        try:
            d, _ = self._req("GET", f"/repos/{self.repo}/issues/{n}")
        except RuntimeError:
            return None
        if not isinstance(d, dict) or "pull_request" in d:
            return None
        return self._issue(d, self._comments(n))

    def contents(self, rel: str) -> tuple[str | None, str]:
        """(text, state) for one committed file:
        `read` when its text stands, `absent` when
        the repo answers 404 for it, `failed` when
        the read did not answer — absence is claimed
        only from an answer, never from a silence."""
        try:
            blob, _ = self._req("GET", f"/repos/{self.repo}/contents/{rel}")
        except RuntimeError as exc:
            return None, ("absent" if "HTTP 404" in str(exc) else "failed")
        content = blob.get("content") if isinstance(blob, dict) else None
        if not isinstance(content, str) or not content:
            return None, "failed"
        try:
            return base64.b64decode(content).decode("utf-8-sig"), "read"
        except (ValueError, UnicodeDecodeError):
            return None, "failed"

    def comment(self, n: int, body: str) -> None:
        self._req("POST", f"/repos/{self.repo}/issues/{n}/comments", {"body": body})

    def add_label(self, n: int, label: str) -> None:
        self._req("POST", f"/repos/{self.repo}/issues/{n}/labels", {"labels": [label]})

    def remove_label(self, n: int, label: str) -> None:
        self._req("DELETE", f"/repos/{self.repo}/issues/{n}/labels/{urllib.parse.quote(label)}")


# ---------- the command handlers ----------


def _event_dry_run() -> bool:
    """The generated workflow's dry-run input, read
    from the event payload the runner hands the
    command — the claims sweep's proven route for
    the dispatch input."""
    path = os.environ.get("GITHUB_EVENT_PATH") or ""
    if not path:
        return False
    try:
        event = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return False
    return (event.get("inputs") or {}).get("dry_run") == "true"


def _prepare(ctx, what: str, disables: str, acting: bool = True):
    """The handlers' shared ground: (refusal, cfg,
    repo, gh) — exactly one of the pair stands.
    Every refusal is plain words before any act:
    unreadable settings, no repo, no token. The tree's
    posture gates first (issue #944): under a non-GitHub
    source-control posture the surface stands down by
    name, and under the read-only posture an acting run
    stands down by name — the read (dry-run) form still
    prepares."""
    root_raw = str(getattr(ctx.args, "root", "") or "")
    root = Path(root_raw).expanduser() if root_raw else Path.cwd()
    for gate in (
        github_stand_down(root, what, disables),
        read_only_stand_down(root, what, "its acts on the board")
        if acting else None,
    ):
        if gate is not None:
            for line in gate.lines:
                ctx.out.line(line)
            state = (
                "refused" if gate.fields.get("posture_problem")
                else "stood-down"
            )
            return (
                (gate.status, {"state": state, **gate.fields}),
                None, None, None,
            )
    try:
        cfg = load_config(root)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        ctx.out.line(f"Issue sort refused: the settings at {root / CONFIG_REL} cannot be read ({exc}). Nothing was sorted.")
        return (("FAIL", {"state": "refused", "error": "bad-config"}), None, None, None)
    repo = str(getattr(ctx.args, "repo", "") or "").strip() or os.environ.get("GITHUB_REPOSITORY", "")
    if not repo or "/" not in repo:
        ctx.out.line(
            "Issue sort refused: no repo is named — pass --repo OWNER/REPO "
            "or run where GITHUB_REPOSITORY names it. Nothing was sorted."
        )
        return (("FAIL", {"state": "refused", "error": "no-repo"}), None, None, None)
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
    if not token:
        ctx.out.line(
            "Issue sort refused: no GitHub token stands in the environment "
            "(GITHUB_TOKEN, else GH_TOKEN) — the actors read and act "
            "through the GitHub API. Nothing was sorted."
        )
        return (("FAIL", {"state": "refused", "error": "no-token"}), None, None, None)
    gh = Gh(repo, token, os.environ.get("GITHUB_API_URL", "https://api.github.com"))
    return (None, cfg, repo, gh)


def _summary(lines: list[str], repo: str, mode: str) -> None:
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY") or ""
    if not summary_path:
        return
    try:
        with open(summary_path, "a", encoding="utf-8") as handle:
            handle.write(f"## Issue {mode} ({repo})\n\n")
            handle.write("\n".join(lines) + "\n")
    except OSError:
        pass


def _tables_line(tables: Tables) -> str | None:
    if tables.vocabulary is None:
        return (
            "the board's code-map vocabulary could not be read, so "
            "no row acts were taken — the board's row organization "
            "is unverified, never clean."
        )
    return None


def issue_sort(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status issue-sort``:
    walk the repo's open issues once, act and report
    per issue, and print the pass's record. The
    actors' own failures refuse in plain words; the
    acts are the report, never the command's
    failure."""
    dry_run = bool(getattr(ctx.args, "dry_run", False)) or _event_dry_run()
    refusal, cfg, repo, gh = _prepare(
        ctx, "The issue sort",
        "the sort of the repo's open issues",
        acting=not dry_run,
    )
    if refusal is not None:
        return refusal
    try:
        tables = load_tables(gh)
        results = IssueSort(gh, cfg, tables).sweep(dry_run=dry_run)
    except RuntimeError as exc:
        ctx.out.line(f"Issue sort failed: {exc}")
        return "FAIL", {"state": "failed", "error": "api-error"}
    note = _tables_line(tables)
    if note:
        ctx.out.line(f"Issue sort over {repo}: {note}")
    acted: list[str] = []
    for number, what in results:
        ctx.out.line(f"#{number}: {what}")
        if what not in ("clean", "sorted"):
            acted.append(f"- #{number}: {what}")
    mode = " (dry run: nothing was changed)" if dry_run else ""
    ctx.out.line(
        f"Issue sort over {repo}: {len(results)} open issue(s); "
        f"{len(acted)} acted on{mode}."
    )
    _summary(
        [f"{len(results)} open issue(s); {len(acted)} acted on{mode}."]
        + ([""] + acted if acted else []),
        repo, "sort",
    )
    return "PASS", {
        "state": "sorted",
        "repo": repo,
        "issues": len(results),
        "acted": len(acted),
        "dry_run": dry_run,
    }


def issue_event(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status issue-event``:
    handle the one event the runner hands the
    command. Without an event payload there is
    nothing to handle, and the run refuses in plain
    words."""
    refusal, cfg, repo, gh = _prepare(
        ctx, "The issue event",
        "the handling of the runner's event",
        acting=not _event_dry_run(),
    )
    if refusal is not None:
        return refusal
    path = os.environ.get("GITHUB_EVENT_PATH") or ""
    event_name = os.environ.get("GITHUB_EVENT_NAME") or ""
    if not path or not event_name:
        ctx.out.line(
            "Issue event refused: no event stands in the environment "
            "(GITHUB_EVENT_PATH and GITHUB_EVENT_NAME name it) — the "
            "handler runs on a runner's event, and there is nothing "
            "to handle without one."
        )
        return "FAIL", {"state": "refused", "error": "no-event"}
    try:
        event = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        ctx.out.line(f"Issue event refused: the event payload cannot be read ({exc}). Nothing was handled.")
        return "FAIL", {"state": "refused", "error": "bad-event"}
    try:
        tables = load_tables(gh)
        number, outcome = IssueSort(gh, cfg, tables).handle_event(event_name, event)
    except RuntimeError as exc:
        ctx.out.line(f"Issue event failed: {exc}")
        return "FAIL", {"state": "failed", "error": "api-error"}
    where = f"#{number}" if number else "the event"
    ctx.out.line(f"Issue event ({event_name}) on {repo}: {where}: {outcome}.")
    _summary([f"{where}: {outcome}."], repo, "event")
    return "PASS", {
        "state": "handled",
        "repo": repo,
        "issue": number or 0,
        "outcome": outcome,
    }


def issue_route(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status issue-route``:
    select a batch on the derived axes and route it
    to a desk. A dry run is the default posture —
    the membership is printed and nothing is
    posted; --execute performs the route."""
    refusal, cfg, repo, gh = _prepare(
        ctx, "The issue route",
        "the routing of the repo's open issues",
        acting=bool(getattr(ctx.args, "execute", False)),
    )
    if refusal is not None:
        return refusal
    dest = str(getattr(ctx.args, "to_desk", "") or "").strip()
    if not dest:
        ctx.out.line(
            "Issue route refused: no destination desk is named — "
            "pass --to-desk <desk>. Nothing was routed."
        )
        return "FAIL", {"state": "refused", "error": "no-destination"}
    if cfg["desks"] and dest not in cfg["desks"]:
        ctx.out.line(
            f"Issue route refused: desk {dest!r} is not one of the "
            f"desks .github/issue-sort.yml declares "
            f"({', '.join(cfg['desks'])}). Nothing was routed."
        )
        return "FAIL", {"state": "refused", "error": "unknown-desk"}
    sel = {
        "row": str(getattr(ctx.args, "row", "") or "").strip(),
        "door": str(getattr(ctx.args, "door", "") or "").strip(),
        "state": str(getattr(ctx.args, "state", "") or "").strip(),
        "desk": str(getattr(ctx.args, "desk", "") or "").strip(),
        "needs": str(getattr(ctx.args, "needs", "") or "").strip(),
    }
    if not any(sel.values()):
        ctx.out.line(
            "Issue route refused: the selection names no dimension — "
            "pass at least one of --row, --door, --state, --desk, "
            "--needs. Nothing was routed."
        )
        return "FAIL", {"state": "refused", "error": "no-selection"}
    if sel["state"] and sel["state"] not in STATES:
        ctx.out.line(
            f"Issue route refused: state {sel['state']!r} is not in "
            f"the consolidated vocabulary ({', '.join(STATES)}). "
            "Nothing was routed."
        )
        return "FAIL", {"state": "refused", "error": "unknown-state"}
    execute = bool(getattr(ctx.args, "execute", False))
    try:
        tables = load_tables(gh)
        if sel["row"] and tables.vocabulary is not None and sel["row"] not in tables.vocabulary:
            ctx.out.line(
                f"Issue route refused: row {sel['row']!r} names no "
                "row in the board's design/code-map.md. Nothing "
                "was routed."
            )
            return "FAIL", {"state": "refused", "error": "unknown-row"}
        members, named = IssueRoute(gh, cfg, tables).route(
            sel, dest, execute, emit=ctx.out.line
        )
    except RuntimeError as exc:
        ctx.out.line(f"Issue route failed: {exc}")
        return "FAIL", {"state": "failed", "error": "api-error"}
    return "PASS", {
        "state": "routed" if execute else "dry-run",
        "repo": repo,
        "dest": dest,
        "members": len(members),
        "named": len(named),
    }

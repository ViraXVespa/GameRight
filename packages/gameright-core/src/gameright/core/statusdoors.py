"""The status packet's door axis (issue #1228, plan step
8's code half): each repo section's counts, resolved by
door as well as by repo.

The packet carried, per repo, issue counts, PR counts, a
read window, roadmap figures and notes — and no count was
readable by door, so the surface the Author reads could
not show work the way the work is addressed. This module
is the axis: it derives an address for every work line the
packet carries, from the repo's own map — the same
``design/routes.yaml`` + ``design/code-map.md`` the rest
of the system resolves against — and counts the section's
work under those addresses. It lives in core, beside the
packet, and reads the map in core's own hand, exactly as
prove's doorjoin reads the join in prove's: the packages
carry no sideways dependency, each reads the one declared
map.

**The witnesses.** An address is derived, never guessed,
from the two witnesses the house's derivation grammar
(``gameright doc roadmap``'s row and door axes) sanctions,
in the form the packet's own reads can see:

- **An issue's record.** The derivation record standing
  in the issue's body — the birth form, the first record
  the text carries, in the settled grammar: ``Row
  (predicted): <row>`` names a code-map row, and the
  declared row→door join (a door's ``systems:`` list in
  routes.yaml) names its door; ``Row: none —
  door:<name>`` names a door outright, judged against the
  map's declared doors; ``Row: none — <reason>`` names an
  exception class (``programme``, a miss reason), which
  stands as the line's area, counted under its class,
  never as a guessed door. A record naming a row the
  code-map does not declare, or a door routes.yaml does
  not declare, is a **miss**: the line stands unaddressed
  and the miss is listed on the axis, naming the issue
  and what it named — a correctable defect on the issue,
  surfaced, not smoothed over. Records standing only in
  an issue's comments are the claims read's witnesses,
  not this read's: the packet's list read carries bodies,
  so a body with no record is unaddressed here even when
  a comment carries one.
- **A PR's files.** The measured witness: each file
  votes for the code-map row(s) whose ticks cover it; the
  primary row holds the majority (ties break by slug, so
  the answer is stable), and the join names its door.
  Where no file maps to a row, a door whose own doc
  stands in the file list names the door directly (the
  first by name — a door routes exactly one doc, so there
  is no majority to take). A PR with neither witness
  stands unaddressed.

The address a line carries is its **door**. The whole
``door.job`` stands where a witness names a job the door
carries; no witness in these reads names one for an issue
or a PR, so lines carry the door alone — prove's verdict
form exactly (the door alone where the joined door
carries no job for the work). Every address the axis
prints is checked against the repo's map at the read, so
each one resolves through ``gameright look route`` in
that repo's tree.

**The partition.** Every counted line lands in exactly
one bucket: a door's counts, an exception class's counts,
or the unaddressed counts — the buckets sum to the
section's own counts, never a double count and never a
silent drop. A row the map declares **doorless** counts
under the exception class ``doorless`` (the declared
no-door decision, named, not hidden in unaddressed); a
row with no join decision at all stands unaddressed —
the join's undecided rows are the map check's findings
to name, and this axis does not guess past them. A repo
carrying routes but no code-map (the game tree's shape)
derives door records and doc-file doors, and its row
records stand unaddressed: with no code-map there are no
declared rows to judge a record against, so none is
called a miss.

**Degradation.** The axis is additive: its failure never
fails the repo's read and never holds a watermark. A repo
GitHub (or its checkout) shows carrying no routes.yaml
carries no axis and no note — it simply has no map. A map
read that fails, or a routes file that cannot be parsed,
earns a note on the section naming why, and no axis. The
axis carries its map's provenance (the transport and the
blob shas, or the checkout it read), so which copy of the
map the addresses were derived from is part of the
packet, not an assumption behind it.
"""
from __future__ import annotations

import base64
import re
from pathlib import Path

from .found import _gh_json, parse_routes, routes_jobs

ROUTES_REPO_PATH = "design/routes.yaml"
CODEMAP_REPO_PATH = "design/code-map.md"

# The counted fields, in the section's own terms: the
# window's new and closed issues, the standing open
# issues, the window's merged PRs, the standing open PRs.
FIELDS = ("new_issues", "closed_issues", "open_issues",
          "merged_prs", "open_prs")

_PREDICTED_RE = re.compile(r"^Row \(predicted\):\s*(\S+)\s*$")
_NONE_RE = re.compile(r"^Row: none\s+—\s*(.+?)\s*$")
_NONE_HYPHEN_RE = re.compile(r"^Row: none\s+-\s*(.+?)\s*$")
_DOOR_PREFIX = "door:"
_TICK_RE = re.compile(r"`([^`]+)`")


def _slugify(system: str) -> str:
    """A code-map system name in slug form — the roadmap
    row axis's rule, mirrored: the name before any ` — `
    description, lowercased, every run of non-alphanumerics
    collapsed to one hyphen."""
    name = system.split(" — ", 1)[0].strip().lower()
    return re.sub(r"[^a-z0-9]+", "-", name).strip("-")


def parse_record(text: str) -> tuple[str, str] | None:
    """The first derivation record standing in a text, as
    (kind, value): ("row", slug) for a predicted row,
    ("none", reason) for an exception record. None when the
    text carries no record. The grammar is the settled
    one, mirrored from the doc toolset's row axis: the
    record is found by its opening line, wherever the
    surrounding prose puts it."""
    if not text:
        return None
    for line in text.splitlines():
        m = _PREDICTED_RE.match(line)
        if m:
            return "row", _slugify(m.group(1))
        m = _NONE_RE.match(line) or _NONE_HYPHEN_RE.match(line)
        if m:
            return "none", m.group(1)
    return None


class Row:
    """One code-map row, reduced to what the axis votes
    with: its slug, the exact file paths its ticks name,
    and the folder prefixes its folder ticks name."""

    def __init__(self, slug: str):
        self.slug = slug
        self.files: set[str] = set()
        self.folders: list[str] = []

    def owns(self, path: str) -> bool:
        if path in self.files:
            return True
        return any(path.startswith(f) for f in self.folders)


def _resolve_ticks(cell: str) -> list[str]:
    """A Live files cell's ticks, resolved to paths, in
    cell order — the code-map's own rule, mirrored: a tick
    carrying a `/` is a path (a folder when it ends in
    one); a bare basename inherits the folder of the last
    full-path tick before it."""
    out: list[str] = []
    folder = ""
    for tick in _TICK_RE.findall(cell):
        tick = tick.strip()
        if not tick:
            continue
        if "/" in tick:
            out.append(tick)
            folder = tick.rsplit("/", 1)[0] + "/" if "/" in tick else ""
            if tick.endswith("/"):
                folder = tick
        elif folder:
            out.append(folder + tick)
    return out


def parse_codemap(text: str) -> list[Row]:
    """The rows of a design/code-map.md: its one markdown
    table, `| System | Live files |`, one row per system.
    Lines that are not table rows, and the header and
    separator rows, carry no row."""
    rows: list[Row] = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        cells = [c.strip() for c in stripped.strip("|").split("|")]
        if len(cells) < 2:
            continue
        system, live = cells[0], cells[1]
        if not system or system.lower() == "system":
            continue
        if set(system) <= set("-: "):
            continue
        row = Row(_slugify(system))
        for path in _resolve_ticks(live):
            if path.endswith("/"):
                row.folders.append(path)
            else:
                row.files.add(path)
        rows.append(row)
    return rows


class DoorMap:
    """One repo's map, as the axis reads it: the declared
    doors with their jobs and governed systems, the
    row→door join the routes declare, the doorless rows,
    and the code-map's rows. ``rows`` is None when the
    repo carries no code-map at all — a different state
    from a code-map with no rows, judged differently."""

    def __init__(self, routes: dict, rows: list[Row] | None):
        self.doors: dict[str, dict] = {}
        raw_doors = routes.get("doors")
        if isinstance(raw_doors, dict):
            for name, spec in raw_doors.items():
                if not isinstance(spec, dict):
                    continue
                jobs, _problem = routes_jobs(spec)
                systems = spec.get("systems")
                slugs: tuple[str, ...] = ()
                if isinstance(systems, list):
                    slugs = tuple(
                        _slugify(s) for s in systems
                        if isinstance(s, str) and s.strip()
                    )
                elif isinstance(systems, str) and systems.strip():
                    slugs = (_slugify(systems),)
                self.doors[str(name)] = {
                    "jobs": tuple(jobs),
                    "systems": slugs,
                    "file": str(spec.get("file") or ""),
                }
        self.join: dict[str, tuple[str, ...]] = {}
        for name, spec in self.doors.items():
            for slug in spec["systems"]:
                if name not in self.join.setdefault(slug, ()):
                    self.join[slug] = self.join[slug] + (name,)
        doorless = routes.get("doorless_systems")
        self.doorless: frozenset[str] = frozenset()
        if isinstance(doorless, list):
            self.doorless = frozenset(
                _slugify(s) for s in doorless
                if isinstance(s, str) and s.strip()
            )
        elif isinstance(doorless, str) and doorless.strip():
            self.doorless = frozenset({_slugify(doorless)})
        self.rows = rows
        self.row_slugs = (
            frozenset(r.slug for r in rows) if rows is not None
            else frozenset()
        )

    def doors_for_row(self, slug: str) -> tuple[str, ...]:
        return self.join.get(slug, ())


def _join_bucket(
    slug: str, door_map: DoorMap
) -> tuple[str, str]:
    """(bucket, key) for a derived row slug, judged
    against the map: its first joined door, the declared
    doorless class, or unaddressed when the join has not
    decided the row."""
    doors = door_map.doors_for_row(slug)
    if doors:
        return "door", doors[0]
    if slug in door_map.doorless:
        return "exception", "doorless"
    return "unaddressed", ""


def issue_bucket(
    body: str, door_map: DoorMap
) -> tuple[str, str, tuple[str, str] | None]:
    """(bucket, key, miss) for one issue: its body's
    derivation record, judged against the map. A miss is
    (kind, name) — the record named a row or a door the
    map does not declare; the line itself stands
    unaddressed."""
    record = parse_record(body or "")
    if record is None:
        return "unaddressed", "", None
    kind, value = record
    if kind == "row":
        if door_map.rows is None:
            return "unaddressed", "", None
        if value not in door_map.row_slugs:
            return "unaddressed", "", ("row", value)
        bucket, key = _join_bucket(value, door_map)
        return bucket, key, None
    reason = value
    if reason.startswith(_DOOR_PREFIX) and len(reason) > len(_DOOR_PREFIX):
        name = reason[len(_DOOR_PREFIX):]
        if name in door_map.doors:
            return "door", name, None
        return "unaddressed", "", ("door", name)
    return "exception", reason, None


def pr_bucket(
    files: list[str], door_map: DoorMap
) -> tuple[str, str]:
    """(bucket, key) for one PR: the measured witness of
    its files — the majority row's joined door; where no
    file maps to a row, the door whose own doc the PR
    amended; otherwise unaddressed."""
    if door_map.rows is not None:
        votes: dict[str, int] = {}
        for path in files:
            for row in door_map.rows:
                if row.owns(path):
                    votes[row.slug] = votes.get(row.slug, 0) + 1
        if votes:
            ranked = sorted(votes.items(), key=lambda kv: (-kv[1], kv[0]))
            return _join_bucket(ranked[0][0], door_map)
    touched = sorted(
        name for name, spec in door_map.doors.items()
        if spec["file"] and spec["file"] in files
    )
    if touched:
        return "door", touched[0]
    return "unaddressed", ""


def _empty_counts() -> dict[str, int]:
    return {field: 0 for field in FIELDS}


def build_axis(
    door_map: DoorMap,
    provenance: dict,
    issue_records: list[dict],
    pr_records: list[dict],
    section: dict,
) -> tuple[dict, dict[int, str], dict[int, str]]:
    """(axis, issue_addresses, pr_addresses) for one
    repo's section: the axis entry the section carries,
    and each carried brief's address by number (the door,
    or "" where the line stands in another bucket), for
    the caller to stamp onto the briefs the section
    already built. The window's membership is the
    section's own — the id sets of its new/closed/merged/
    open lists — so the axis partitions exactly the work
    the section counts, and the standing sets are the
    records' open ones."""
    issues = section["issues"]
    prs = section["prs"]
    new_ids = {e["number"] for e in issues["new"]}
    closed_ids = {e["number"] for e in issues["closed"]}
    merged_ids = {e["number"] for e in prs["merged"]}
    open_pr_ids = {e["number"] for e in prs["open"]}

    counts: dict[str, dict[str, int]] = {}
    exceptions: dict[str, dict[str, int]] = {}
    unaddressed = _empty_counts()
    misses: list[dict] = []

    def tally(bucket: str, key: str, field: str) -> None:
        if bucket == "door":
            counts.setdefault(key, _empty_counts())[field] += 1
        elif bucket == "exception":
            exceptions.setdefault(key, _empty_counts())[field] += 1
        else:
            unaddressed[field] += 1

    issue_addresses: dict[int, str] = {}
    for rec in issue_records:
        if not isinstance(rec.get("number"), int):
            continue
        number = rec["number"]
        bucket, key, miss = issue_bucket(
            str(rec.get("body") or ""), door_map
        )
        if miss is not None:
            misses.append({
                "issue": number, "kind": miss[0], "names": miss[1],
            })
        address = key if bucket == "door" else ""
        issue_addresses[number] = address
        if number in new_ids:
            tally(bucket, key, "new_issues")
        if number in closed_ids:
            tally(bucket, key, "closed_issues")
        if str(rec.get("state")) == "OPEN":
            tally(bucket, key, "open_issues")

    pr_addresses: dict[int, str] = {}
    for rec in pr_records:
        if not isinstance(rec.get("number"), int):
            continue
        number = rec["number"]
        files = [
            str(f.get("path"))
            for f in (rec.get("files") or [])
            if isinstance(f, dict) and f.get("path")
        ]
        bucket, key = pr_bucket(files, door_map)
        pr_addresses[number] = key if bucket == "door" else ""
        if number in merged_ids:
            tally(bucket, key, "merged_prs")
        if number in open_pr_ids:
            tally(bucket, key, "open_prs")

    axis: dict = {
        "map": provenance,
        "counts": {name: counts[name] for name in sorted(counts)},
        "unaddressed": unaddressed,
    }
    if exceptions:
        axis["exceptions"] = {
            name: exceptions[name] for name in sorted(exceptions)
        }
    if misses:
        axis["misses"] = sorted(misses, key=lambda m: m["issue"])
    return axis, issue_addresses, pr_addresses


def axis_clause(axis: dict) -> str:
    """The summary line's door clause, in the packet
    line's compact form: each standing bucket with its
    nonzero figures, doors first in name order, then the
    exception classes, then the unaddressed remainder —
    or "" when nothing anywhere was counted, so a line
    never carries an empty axis."""

    def words(entry: dict) -> str:
        parts = []
        if entry["new_issues"]:
            parts.append(f"{entry['new_issues']} new")
        if entry["closed_issues"]:
            parts.append(f"{entry['closed_issues']} closed")
        if entry["open_issues"]:
            parts.append(f"{entry['open_issues']} open")
        if entry["merged_prs"]:
            parts.append(f"{entry['merged_prs']} PR(s) merged")
        if entry["open_prs"]:
            parts.append(f"{entry['open_prs']} PR(s) open")
        return ", ".join(parts)

    chunks = []
    for name, entry in axis["counts"].items():
        text = words(entry)
        if text:
            chunks.append(f"{name} ({text})")
    for name, entry in (axis.get("exceptions") or {}).items():
        text = words(entry)
        if text:
            chunks.append(f"{name} ({text})")
    text = words(axis["unaddressed"])
    if text:
        chunks.append(f"unaddressed ({text})")
    if not chunks:
        return ""
    return "by door: " + ", ".join(chunks)


def section_axis(
    root: Path,
    config,
    repo: str,
    read: str,
    records: dict,
    section: dict,
) -> tuple[dict | None, str]:
    """(axis, note) for one repo's packet section: reads
    the repo's map through the run's transport for the
    repo (the roadmap read's split — GitHub, or the
    configured checkout), builds the axis over the
    records the caller's board read took, and stamps each
    carried brief in the section with its address in
    place. (None, "") when the repo carries no map;
    (None, note) when the map read failed — the axis is
    additive, so its absence degrades to a note, never a
    failed read."""
    if read == "github":
        door_map, provenance, note = read_map_github(repo)
    else:
        raw_path = config.checkouts.get(repo)
        if not raw_path:
            return None, (
                f"door axis not read for {repo}: no local "
                "checkout is configured for it in "
                "design/status.yaml (checkouts:)"
            )
        checkout = Path(raw_path).expanduser()
        if not checkout.is_absolute():
            checkout = root / checkout
        checkout = checkout.resolve()
        if not checkout.is_dir():
            return None, (
                f"door axis not read for {repo}: the "
                f"configured checkout {checkout} is not a "
                "directory"
            )
        door_map, provenance, note = read_map_checkout(checkout)
    if door_map is None:
        return None, note
    axis, issue_addresses, pr_addresses = build_axis(
        door_map,
        provenance,
        records.get("issues") or [],
        records.get("prs") or [],
        section,
    )
    for entry in section["issues"]["new"] + section["issues"]["closed"]:
        entry["address"] = issue_addresses.get(entry["number"], "")
    for entry in section["prs"]["merged"] + section["prs"]["open"]:
        entry["address"] = pr_addresses.get(entry["number"], "")
    return axis, ""


# ---------------------------------------------------------------------------
# the map read — the roadmap read's two transports, mirrored.
# ---------------------------------------------------------------------------


def _github_file(repo: str, path: str) -> tuple[str | None, str | None, bool]:
    """(text, sha, answered) for one file on the repo's
    default branch through the contents API: text None
    when the call answered without a usable body (a 404
    answers None at the seam, as a failure does — the
    caller proves absence from a listing, never from this
    silence)."""
    blob = _gh_json("api", f"repos/{repo}/contents/{path}")
    if not isinstance(blob, dict):
        return None, None, blob is not None
    content = blob.get("content")
    if not isinstance(content, str) or (not content and blob.get("size")):
        return None, None, True
    try:
        text = base64.b64decode(content).decode("utf-8-sig")
    except (ValueError, UnicodeDecodeError):
        return None, None, True
    sha = blob.get("sha")
    return text, sha if isinstance(sha, str) and sha else None, True


def _github_design_listing(repo: str) -> list[str] | None:
    """The names in the repo's design/ listing, or None
    when no listing answered — absence is only ever
    claimed from a listing that DID answer."""
    listing = _gh_json("api", f"repos/{repo}/contents/design")
    if isinstance(listing, list):
        return [
            str(e.get("name")) for e in listing
            if isinstance(e, dict) and e.get("name")
        ]
    root_listing = _gh_json("api", f"repos/{repo}/contents")
    if isinstance(root_listing, list):
        if all(
            not (isinstance(e, dict) and e.get("name") == "design")
            for e in root_listing
        ):
            return []
    return None


def read_map_github(repo: str) -> tuple[DoorMap | None, dict | None, str]:
    """(map, provenance, note) for one repo's map read
    from GitHub: the map and its provenance when the read
    stands; (None, None, "") when the repo carries no
    routes.yaml — proven from a listing that answered, so
    the axis's absence is a fact, not a silence; (None,
    None, note) when the read failed or the routes cannot
    be parsed, the note naming why in plain words."""
    routes_text, routes_sha, _answered = _github_file(repo, ROUTES_REPO_PATH)
    if routes_text is None:
        names = _github_design_listing(repo)
        if names is not None and "routes.yaml" not in names:
            return None, None, ""
        return None, None, (
            f"door axis not read for {repo}: the GitHub read of "
            f"{ROUTES_REPO_PATH} failed (no network, or `gh` is "
            "not signed in)"
        )
    routes = parse_routes(routes_text)
    if not isinstance(routes, dict) or not routes:
        return None, None, (
            f"door axis not read for {repo}: {ROUTES_REPO_PATH} "
            "could not be parsed as routes"
        )
    codemap_text, codemap_sha, _a = _github_file(repo, CODEMAP_REPO_PATH)
    rows = parse_codemap(codemap_text) if codemap_text is not None else None
    info = _gh_json("api", f"repos/{repo}")
    ref = None
    if isinstance(info, dict) and isinstance(info.get("default_branch"), str):
        ref = info["default_branch"]
    provenance = {
        "source": "github",
        "ref": ref,
        "routes_sha": routes_sha,
        "codemap_sha": codemap_sha,
    }
    return DoorMap(routes, rows), provenance, ""


def read_map_checkout(checkout: Path) -> tuple[DoorMap | None, dict | None, str]:
    """(map, provenance, note) for one repo's map read
    from a configured local checkout: (None, None, "")
    when the checkout carries no design/routes.yaml — the
    repo simply has no map; a note when a file stands but
    cannot be read or parsed."""
    routes_path = checkout / ROUTES_REPO_PATH
    if not routes_path.exists():
        return None, None, ""
    try:
        routes_text = routes_path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return None, None, (
            f"door axis not read: {routes_path} cannot be read "
            "as UTF-8 text"
        )
    routes = parse_routes(routes_text)
    if not isinstance(routes, dict) or not routes:
        return None, None, (
            f"door axis not read: {routes_path} could not be "
            "parsed as routes"
        )
    rows = None
    codemap_path = checkout / CODEMAP_REPO_PATH
    if codemap_path.exists():
        try:
            rows = parse_codemap(
                codemap_path.read_text(encoding="utf-8-sig")
            )
        except (OSError, UnicodeDecodeError):
            rows = None
    provenance = {"source": "checkout", "checkout": str(checkout)}
    return DoorMap(routes, rows), provenance, ""

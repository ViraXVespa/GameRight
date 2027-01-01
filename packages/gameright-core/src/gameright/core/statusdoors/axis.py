from __future__ import annotations
from pathlib import Path
from .maps import DoorMap
from .buckets import issue_bucket, pr_bucket
from .reads import read_map_checkout, read_map_database, read_map_github


# The counted fields, in the section's own terms: the
# window's new and closed issues, the standing open
# issues, the window's merged PRs, the standing open PRs.
FIELDS = ("new_issues", "closed_issues", "open_issues",
          "merged_prs", "open_prs")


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
    configured checkout), the GitHub leg reading the
    database form first where a design database stands
    for the repo (GR #3064), builds the axis over the
    records the caller's board read took, and stamps each
    carried brief in the section with its address in
    place. (None, "") when the repo carries no map;
    (None, note) when the map read failed — the axis is
    additive, so its absence degrades to a note, never a
    failed read."""
    if read == "github":
        # The database form first (GR #3064): where a
        # design database stands for the repo, the map
        # composes from it and the provenance says so;
        # where none stands, the run's GitHub transport
        # answers as the render's standing read, its
        # provenance naming it.
        door_map, provenance, note = read_map_database(repo)
        if door_map is None:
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

from __future__ import annotations
import re
from .. import statusrows
from .config import CODEMAP_REL, CODEMAP_SOURCE_REL, ROUTES_REL, STATES, _PATH_TOKEN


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
    ownership, routes.yaml for the door join. The map
    is read at its committed source where the board
    carries the source/render split (GR #2027) — the
    rows parse to the render's own vocabulary and
    owners — and at the map itself where a board
    still commits it. A routes file that does not
    stand leaves the join empty — doors are a
    suggestion's clause and a selection axis, never a
    row act's ground."""
    text, state = gh.contents(CODEMAP_SOURCE_REL)
    if state != "read" or not text:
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

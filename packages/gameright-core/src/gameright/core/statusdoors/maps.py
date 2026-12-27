from __future__ import annotations
import re
from ..found import _gh_json, parse_routes, routes_jobs


ROUTES_REPO_PATH = "design/routes.yaml"


CODEMAP_REPO_PATH = "design/code-map.md"


# The code map's authored rows source (GR #2027): where a
# tree carries the source/render split, the rows stand
# committed here and the map at CODEMAP_REPO_PATH is
# their unversioned render. A read of rows and claims —
# this axis's whole read — stands on the source when it
# stands, and on the map file where no split stands.
CODEMAP_ROWS_REPO_PATH = "design/code-map-rows.md"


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

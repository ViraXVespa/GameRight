from __future__ import annotations
import re
from pathlib import Path
from .. import slicehandoff, sliceindex as si, slicemsg
from ..statusdoors import DoorMap, read_map_checkout
from ..doclayout import tree_path


REL = "session-plan.md"


MARKER = si.MARKER


MAX_KEY_FILES = 12  # a door's key files, as declared-names items


MAX_CANDS = 12  # candidates per system row; adjust prunes or adds


MAX_PATHS = 30  # candidate paths across the seed


CODE_SUFFIXES = (".py", ".gd")


KEPT_HEADS = (
    ("## Outcome", "(one line: what will be observably different, and how to measure it)"),
    ("## Open questions", "- none yet"),
    ("## Changed files", "- none yet"),
    ("## Latest results", "- none yet"),
    ("## Approach", "(the edit, in the order to type it)"),
)


INTRO = (
    "# Session plan\n\n"
    "Same-worktree continuity after a compact. Not a task file and not a survey handoff.\n"
    "Write Outcome, Open questions, Changed files and Latest results above the marker in the same turn a fact lands.\n"
    "Approach is the edit in the order to type it. Write it only with `gameright slice adjust approach`.\n"
    "Below the marker is the context index: change it with `gameright slice adjust`, never by hand; "
    "`gameright slice expand` builds the packet.\n"
)


TICK_RE = re.compile(r"`([^`]+)`")


NAMED_RE = re.compile(r"`([^`\s]+?\.[A-Za-z0-9]+)`(?:\s*\(([^)]{0,200})\))?")


def plan_path(root: Path) -> Path:
    return root / REL


def default_kept() -> str:
    parts = [INTRO]
    for title, body in KEPT_HEADS:
        parts.append(f"{title}\n\n{body}\n")
    return "\n".join(parts).rstrip() + "\n\n"


def kept_block(existing: str) -> str:
    """Agent sections above the marker. A missing marker keeps the old text so a refresh cannot drop it."""
    if not existing.strip():
        return default_kept()
    head = existing.split(MARKER, 1)[0].rstrip() + "\n"
    if not head.lstrip().startswith("# Session plan"):
        head = INTRO + "\n" + head
    for title, body in KEPT_HEADS:
        if title not in head:
            head += f"\n{title}\n\n{body}\n"
    return head.rstrip() + "\n\n"


def _read(root: Path, rel: str) -> str:
    path = root / rel
    if not rel or not path.is_file():
        return ""
    try:
        return path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError as exc:
        return f"(unreadable {rel}: {exc})"


def _door_job(door: str, job: str) -> tuple[str, str]:
    door, job = (door or "").strip(), (job or "").strip()
    if job and "." in job:
        named_door, _, job_name = job.partition(".")
        if not door:
            door = named_door
        job = job_name
    return door, job


def _routes(root: Path) -> dict:
    from ..found import read_routes

    data, _problem = read_routes(tree_path(root, 'design') / "routes.yaml")
    return data if isinstance(data, dict) else {}


def _door_spec(routes: dict, door: str) -> dict:
    doors = routes.get("doors")
    if isinstance(doors, dict):
        spec = doors.get(door)
        if isinstance(spec, dict):
            return spec
    return {}


def _job_doc(routes: dict, door: str, job: str) -> str:
    from ..found import routes_jobs

    jobs, _problem = routes_jobs(_door_spec(routes, door))
    return str(jobs.get(job) or "")


def address_problems(root: Path, door_map: DoorMap | None, routes: dict,
                     door: str, job: str) -> list[str]:
    """The read-back check, run before the seed and again over
    the written card: every part of the address judged against
    the carried map, each miss named."""
    problems: list[str] = []
    if door_map is None:
        return ["no carried map: design/routes.yaml does not stand in this tree, "
                "so no address can be resolved or judged"]
    if not door and not job:
        problems.append("no address: pass --door D or --job door.job")
        return problems
    spec = door_map.doors.get(door)
    if spec is None:
        problems.append(f"door {door!r} is not declared in design/routes.yaml")
        return problems
    if job and job not in spec["jobs"]:
        problems.append(f"job {job!r} is not carried by door {door!r} "
                        f"(its jobs: {', '.join(spec['jobs']) or 'none declared'})")
    if door_map.rows is not None:
        for slug in spec["systems"]:
            if slug not in door_map.row_slugs:
                problems.append(f"door {door!r} declares system {slug!r}, "
                                "which design/code-map.md does not carry")
    door_file = spec["file"]
    if door_file and not (root / door_file).is_file():
        problems.append(f"the door's doc {door_file} does not stand on disk")
    if job and job in spec["jobs"]:
        job_file = _job_doc(routes, door, job)
        if job_file and not (root / job_file).is_file():
            problems.append(f"the job's doc {job_file} does not stand on disk")
    return problems


def _row_files(root: Path, door_map: DoorMap, slug: str) -> list[str]:
    """A code-map row's live code files: its exact file ticks,
    then the code files under its folder ticks, in path order."""
    row = next((r for r in (door_map.rows or []) if r.slug == slug), None)
    if row is None:
        return []
    out: list[str] = []
    for rel in sorted(row.files):
        if rel.endswith(CODE_SUFFIXES):
            out.append(rel)
    for folder in row.folders:
        base = root / folder
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*")):
            if path.is_file() and path.suffix in CODE_SUFFIXES:
                out.append(path.relative_to(root).as_posix())
    return list(dict.fromkeys(out))


def _named_paths(root: Path, text: str, skip: set[str]) -> tuple[list[tuple[str, str]], list[str]]:
    """(resolved path, condition) for every file the doc names in
    backticks outside its declared structure, in doc order; the
    parenthetical after a name (its functions) goes into the
    condition. Unresolvable path-shaped tokens are returned too,
    to be named in the identity."""
    out: list[tuple[str, str]] = []
    missing: list[str] = []
    for m in NAMED_RE.finditer(text or ""):
        token = m.group(1).strip()
        if "/" not in token and "." not in token:
            continue
        if (root / token).is_file():
            if token not in skip and token not in [p for p, _ in out]:
                funcs = (m.group(2) or "").strip()
                out.append((token, f"the change reaches it (job doc: {funcs})" if funcs
                            else "the change reaches it (named in the job doc)"))
        elif "/" in token and token not in missing:
            missing.append(token)
    return out[:MAX_CANDS], missing


def _card(routes: dict, door_map: DoorMap, door: str, job: str) -> str:
    """The route card, rendered from the map in the seed's own
    hand: the door, its Read-when, its doc, its systems, and its
    jobs — the routing a session re-reads from the packet."""
    spec = door_map.doors.get(door) or {}
    raw = _door_spec(routes, door)
    lines = [f"door: {door}"]
    if spec.get("file"):
        lines.append(f"doc: {spec['file']}")
    read_when = raw.get("read_when")
    if read_when:
        lines.append(f"read when: {read_when}")
    if spec.get("systems"):
        lines.append(f"systems: {', '.join(spec['systems'])}")
    jobs = spec.get("jobs") or ()
    if jobs:
        lines.append("jobs:")
        for name in jobs:
            marker = " *" if name == job else ""
            lines.append(f"  {door}.{name} -> {_job_doc(routes, door, name)}{marker}")
    if job:
        lines.append(f"job: {door}.{job} -> {_job_doc(routes, door, job)}")
    return "\n".join(lines)

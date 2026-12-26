from __future__ import annotations
from pathlib import Path
from .. import slicehandoff, sliceindex as si, slicemsg
from ..found import Found, _fail, _git, _pass, _root
from ..statusdoors import DoorMap, read_map_checkout
from ..doclayout import tree_path
from .rel import CODE_SUFFIXES, MAX_KEY_FILES, MAX_PATHS, _card, _door_job, _job_doc, _named_paths, _read, _routes, _row_files, address_problems, kept_block, plan_path


def seed(root: Path, door: str, job: str, area: str, mode: str, task: str,
         decides: bool, run: str, door_map: DoorMap, routes: dict) -> si.Index:
    """The mechanical seed: identity, core (job doc, task file,
    the door's key files as declared names) and candidates (door
    doc when a job is named; the files the job doc names in its
    text, else the systems' remaining files), plus the route
    card. Deterministic for one commit."""
    door, job = _door_job(door, job)
    spec = door_map.doors[door]
    door_file = spec["file"]
    job_file = _job_doc(routes, door, job) if job else ""
    job_text = _read(root, job_file) if job_file else ""
    door_text = _read(root, door_file) if door_file else ""
    code, head, _err = _git(root, "rev-parse", "--short", "HEAD")
    systems = list(spec["systems"])
    idx = si.Index(identity=[
        ("door", door or "(none)"),
        ("job", f"{door}.{job}" if job else "(none)"),
        ("task", task or "(none)"),
        ("area", area or job or door or "(none)"),
        ("mode", mode or "(none)"),
        ("systems", ", ".join(systems) or "(none declared)"),
        ("seed", head.strip() if code == 0 and head.strip() else "(no git)"),
        ("gather", "seed"),
        ("decides", "yes" if decides else "no"),
    ])
    if run:
        idx.identity.append(("run", run))
    seen: set[str] = set()

    def add(kind: str, ref: str, core: bool, note: str) -> None:
        if ref in seen or not ref:
            return
        seen.add(ref)
        idx.items.append(si.Item(idx.next_id(core), kind, ref, core, note))

    tid = (task or "").strip()
    if tid and (tree_path(root, 'design') / "tasks" / f"{tid}.md").is_file():
        add("doc", f"design/tasks/{tid}.md", True, "the assignment")
    if job_file:
        add("doc", job_file, True, "job doc")
    key_files: list[str] = []
    for slug in systems:
        key_files += _row_files(root, door_map, slug)
    for rel in key_files[:MAX_KEY_FILES]:
        add("names", rel, True, "key file (declared names)")
    if door_file:
        if job_file:
            add("doc", door_file, False, "the change touches door-wide rules or a sibling job")
        else:
            add("doc", door_file, True, "door doc")
    named, missing = _named_paths(root, job_text or door_text, seen)
    for rel, cond in named:
        kind = "names" if rel.endswith(CODE_SUFFIXES) else "doc" if rel.endswith(".md") else "file"
        add(kind, rel, False, cond)
    if not named:
        for rel in key_files[MAX_KEY_FILES:][:MAX_PATHS]:
            add("names", rel, False, "the change reaches the door's systems' code")
    if missing:
        idx.set("unresolved", ", ".join(missing))
    idx.card = _card(routes, door_map, door, job)
    return idx


def render(root: Path, existing: str, door: str, job: str, area: str, mode: str,
           task: str, decides: bool, run: str, door_map: DoorMap, routes: dict) -> str:
    return si.join_plan(kept_block(existing),
                        seed(root, door, job, area, mode, task, decides, run, door_map, routes))


def ensure(root: Path, door: str, job: str, area: str = "", mode: str = "", task: str = "",
           decides: bool = True, run: str = "", refresh: bool = False,
           clean: bool = False) -> tuple[Found, str]:
    """Write session-plan.md when missing, or when refresh
    replaces the gathered half. (result, action) — action ''
    when the card already stands and nothing was written."""
    from .. import sliceadjust

    door, job = _door_job(door, job)
    door_map, _prov, note = read_map_checkout(root)
    routes = _routes(root)
    problems = address_problems(root, door_map, routes, door, job)
    if note and door_map is None:
        problems.append(note)
    if problems:
        return _fail([f"slice plan: the address does not resolve against the carried map; nothing written:"]
                     + [f"- {p}" for p in problems],
                     error="address-unresolved", problems=len(problems)), ""
    path = plan_path(root)
    if path.is_file() and not refresh:
        return _pass(["session-plan.md present. Pass --refresh only when the index is stale "
                      "(adjustments are replayed)."]), ""
    existing = path.read_text(encoding="utf-8-sig", errors="replace") if path.is_file() else ""
    text = render(root, existing, door, job, area, mode, task, decides, run,
                  door_map, routes)  # type: ignore[arg-type]
    # The read-back: the written card's own identity, judged
    # against the map a second time, from the text itself.
    parsed = si.parse(si.split_plan(text)[1])
    back = address_problems(root, door_map, routes,
                            parsed.get("door"), parsed.get("job").split(".", 1)[-1]
                            if "." in parsed.get("job") else "")
    if back:
        return _fail([f"slice plan: the seeded card does not read back against the map; nothing written:"]
                     + [f"- {p}" for p in back], error="readback-failed"), ""
    path.write_text(text, encoding="utf-8")
    if refresh and existing:
        if clean:
            sliceadjust.clear_delta(root)
            return _pass(["session-plan.md refreshed clean (index re-seeded; adjustments dropped; "
                          "the sections above the marker kept)."]), "refreshed-clean"
        n = sliceadjust.replay(root)
        return _pass([f"session-plan.md refreshed (index re-seeded, {n} logged adjustments replayed; "
                      "the sections above the marker kept)."]), "refreshed"
    return _pass(["session-plan.md written (mechanical seed)."]), "written"


def is_slice_worktree(root: Path) -> bool:
    """True when root is inside a linked git worktree (not the main checkout)."""
    code_g, gdir, _ = _git(root, "rev-parse", "--git-dir")
    code_c, cdir, _ = _git(root, "rev-parse", "--git-common-dir")
    if code_g != 0 or code_c != 0:
        return False
    gp = Path(gdir.strip())
    cp = Path(cdir.strip())
    if not gp.is_absolute():
        gp = (root / gp).resolve()
    if not cp.is_absolute():
        cp = (root / cp).resolve()
    return gp != cp

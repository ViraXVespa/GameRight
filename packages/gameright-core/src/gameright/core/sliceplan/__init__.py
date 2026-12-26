"""The session-plan seed: ``gameright slice plan`` and
``gameright slice start``.

The demo's ``slice.py plan`` (``session_plan.py``), carried into
GameRight (issue #1334) and generalized: the demo seeded its card
from its own tree's routes and code-map; this seed reads the
carried map every GameRight consumer carries —
``design/routes.yaml`` (doors, their ``read_when``, their jobs
and the systems each door governs) plus ``design/code-map.md``
(the systems' live files) — through the same map read the status
packet's door axis uses (``gameright.core.statusdoors``), so the
address a card is born with is judged by the one join.

The seed writes ``session-plan.md`` in the tree root: the kept
heads (Outcome, Open questions, Changed files, Latest results,
Approach — always kept; a refresh never drops them) above the
marker, and the tool-maintained context index below it
(``gameright.core.sliceindex``). The seed is an index, never a
paste: no doc or code bodies are copied into it. Approach is
written only with ``gameright slice adjust approach``, never by
hand.

The address is resolved before anything is written, and the
written card is read back and judged against the map: a door
the routes do not declare, a job the door does not carry, a
system the door declares that the code-map does not, or a door
or job doc that does not stand on disk refuses the seed in
plain words, naming each miss — an address wrong by one letter
(the house's ``door:roadmap`` specimen, GR #1200) fails here,
at open, not later in someone's reading.
"""
from __future__ import annotations

import re
from pathlib import Path

from . import slicehandoff, sliceindex as si, slicemsg
from .found import Found, _fail, _git, _pass, _root
from .statusdoors import DoorMap, read_map_checkout
from .doclayout import tree_path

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
    from .found import read_routes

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
    from .found import routes_jobs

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
    from . import sliceadjust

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


def build_plan(root: Path, door: str, job: str, area: str, mode: str, task: str,
               decides: bool, run: str, refresh: bool, clean: bool,
               dry_run: bool) -> Found:
    door, job = _door_job(door, job)
    if not door and not job:
        # No address named: the standing card is the state —
        # refresh and dry-run fall back to its identity, the
        # demo's slice-state read in the carried form.
        path = plan_path(root)
        if path.is_file():
            gathered = si.split_plan(path.read_text(encoding="utf-8-sig", errors="replace"))[1]
            if gathered:
                idx = si.parse(gathered)
                door, job = _door_job(idx.get("door"), idx.get("job"))
    if not door and not job:
        return _fail(["slice plan: pass --door D or --job door.job."], error="no-address")
    code, _out, _err = _git(root, "rev-parse", "--git-dir")
    if code != 0:
        return _fail(["slice plan: session-plan.md is written in a git tree; this root is not one."],
                     error="not-a-git-tree")
    if not dry_run and not is_slice_worktree(root):
        return _fail(
            ["slice plan: refusing to write session-plan.md outside a slice worktree (run inside a worktree created by `gameright slice open`)."],
            error="not-a-worktree",
        )
    if dry_run:
        door_map, _prov, note = read_map_checkout(root)
        routes = _routes(root)
        problems = address_problems(root, door_map, routes, door, job)
        if note and door_map is None:
            problems.append(note)
        if problems:
            return _fail([f"slice plan: the address does not resolve against the carried map; nothing written:"]
                         + [f"- {p}" for p in problems], error="address-unresolved")
        text = render(root, "", door, job, area, mode, task, decides, run,
                      door_map, routes)  # type: ignore[arg-type]
        return _pass([f"dry-run: session-plan.md not written ({len(text.splitlines())} lines). "
                      f"door={door} job={door}.{job}" if job else
                      f"dry-run: session-plan.md not written ({len(text.splitlines())} lines). door={door}"],
                     dry_run=True)
    found, _action = ensure(root, door, job, area, mode, task, decides, run, refresh, clean)
    return found


def law_lines(text: str) -> list[str]:
    """The card's standing law: the kept half's header block,
    above the first kept head — the write disciplines the file
    teaches at the point of use. `start` prints it whole: in
    the demo's lived session the printed card was the protocol,
    denser than the doc that described it (GR #1358's runs,
    carry-preserve item 5), so a resume that prints only the
    identity has dropped the law the session works under."""
    head = text.split(MARKER, 1)[0]
    out: list[str] = []
    for ln in head.splitlines():
        if ln.startswith("## "):
            break
        if ln.strip():
            out.append(ln)
    return out


def plan(ctx) -> tuple[str, dict]:
    """Handler for ``gameright slice plan``."""
    args = ctx.args
    found = build_plan(
        _root(ctx), str(getattr(args, "door", "") or ""), str(getattr(args, "job", "") or ""),
        str(getattr(args, "area", "") or ""), str(getattr(args, "mode", "") or ""),
        str(getattr(args, "task", "") or ""), not bool(getattr(args, "no_decides", False)),
        str(getattr(args, "run", "") or ""), bool(getattr(args, "refresh", False)),
        bool(getattr(args, "clean", False)), bool(getattr(args, "dry_run", False)),
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields


def start(ctx) -> tuple[str, dict]:
    """Handler for ``gameright slice start``: the door card that
    opens a slice — seed the card in this worktree when it is
    missing; when it stands, print its standing law and its
    identity and write nothing."""
    args = ctx.args
    root = _root(ctx)
    door = str(getattr(args, "door", "") or "")
    job = str(getattr(args, "job", "") or "")
    task = str(getattr(args, "task", "") or "")
    if bool(getattr(args, "failed", False)):
        found = slicehandoff.run_failed(root)
        ctx.out.extend(found.lines)
        return found.status, found.fields
    if bool(getattr(args, "handoff", False)):
        found = slicehandoff.run_handoff(root, task, door)
        ctx.out.extend(found.lines)
        return found.status, found.fields
    if bool(getattr(args, "unit_done", False)):
        found = slicehandoff.run_unit_done(root, task, str(getattr(args, "unit", "") or ""))
        ctx.out.extend(found.lines)
        return found.status, found.fields
    from_handoff = str(getattr(args, "from_handoff", "") or "")
    from_task = str(getattr(args, "from_task", "") or "")
    if from_handoff or from_task:
        src = (
            (Path(from_handoff) if Path(from_handoff).is_absolute() else root / from_handoff)
            if from_handoff else slicehandoff._task_path(root, from_task)
        )
        found = slicehandoff.run_from_source(root, src)
        ctx.out.extend(found.lines)
        return found.status, found.fields
    path = plan_path(root)
    if path.is_file():
        text = path.read_text(encoding="utf-8-sig", errors="replace")
        gathered = si.split_plan(text)[1]
        if gathered:
            idx = si.parse(gathered)
            lines = slicemsg.start_card_lines(root, str(getattr(args, "mode", "") or "implement"))
            lines += [""] + law_lines(text)
            lines += ["", "session-plan.md stands; its identity:"]
            lines += [f"- {k}: {v}" for k, v in idx.identity]
            lines.append("Resume from it: `gameright slice expand --all` prints the packet whole (or `gameright slice expand` writes session-context.md).")
            ctx.out.extend(lines)
            return "PASS", {"state": "standing", "door": idx.get("door")}
    found = build_plan(
        root, door, job, str(getattr(args, "area", "") or ""),
        str(getattr(args, "mode", "") or ""), str(getattr(args, "task", "") or ""),
        not bool(getattr(args, "no_decides", False)), str(getattr(args, "run", "") or ""),
        False, False, False,
    )
    ctx.out.extend(found.lines)
    if found.status == "PASS" and path.is_file():
        text = path.read_text(encoding="utf-8-sig", errors="replace")
        idx = si.parse(si.split_plan(text)[1])
        ctx.out.extend([""] + slicemsg.start_card_lines(root, str(getattr(args, "mode", "") or "implement")))
        ctx.out.extend([""] + law_lines(text) + ["", "The card's identity:"])
        ctx.out.extend([f"- {k}: {v}" for k, v in idx.identity])
    return found.status, {**found.fields, "state": "seeded" if found.status == "PASS" else "refused"}

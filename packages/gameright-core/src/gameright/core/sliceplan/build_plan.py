from __future__ import annotations
from pathlib import Path
from .. import slicehandoff, sliceindex as si, slicemsg
from ..found import Found, _fail, _git, _pass, _root
from ..statusdoors import DoorMap, read_map_checkout
from .rel import MARKER, _door_job, _routes, address_problems, plan_path
from .seed import ensure, is_slice_worktree, render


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


def handoff(ctx) -> tuple[str, dict]:
    """Handler for ``gameright slice handoff`` (issue #1371): the
    survey handoff as its own instrument — the first run writes
    the skeleton with its Ledger, the second validates it (an
    unfilled Ledger refused with its sections named), stashes
    the survey session's edits, and prints the launcher
    (`slice open ... --prompt-file <handoff>`) and the stop.
    The same machinery the `slice start --handoff` mode carries."""
    args = ctx.args
    root = _root(ctx)
    door = str(getattr(args, "door", "") or "")
    job = str(getattr(args, "job", "") or "")
    door, job = _door_job(door, job)
    task = str(getattr(args, "task", "") or "")
    from_handoff = str(getattr(args, "from_handoff", "") or "")
    if from_handoff:
        src = Path(from_handoff) if Path(from_handoff).is_absolute() else root / from_handoff
        found = slicehandoff.run_from_source(root, src)
    else:
        found = slicehandoff.run_handoff(root, task, door)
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

"""``gameright slice open``: open a worktree for a slice and
seed its card.

The demo's ``slice.py open`` was its Build programme's
launcher — week branches, folder trust for one agent's
config, a chained gather (census §C1: deliberately not
carried, the lifecycle staying with the game repos). What
generalizes, and what this command is, is the act underneath
the programme: a fresh worktree standing for one door.job,
its session-plan card seeded from the carried map before any
work begins, and the packet built from the seed standing
beside it (``session-context.md``), so the session that
enters the worktree reads the card and the packet, not a
ritual. No week model, no branch ritual beyond the slice's
own branch, no agent config touched.

The card and the packet are per-worktree artefacts, not tree
content: open records both names in the repo's
``.git/info/exclude`` (the per-repo exclude git itself
provides — no tracked file is edited) when they are not
already excluded there.

A gather halt standing in the source tree
(``_logs/gather/halt``, written by ``slice adjust report
--halt``) refuses the launch, as the demo's open refused it:
the halt's reason is named, and nothing is created.
"""
from __future__ import annotations

from pathlib import Path

from . import sliceexpand, slicemsg, sliceplan
from .found import Found, _fail, _git, _pass, _root

EXCLUDE_NAMES = ("session-plan.md", "session-context.md")


def _exclude(root: Path) -> list[str]:
    """Record the card and packet names in the repo's
    info/exclude; returns the names it added."""
    code, common, _err = _git(root, "rev-parse", "--git-common-dir")
    if code != 0:
        return []
    git_dir = Path(common.strip())
    if not git_dir.is_absolute():
        git_dir = (root / git_dir).resolve()
    path = git_dir / "info" / "exclude"
    try:
        existing = path.read_text(encoding="utf-8-sig", errors="replace") if path.is_file() else ""
    except OSError:
        return []
    have = {ln.strip() for ln in existing.splitlines()}
    added = [name for name in EXCLUDE_NAMES if name not in have]
    if added:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, "a", encoding="utf-8") as fh:
                if existing and not existing.endswith("\n"):
                    fh.write("\n")
                for name in added:
                    fh.write(name + "\n")
        except OSError:
            return []
    return added


def build_open(root: Path, area: str, door: str, job: str, task: str,
               branch: str, path_arg: str, decides: bool, run: str,
               prompt_file: str = "") -> Found:
    area = (area or "").strip()
    if not area:
        return _fail(["slice open: an area names the slice (it names the worktree and the branch)."],
                     error="no-area")
    prompt: tuple[str, str] | None = None
    if prompt_file:
        ppath = Path(prompt_file).expanduser()
        if not ppath.is_absolute():
            ppath = root / ppath
        if not ppath.is_file():
            return _fail([f"slice open: --prompt-file names no standing file: {prompt_file}. "
                          "Nothing was created."],
                         error="no-prompt-file")
        prel = ppath.relative_to(root).as_posix() if ppath.is_relative_to(root) else str(ppath)
        prompt = (prel, ppath.read_text(encoding="utf-8-sig", errors="replace"))
    halt = root / "_logs" / "gather" / "halt"
    if halt.is_file():
        reason = halt.read_text(encoding="utf-8-sig", errors="replace").strip()
        return _fail([f"slice open: a gather halt stands in this tree — {reason or '(no reason recorded)'}",
                      "Nothing was created. The halt stands until its cause is settled and "
                      "_logs/gather/halt is removed."],
                     error="gather-halt")
    door, job = sliceplan._door_job(door, job)
    if not door and not job:
        return _fail(["slice open: pass --door D or --job door.job — the worktree is opened for an address."],
                     error="no-address")
    branch = branch or f"slice/{area}"
    target = Path(path_arg).expanduser().resolve() if path_arg else root.parent / f"{root.name}-{area}"
    if target.exists():
        return _fail([f"slice open: {target} already stands; nothing was created."], error="path-stands")
    door_map, _prov, note = sliceplan.read_map_checkout(root)
    routes = sliceplan._routes(root)
    problems = sliceplan.address_problems(root, door_map, routes, door, job)
    if note and door_map is None:
        problems.append(note)
    if problems:
        return _fail(
            ["slice open: the address does not resolve against the carried map; nothing was created:"]
            + [f"- {p}" for p in problems],
            error="address-unresolved",
        )
    code, _out, err = _git(root, "worktree", "add", "-b", branch, str(target), "HEAD")
    if code != 0:
        return _fail([f"slice open: git worktree add refused: {err.strip() or 'no reason given'}. "
                      "Nothing was created."], error="worktree-refused")
    found, _action = sliceplan.ensure(target, door, job, area, "", task, decides, run)
    if found.status == "FAIL":
        return _fail([f"slice open: the worktree stands at {target} on branch {branch}, "
                      "but its card was not seeded:"]
                     + [f"  {ln}" for ln in found.lines]
                     + ["The worktree is left standing for inspection; remove it with "
                        "`git worktree remove` when it is not wanted."],
                     error="seed-failed", worktree=str(target))
    packet = sliceexpand.build_expand(target, False, "session-context.md", [], sliceexpand.BUDGET)
    added = _exclude(root)
    lines = [f"worktree: {target}",
             f"branch: {branch}",
             "card: session-plan.md seeded from the carried map.",
             "packet: session-context.md written from the seed's index."
             if packet.status == "PASS" else
             "packet: session-context.md NOT written — the seed's index does not expand cleanly; "
             "`gameright slice expand --check` in the worktree names why."]
    if added:
        lines.append(f"exclude: {', '.join(added)} recorded in the repo's .git/info/exclude.")
    if prompt is not None:
        lines.append(f"prompt: {prompt[0]} carried as the first message.")
    lines.append("")
    lines.extend(slicemsg.open_first_message_lines(root, target, branch, door, job, task, packet.status == "PASS", prompt))
    return _pass(lines, worktree=str(target), branch=branch,
                 packet="written" if packet.status == "PASS" else "failed")


def open_slice(ctx) -> tuple[str, dict]:
    """Handler for ``gameright slice open``."""
    args = ctx.args
    found = build_open(
        _root(ctx), str(getattr(args, "area", "") or ""), str(getattr(args, "door", "") or ""),
        str(getattr(args, "job", "") or ""), str(getattr(args, "task", "") or ""),
        str(getattr(args, "branch", "") or ""), str(getattr(args, "path", "") or ""),
        not bool(getattr(args, "no_decides", False)), str(getattr(args, "run", "") or ""),
        str(getattr(args, "prompt_file", "") or ""),
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields

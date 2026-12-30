from __future__ import annotations
from datetime import date
from pathlib import Path
from .. import docio
from .. import roadmap_labels
from gameright.core import judge as _judge
from gameright.core.found import (
    Found,
    _action_result,
    _content_line,
    _fail,
    _folded_block,
    _gh,
    _gh_json,
    _gh_on_path,
    _git,
    _missing_root,
    _pass,
    github_stand_down,
    read_only_stand_down,
    read_routes,
)
from gameright.core.doclayout import tree_path
from .constants import ACTIONS, ROADMAP_REL, _Refused
from .derivation_lines import _derivation_line, _door_axis_line, _row_axis_line
from .derive import _derive, _stored_derivation
from .write_actions import _do_add, _do_set, _load, _require_valid
from .batch import _do_batch
from .derive_area import _do_capture
from .check import _do_check
from .diagnose import _do_diagnose
from .init_group import _do_group, _do_init
from .issues import _do_issues
from .list_show import _do_list, _do_show
from .milestones_action import _do_milestones
from .render_action import _do_render
from .sync import _do_sync
from .triage import _do_triage


# ---------------------------------------------------------------------------
# dispatch + handler
# ---------------------------------------------------------------------------


def build_roadmap(root: Path, action: str, opts: dict) -> Found:
    """Run one roadmap action against ``root``; refusals become FAILs."""
    if not root.is_dir():
        return _missing_root(root, "a roadmap tree")
    try:
        return _dispatch(root, action, opts)
    except (_Refused, docio.WriteError) as exc:
        return _fail([str(exc)], action=action, changed=0)


def _dispatch(root: Path, action: str, opts: dict) -> Found:
    # The posture gates (issue #944): the actions that read
    # or write the board on GitHub stand down by name under
    # a non-GitHub source-control posture, and the acting
    # actions stand down by name under the read-only
    # posture — their read forms (list, show, check,
    # diagnose) proceed, on the stored fallback the
    # derivation names. Diagnose is a read form only
    # without --fix: the fix form applies its remedies
    # (the render, the sync-stored render), so it stands
    # down with the acting actions (issue #1123).
    if action in ("issues", "sync", "milestones"):
        down = github_stand_down(
            root, f"The roadmap {action} action",
            "the action's read of the repo's issues and "
            "milestones on GitHub",
        )
        if down is not None:
            return Found(
                lines=down.lines, status=down.status,
                fields={**down.fields, "action": action, "changed": 0},
            )
    if action in (
        "init", "pillar", "milestone", "add", "set", "sync",
        "milestones", "batch", "render", "capture",
    ):
        down = read_only_stand_down(
            root, f"The roadmap {action} action", "its writes",
        )
        if down is not None:
            return Found(
                lines=down.lines, status=down.status,
                fields={**down.fields, "action": action, "changed": 0},
            )
    if action == "diagnose" and bool(opts.get("fix")):
        down = read_only_stand_down(
            root, "The roadmap diagnose action", "its fix's writes",
        )
        if down is not None:
            return Found(
                lines=down.lines, status=down.status,
                fields={**down.fields, "action": action, "changed": 0},
            )
    if action == "init":
        return _do_init(root, opts)
    if action not in ACTIONS:
        return _fail(
            [f"unknown roadmap action {action!r} (one of {', '.join(ACTIONS)})."],
            action=action, changed=0,
        )
    if not (tree_path(root, ROADMAP_REL)).is_file():
        return Found(
            lines=[
                f"No {ROADMAP_REL} under {root}.",
                "Run `gameright doc roadmap init` to start one.",
            ],
            fields={"count": 0},
        )
    if action == "pillar":
        return _do_group(root, opts, "pillar")
    if action == "milestone":
        return _do_group(root, opts, "milestone")
    if action == "add":
        return _do_add(root, opts)
    if action == "set":
        return _do_set(root, opts)
    if action == "sync":
        return _do_sync(root, opts)
    if action == "milestones":
        return _do_milestones(root, opts)
    _path, _before, rm = _load(root)
    if action in ("render", "list", "show", "issues", "batch", "diagnose", "capture"):
        _require_valid(rm)
    today = opts.get("today")
    if not isinstance(today, date):
        today = date.today()
    if action == "issues":
        return _do_issues(root, rm, opts)
    if action == "capture":
        return _do_capture(root, rm, opts)
    if action == "check":
        # The check never derives (#2843): it is a verdict on
        # a PR, and under the settled law
        # (design/decoupling-the-division.md) no verdict on
        # a PR reads main's generated state — the check sits
        # on the tree alone, its ground named in its output.
        return _do_check(root, rm, _stored_derivation(rm))
    # The generation actions derive item state from the board
    # (#260): list, show and render all work on the derived
    # roadmap when the board reads whole, and on the stored
    # fallback — named as such in the output — when it does not.
    d = _derive(root, rm, opts)
    if action == "diagnose":
        return _do_diagnose(root, rm, d, (_path, _before, rm), opts)
    if action == "batch":
        found = _do_batch(root, d, opts)
    elif action == "list":
        triage = str(opts.get("triage") or "")
        if triage:
            if triage not in roadmap_labels.FAMILIES + ("row", "door"):
                return _fail(
                    [
                        f"--triage is {triage!r}; a triage axis is "
                        "one of "
                        + ", ".join(
                            roadmap_labels.FAMILIES + ("row", "door")
                        )
                        + "."
                    ],
                    action=action, changed=0,
                )
            found = _do_triage(root, d, triage)
        else:
            found = _do_list(root, d, today, opts)
    elif action == "show":
        found = _do_show(d, str(opts.get("id") or ""), today)
    else:  # render
        found = _do_render(
            root, d.rm, d, (_path, _before, rm),
            sync_stored=bool(opts.get("sync_stored")),
        )
    cited_count = sum(1 for it in rm.items if it.cited_issues)
    note = _derivation_line(d, cited_count)
    if note:
        found.lines.append(note)
    if d.board_line:
        found.lines.append(d.board_line)
    row_line = _row_axis_line(d, cited_count)
    if row_line:
        found.lines.append(row_line)
    door_line = _door_axis_line(d, cited_count)
    if door_line:
        found.lines.append(door_line)
    return found


def roadmap(ctx) -> tuple[str, dict]:
    # The CLI flag is --subgroup (the CLI's --group is its phase-group
    # selector); the source field it writes is `group:`.
    action = str(getattr(ctx.args, "action", "") or "")
    identity = None
    if action == "check":
        # The judging-installs gate (issue #515): the roadmap check
        # is the wrapper-consumed verdict — DD's tools/roadmap_check.py
        # locates an install and gates on this command — so its
        # verdict names the install that produced it, and code no
        # installed distribution carries refuses before the check
        # runs instead of passing on nothing.
        identity = _judge.judge_for(__name__)
        if identity is None:
            refusal = _judge.unnamed_refusal(ctx.command, __name__)
            ctx.out.extend(refusal.lines)
            return refusal.status, {"action": action, **refusal.fields}
    status, fields = _action_result(
        ctx,
        build_roadmap,
        (
            "id", "title", "milestone", "pillar", "status", "needs", "want",
            "issue", "manual", "ahead", "repo", "mode", "stretch", "by",
            "dry_run",
            "sync_stored", "triage", "row", "fix", "all",
            "board_records", "board_records_out",
        ),
        aliases={"group": "subgroup"},
    )
    if identity is not None:
        fields = {**fields, **_judge.verdict_fields(identity)}
    return status, fields

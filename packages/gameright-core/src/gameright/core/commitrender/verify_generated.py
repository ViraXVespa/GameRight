from __future__ import annotations
import tempfile
from pathlib import Path
from ..ciform import CoupledForm, detect_ci_form
from ..cisetup import (
    ABSENT_DIGEST,
    BASELINE_RELS,
    COMMIT_EMAIL,
    COMMIT_NAME,
    RENDER_COMMANDS,
    render_invocation,
    render_toolset,
)
from ..found import Found, _git, _ignored_paths, _missing_root, _root, git_stand_down
from ..mergeregen import (
    ROUTES_REL,
    GeneratedSurface,
    _pattern_matches,
    surface_generated,
)
from .all import EXCLUDED_SURFACES
from .stale_report import _stale_report
from .triggered_surfaces import _triggered_surfaces, _verify_declared


def verify_generated(root: Path, changed: list[str] | None = None) -> Found:
    """The verify-only read over every generated surface
    (issue #1307): the committed files, checked against
    their sources, authoring nothing.

    With ``changed`` — a change set's paths, the scoped
    form (issue #1399) — the read renders only the
    surfaces the change triggers (:func:`_triggered_surfaces`)
    and names the rest as not triggered: a change can only
    stale a surface whose declared inputs or outputs it
    touches, so what the scoped read skips stands exactly
    as its last triggered verification left it. Without a
    change set the read stands as it always has, over
    every declared surface.

    For each surface the merge driver declares — the
    hook's own set, read through
    :func:`mergeregen.surface_generated` — the read stands
    a scratch worktree of the committed tree (HEAD), one
    per surface so each surface is judged against the
    judged tree alone and never against another surface's
    fresh render, renders the surface twice through the
    hook's own dispatch (the two passes standing on one
    board snapshot, the #1257 discipline), and compares
    the committed files against the settled render. The
    judged tree is never written; each scratch worktree is
    removed in the act.

    Each surface is judged in its own adjudicated form —
    the per-surface catches' forms, carried into the one
    read. A tree-input surface that still rides in a branch
    (the baselines, the workflows) standing behind its
    render fails the read, naming the surface and its
    stale paths; the publish-rendered surfaces (the
    registry, the code map, the roadmap, the showcase —
    GR #2027) are not judged at all: they render at the
    Pages publish, so their freshness is the publish
    act's read-back, and this read names them
    publish-rendered and renders nothing for them.
    design/routes.yaml is named the same way (GR #3064):
    the design database's render, whose drift
    design-render --check judges where a database
    stands. A
    declared output that does not stand in the judged
    tree at all is judged as a materialization, not a
    staleness (issue #1747): the unversioned instances —
    a baseline's folded JSON, the MCP catalogue, the
    rendered site — carry no committed copy to keep
    fresh, so the render's settle is their whole
    judgement, and the read names them materialized.
    A render that does not settle fails likewise, as a
    render defect; a render
    that refuses (the baselines derivation's beyond-claim
    refusal among them) fails with the refusal's own
    words — except the baselines derivation under a
    stood-down gate (issue #1943), whose render form
    reports the growth as a measurement and stands the
    surface as committed, and except the same derivation
    in this read's scoped (change) form (issue #2841):
    a refusal on the raise alone — every refused member's
    named species the raise, no member defect, unjudged
    or unverified — is adjudicated as measurement, the
    growth reported in the read's lines and the surface
    standing as committed, because banking is the weekly
    consolidation act's and a change read is not a
    landing. The roadmap's render takes the live board, an
    input outside the tree: standing behind the board
    this read rendered against is a regeneration note,
    never a failure — ``doc roadmap check``'s standing
    discipline — and a roadmap render that cannot
    complete (the board unreadable) leaves the surface
    named unverified, the check's degrade in the same
    form. In a coupled tree, a surface whose render an
    unconsumed toolset registers is not verified and is
    named (issue #826, the auto-render's rule carried to
    the read): the coupled install does not carry its
    command, so the read would judge the install, not
    the tree.
    """
    if not root.is_dir():
        return _missing_root(root, "a tree to verify the generated surfaces of")
    code, out, _err = _git(root, "rev-parse", "--show-toplevel")
    if code != 0:
        return Found(
            lines=[
                f"{root} is not inside a git working tree, so "
                "there is no committed state for the read to "
                "judge. Nothing was verified."
            ],
            status="FAIL",
            fields={"error": "not-a-git-tree"},
        )
    top = Path(out.strip())
    code, _out, _err = _git(top, "rev-parse", "--verify", "--quiet", "HEAD")
    if code != 0:
        return Found(
            lines=[
                "This tree has no committed state (HEAD does "
                "not resolve), so there are no committed files "
                "for the read to judge. Nothing was verified."
            ],
            status="FAIL",
            fields={"error": "no-committed-state"},
        )
    declared, problems = surface_generated(top)
    if problems:
        lines = [
            "The tree's generated surfaces could not be read, "
            "so nothing was verified:"
        ]
        lines += [f"  problem: {problem}" for problem in problems]
        return Found(
            lines=lines, status="FAIL", fields={"error": "surfaces-unreadable"}
        )
    excluded = [key for key in EXCLUDED_SURFACES if key in declared]
    for key in excluded:
        del declared[key]
    # The publish-rendered surfaces are not judged here
    # (GR #2027): CI checks conformance — the registry
    # definitions ride as ordinary code and are judged as
    # code — and the renders are the publish act's,
    # verified by its own read-back. Their outputs stand
    # unversioned, so no committed copy stands to be
    # judged; the surfaces are named, never rendered.
    merge_keys = [
        key for key, surface in declared.items() if surface.placement == "publish"
    ]
    for key in merge_keys:
        del declared[key]
    # design/routes.yaml is named in the same form
    # (GR #3064): it is the design database's render,
    # regenerated at landing — not a surface this read
    # renders or judges, and its drift is judged by
    # `gameright doc design-render --check` where a
    # database stands, never by a branch read demanding
    # the database in CI.
    routes_lines = (
        [
            "publish-rendered: design/routes.yaml — the "
            "design database's render, regenerated at "
            "landing by `gameright doc design-render`; "
            "this read judges nothing of it, and its "
            "drift is judged by `gameright doc "
            "design-render --check` where a database "
            "stands (GR #3064)."
        ]
        if (top / ROUTES_REL).is_file()
        else []
    )
    if not declared:
        lines = [
            "This tree carries no generated surface with a "
            "render, so there is nothing to verify."
        ]
        lines += [
            f"publish-rendered: the {key} surface — it "
            "renders at the Pages publish by `gameright "
            "setup merge-render`, so this read judges "
            "nothing of it (GR #2027)."
            for key in merge_keys
        ]
        lines += routes_lines
        return Found(
            lines=lines,
            status="PASS",
            fields={
                "verified": 0,
                "surfaces": "",
                "stale": "",
                "untriggered": "",
            },
        )

    # The coupled form's earning rule stands at the read
    # too (issue #826): a CLI render dispatches through
    # the installed registry, so a render whose command an
    # unconsumed toolset registers cannot run in the
    # coupled install — it is named not verified, never
    # failed on as though the tree were broken.
    form, _form_guards, _form_problems = detect_ci_form(top)
    skipped: list[str] = []
    if isinstance(form, CoupledForm):
        kept: dict[str, GeneratedSurface] = {}
        for key, surface in declared.items():
            if (
                key in RENDER_COMMANDS
                and render_toolset(key) not in form.packages
            ):
                skipped.append(key)
            else:
                kept[key] = surface
        declared = kept

    # The scoped form (issue #1399): handed a change set,
    # the read renders only the surfaces the change
    # triggers and names the rest as not triggered — a
    # surface the change cannot have staled stands as its
    # last triggered verification left it, and the read
    # says so rather than passing over it in silence.
    untriggered: list[str] = []
    if changed is not None:
        triggered = _triggered_surfaces(top, declared, changed)
        untriggered = [key for key in declared if key not in triggered]
        declared = {key: declared[key] for key in triggered}

    board_dir = tempfile.TemporaryDirectory(prefix="gameright-verify-board-")
    board_snapshot = (
        Path(board_dir.name) / "board-records.json" if "roadmap" in declared else None
    )
    report: list[str] = []
    stale: dict[str, list[str]] = {}
    _kind, _r0 = _verify_declared(top, declared, board_snapshot, board_dir, report, stale, changed)
    if _kind == "return":
        return _r0
    changed = _r0

    lines = list(report)
    for key in skipped:
        lines.append(
            f"not verified: the {key} surface — the tree's "
            f"coupling declaration does not consume "
            f"{render_toolset(key)}, the toolset that registers "
            f"`{render_invocation(key)}`, so the coupled install "
            "does not carry the command (issue #826). Its "
            "committed copy stands as it was."
        )
    for key in excluded:
        lines.append(
            f"The {key} surface stands outside the verified "
            "set (its retirement is graded on issue #1231) and "
            "was not rendered."
        )
    for key in merge_keys:
        lines.append(
            f"publish-rendered: the {key} surface — it "
            "renders at the Pages publish by `gameright "
            "setup merge-render`, so this read judges "
            "nothing of it; the publish act's read-back is "
            "its verdict (GR #2027)."
        )
    lines += routes_lines
    for key in untriggered:
        lines.append(
            f"not triggered: the {key} surface — this change "
            "touches none of its declared inputs or outputs, "
            "so the scoped read did not render it (issue "
            "#1399); its committed copy stands as its last "
            "triggered verification left it."
        )
    verified = [key for key in declared if key not in stale]
    _early = _stale_report(lines, stale, verified, untriggered)
    if _early is not None:
        return _early
    if changed is not None:
        lines.append(
            "Every generated surface this change touches has "
            "its committed files matching its settled render; "
            "the surfaces it does not touch stand named above "
            "as not triggered, unverified by this read by "
            "rule. Nothing was written to the judged tree; "
            "the scratch worktrees were removed."
        )
    else:
        lines.append(
            "Every declared generated surface's committed files "
            "match their settled render. Nothing was written to "
            "the judged tree; the scratch worktrees were removed."
        )
    return Found(
        lines=lines,
        status="PASS",
        fields={
            "verified": len(verified),
            "surfaces": ",".join(verified),
            "stale": "",
            "untriggered": ",".join(untriggered),
        },
    )

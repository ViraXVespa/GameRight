from __future__ import annotations
from pathlib import Path
from .. import docio
from .. import roadmap_diagnose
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
from .derive import Derivation, _derive
from .model import Roadmap
from .divergence import _derived_divergence, _stored_divergence
from .check import _do_check
from .render_action import _do_render
from .freshness import _freshness
from .write_actions import _load


def _blind_check(root: Path, rm: Roadmap) -> Found:
    """The check as the board-blind judge (CI) reads it: the
    surfaces compared against the source as stored, the
    derivation never attempted — constructed in-process, so
    the judge's read is reproduced by construction rather
    than by hiding `gh` from the shell."""
    blind = Derivation(
        rm=rm, live=False, note="the board-blind judge reads no board"
    )
    return _do_check(root, rm, blind)


def _diagnose_pass(
    root: Path, rm: Roadmap, d: Derivation,
) -> tuple[list[str], str, dict, dict]:
    """One diagnosis over the tree as it stands: the check
    under both judges, each judge's freshness read (the
    surfaces behind or missing on that judge's own basis,
    causes named), the divergence read, and the composed
    report (`roadmap_diagnose.compose`). When the board
    could not be read the two judges are the same judge, and
    the composed report says so. The returned dict carries
    the composition's working parts (the problems, the
    divergence, each judge's freshness) for the fix flow."""
    derived_found = _do_check(root, rm, d)
    blind_found = (
        _blind_check(root, rm) if d.live else derived_found
    )
    parts = {
        "problems": roadmap_diagnose.problems_of(derived_found),
        "divergence": _stored_divergence(d, rm),
        "derived": _derived_divergence(d, rm),
        "derived_freshness": _freshness(root, rm, d.rm, d.live),
        "blind_freshness": _freshness(root, rm, rm, False),
    }
    lines, status, fields = roadmap_diagnose.compose(
        live=d.live,
        note=d.note,
        cited=any(it.cited_issues for it in rm.items),
        derived_status=derived_found.status,
        derived_problems=parts["problems"],
        blind_status=blind_found.status,
        blind_problem_count=int(blind_found.fields.get("problems", 0)),
        divergence=parts["divergence"],
        derived=parts["derived"],
        derived_freshness=parts["derived_freshness"],
        blind_freshness=parts["blind_freshness"],
    )
    return lines, status, fields, parts


def _do_diagnose(
    root: Path,
    rm: Roadmap,
    d: Derivation,
    stored: tuple[Path, docio.TextFile, Roadmap],
    opts: dict,
) -> Found:
    """`diagnose` (#726, re-grounded by #733): the reading
    the retired read-roadmap-staleness skill carried as
    prose, performed as machinery — the check under both
    judges, each surface's freshness named on its judge's
    own basis with its cause, the divergence listed with
    its sync remedy, and the landing regeneration named as
    the freshness remedy no change owes. Read-only without
    `--fix`; with it, the remedies this command performs
    (the render, and `render --sync-stored` for a
    divergence) are applied and both judges re-run over the
    fixed tree, their after verdicts composing the second
    half of the report. Freshness alone never blocks the
    fix: a surface behind on either judge's basis is the
    render's to refresh here, or the landing regeneration's
    if it is left standing."""
    lines, status, fields, parts = _diagnose_pass(root, rm, d)
    if not bool(opts.get("fix")):
        return Found(lines=lines, status=status, fields=fields)
    divergence = parts["divergence"]
    if not roadmap_diagnose.fixable(
        divergence,
        parts["derived_freshness"],
        parts["blind_freshness"],
        parts["problems"],
    ):
        if parts["problems"]:
            lines.append(
                "fix: nothing applied — the problem(s) standing "
                "are authored-source defects, not freshness this "
                "command remedies"
            )
        else:
            lines.append(
                "fix: nothing to apply — no remedy this command "
                "performs is owed"
            )
        return Found(lines=lines, status=status, fields=fields)
    rendered = _do_render(
        root, d.rm, d, stored, sync_stored=bool(divergence)
    )
    lines.append(
        "fix: applied `gameright doc roadmap render"
        + (" --sync-stored" if divergence else "")
        + "`:"
    )
    lines += rendered.lines
    _path2, _before2, rm2 = _load(root)
    d2 = _derive(root, rm2, opts)
    lines2, status2, fields2, _causes2 = _diagnose_pass(root, rm2, d2)
    lines.append("after the fix:")
    lines += lines2
    return Found(
        lines=lines,
        status=status2,
        fields={**fields2, "changed": int(rendered.fields.get("changed", 0))},
    )

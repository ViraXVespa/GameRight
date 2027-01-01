from __future__ import annotations
from pathlib import Path
from .. import docio
from .. import roadmap_doors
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
from .constants import BADGE_REL, BEGIN, DOC_REL, END, README_REL
from .derive import Derivation
from .model import Roadmap
from .derived_state import _counts
from .derivation_lines import (
    _derivation_line,
    _door_axis_line,
    _ground_line,
    _row_axis_line,
)
from .divergence import _derived_divergence, _derived_lines
from .freshness import _freshness, _regen_note
from .evidence import _load_join
from .render_readme import _pen_phrase, _pen_split
from .write_actions import _problems_found
from .render_doc import _readme_span
from .validate import citation_problems, roadmap_problems


def _do_check(root: Path, rm: Roadmap, d: Derivation) -> Found:
    """`check`: the format is valid, every item's state has a
    source (citation or manual mark), and the surface files
    standing in the checkout are readable. The README's
    markers are stated, never judged: a markerless README
    has retired its block (GR #2027), and a verdict keyed
    on the rendered surfaces standing in the checkout
    would judge the operator's local residue, not the
    tree (GR #3037). The rendered surfaces' freshness is
    REPORTED, never judged (#733): each behind-or-missing
    surface earns a regeneration note on the sitting judge's
    own basis, with its cause when the judge's basis carries
    one (#563), per `_regen_note` — the surfaces are derived
    content, and their freshness is the landing
    regeneration's office, not this change's defect.
    A stated state (#757) is named with its
    stated evidence, never judged: it is standing by design on
    both judges' bases, since the board-blind judge reads
    the same stored status the derivation honors.
    The check action itself sits on the grounded sitting
    (#2843, `_stored_derivation`): its ground is the tree,
    its verdict whole on that ground — PASS, or FAIL on the
    source's own problems — and no board read stands in it,
    so neither the unreadable-read form nor the
    zero-derivation form can arise in it. The INFO
    degradation below serves the remaining sittings (the
    board-reading judge within `diagnose`, whose derivation
    may not run): never a silent PASS over unread reality,
    never a FAIL for being offline."""
    problems = roadmap_problems(rm)
    problems += citation_problems(rm)
    # The declared row→door join, checked like the code-map
    # (#469) — but only once the tree declares one: a tree
    # with no join declaration has taken no decision the
    # check could judge, so its rows earn no problems here.
    join, _join_doors = _load_join(root)
    if join is not None and join.declared:
        problems += roadmap_doors.join_problem_lines(join)
    eff = d.rm
    cited = sum(1 for it in rm.items if it.cited_issues)
    readme_path = root / README_REL
    readme_text: str | None = None
    if readme_path.is_file():
        try:
            readme_text = docio.read_text(readme_path).text
        except (OSError, UnicodeDecodeError):
            problems.append(f"{README_REL} is not readable UTF-8 text")
    span = _readme_span(readme_text) if readme_text is not None else None
    doc_path = root / DOC_REL
    doc_exists = doc_path.is_file()
    badge_path = root / BADGE_REL
    badge_exists = badge_path.is_file()
    if doc_exists:
        try:
            docio.read_text(doc_path)
        except (OSError, UnicodeDecodeError):
            problems.append(f"{DOC_REL} is not readable UTF-8 text")
    if badge_exists:
        try:
            docio.read_text(badge_path)
        except (OSError, UnicodeDecodeError):
            problems.append(f"{BADGE_REL} is not readable UTF-8 text")
    markers_note: str | None = None
    if span is None and (doc_exists or badge_exists):
        # The markers' absence is authored content standing
        # in the tree: a markerless README has retired its
        # block (GR #2027) and the render writes the document
        # and the badge alone. Stated, never judged (GR
        # #3037): the leg this replaces fired only when a
        # rendered surface stood in the checkout, so the
        # same tree passed before a render and failed after
        # one — a verdict on the operator's local residue,
        # not on the tree.
        markers_note = (
            f"{README_REL} has no {BEGIN} ... {END} block — stated, "
            "not judged: the block stands retired on a markerless "
            "README (GR #2027), and no verdict keys on the rendered "
            "surfaces standing in the checkout (GR #3037)"
        )
    # The freshness basis: the derived state when the board
    # was read, the stored state otherwise — and on the
    # grounded sitting the stored state IS the basis, so a
    # behind surface attributes on it (the SOURCE cause:
    # it disagrees with the source as stored), never to a
    # board this judge does not read.
    freshness = _freshness(root, rm, eff, d.live or d.grounded)
    notes = [
        _regen_note(subject, state, cause)
        for subject, state, cause in freshness
        if state != "current"
    ]
    if problems:
        found = _problems_found(problems, rm)
        found.fields["regen"] = len(notes)
        found.lines += notes
        if markers_note:
            found.lines.append(markers_note)
        if d.grounded:
            found.lines.append(_ground_line())
        elif not d.live and cited:
            found.lines.append(
                "the derivation pass did not run: " + d.note
                + " — the rendered surfaces were compared against "
                "the source's stored status (source-state, "
                "UNMEASURED against the board)"
            )
        return found
    done, total = _counts(eff.counted_items())
    pen, pen_done = _pen_split(eff)
    lines = [
        f"roadmap ok: {len(rm.groups())} {rm.group_noun}(s), "
        f"{total} item(s), {done} done"
    ]
    if pen or pen_done:
        lines[0] += _pen_phrase(pen, pen_done, ", ")
    stretch = eff.stretch_items()
    if stretch and not eff.stretch_phase():
        lines[0] += f", {len(stretch)} stretch beyond the plan"
    lines += notes
    if markers_note:
        lines.append(markers_note)
    note = _derivation_line(d, cited)
    if note:
        lines.append(note)
    elif d.grounded:
        # The ground is named even when nothing is cited:
        # every check names its ground (design/prove.md),
        # cited or not.
        lines.append(_ground_line())
    derived = _derived_divergence(d, rm)
    if derived:
        lines.append(
            f"{len(derived)} stated state(s) stand "
            "ahead of the board on their stated evidence "
            "(standing, named, not a defect):"
        )
        lines += _derived_lines(derived)
    row_line = _row_axis_line(d, cited)
    if row_line:
        lines.append(row_line)
    door_line = _door_axis_line(d, cited)
    if door_line:
        lines.append(door_line)
    if span is None and not doc_exists and not badge_exists:
        lines.append("not rendered yet (no README markers, no ROADMAP.md)")
    fields = dict(
        milestones=len(rm.milestones), items=total, done=done, pen=pen,
        pen_done=pen_done, problems=0, regen=len(notes),
        derived=len(derived),
    )
    if not d.live and cited and not d.grounded:
        return Found(lines=lines, status="INFO", fields=fields)
    return _pass(lines, **fields)

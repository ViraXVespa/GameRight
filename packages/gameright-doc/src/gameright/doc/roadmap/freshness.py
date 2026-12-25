from __future__ import annotations
from pathlib import Path
from .. import docio
from .. import roadmap_diagnose
from .constants import BADGE_REL, BEGIN, DOC_REL, END, README_REL
from .model import Roadmap
from .render_doc import _doc_current, _readme_span, roadmap_doc
from .render_readme import badge_text, readme_block


def _freshness(
    root: Path, rm: Roadmap, eff: Roadmap, live: bool
) -> list[tuple[str, str, str | None]]:
    """The rendered surfaces' freshness under one judge: a
    list of (subject, state, cause) for every surface that
    stands or is owed — state "current", "behind" or
    "missing"; cause the #563 vocabulary
    (``roadmap_diagnose.BOARD`` / ``roadmap_diagnose.SOURCE``)
    when the derivation ran and the surface is behind, else
    None. Computed against ``eff`` — the state the sitting
    judge reads (the board's derived state live, the stored
    fallback when the board could not be read) — with the
    stored render as the second comparison that separates
    the causes: a surface that still agrees with the source
    as stored is behind only against board state; one that
    disagrees with the source itself was left behind by the
    branch's own source changes. A surface file that cannot
    be read earns no entry here — the check names it as a
    problem instead: a file that cannot be read cannot be
    pronounced behind. Empty when no surface stands and no
    README span stands (the not-rendered-yet tree)."""
    out: list[tuple[str, str, str | None]] = []
    readme_path = root / README_REL
    readme_text: str | None = None
    if readme_path.is_file():
        try:
            readme_text = docio.read_text(readme_path).text
        except (OSError, UnicodeDecodeError):
            readme_text = None
    span = _readme_span(readme_text) if readme_text is not None else None
    doc_path = root / DOC_REL
    badge_path = root / BADGE_REL
    if span is None and not doc_path.is_file() and not badge_path.is_file():
        return out

    def cause_of(agrees_stored: bool) -> str | None:
        if not live:
            return None
        return roadmap_diagnose.BOARD if agrees_stored else roadmap_diagnose.SOURCE

    if not doc_path.is_file():
        out.append((DOC_REL, "missing", None))
    else:
        try:
            current = docio.read_text(doc_path).text
        except (OSError, UnicodeDecodeError):
            current = None
        if current is not None:
            if _doc_current(current, roadmap_doc(eff)):
                out.append((DOC_REL, "current", None))
            else:
                out.append((
                    DOC_REL, "behind",
                    cause_of(_doc_current(current, roadmap_doc(rm))),
                ))
    if not badge_path.is_file():
        out.append((BADGE_REL, "missing", None))
    else:
        try:
            current_badge = docio.read_text(badge_path).text
        except (OSError, UnicodeDecodeError):
            current_badge = None
        if current_badge is not None:
            if current_badge == badge_text(eff):
                out.append((BADGE_REL, "current", None))
            else:
                out.append((
                    BADGE_REL, "behind",
                    cause_of(current_badge == badge_text(rm)),
                ))
    if span is not None:
        assert readme_text is not None
        want = "\n".join([BEGIN, readme_block(eff), END])
        if readme_text[span[0]:span[1]] == want:
            out.append((f"{README_REL} roadmap block", "current", None))
        else:
            stored_want = "\n".join([BEGIN, readme_block(rm), END])
            out.append((
                f"{README_REL} roadmap block", "behind",
                cause_of(readme_text[span[0]:span[1]] == stored_want),
            ))
    return out


def _regen_note(subject: str, state: str, cause: str | None) -> str:
    """The regeneration note a behind-or-missing surface earns
    on the check's output (#733): the surface is derived
    content, so its freshness is the landing regeneration's
    office — the note names the surface, the basis this judge
    read it on, and its cause when the derivation ran, and
    states plainly that no hand-render is owed in the change.
    A surface behind only against board state is not even the
    regeneration's to refresh: the landing regeneration
    renders on the stored basis and leaves it standing — the
    lag is the stored statuses', and the sync bridge is its
    remedy."""
    if state == "missing":
        return (
            f"{subject} is not rendered: the landing "
            "regeneration (the auto-render) writes it — a "
            "missing derived surface is the regeneration's "
            "input, not this change's defect"
        )
    if cause == roadmap_diagnose.BOARD:
        return (
            f"{subject} is behind the board's derived state "
            "— it still agrees with the source as stored (the "
            "board moved since the render), so the landing "
            "regeneration, which renders on the stored basis, "
            "leaves it standing: the lag is the stored "
            "statuses', and `gameright doc roadmap render "
            "--sync-stored` (or `sync`) is the bridge — no "
            "hand-render is owed in this change"
        )
    if cause == roadmap_diagnose.SOURCE:
        return (
            f"{subject} is behind the source as stored — "
            "this change's own source edits left it behind: "
            "the landing regeneration (the auto-render) "
            "refreshes it on the stored basis — no "
            "hand-render is owed in this change"
        )
    return (
        f"{subject} is behind the source as stored "
        "(source-state, UNMEASURED against the board): the "
        "landing regeneration (the auto-render) refreshes "
        "it — no hand-render is owed in this change"
    )

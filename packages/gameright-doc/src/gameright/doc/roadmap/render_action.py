from __future__ import annotations
from pathlib import Path
from .. import docio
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
from .constants import BADGE_REL, BEGIN, DOC_REL, END, README_REL, ROADMAP_REL, _Refused
from .derive import Derivation
from .model import Roadmap
from .divergence import _derived_divergence, _derived_lines, _stored_divergence
from .render_doc import _doc_current, _readme_span, roadmap_doc
from .edits_fields import _set_field, _shift_positions
from .render_readme import badge_text, readme_block


def _readme(root: Path) -> tuple[Path, docio.TextFile]:
    path = root / README_REL
    if not path.is_file():
        raise _Refused(f"no {README_REL} under {root}; render needs the README's roadmap markers.")
    try:
        return path, docio.read_text(path)
    except (OSError, UnicodeDecodeError):
        raise _Refused(f"{README_REL} is not readable UTF-8 text; refusing to edit it.") from None


def _do_render(
    root: Path,
    rm: Roadmap,
    d: Derivation | None = None,
    stored: tuple[Path, docio.TextFile, Roadmap] | None = None,
    sync_stored: bool = False,
) -> Found:
    """`render`: regenerate the surfaces from the effective
    roadmap. The divergence the render creates is named on
    its own output (#613): when the board was read and an
    item's derived state differs from the status the source
    stores, the render lists the item with both states —
    because the landing regeneration renders on the STORED
    basis, and a silently divergent render would leave it to
    re-render these surfaces from the stored statuses with
    no word spoken; the divergence is named here, at the
    decision point, instead. `--sync-stored` closes the
    divergence at the same render:
    the derived statuses are written into the source through
    the in-place edit machinery, each change named, so the
    source both judges read stores the states the surfaces
    carry. Without the flag the source is never written —
    derivation stays computed at generation, and the warning
    is the whole intervention. A stated state (#757) is
    named apart, with its stated evidence: the render
    publishes the item's stored status by design, and no
    sync — flagged or not — moves a stored status for it."""
    readme_path, readme = _readme(root)
    span = _readme_span(readme.text)
    # The README block is a committed copy of this render
    # inside an authored file: a tree that keeps its markers
    # is served the block, and a tree whose README carries
    # none has retired its own (GR #2027 — this tree's form,
    # the block replaced by pointer prose to the published
    # roadmap) — the render then writes the document and
    # the badge alone, and says the block stood down.
    new_readme = readme.text
    if span is not None:
        block = "\n".join([BEGIN, readme_block(rm), END])
        new_readme = readme.text[:span[0]] + block + readme.text[span[1]:]
    doc_path = root / DOC_REL
    doc_before: docio.TextFile | None = None
    if doc_path.is_file():
        try:
            doc_before = docio.read_text(doc_path)
        except (OSError, UnicodeDecodeError):
            raise _Refused(f"{DOC_REL} is not readable UTF-8 text; refusing to overwrite it.") from None
    doc_text = roadmap_doc(rm)
    badge_path = root / BADGE_REL
    badge_before: docio.TextFile | None = None
    if badge_path.is_file():
        try:
            badge_before = docio.read_text(badge_path)
        except (OSError, UnicodeDecodeError):
            raise _Refused(f"{BADGE_REL} is not readable UTF-8 text; refusing to overwrite it.") from None
    badge = badge_text(rm)
    divergence = _stored_divergence(d, stored[2] if stored else None)
    derived = _derived_divergence(
        d, stored[2] if stored else None
    )
    stored_lines: list[str] = []
    if sync_stored and divergence and stored is not None:
        # The source write is computed in memory first, through
        # the same in-place machinery as set/sync, so a refusal
        # anywhere above has written nothing and a failure here
        # precedes every file write below.
        src_path, src_before, stored_rm = stored
        src_lines = src_before.text.split("\n")
        for iid, old, new in divergence:
            stored_it = stored_rm.item_by_id(iid)
            assert stored_it is not None
            _did, splice = _set_field(src_lines, stored_it, "status", new)
            if splice is not None:
                _shift_positions(stored_rm, splice[0], splice[1], stored_it)
            stored_lines.append(
                f"- item {iid}: status {old} -> {new} "
                "(derived from the board; brought along by "
                "render --sync-stored)"
            )
        docio.write_text(
            src_path, "\n".join(src_lines),
            eol=src_before.eol, bom=src_before.bom,
        )
    changed = 0
    lines: list[str] = []
    if stored_lines:
        changed += 1
    if new_readme != readme.text:
        docio.write_text(readme_path, new_readme, eol=readme.eol, bom=readme.bom)
        changed += 1
        lines.append(f"{README_REL}: roadmap block refreshed")
    elif span is None:
        lines.append(
            f"{README_REL}: no roadmap block stands in this "
            "tree — the block stands retired, the document "
            "and the badge render alone"
        )
    else:
        lines.append(f"{README_REL}: roadmap block already current")
    if doc_before is None or not _doc_current(doc_before.text, doc_text):
        docio.write_text(
            doc_path, doc_text,
            eol=doc_before.eol if doc_before else "\n",
            bom=doc_before.bom if doc_before else False,
        )
        changed += 1
        lines.append(f"{DOC_REL}: {'written' if doc_before is None else 'refreshed'}")
    else:
        lines.append(f"{DOC_REL}: already current")
    if badge_before is None or badge_before.text != badge:
        docio.write_text(
            badge_path, badge,
            eol=badge_before.eol if badge_before else "\n",
            bom=badge_before.bom if badge_before else False,
        )
        changed += 1
        lines.append(f"{BADGE_REL}: {'written' if badge_before is None else 'refreshed'}")
    else:
        lines.append(f"{BADGE_REL}: already current")
    if sync_stored:
        if stored_lines:
            lines.append(
                f"{ROADMAP_REL}: stored statuses brought along "
                "with the render — the source now stores the "
                "states the surfaces carry:"
            )
            lines += stored_lines
        elif d is not None and not d.live:
            lines.append(
                "--sync-stored brought nothing along: the board "
                "could not be read, so no derived states exist "
                "to store — the source stands as stored"
            )
        elif derived:
            lines.append(
                "--sync-stored had nothing to bring along: "
                "every cited item's stored status already "
                "agrees with the board, or stands ahead of "
                "it on its `ahead:` stated evidence — a "
                "stated state is not synced, it stands "
                "on its mark (the stated item(s) are "
                "listed below)"
            )
        else:
            lines.append(
                "--sync-stored had nothing to bring along: "
                "every cited item's stored status already "
                "agrees with the board"
            )
    elif divergence:
        lines.append(
            f"this render leaves {len(divergence)} stored "
            "status(es) behind: the surfaces carry the board's "
            "derived states, but the source still stores the "
            "old ones — the landing regeneration renders on "
            "the stored basis, so the surfaces it lands will "
            "be re-rendered from the stored statuses until "
            "the stored statuses are brought along:"
        )
        lines += [
            f"- item {iid}: stored '{old}' -> derived '{new}'"
            for iid, old, new in divergence
        ]
        lines.append(
            "bring the stored statuses along with `gameright "
            "doc roadmap render --sync-stored`, or set them by "
            "hand with `gameright doc roadmap set` — or leave "
            "them: the check names the divergence, it does "
            "not fail it"
        )
    if derived:
        lines.append(
            f"this render carries {len(derived)} "
            "stated state(s) standing ahead of the "
            "board: the surfaces publish each item's stored "
            "status, which stands on the evidence its "
            "`ahead:` mark names — a stated state is "
            "not a divergence to sync, and no stored status "
            "moves for it:"
        )
        lines += _derived_lines(derived)
    return _pass(lines, changed=changed)

from __future__ import annotations
from pathlib import Path
from .. import roadmap_doors
from .. import roadmap_labels
from .. import roadmap_milestones
from .. import roadmap_rows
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
from .constants import CODEMAP_REL
from .model import Roadmap
from .issues_axes import _citation_what, _milestone_claims, _read_milestones, _taxonomy_sweep, _whole_citations
from .board_claims import _claimed_by_citation, _claimed_by_issue, _derived_status
from .evidence import _door_evidence, _load_codemap, _load_doors, _read_closing_prs, _row_evidence
from .board_read import _group_label_prefix, _issues_info, _read_universe


def _label_drift(
    rm: Roadmap, known: dict, claimed: dict, claimed_any: set,
    prefix: str, noun: str,
) -> tuple[list[tuple[str, str | None]], list[str], list[tuple[str, str | None]]]:
    """The label drift in three sections, in the read's
    standing order: the group-label lines (an issue carrying a
    group label no item claims), the taxonomy lines (an issue
    carrying a lane:/desk:/state: label no item claims), and
    the mismatch lines (a claimed issue whose labels disagree
    with its item's standing). The group-label and mismatch
    lines carry their attribution — the declared group id they
    belong to, or None where they name no declared group (an
    undeclared label, a holding-pen item); the taxonomy lines
    name no group by construction and stand unattributed."""
    declared = {g.id for g in rm.groups()}
    label_lines: list[tuple[str, str | None]] = []
    for num in sorted(known):
        rec = known[num]
        if num in claimed_any:
            continue
        for lab in sorted(
            name for name in rec["labels"]
            if name.startswith(prefix)
        ):
            gid = lab[len(prefix):]
            title = f" ({rec['title']})" if rec["title"] else ""
            if gid in declared:
                label_lines.append((
                    f"issue #{num}{title} carries {lab} but no roadmap item "
                    f"claims it — name it in the item it tracks "
                    f"(`issue: {num}`), or drop the label",
                    gid,
                ))
            else:
                label_lines.append((
                    f"issue #{num}{title} carries {lab}, a {noun} the "
                    "roadmap does not declare, and no roadmap item claims it",
                    None,
                ))
    # Taxonomy labels on unclaimed issues, by family (#465):
    # the holding-pen report HQ's backfill consumes — an issue
    # carrying lane:/desk:/state: that no item claims is work
    # the roadmap has not taken up, whatever group labels it
    # also carries (those are reported above).
    taxonomy_lines: list[str] = []
    for num in sorted(known):
        if num in claimed_any:
            continue
        rec = known[num]
        title = f" ({rec['title']})" if rec["title"] else ""
        for family, value in roadmap_labels.taxonomy_labels(rec["labels"]):
            taxonomy_lines.append(
                f"issue #{num}{title} carries {family}:{value} but "
                "no roadmap item claims it — cite it from the item "
                "it tracks (`issue: "
                f"{num}`), or drop the label"
            )
    mismatch_lines: list[tuple[str, str | None]] = []
    for num in sorted(claimed):
        it = claimed[num]
        rec = known.get(num)
        if rec is None:
            continue
        glabels = sorted(
            name for name in rec["labels"]
            if name.startswith(prefix)
        )
        gid = rm.group_id_of(it)
        attrib = gid if gid in declared else None
        if gid:
            want_label = f"{prefix}{gid}"
            if want_label not in rec["labels"]:
                others = [name for name in glabels if name != want_label]
                if others:
                    mismatch_lines.append((
                        f"item {it.id} names issue #{num}, which carries "
                        f"{others[0]} but not {want_label} — relabel the "
                        "issue, or move the item",
                        attrib,
                    ))
                else:
                    mismatch_lines.append((
                        f"item {it.id} names issue #{num}, which does not "
                        f"carry {want_label} — label the issue, or clear "
                        "the item's `issue:`",
                        attrib,
                    ))
        else:
            for lab in glabels:
                mismatch_lines.append((
                    f"issue #{num} carries {lab} but item {it.id} sits in "
                    f"the holding pen — assign the item to that {noun}, "
                    "or drop the label",
                    attrib,
                ))
    return label_lines, taxonomy_lines, mismatch_lines


def _state_drift(
    rm: Roadmap, known: dict, unreadable,
) -> tuple[list[tuple[str, str | None]], list[tuple[str, str | None]]]:
    """The state drift in two sections: the state lines (an
    item's derived state against its stored fallback) and the
    label-layer lines (the #465 reconciliation over the same
    citations). Each line carries its attribution — the
    declared group id its item stands in, or None where the
    item stands in no declared group."""
    declared = {g.id for g in rm.groups()}

    def attrib(it) -> str | None:
        gid = rm.group_id_of(it)
        return gid if gid in declared else None

    state_lines: list[tuple[str, str | None]] = []
    # State agreement, judged per item over its WHOLE citation —
    # the field's numbers and the "also cites" prose alike. An
    # item derives done only when every cited issue is closed, so
    # judging per issue would name drift that is not there (one
    # closed citation of several) and miss the open also-cited
    # issue that keeps a stored-done item from deriving done.
    for it, cited, states in _whole_citations(rm, known, unreadable):
        derived = _derived_status(states)
        if derived == "done" and it.status != "done":
            if len(cited) == 1:
                who = f"issue #{cited[0]} is closed"
            else:
                names = ", ".join(f"#{n}" for n in cited)
                who = f"issues {names} are closed"
            state_lines.append((
                f"{who}, so item {it.id} derives done, "
                f"but the source stores {it.status} — the stored status "
                "is only the offline fallback now; `sync` pulls it "
                "forward, and generation derives live either way",
                attrib(it),
            ))
        elif derived != "done" and it.status == "done":
            open_num = next(
                n for n in cited if known[n]["state"] != "CLOSED"
            )
            state_lines.append((
                f"item {it.id} derives not-done from issue #{open_num}, "
                "which is still open, but the source stores done — "
                "close the issue, or correct the stored fallback",
                attrib(it),
            ))
    # The label layer, judged per item over its whole citation
    # (#465): disputed families, partially labelled citations,
    # and `state:` labels the board's derivation contradicts.
    layer_lines: list[tuple[str, str | None]] = []
    for it, cited, states in _whole_citations(rm, known, unreadable):
        label_sets = [known[n]["labels"] for n in cited]
        labs = roadmap_labels.item_labels(
            label_sets, cited, _derived_status(states), it.needs
        )
        for line in roadmap_labels.reconciliation_lines(
            it.id, cited, label_sets, _derived_status(states), labs
        ):
            layer_lines.append((line, attrib(it)))
    return state_lines, layer_lines



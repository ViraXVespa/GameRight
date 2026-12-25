from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
from ..statuspacket import _iso


PROVENANCE = (
    "the source records read at {at}: {files}; every "
    "figure extracted from that one read of each file — "
    "the records are verified, never edited"
)


def compute_section(
    sources: list[dict],
    claims: list[dict],
    malformed: list[dict],
    claims_problem: str,
    moment: datetime,
) -> dict:
    """The check's section over its reads: one record
    per source (``{"path", "figures", "problem"}``, a
    problem naming the source that could not be read),
    the claims and their malformed lines, and the
    claims file's own problem when it could not be
    read. Claims are judged against the extracted
    figures: a mismatch, an unmatched name, an
    ambiguous name — each a disagreement, named. The
    state is ``unverified`` when any source went
    unread, yielded no figures, or the claims file
    could not be read; ``disagreed`` when any
    disagreement stands; ``agree`` when claims were
    supplied and all match; ``extracted`` when none
    were."""
    figures: list[dict] = []
    disagreements: list[dict] = list(malformed)
    any_unread = bool(claims_problem)
    for source in sources:
        if source.get("problem"):
            any_unread = True
            continue
        if not source["figures"]:
            any_unread = True
        for own in source.get("self_disagreements", []):
            disagreements.append(
                {
                    "kind": own["kind"],
                    "detail": f"{source['path']}: {own['detail']}",
                }
            )
        for figure in source["figures"]:
            figures.append({**figure, "source": source["path"]})
    for claim in claims:
        named = claim["name"]
        candidates = [
            figure
            for figure in figures
            if figure["name"] == named
            and (
                not claim["file"]
                or Path(figure["source"]).name == claim["file"]
            )
        ]
        if not candidates:
            disagreements.append(
                {
                    "kind": "unmatched-claim",
                    "detail": (
                        f"claims {named} = {claim['figure']}, "
                        "but no source carries a figure of "
                        "that name"
                    ),
                }
            )
        elif len(candidates) > 1:
            disagreements.append(
                {
                    "kind": "ambiguous-claim",
                    "detail": (
                        f"claims {named} = {claim['figure']}, "
                        f"but the name stands {len(candidates)} "
                        "times across the sources, so no "
                        "single extracted figure answers it"
                    ),
                }
            )
        elif candidates[0]["value"] != claim["figure"]:
            disagreements.append(
                {
                    "kind": "claim-mismatch",
                    "detail": (
                        f"claims {named} = {claim['figure']}, "
                        f"but {candidates[0]['source']} "
                        f"carries {candidates[0]['value']} "
                        f"({candidates[0]['where']})"
                    ),
                }
            )
    if any_unread:
        state = "unverified"
    elif disagreements:
        state = "disagreed"
    elif claims:
        state = "agree"
    else:
        state = "extracted"
    return {
        "state": state,
        "sources": sources,
        "figures": figures,
        "claims": claims,
        "disagreements": disagreements,
        "claims_problem": claims_problem,
        "counts": {
            "sources": len(sources),
            "figures": len(figures),
            "claims": len(claims),
            "disagreements": len(disagreements),
        },
        "provenance": PROVENANCE.format(
            at=_iso(moment),
            files=", ".join(source["path"] for source in sources),
        ),
    }


def section_lines(section: dict) -> list[str]:
    """The extraction in plain words: every figure with
    the file and line or key path it came from, every
    disagreement named with its reason, every unread or
    figureless source named — and the state itself
    stated. The check reports counts; it does not price
    them."""
    lines: list[str] = []
    for source in section["sources"]:
        path = source["path"]
        if source.get("problem"):
            lines.append(
                f"Figures check: {path} could not be read "
                f"({source['problem']}), so its figures are "
                "unverified — the check cannot say what "
                "counts that record carries."
            )
            continue
        if not source["figures"]:
            lines.append(
                f"Figures check: {path} carries no figures "
                "in the shapes this check reads (a JSON "
                "registry's lists and numbers, a markdown "
                "table's rows and sums, a verdict line's "
                "labelled count) — its format may have "
                "drifted, or it is not a record this check "
                "reads, so its figures are unverified."
            )
            continue
        for figure in source["figures"]:
            lines.append(
                f"Figures check: {path}: {figure['name']} = "
                f"{figure['value']} ({figure['where']})."
            )
    if section["claims_problem"]:
        lines.append(
            f"Figures check: the claims file could not be "
            f"read ({section['claims_problem']}), so no "
            "claim was compared — a filing is never judged "
            "against an unread claims file."
        )
    for disagreement in section["disagreements"]:
        lines.append(
            f"Figures check: disagreement — "
            f"{disagreement['detail']}."
        )
    counts = section["counts"]
    state = section["state"]
    if state == "agree":
        lines.append(
            f"Figures check: all {counts['claims']} claimed "
            f"figure(s) match the {counts['figures']} figure(s) "
            "the sources carry — the filing's counts agree "
            "with its records."
        )
    elif state == "extracted":
        lines.append(
            f"Figures check: {counts['figures']} figure(s) "
            "stand extracted from the sources above, and "
            "no claimed figures were supplied to compare "
            "them against."
        )
    elif state == "disagreed":
        lines.append(
            "Figures check: the disagreements above stand "
            "between the filing's claimed figures and the "
            "counts its records carry — the check reports "
            "them; pricing them is the reader's work."
        )
    else:
        lines.append(
            "Figures check: a source above could not be "
            "read or carried no figures, so the counts "
            "are unverified — no agreement should be taken "
            "from a record this run did not read."
        )
    return lines

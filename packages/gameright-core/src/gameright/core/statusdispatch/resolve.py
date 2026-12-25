from __future__ import annotations
from pathlib import Path
from .. import statusgates, statuspacket
from ..statuspacket import _gh_json, _iso
from ..statusreport import _resolve
from .patterns import REGISTRY_STATES
from .parse import parse_citation


def _fetch_source(citation: dict, root: Path) -> tuple[str | None, str | None]:
    """(text, problem) for one citation. The text is
    the source the quote must be found in, character
    for character: a comment or issue body as ``gh``
    returns it, or a file's text (the named span when
    the citation names one). A source that cannot be
    read is a problem, never an empty text."""
    kind = citation["kind"]
    if kind == "comment":
        data = _gh_json(
            "api",
            f"repos/{citation['owner']}/{citation['repo']}"
            f"/issues/comments/{citation['comment']}",
        )
    elif kind == "issue":
        data = _gh_json(
            "api",
            f"repos/{citation['owner']}/{citation['repo']}"
            f"/issues/{citation['number']}",
        )
    elif kind == "pull":
        data = _gh_json(
            "api",
            f"repos/{citation['owner']}/{citation['repo']}"
            f"/pulls/{citation['number']}",
        )
    else:  # file
        path = _resolve(root, citation["path"])
        if not path.is_file():
            return None, f"the file {citation['path']} is not in the tree"
        try:
            text = path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            return None, f"the file {citation['path']} cannot be read as UTF-8 text"
        if citation["span"]:
            first, last = citation["span"]
            sliced = text.splitlines()[first - 1 : last]
            if not sliced:
                return None, (
                    f"the span #L{first}-L{last} of "
                    f"{citation['path']} names no lines"
                )
            text = "\n".join(sliced)
        return text, None
    if not isinstance(data, dict) or not isinstance(data.get("body"), str):
        return None, "the cited GitHub source could not be read through gh"
    return data["body"], None


def resolve_entry(entry: dict, root: Path) -> None:
    """Resolve one entry's quote against its cited
    source, in place: appends the resolution defects
    (missing-quote, uncited-quote, unresolvable-
    citation, unresolved-quote) and sets
    ``unverifiable`` when the source could not be
    read. Own-direction entries resolve trivially —
    they claim no words of hers."""
    if entry["own_direction"]:
        return
    citation_raw = entry["authority"]
    quote = entry["quote"]
    if citation_raw is None:
        return  # the missing field is already a malformed defect
    citation = parse_citation(citation_raw)
    if citation is None:
        if quote:
            entry["defects"].append(
                {
                    "kind": "uncited-quote",
                    "detail": (
                        f"carries a verbatim quote, but its "
                        f"Authority field reads {citation_raw!r}, "
                        "which is no citation this check can "
                        "resolve (a GitHub issue or comment URL, "
                        "or a file: citation) — a quote that "
                        "resolves nowhere cannot be told from "
                        "an invention"
                    ),
                }
            )
        else:
            entry["defects"].append(
                {
                    "kind": "unresolvable-citation",
                    "detail": (
                        f"its Authority field reads "
                        f"{citation_raw!r}, which is no citation "
                        "this check can resolve (a GitHub issue "
                        "or comment URL, or a file: citation), "
                        "and not the own-direction form"
                    ),
                }
            )
        return
    entry["citation"] = citation
    if not quote:
        entry["defects"].append(
            {
                "kind": "missing-quote",
                "detail": (
                    "cites a source but carries no verbatim "
                    "quote under its Authority field — the "
                    "brief would carry her authority with "
                    "none of her words"
                ),
            }
        )
        return
    text, problem = _fetch_source(citation, root)
    if problem is not None:
        entry["unverifiable"] = problem
        return
    if quote not in text:
        entry["defects"].append(
            {
                "kind": "unresolved-quote",
                "detail": (
                    "its quote does not resolve: the cited "
                    "source does not carry these words "
                    "character for character"
                ),
            }
        )


def _read_registry(
    registry_path: Path,
) -> tuple[dict[str, str] | None, str | None]:
    """({gate id: state word}, problem) for the gates
    half. An unreadable registry is a problem, and the
    gates half then stands unverified — the quotes
    still resolve on their own evidence."""
    if not registry_path.is_file():
        return None, "the registry path is not a file"
    try:
        text = registry_path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return None, "the registry cannot be read as UTF-8 text"
    states = {}
    for gate in statusgates.parse_registry(text):
        states[gate["id"]] = gate["state_word"]
    return states, None


def _gate_verdicts(entry: dict, registry: dict[str, str]) -> None:
    """Compare one entry's recorded gates with the
    registry's, in place: defects for the dangerous
    directions, notes for the truthful ones."""
    for gate in entry["gates"]:
        gate_id, recorded = gate["id"], gate["state"]
        current = registry.get(gate_id)
        if current is None:
            entry["defects"].append(
                {
                    "kind": "gate-unknown",
                    "detail": (
                        f"names gate {gate_id}, which the "
                        "approval-gates registry does not carry"
                    ),
                }
            )
        elif current not in REGISTRY_STATES:
            entry.setdefault("notes", []).append(
                {
                    "kind": "gate-state-unreadable",
                    "detail": (
                        f"gate {gate_id}'s state in the registry "
                        f"reads {current!r}, outside the "
                        "vocabulary — gates-check names that "
                        "defect on the registry itself"
                    ),
                }
            )
            entry["unverifiable"] = (
                f"gate {gate_id}'s registry state is unreadable"
            )
        elif recorded == "RELEASED" and current != "RELEASED":
            entry["defects"].append(
                {
                    "kind": "gate-state-conflict",
                    "detail": (
                        f"records gate {gate_id} as RELEASED, "
                        f"but the registry reads it {current} — "
                        "a dispatch that claims a release the "
                        "registry does not record"
                    ),
                }
            )
        elif recorded in ("WAITING", "PARKED") and current == "RELEASED":
            entry.setdefault("notes", []).append(
                {
                    "kind": "gate-released-since",
                    "detail": (
                        f"recorded gate {gate_id} as {recorded} "
                        "at dispatch; the registry now reads it "
                        "RELEASED — released since, on the "
                        "registry's record"
                    ),
                }
            )

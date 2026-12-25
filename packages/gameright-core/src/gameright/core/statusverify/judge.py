from __future__ import annotations
import re
from pathlib import Path
from .. import statusdispatch, statuspacket
from ..statuspacket import _gh_json, _iso
from ..statusreport import _resolve


_INSTANT_RE = re.compile(
    r"\b\d{4}-\d{2}-\d{2}"
    r"(?:[T ]\d{2}:\d{2}(?::\d{2})?"
    r"(?:Z|[+-]\d{2}:?\d{2})?)?\b"
)


_URL_RE = re.compile(r"https://github\.com/\S+")


_FILE_CITE_RE = re.compile(r"file:\S+")


_STATE_WORDS = ("open", "closed", "merged")


def _substrate_form(substrate: str, root: Path) -> dict | None:
    """The re-readable form a substrate names, or
    None: a GitHub issue / pull / comment URL or a
    ``file:`` citation (the dispatch records'
    citation forms, extracted from the substrate's
    prose), or a bare path that is a file in the
    watching tree."""
    url = _URL_RE.search(substrate)
    if url:
        citation = statusdispatch.parse_citation(
            url.group(0).rstrip(").,]")
        )
        if citation and citation["kind"] in (
            "comment", "issue", "pull",
        ):
            return citation
    cite = _FILE_CITE_RE.search(substrate)
    if cite:
        citation = statusdispatch.parse_citation(
            cite.group(0).rstrip(").,]")
        )
        if citation:
            return citation
    candidate = substrate.strip().strip("`").strip()
    if candidate and _resolve(root, candidate).is_file():
        return {"kind": "file", "path": candidate, "span": None}
    return None


def _reread(form: dict, root: Path) -> tuple[str | None, str | None]:
    """(state, problem) for one substrate form. The
    state is what the re-read yields for comparison:
    an issue's or pull's state word (open / closed /
    merged), or ``read`` for a comment or file — the
    substrate resolved and its text stands. A
    substrate that cannot be read is a problem,
    never an empty state."""
    kind = form["kind"]
    if kind == "comment":
        data = _gh_json(
            "api",
            f"repos/{form['owner']}/{form['repo']}"
            f"/issues/comments/{form['comment']}",
        )
        if not isinstance(data, dict) or not isinstance(
            data.get("body"), str
        ):
            return None, "the cited comment could not be read through gh"
        return "read", None
    if kind in ("issue", "pull"):
        noun = "issues" if kind == "issue" else "pulls"
        data = _gh_json(
            "api",
            f"repos/{form['owner']}/{form['repo']}"
            f"/{noun}/{form['number']}",
        )
        if not isinstance(data, dict) or not isinstance(
            data.get("state"), str
        ):
            return None, (
                f"the cited {kind} could not be read through gh"
            )
        if kind == "pull" and data.get("merged_at"):
            return "merged", None
        return data["state"].lower(), None
    path = _resolve(root, form["path"])
    if not path.is_file():
        return None, f"the file {form['path']} is not in the tree"
    try:
        path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return None, f"the file {form['path']} cannot be read as UTF-8 text"
    return "read", None


def judge_claim(claim: dict, root: Path) -> None:
    """Judge one claim in place: its defects (the
    unrecorded / malformed / disagrees classes), its
    weak label, and its unresolved / unreached
    standing. The order is the record's own logic:
    shape first, then the provenance's resolution,
    then the substrate's re-read and the figure."""
    block = claim["block"]
    carried = [
        key
        for key in ("substrate", "evidence", "provenance")
        if block.get(key)
    ]
    if not carried:
        claim["defects"].append(
            {
                "kind": "unrecorded",
                "detail": (
                    "a map-moving claim with no evidence "
                    "block — no substrate, no evidence "
                    "kind, no provenance; the acceptance "
                    "of it is the defect recorded"
                ),
            }
        )
        return
    missing = [
        key
        for key in ("substrate", "evidence", "provenance")
        if not block.get(key)
    ]
    if missing:
        claim["defects"].append(
            {
                "kind": "malformed",
                "detail": (
                    "its evidence block is incomplete: "
                    f"no {' or '.join(missing)} line stands "
                    "in it"
                ),
            }
        )
        return
    if block["kind"] is None:
        claim["defects"].append(
            {
                "kind": "malformed",
                "detail": (
                    f"its evidence kind reads "
                    f"{block['evidence']!r} — the kinds are "
                    "rendered (a rendered-state read) and "
                    "flag (a flag read), named as which "
                    "it is"
                ),
            }
        )
        return
    if not _INSTANT_RE.search(block["provenance"]):
        claim["unresolved"] = (
            "its provenance names no instant — the read "
            "it rests on cannot be placed, so the record "
            "does not resolve"
        )
        return
    form = _substrate_form(block["substrate"], root)
    if form is None:
        claim["unreached"] = (
            "its substrate is in no form this machine "
            "can re-read (a GitHub issue, pull, or "
            "comment URL, or a file in the tree) — its "
            "kind stands labelled, and its truth rests "
            "on its reader"
        )
        return
    state, problem = _reread(form, root)
    if problem is not None:
        claim["unresolved"] = (
            f"its substrate does not resolve: {problem}"
        )
        return
    figure = (block.get("figure") or "").strip().lower()
    if figure:
        word = re.split(r"[\s(]", figure, 1)[0].strip("`.,")
        if word in _STATE_WORDS and form["kind"] in (
            "issue", "pull",
        ):
            claim["compared"] = (word, state)
            if word != state:
                claim["defects"].append(
                    {
                        "kind": "disagrees",
                        "detail": (
                            f"its figure asserts {word}, "
                            f"and the substrate re-read in "
                            f"this run reads {state} — the "
                            "claim and its substrate disagree"
                        ),
                    }
                )
                return
        else:
            claim["compared"] = (word or figure, None)
    if block["kind"] == "flag":
        # A rendered read exists for this substrate —
        # the check just took one — so a flag read is
        # the weaker kind here, and is labelled so.
        claim["weak"] = True

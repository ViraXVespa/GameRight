"""Verification-evidence records: what main may
accept as "verified" (incorporation slice 4,
issue #526; design §2.3).

A desk claim that moves the map — *verified, live,
passing, drained, landed* — used to be accepted on
the claim's own say-so, and the day's record shows
the species it produced: verifications that read a
flag, a boolean, a counter, and presented themselves
as rendered-state witnesses. The evidence block is
the record that answers it. A map-moving claim, in
the channels the check reads (the receipts channel
and the checkpoint — the two places claims land in
writing), carries on its face:

- ``substrate:`` — what was actually read: the URL,
  the build stamp or commit sha, the checkout and
  its state, the API and query — the identity of
  the thing read, per R4;
- ``evidence:`` — the kind: ``rendered`` (a
  rendered-state read — a capture, a served page's
  payload, a live API response) or ``flag`` (a
  boolean, a status field, a counter) — named as
  which it is;
- ``provenance:`` — the read and its instant, per
  R1: who read it, and when.

``status verify-check`` reads the named claims
sources and judges every map-moving claim in them:

- a claim carrying no evidence block at all is
  **unrecorded** — the defect is main's acceptance
  of it, named on the record;
- a claim carrying part of a block, or an evidence
  kind outside the vocabulary, is **malformed**;
- a claim whose substrate this machine can re-read
  (a GitHub issue, pull, or comment URL, or a file
  in the tree — the forms the dispatch records'
  citations already take) is **re-read in this
  run**, and a ``figure:`` the record asserts is
  compared where the substrate yields that figure's
  kind: an issue or pull substrate yields its state
  (open / closed / merged), and a figure that
  disagrees is a **disagrees** defect. A figure of
  any other kind is named not-compared on the
  claim's line — the re-read still resolves the
  substrate, and no comparison is invented;
- a substrate that cannot be read, or a provenance
  carrying no instant, leaves the claim
  **unresolved**; a substrate in no form this
  machine can re-read leaves it **unreached** —
  the design's honest remainder (§3.3): the block
  can be required and its kind labelled, but where
  the substrate is a state only a human walk
  reaches, the truth of the read rests on the
  reader. Both classes leave the run **unverified**
  — never a pass over a claim the check did not
  reach;
- a claim resting on a **flag** read, over a
  substrate a rendered read can reach, is **weak**:
  accepted, never refused, and labelled the weaker
  kind on the record — permanently. The label is
  derived from the record's own declared kind on
  every run, so no later run can present the claim
  at full strength while the record stands on a
  flag read; the claim is upgraded only by being
  re-made on a rendered read, as a new record.

The section's state is ``defective`` when any
claim is unrecorded, malformed, or disagrees;
``unverified`` when any claim is unresolved or
unreached, or a source cannot be read; ``weakened``
when every claim stands recorded and resolved but
at least one is weak; and ``sound`` otherwise. The
run passes on sound and weakened — a weak claim is
labelled, not refused — and fails on any other
state. A set of sources carrying no map-moving
claim at all is **unverified**, never a pass: the
check does not certify an empty universe (the
family's no-vacuous-pass rule). The named sources
are the window: each receipts batch is one send's
worth of claims, and the checkpoint is the current
claims surface — the check takes no --since, and
says so rather than pretending a finer window.

The claims sources resolve in order: ``--claims
PATH`` (repeatable; the config is not loaded at
all, the gates-check rule) → the ``claims:`` path
list in design/status.yaml (layered top-level /
profile exactly like ``gates:``) → the configured
checkpoint file, the design's named default input.
Nothing named anywhere is a plain-words refusal —
no run, no verdict over sources the check was
never pointed at.

Records are written for claims as they are made,
going forward: the check papering nothing over old
claims — an old claim without a block is named
unrecorded, not quietly supplied one.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status verify-check`` is a **read** — it reads
the claims sources and the substrates they name,
and writes nothing.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path

from . import statusdispatch, statuspacket
from .found import Found, _clip, _root
from .statuspacket import _gh_json, _iso
from .statusreport import _resolve

# The map-moving vocabulary: the design's five
# (verified, live, passing, drained, landed) and the
# state words the receipts channel actually moves
# the map with. A unit asserting any of them is a
# claim, and owes the block.
MAP_MOVING = (
    "verified", "live", "passing", "drained", "landed",
    "merged", "closed", "shipped", "published",
    "released", "green", "complete", "completed",
)
_MAP_MOVING_RE = re.compile(
    r"\b(" + "|".join(MAP_MOVING) + r")\b", re.IGNORECASE
)
_FIELD_RE = re.compile(
    r"^\s*(?:[-*]\s*)?\**"
    r"(substrate|evidence|provenance|figure)"
    r"\**\s*:\**\s*(.*)$",
    re.IGNORECASE,
)
_HEADING_RE = re.compile(r"^#{1,6}\s")
_BULLET_RE = re.compile(r"^[-*]\s")
_FENCE_RE = re.compile(r"^\s*```")
_INSTANT_RE = re.compile(
    r"\b\d{4}-\d{2}-\d{2}"
    r"(?:[T ]\d{2}:\d{2}(?::\d{2})?"
    r"(?:Z|[+-]\d{2}:?\d{2})?)?\b"
)
_URL_RE = re.compile(r"https://github\.com/\S+")
_FILE_CITE_RE = re.compile(r"file:\S+")
_STATE_WORDS = ("open", "closed", "merged")

CHECK_PROVENANCE = (
    "the claims read from {sources} at {at}; every "
    "substrate in a resolvable form re-read in this "
    "run, and every flag-read claim labelled from its "
    "record's own declared kind — the claims are "
    "verified, never edited"
)


# ---------------------------------------------------------------------------
# the parse — pure over a claims source's text.
# ---------------------------------------------------------------------------


def split_units(text: str) -> list[str]:
    """The units of one claims source: top-level
    bullets and blank-line-separated paragraphs.
    Headings and fenced code are separators, never
    units — a heading asserts nothing, and a code
    fence is an exhibit, not a claim. A blank line
    closes a unit; a top-level bullet opens a new
    one even without a blank line before it (the
    receipts channel's shape)."""
    units: list[str] = []
    current: list[str] = []

    def flush() -> None:
        if current:
            joined = "\n".join(current).strip()
            if joined:
                units.append(joined)
            current.clear()

    in_fence = False
    for line in text.splitlines():
        if _FENCE_RE.match(line):
            flush()
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if _HEADING_RE.match(line):
            flush()
            continue
        if _BULLET_RE.match(line):
            flush()
            current.append(line)
            continue
        if not line.strip():
            flush()
            continue
        current.append(line)
    flush()
    return units


def parse_block(unit: str) -> dict:
    """The evidence block one unit carries, if any:
    the substrate / evidence / provenance / figure
    lines, in whatever bullet or bold dress the
    channel writes them in. The evidence kind is
    the first word of its value — ``rendered`` or
    ``flag``; any other word is no kind at all."""
    block: dict = {}
    for line in unit.splitlines():
        field = _FIELD_RE.match(line)
        if field:
            block[field.group(1).lower()] = field.group(2).strip()
    kind = None
    raw_kind = block.get("evidence")
    if raw_kind:
        first = re.split(r"[\s(]", raw_kind.strip().lower(), 1)[0]
        if first in ("rendered", "flag"):
            kind = first
    block["kind"] = kind
    return block


def parse_claims(source: str, text: str) -> list[dict]:
    """Every map-moving claim in one source's text,
    each with the block it carries (or does not).
    Judgement about substrates lives in the run
    below; this reads the shape."""
    claims: list[dict] = []
    for unit in split_units(text):
        if not _MAP_MOVING_RE.search(unit):
            continue
        first_line = unit.splitlines()[0].strip()
        claims.append(
            {
                "source": source,
                "text": _clip(first_line, 110),
                "block": parse_block(unit),
                "defects": [],
                "weak": False,
                "unresolved": None,
                "unreached": None,
                "compared": None,
            }
        )
    return claims


# ---------------------------------------------------------------------------
# substrate resolution — the one IO seam besides the
# claims sources themselves. A substrate's re-read,
# or the reason it cannot be re-read here.
# ---------------------------------------------------------------------------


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


# ---------------------------------------------------------------------------
# the check — the claims verified, source by source.
# ---------------------------------------------------------------------------


def compute_section(
    claims: list[dict],
    sources: list[str],
    source_problems: list[str],
    moment: datetime,
) -> dict:
    """The check's section over the read sources.
    Its state is ``defective`` when any claim
    carries a defect, ``unverified`` when any claim
    is unresolved or unreached, a source could not
    be read, or no map-moving claim stood in the
    sources at all; ``weakened`` when every claim
    stands recorded and resolved but at least one
    is weak; and ``sound`` otherwise."""
    counts = {
        "claims": len(claims),
        "strong": 0,
        "weak": 0,
        "defects": 0,
        "unresolved": 0,
        "unreached": 0,
    }
    for claim in claims:
        if claim["defects"]:
            counts["defects"] += 1
        elif claim["unresolved"]:
            counts["unresolved"] += 1
        elif claim["unreached"]:
            counts["unreached"] += 1
        elif claim["weak"]:
            counts["weak"] += 1
        else:
            counts["strong"] += 1
    if counts["defects"]:
        state = "defective"
    elif (
        counts["unresolved"]
        or counts["unreached"]
        or source_problems
        or not claims
    ):
        state = "unverified"
    elif counts["weak"]:
        state = "weakened"
    else:
        state = "sound"
    return {
        "state": state,
        "claims": claims,
        "counts": counts,
        "sources": sources,
        "source_problems": source_problems,
        "provenance": CHECK_PROVENANCE.format(
            sources=", ".join(sources) or "(none)",
            at=_iso(moment),
        ),
    }


def _claim_lines(claim: dict) -> list[str]:
    """One claim's verdict lines, in plain words:
    its outcome, and for every outcome but the
    strongest, the reason on its face."""
    head = f"Verify check: {claim['text']}"
    block = claim["block"]
    if claim["defects"]:
        return [
            f"{head} — {defect['kind'].upper()}: "
            f"{defect['detail']}."
            for defect in claim["defects"]
        ]
    if claim["unresolved"]:
        return [f"{head} — UNRESOLVED: {claim['unresolved']}."]
    kind_words = (
        "a rendered-state read"
        if block["kind"] == "rendered"
        else "a flag read"
    )
    if claim["unreached"]:
        return [
            f"{head} — recorded; its evidence is "
            f"{kind_words}, and {claim['unreached']}."
        ]
    if claim["weak"]:
        return [
            f"{head} — recorded, and WEAK: it rests on "
            "a flag read of a substrate a rendered read "
            "reaches — the weaker kind, labelled from "
            "its record's own declared kind, and the "
            "label stands on every run: a flag read "
            "never presents as a rendered-state witness."
        ]
    compared = claim["compared"]
    if compared and compared[1] is not None:
        tail = (
            f"; its figure ({compared[0]}) agrees with "
            "the substrate re-read in this run"
        )
    elif compared:
        tail = (
            f"; its figure ({compared[0]}) is of a kind "
            "this substrate does not yield, so it stands "
            "not-compared — the substrate itself was "
            "re-read and resolved"
        )
    else:
        tail = "; its substrate was re-read in this run"
    return [
        f"{head} — recorded; its evidence is "
        f"{kind_words}{tail}."
    ]


def section_lines(section: dict) -> list[str]:
    """The verdict in plain words: every claim named
    with its outcome, every source problem named,
    and the section's state stated with what it
    means for the claims main has accepted."""
    lines: list[str] = []
    for problem in section["source_problems"]:
        lines.append(f"Verify check: {problem}.")
    for claim in section["claims"]:
        lines.extend(_claim_lines(claim))
    counts = section["counts"]
    if not section["claims"] and not section["source_problems"]:
        lines.append(
            "Verify check: the named sources carry no "
            "map-moving claim — nothing stood to be "
            "verified, and the check does not certify "
            "an empty universe."
        )
    if section["state"] == "sound":
        lines.append(
            f"Verify check: all {counts['claims']} "
            "map-moving claim(s) stand recorded on "
            "rendered-state evidence, their substrates "
            "re-read in this run — the acceptances "
            "stand as measured."
        )
    elif section["state"] == "weakened":
        lines.append(
            f"Verify check: every claim stands recorded "
            f"and resolved, and {counts['weak']} of "
            "them rest on flag reads — accepted, and "
            "labelled the weaker kind on the record, "
            "permanently: relay them labelled, never "
            "as rendered-state witnesses."
        )
    elif section["state"] == "defective":
        lines.append(
            "Verify check: the defects above stand in "
            "the claims main has accepted — a claim "
            "named unrecorded was accepted with no "
            "evidence block, and that acceptance, not "
            "the claim's truth, is what this check "
            "records."
        )
    elif section["state"] == "unverified":
        lines.append(
            "Verify check: the unresolved and unreached "
            "claims above stand — a substrate this run "
            "could not read, or cannot reach, proves "
            "nothing either way, and no acceptance "
            "should rest on this run for them."
        )
    return lines


def run_verify_check(
    source_paths: list[Path],
    root: Path,
    *,
    now: datetime | None = None,
) -> tuple[Found, dict]:
    """(Found, section) for one check over the named
    claims sources. Nothing is written; the run
    passes on sound and weakened, and fails on any
    other state."""
    moment = now if now is not None else datetime.now(timezone.utc)
    sources = [str(path) for path in source_paths]
    claims: list[dict] = []
    problems: list[str] = []
    for path in source_paths:
        if not path.is_file():
            problems.append(
                f"the claims source {path} is not a file, "
                "so its claims stand unread"
            )
            continue
        try:
            text = path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            problems.append(
                f"the claims source {path} cannot be read "
                "as UTF-8 text, so its claims stand unread"
            )
            continue
        for claim in parse_claims(str(path), text):
            judge_claim(claim, root)
            claims.append(claim)
    section = compute_section(claims, sources, problems, moment)
    return _check_found(section), section


def _check_found(section: dict) -> Found:
    counts = section["counts"]
    lines = [
        f"verify check over {len(section['sources'])} "
        f"claims source(s) ({counts['claims']} map-moving "
        f"claim(s): {counts['strong']} on rendered "
        f"evidence, {counts['weak']} weak (flag reads), "
        f"{counts['defects']} defective, "
        f"{counts['unresolved']} unresolved, "
        f"{counts['unreached']} unreached)",
    ]
    lines.extend(section_lines(section))
    lines.append(f"provenance: {section['provenance']}.")
    status = (
        "PASS"
        if section["state"] in ("sound", "weakened")
        else "FAIL"
    )
    fields = {
        "state": section["state"],
        "claims": counts["claims"],
        "strong": counts["strong"],
        "weak": counts["weak"],
        "defects": counts["defects"],
        "unresolved": counts["unresolved"],
        "unreached": counts["unreached"],
        "sources": len(section["sources"]),
    }
    return Found(lines=lines, status=status, fields=fields)


def _refusal(ctx, lines: list[str], error: str) -> tuple[str, dict]:
    ctx.out.extend(lines)
    return "FAIL", {"error": error}


def verify_check(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status verify-check``.

    With ``--claims`` named directly, those files are
    the run's only subjects and the config is not
    loaded at all — an unrelated config problem must
    not block the read, the gates-check rule. Without
    it, the sources resolve through the config: the
    ``claims:`` path list (layered top-level /
    profile like ``gates:``), or the configured
    checkpoint when no list stands."""
    args = ctx.args
    claims_arg = [
        str(value)
        for value in (getattr(args, "claims", None) or [])
        if str(value).strip()
    ]
    root = _root(ctx)
    if claims_arg:
        source_paths = [
            Path(value).expanduser() for value in claims_arg
        ]
        found, _section = run_verify_check(source_paths, root)
        ctx.out.extend(found.lines)
        return found.status, dict(found.fields)
    config, problems = statuspacket.load_config(root)
    if problems:
        return _refusal(
            ctx, problems + ["The check did not run."], "bad-config"
        )
    requester = str(
        getattr(args, "requester", "")
        or statuspacket.DEFAULT_REQUESTER
    )
    watch = statuspacket.resolve_watch(config, requester, None, "", "")
    declared = list(watch.claims)
    if not declared and watch.checkpoint:
        declared = [watch.checkpoint]
    if not declared:
        return _refusal(
            ctx,
            [
                "Verify check refused: no claims source is "
                "named — pass --claims PATH (repeatable), "
                "declare claims: in design/status.yaml, or "
                "configure a checkpoint for the check to "
                "read. The check does not run over sources "
                "it was never pointed at."
            ],
            "no-claims-source",
        )
    source_paths = [_resolve(root, raw) for raw in declared]
    found, _section = run_verify_check(source_paths, root)
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)

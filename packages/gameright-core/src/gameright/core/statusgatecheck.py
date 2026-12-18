"""The dispatch-time approval-gate check (issue #1043).

``status gates-check`` verifies the approval-gates
registry's own shape; ``status dispatch-check`` compares
a dispatch entry's *named* gates against it. Neither
answers the question a dispatcher actually stands on
before an entry exists: **does a registered gate cover
the act I am about to dispatch?** This check is that
consultation, mechanized — the harness form of the
house's dispatch habit (read the registry before a
dispatch; a covering gate blocks and names itself; no
gate, the dispatch proceeds), for any GameRight consumer
with gates of their own. It reads the same registry
``gates-check`` verifies, in the same grammar, through
the same parser — one registry, two consultations.

**The act is described in denominated terms.** The
caller states the act's scope terms (``--term``,
repeatable) and may name the act itself (``--act``) for
the record. A gate denominates its scope the same way,
with an optional ``**Scope:**`` field on its registry
entry: a comma-separated list of terms. Terms normalize
identically on both sides — case-folded, whitespace
squeezed — and matching is **exact equality over the
normalized terms**: no substring, no stemming, no
synonyms. A gate that means wider coverage states more
terms. An act stating no terms cannot be checked and
the check refuses it: coverage denominated from nothing
would be a vacuous clearance, the family's founding
failure in a new coat.

**The verdict's states are four.** ``blocked`` — a
standing gate (WAITING or PARKED) whose Scope terms
meet the act's terms covers the act: the run fails,
naming each covering gate with its release condition
(its ``Releases on:`` field where the entry carries
one, else its ``Gate:`` text). ``clear`` — no standing
gate covers the act on the denominated terms and no
residue stands: the dispatch proceeds. ``residue`` —
no gate covers the act deterministically, but a
candidate stands whose coverage the deterministic rule
cannot settle, named for a person's call; the run
reports INFO with ``state=residue``, neither a block
nor a clearance. ``unverified`` — the registry could
not be read, or parsed to no entries at all: never a
pass, on the same principle as gates-check.

**The residue is denominated, not hidden.** Scope-
matching a novel act to a gate's prose is the judgment
residue the determinism census named; this mechanism
denominates where it sits instead of automating it
away. A standing gate is a residue candidate when:

- it carries **no Scope field** (or one naming no
  terms) — its coverage is its prose, and prose is a
  person's read;
- it covers the act by its terms but carries a
  **cited Override** — the Author's word releasing that
  gate for one signal stands on the entry, and whether
  this act is that signal is a person's call against
  the override's text;
- its **state cannot be consulted** — a state word
  outside the registry's vocabulary, or shape defects
  on the entry (gates-check names the same defects);
- it reads RELEASED over the act's ground but its
  State line **cites no releasing event** — a release
  standing on no record does not clear an act.

A gate whose Scope terms settle the question the other
way — denominated scope, no term in common — is settled
out whatever its state: the deterministic half is
allowed to finish. A RELEASED gate with its citation
standing whose scope covers the act is named as a fact
and blocks nothing. An *uncited* override does not
stand (gates-check's own words), so a covering gate
carrying one still blocks, with the fact named.

**The check's boundaries are the point.** It never
releases a gate, never edits the registry, and never
dispatches anything itself: it reads the registry fresh
and returns a verdict a dispatcher gates on. The
registry path resolves exactly as gates-check's does —
``--registry`` (the config is then not loaded at all),
then the ``gates:`` path in design/status.yaml, then
``gates.md`` at the watching tree's root.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status gate-check`` is a **read** — it writes nothing
and moves no watermark.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path

from . import statusgates, statuspacket
from .found import Found, _root
from .statuspacket import _iso
from .statusreport import _resolve

REGISTRY_REL = statusgates.REGISTRY_REL
STANDING = ("WAITING", "PARKED")

_WS_RE = re.compile(r"\s+")

PROVENANCE = (
    "the approval-gates registry read from {path} at "
    "{at}, and the act's scope terms as the caller "
    "stated them — the registry is consulted fresh, "
    "never edited, and no gate is released by this read"
)


def normalize_term(raw: str) -> str:
    """One scope term in its matched form: case-folded,
    whitespace squeezed and trimmed. Both sides of the
    match pass through here, so the comparison is over
    denominated terms, not over typing."""
    return _WS_RE.sub(" ", str(raw)).strip().casefold()


def scope_terms(entry: dict) -> list[str] | None:
    """The gate's denominated scope terms, or None when
    the entry denominates none — no Scope field, or a
    field naming no terms. None is the residue signal:
    the gate's coverage is its prose."""
    raw = entry.get("scope")
    if raw is None:
        return None
    terms = [
        term
        for term in (normalize_term(part) for part in raw.split(","))
        if term
    ]
    return terms or None


def act_terms(raw_terms) -> list[str]:
    """The act's stated terms, normalized, deduplicated,
    in the caller's order."""
    terms: list[str] = []
    for raw in raw_terms or []:
        term = normalize_term(raw)
        if term and term not in terms:
            terms.append(term)
    return terms


# ---------------------------------------------------------------------------
# the verdict — pure over the entries and terms it is handed.
# ---------------------------------------------------------------------------


def _field_line(text: str) -> str:
    """A registry field's text as a line fragment: the
    field's own closing period comes off, so the line
    that quotes it punctuates once."""
    text = str(text).strip()
    return text[:-1] if text.endswith(".") else text


def _release_condition(entry: dict) -> str:
    """What a covering gate releases on, in the entry's
    own words: its Releases on field where it carries
    one, else its Gate text."""
    return _field_line(
        entry.get("releases_on")
        or entry.get("gate")
        or "the entry names no release condition"
    )


def classify(entry: dict, terms: list[str]) -> dict:
    """One gate against the act's terms. The outcome is
    ``covers`` (it blocks), ``residue`` (a candidate for
    a person's call, with its reason), ``released``
    (a released gate over the act's ground — a fact,
    not a block), or ``out`` (the denominated terms
    settle it: not this act's gate)."""
    gate_scope = scope_terms(entry)
    covering = bool(
        gate_scope and terms and set(gate_scope) & set(terms)
    )
    unscoped = gate_scope is None
    if not covering and not unscoped:
        return {"outcome": "out"}
    name = f"{entry['id']} · {entry['title']}"
    state_word = entry["state_word"]
    if state_word not in statusgates.STATES:
        return {
            "outcome": "residue",
            "reason": (
                "its state cannot be consulted — the entry "
                f"names state {state_word!r}, outside the "
                "registry's vocabulary (WAITING, RELEASED, "
                "PARKED), so no read can say whether it stands"
            ),
            "name": name,
            "state": state_word,
        }
    if state_word in STANDING:
        if entry["defects"]:
            return {
                "outcome": "residue",
                "reason": (
                    "its entry is not in the registry's shape "
                    f"({entry['defects'][0]}), so the gate "
                    "cannot be consulted as written — "
                    "gates-check names the same defect"
                ),
                "name": name,
                "state": state_word,
            }
        if covering:
            if entry["override"] and entry["override_cited"]:
                return {
                    "outcome": "residue",
                    "reason": (
                        "its scope covers the act and a cited "
                        "Override stands on the entry — the "
                        "Author's word releasing this gate for "
                        "one signal; whether this act is that "
                        "signal is a person's call against the "
                        "override's text"
                    ),
                    "name": name,
                    "state": state_word,
                }
            return {
                "outcome": "covers",
                "name": name,
                "state": state_word,
                "scope": gate_scope,
                "matched": sorted(set(gate_scope) & set(terms)),
                "releases_on": _release_condition(entry),
                "uncited_override": bool(entry["override"]),
            }
        return {
            "outcome": "residue",
            "reason": (
                "it denominates no scope — no Scope field "
                "naming terms — so its coverage is its prose "
                "(held work: "
                f"{_field_line(entry.get('held_work') or 'unnamed')}), "
                "and prose coverage is a person's read"
            ),
            "name": name,
            "state": state_word,
        }
    # RELEASED.
    if not entry["cited"]:
        return {
            "outcome": "residue",
            "reason": (
                "it reads RELEASED over ground this act "
                "touches, but its State line cites no "
                "releasing event — a release standing on no "
                "record does not clear an act"
            ),
            "name": name,
            "state": state_word,
        }
    if covering:
        return {
            "outcome": "released",
            "name": name,
            "state": state_word,
            "matched": sorted(set(gate_scope) & set(terms)),
        }
    return {"outcome": "out"}


def compute_verdict(
    entries: list[dict],
    terms: list[str],
    registry: str,
    moment: datetime,
) -> dict:
    """The check's verdict over a read registry and the
    act's terms: ``blocked`` when a standing gate covers,
    ``residue`` when only unsettleable candidates stand,
    ``clear`` when neither does, ``unverified`` when the
    registry parsed to no entries at all."""
    covering: list[dict] = []
    residue: list[dict] = []
    released: list[dict] = []
    for entry in entries:
        result = classify(entry, terms)
        if result["outcome"] == "covers":
            covering.append(result)
        elif result["outcome"] == "residue":
            residue.append(result)
        elif result["outcome"] == "released":
            released.append(result)
    if not entries:
        state = "unverified"
    elif covering:
        state = "blocked"
    elif residue:
        state = "residue"
    else:
        state = "clear"
    return {
        "state": state,
        "covering": covering,
        "residue": residue,
        "released": released,
        "gates": len(entries),
        "terms": terms,
        "registry": registry,
        "provenance": PROVENANCE.format(
            path=registry, at=_iso(moment)
        ),
    }


def unverified_verdict(
    registry: str, problem: str, terms: list[str], moment: datetime
) -> dict:
    """The verdict for a registry that could not be
    read: ``unverified`` with the problem named — never
    a clearance over a registry this run did not read."""
    return {
        "state": "unverified",
        "covering": [],
        "residue": [],
        "released": [],
        "gates": 0,
        "terms": terms,
        "problem": problem,
        "registry": registry,
        "provenance": PROVENANCE.format(
            path=registry, at=_iso(moment)
        ),
    }


# ---------------------------------------------------------------------------
# the verdict's plain-words lines.
# ---------------------------------------------------------------------------


def verdict_lines(verdict: dict, act: str = "") -> list[str]:
    """The verdict in plain words: every covering gate
    named with its release condition, every residue
    candidate named with the reason it cannot be
    settled, every released gate over the act's ground
    named as a fact, and the state itself stated."""
    lines: list[str] = []
    terms = ", ".join(verdict["terms"])
    if act:
        lines.append(f"Gate check: the act — {act}")
    lines.append(f"Gate check: the act's terms — {terms}.")
    if verdict["state"] == "unverified":
        if verdict.get("problem"):
            lines.append(
                f"Gate check: the registry at "
                f"{verdict['registry']} could not be read "
                f"({verdict['problem']}), so the act is "
                "unverified — no dispatch should stand on a "
                "registry this run did not read."
            )
        else:
            lines.append(
                f"Gate check: the registry at "
                f"{verdict['registry']} carries no gate "
                "entries in the registry's shape (## G-N · a "
                "title, with Held work, Gate and State "
                "fields) — the format has drifted, or this "
                "is not the registry; the act is unverified, "
                "never cleared over a board this run "
                "cannot parse."
            )
        return lines
    for gate in verdict["covering"]:
        matched = ", ".join(gate["matched"])
        line = (
            f"Gate check: {gate['name']} — {gate['state']}: "
            f"this gate covers the act (matched term(s): "
            f"{matched}) and the dispatch is blocked. It "
            f"releases on: {gate['releases_on']}."
        )
        if gate["uncited_override"]:
            line += (
                " The entry also carries an Override that "
                "cites nothing; an uncited override does "
                "not stand, so the gate still blocks."
            )
        lines.append(line)
    for gate in verdict["residue"]:
        lines.append(
            f"Gate check: {gate['name']} — {gate['state']}: "
            f"residue — {gate['reason']}."
        )
    for gate in verdict["released"]:
        matched = ", ".join(gate["matched"])
        lines.append(
            f"Gate check: {gate['name']} — RELEASED: this "
            f"gate's scope covers the act (matched term(s): "
            f"{matched}) and the gate stands released on "
            "its cited event; it does not block."
        )
    if verdict["state"] == "blocked":
        lines.append(
            f"Gate check: the act is BLOCKED by "
            f"{len(verdict['covering'])} gate(s) named "
            "above — the dispatch does not proceed until "
            "each covering gate's release stands on the "
            "registry's record."
        )
    elif verdict["state"] == "residue":
        lines.append(
            "Gate check: no standing gate covers the act "
            "on the registry's denominated terms, and the "
            f"{len(verdict['residue'])} candidate(s) above "
            "stand in the residue — the act is neither "
            "blocked nor cleared by this check; a person's "
            "call over the named candidates is what the "
            "dispatch waits on."
        )
    else:
        lines.append(
            "Gate check: no standing gate covers the act "
            "on the registry's denominated terms and no "
            "residue stands — the dispatch proceeds."
        )
    return lines


# ---------------------------------------------------------------------------
# the standalone run — the registry is read fresh, and
# the exit carries the verdict for the dispatch.
# ---------------------------------------------------------------------------


def run_gate_check(
    registry_path: Path,
    terms: list[str],
    act: str = "",
    *,
    now: datetime | None = None,
) -> tuple[Found, dict]:
    """(Found, verdict) for one check over one registry
    file and one act's terms. A registry that is not a
    file, or cannot be read as UTF-8 text, is
    ``unverified`` with the problem named. Nothing is
    written; the run fails on ``blocked`` and on
    ``unverified``, reports INFO on ``residue``, and
    passes on ``clear``."""
    moment = now if now is not None else datetime.now(timezone.utc)
    registry = str(registry_path)
    clean_terms = act_terms(terms)
    if not registry_path.is_file():
        verdict = unverified_verdict(
            registry, "the path is not a file", clean_terms, moment
        )
    else:
        try:
            text = registry_path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            verdict = unverified_verdict(
                registry,
                "the file cannot be read as UTF-8 text",
                clean_terms,
                moment,
            )
        else:
            verdict = compute_verdict(
                statusgates.parse_registry(text),
                clean_terms,
                registry,
                moment,
            )
    lines = [
        f"gate check over {verdict['registry']} "
        f"({verdict['gates']} gate(s): "
        f"{len(verdict['covering'])} covering, "
        f"{len(verdict['residue'])} residue, "
        f"{len(verdict['released'])} released-covering)",
    ]
    lines.extend(verdict_lines(verdict, act))
    lines.append(f"provenance: {verdict['provenance']}.")
    status = {
        "blocked": "FAIL",
        "unverified": "FAIL",
        "residue": "INFO",
        "clear": "PASS",
    }[verdict["state"]]
    fields = {
        "state": verdict["state"],
        "terms": len(verdict["terms"]),
        "covering": len(verdict["covering"]),
        "residue": len(verdict["residue"]),
        "released": len(verdict["released"]),
        "gates": verdict["gates"],
        "registry": verdict["registry"],
    }
    return Found(lines=lines, status=status, fields=fields), verdict


def _refusal(ctx, lines: list[str], error: str) -> tuple[str, dict]:
    ctx.out.extend(lines)
    return "FAIL", {"error": error}


def gate_check(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status gate-check``."""
    args = ctx.args
    raw_terms = getattr(args, "term", None)
    if isinstance(raw_terms, str):
        raw_terms = [raw_terms]
    terms = act_terms(raw_terms or [])
    if not terms:
        return _refusal(
            ctx,
            [
                "Gate check: the act states no scope terms "
                "(--term), so there is nothing denominated "
                "to read the registry against — an act that "
                "names no terms cannot be checked, and this "
                "check does not clear it.",
                "The check did not run.",
            ],
            "no-terms",
        )
    act = str(getattr(args, "act", "") or "")
    registry_arg = str(getattr(args, "registry", "") or "")
    if registry_arg:
        found, _verdict = run_gate_check(
            Path(registry_arg).expanduser(), terms, act
        )
        ctx.out.extend(found.lines)
        return found.status, dict(found.fields)
    root = _root(ctx)
    config, problems = statuspacket.load_config(root)
    if problems:
        return _refusal(
            ctx,
            problems + ["The check did not run."],
            "bad-config",
        )
    requester = str(
        getattr(args, "requester", "") or statuspacket.DEFAULT_REQUESTER
    )
    watch = statuspacket.resolve_watch(config, requester, None, "", "")
    declared = watch.gates or REGISTRY_REL
    found, _verdict = run_gate_check(
        _resolve(root, declared), terms, act
    )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)

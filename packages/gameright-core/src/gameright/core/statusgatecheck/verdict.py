from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
from .. import statusgates, statuspacket
from ..found import Found, _root
from ..statuspacket import _iso
from ..statusreport import _resolve
from .terms import REGISTRY_REL, act_terms, classify


PROVENANCE = (
    "the approval-gates registry read from {path} at "
    "{at}, and the act's scope terms as the caller "
    "stated them — the registry is consulted fresh, "
    "never edited, and no gate is released by this read"
)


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
            "on the registry's stated terms, and the "
            f"{len(verdict['residue'])} candidate(s) above "
            "stand in the residue — the act is neither "
            "blocked nor cleared by this check; a person's "
            "call over the named candidates is what the "
            "dispatch waits on."
        )
    else:
        lines.append(
            "Gate check: no standing gate covers the act "
            "on the registry's stated terms and no "
            "residue stands — the dispatch proceeds."
        )
    return lines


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
                "(--term), so there is nothing stated "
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

from __future__ import annotations
from datetime import datetime, timedelta, timezone
from pathlib import Path
from ..found import Found, _gh_json, _root, github_stand_down
from ..statuspacket import _iso, _parse_ts
from .section import CARD_PROVENANCE
from .patterns import _ISSUE_ARG_RE
from .fetch import _fetch_issue
from .register import _subject, _subjects_match, parse_register
from .resolve import resolve_decided


def compute_card(
    subject: dict,
    register: dict | None,
    register_problem: str | None,
    root: Path,
) -> tuple[str, list[str]]:
    """One proposed card's verdict: (state, lines),
    the state one of already-decided, registered-open,
    undecided, unverified. The register is read first
    — a ruling the register records settles the card
    without a board read — then the thread: an issue
    standing closed is decided on its own face. A
    claimed ruling whose citation does not resolve
    leaves the card unverified: the re-ask gate
    exists to stop decided items being presented as
    open, and an unresolvable 'decided' is not
    licence to present them either."""
    label = f"{subject['repo']}#{subject['number']}"
    lines = [f"Decisions check: card {label}"]
    if register_problem is not None:
        lines.append(
            f"Decisions check: note — the register could not "
            f"be read ({register_problem}); the card is "
            "answered from the thread alone."
        )
    if register is not None:
        for entry in register["entries"]:
            if entry["section"] != "decided":
                continue
            targets = (
                entry["subjects"]
                if len(entry["subjects"]) == 1
                else entry["subjects"][:1]
            )
            if not any(
                _subjects_match(subject, t) for t in targets
            ):
                continue
            resolve_decided(entry, register, root)
            if entry.get("citation") and not entry["defects"]:
                basis = (
                    "its pointer resolved in this run"
                    if entry["citation"] == "pointer"
                    else "the date and the ruling's verbatim "
                    "stand on the register entry"
                )
                lines.append(
                    f"Decisions check: ALREADY DECIDED — the "
                    f"register records this as decided (the "
                    f"entry dated {entry['date'] or '—'}: "
                    f"{entry['name']}); its citation stands: "
                    f"{basis}. Presenting it as an open "
                    "decision would be the 2026-12-11 re-ask."
                )
                return "already-decided", lines
            problem = entry.get("unverifiable") or (
                "; ".join(
                    f"{d['kind']}: {d['detail']}"
                    for d in entry["defects"]
                )
                or "the entry carries no citation that resolves"
            )
            lines.append(
                f"Decisions check: UNVERIFIED — the register "
                f"claims this as decided (the entry dated "
                f"{entry['date'] or '—'}: {entry['name']}), "
                f"but the claim does not resolve: {problem}. "
                "The card is neither passed as open nor taken "
                "as decided."
            )
            return "unverified", lines
        for entry in register["entries"]:
            if entry["section"] != "open":
                continue
            if any(
                _subjects_match(subject, s)
                for s in entry["subjects"]
            ):
                lines.append(
                    "Decisions check: REGISTERED OPEN — the "
                    f"register already carries this as an open "
                    f"entry (dated {entry['date'] or '—'}: "
                    f"{entry['name']}); the card is not new, "
                    "and presenting it as a fresh decision "
                    "would duplicate the register's own line."
                )
                return "registered-open", lines
    issue, problem = _fetch_issue(subject["repo"], subject["number"])
    if problem is not None:
        lines.append(
            f"Decisions check: UNVERIFIED — the issue could "
            f"not be read ({problem}), so no ruling this run "
            "could resolve stands either way; the card is "
            "not passed as undecided on an unread thread."
        )
        return "unverified", lines
    if issue["state"] == "closed":
        lines.append(
            "Decisions check: ALREADY DECIDED — the issue "
            "stands closed; whatever its ruling was, it is "
            "not an open decision, and a deck built from "
            "titles would have missed it."
        )
        return "already-decided", lines
    if register_problem is not None:
        lines.append(
            "Decisions check: UNVERIFIED — the issue stands "
            "open, but the register could not be read, so a "
            "ruling recorded there would be missed; the "
            "card is not passed as undecided on a partial "
            "record."
        )
        return "unverified", lines
    lines.append(
        "Decisions check: UNDECIDED — the issue stands "
        "open, no ruling stands for it on the register, "
        "and nothing on the thread this run could resolve "
        "decides it; the card may be presented as an open "
        "decision."
    )
    return "undecided", lines


def run_cards(
    register_path: Path,
    issues: list[str],
    *,
    now: datetime | None = None,
    root: Path | None = None,
) -> tuple[Found, dict]:
    """(Found, summary) for the deck-preparation use:
    one verdict per proposed card. The run fails when
    any card stands already-decided or unverified —
    a deck may not present either as open."""
    moment = now if now is not None else datetime.now(timezone.utc)
    tree = root if root is not None else register_path.parent
    register: dict | None = None
    register_problem: str | None = None
    if not register_path.is_file():
        register_problem = "the path is not a file"
    else:
        try:
            text = register_path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            register_problem = "the file cannot be read as UTF-8 text"
        else:
            register = parse_register(text)
    lines = [
        f"decisions check over {len(issues)} proposed "
        f"card(s), against the register at {register_path}",
    ]
    states: list[str] = []
    for raw in issues:
        match = _ISSUE_ARG_RE.match(raw.strip())
        if not match:
            lines.append(
                f"Decisions check: card {raw} — REFUSED: a "
                "card names its issue as owner/repo#N; a "
                "bare #N names a number on no board this "
                "check will guess at."
            )
            states.append("unverified")
            continue
        subject = _subject(
            "issue",
            f"{match.group(1)}/{match.group(2)}",
            int(match.group(3)),
            raw.strip(),
        )
        state, card_lines = compute_card(
            subject, register, register_problem, tree
        )
        lines.extend(card_lines)
        states.append(state)
    worst = (
        "already-decided"
        if "already-decided" in states
        else "unverified"
        if "unverified" in states
        else "undecided"
        if "undecided" in states
        else "registered-open"
    )
    verdicts = {
        "already-decided": (
            "at least one card is already decided — the "
            "deck may not present it as open"
        ),
        "unverified": (
            "at least one card could not be verified "
            "against the record — it is not passed as "
            "undecided"
        ),
        "undecided": (
            "every card stands undecided on the record "
            "this run could read"
        ),
        "registered-open": (
            "every card already stands open on the "
            "register; none is new"
        ),
    }
    lines.append(f"Decisions check: {verdicts[worst]}.")
    lines.append(
        "provenance: "
        + CARD_PROVENANCE.format(
            path=register_path, at=_iso(moment)
        )
        + "."
    )
    status = (
        "FAIL"
        if worst in ("already-decided", "unverified")
        else "PASS"
    )
    fields = {"cards": len(issues), "worst": worst}
    return Found(lines=lines, status=status, fields=fields), fields

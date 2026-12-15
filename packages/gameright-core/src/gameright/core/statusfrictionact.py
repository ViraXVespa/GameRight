"""The friction scrape's consume act (issue
#639), and the ``status friction-scrape``
handler both halves stand on.

A scrape — fired per entry by the append
trigger, or run by the cadence backstop —
records the entries it dispositioned through
this act, in the state file's own form: one
``## <run>`` section, one ``- <heading> —
<note>`` line per entry. The act is the
dedupe law made mechanical:

- **validate before any write** — every
  record's heading must be a heading the pool
  carries, verbatim. An unknown heading
  refuses the whole act and nothing is
  written: a typo'd heading must not silently
  "consume" an entry that is still standing.
- **idempotent over the consumed set** — a
  record naming an already-consumed heading
  is reported as already-consumed and never
  recorded twice, so whichever path reaches
  an entry first, the other's recording of it
  is a named no-op, not a duplicate — and the
  other path's pending read no longer offers
  it at all.
- **all-or-nothing** — the new state text is
  composed whole and written once; a refused
  act leaves the state file byte-identical.

A missing state file is created with the
file's standing header, the scrape cron's own
"create it if absent" step made the tool's.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from . import statusfriction as friction
from . import statusfrictionread as read
from .found import Found
from .statuspacket import _iso

_SEP = " — "

STATE_HEADER = (
    "# Friction scrape — consumed set\n"
    "\n"
    "Headings of pool entries already dispositioned by a scrape run "
    "(verbatim from the pool file). An entry is consumed exactly "
    "once; entries not listed here are still open for a future "
    "scrape.\n"
)


def split_record(record: str, headings) -> tuple[str, str]:
    """One ``--record`` value into (heading,
    note): the heading is matched against the
    pool's headings (``match_heading`` — a
    heading may itself contain `` — ``, so the
    value cannot be split on the separator
    blind); the note is what follows it. A
    value matching no heading stands whole as
    its heading, and the caller's validation
    refuses it by that name."""
    record = record.strip()
    heading = friction.match_heading(record, headings)
    if heading is None:
        return record, ""
    rest = record[len(heading):]
    return heading, rest[len(_SEP):].strip() if rest else ""


def consume_text(
    state_text: str,
    new_records: list[tuple[str, str]],
    run_label: str,
) -> str:
    """The state file's text with one run
    section appended, in the file's own form.
    An absent state file (empty text) gains
    the file's header first. The caller
    validates and partitions before composing
    — this is the write's shape, never its
    judgement."""
    lines: list[str] = []
    if state_text.strip():
        lines.append(state_text.rstrip("\n"))
        lines.append("")
    else:
        lines.append(STATE_HEADER.rstrip("\n"))
        lines.append("")
    lines.append(f"## {run_label}")
    lines.append("")
    for heading, note in new_records:
        lines.append(f"- {heading}{_SEP + note if note else ''}")
    return "\n".join(lines) + "\n"


def run_consume(
    pool_path: Path,
    state_path: Path,
    records: list[str],
    run_label: str,
    *,
    now: datetime | None = None,
) -> tuple[Found, dict]:
    """(Found, report) for the consume act. A
    missing run label refuses before any read:
    the state file's sections are keyed by
    their run, and an unlabelled section would
    be a disposition no run owns."""
    moment = now if now is not None else datetime.now(timezone.utc)
    provenance = friction.PROVENANCE.format(
        pool=str(pool_path), state=str(state_path), at=_iso(moment)
    )
    report: dict = {
        "recorded": [], "already": [], "refused": [],
        "provenance": provenance,
    }

    def refused(lines: list[str], error: str) -> tuple[Found, dict]:
        lines.append(f"provenance: {provenance}.")
        return (
            Found(lines=lines, status="FAIL", fields={"error": error}),
            report,
        )

    if not run_label:
        return refused(
            [
                "Friction consume: the act names its run with "
                "--run (the state file's sections are keyed by "
                "their run — \"2026-12-14 scrape (06:45 CST "
                "run)\" is the standing form). Nothing was "
                "written."
            ],
            "no-run-label",
        )
    section = read.compute_section(pool_path, state_path, None, now=now)
    if section["state"] != "sound":
        return refused(
            [f"Friction consume: {section['problem']}. "
             "Nothing was written."],
            "pool-unreadable",
        )
    known = {e["heading"] for e in section["entries"]}
    parsed = [split_record(r, known) for r in records]
    unknown = [h for h, _n in parsed if h not in known]
    if unknown:
        report["refused"] = unknown
        return refused(
            [
                "Friction consume: "
                + "; ".join(
                    f"\"{h}\" is not a heading the pool carries"
                    for h in unknown
                )
                + " — a record must name its entry verbatim, "
                "or the consumption would stand over nothing. "
                "Nothing was written."
            ],
            "unknown-heading",
        )
    consumed = set(section["consumed"])
    new_records: list[tuple[str, str]] = []
    for heading, note in parsed:
        if heading in consumed:
            report["already"].append(heading)
        else:
            consumed.add(heading)
            new_records.append((heading, note))
            report["recorded"].append(heading)
    lines = [
        f"friction consume over {section['pool']} "
        f"({len(parsed)} record(s) under \"{run_label}\")"
    ]
    for heading in report["recorded"]:
        lines.append(
            f"Friction consume: {heading} — recorded under "
            f"\"{run_label}\"; neither scrape path will "
            "offer it again."
        )
    for heading in report["already"]:
        lines.append(
            f"Friction consume: {heading} — already "
            "consumed; nothing recorded. The dedupe held: "
            "an entry is consumed exactly once, whichever "
            "path reaches it first."
        )
    if new_records:
        state_text = ""
        if state_path.is_file():
            state_text = state_path.read_text(encoding="utf-8-sig")
        state_path.parent.mkdir(parents=True, exist_ok=True)
        state_path.write_text(
            consume_text(state_text, new_records, run_label),
            encoding="utf-8",
        )
        lines.append(
            f"Friction consume: the consumed set at "
            f"{state_path} now records {len(consumed)} "
            "heading(s)."
        )
    else:
        lines.append(
            "Friction consume: every record already stood "
            "in the consumed set; the state file was not "
            "touched."
        )
    lines.append(f"provenance: {provenance}.")
    fields = {
        "state": "sound",
        "recorded": len(report["recorded"]),
        "already": len(report["already"]),
        "consumed": len(consumed),
        "pool": str(pool_path),
    }
    return Found(lines=lines, status="PASS", fields=fields), report


def friction_scrape(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status friction-scrape``."""
    args = ctx.args
    pool = Path(str(getattr(args, "pool", "") or "")).expanduser()
    state = Path(str(getattr(args, "state", "") or "")).expanduser()
    fired_arg = str(getattr(args, "fired", "") or "")
    fired = Path(fired_arg).expanduser() if fired_arg else None
    records = list(getattr(args, "record", None) or [])
    if records:
        found, _report = run_consume(
            pool, state, records, str(getattr(args, "run", "") or "")
        )
        ctx.out.extend(found.lines)
        return found.status, dict(found.fields)
    found, _section = read.run_pending(
        pool,
        state,
        fired,
        record_fired=bool(getattr(args, "record_fired", False)),
    )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)

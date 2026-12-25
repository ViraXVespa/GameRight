from __future__ import annotations
from ..found import (
    Found,
    _clip,
    _content_line,
    _root,
    _subset_scan_problem,
    _yaml_scalar,
    parse_routes,
)


LANDING_REL = "design/landing.yaml"


ENTRY_KEYS = ("run", "fix", "timeout")


DEFAULT_TIMEOUT = 600


TAIL_LINES = 10


def parse_declaration(
    text: str,
) -> tuple[list[dict], list[dict], list[str]]:
    """(entries, direct, problems) for one declaration's
    text: each check entry {name, run, fix, timeout} in
    declaration order, each direct step {name, note} in
    declaration order, and every shape problem in plain
    words. A declaration with problems runs nothing —
    the caller renders them as the refusal."""
    problems: list[str] = []
    scan = _subset_scan_problem(
        text, "landing", lambda line: _clip(line, 80),
        remedy="values are single-line: a wrapped value does not "
        "continue on the next line, so the whole value "
        "belongs on its key's line",
    )
    if scan:
        return [], [], [f"the declaration is not readable: {scan}"]
    data = parse_routes(text)
    for key in data:
        if key not in ("checks", "direct"):
            problems.append(
                f"the declaration names unknown key {key!r} — "
                "a landing declaration declares only checks "
                "and direct"
            )
    raw_checks = data.get("checks")
    if raw_checks is None:
        problems.append(
            "the declaration declares no checks — a landing "
            "declaration names at least one check under checks:"
        )
        return [], [], problems
    if not isinstance(raw_checks, dict):
        problems.append(
            f"checks must be a mapping of check name to its "
            f"entry (run:, fix:, an optional timeout:), "
            f"not {raw_checks!r}"
        )
        return [], [], problems
    if not raw_checks:
        problems.append(
            "the declaration declares no checks — a landing "
            "declaration names at least one check under checks:"
        )
        return [], [], problems
    entries: list[dict] = []
    for name, raw in raw_checks.items():
        where = f"check {name!r}"
        if not isinstance(raw, dict):
            problems.append(
                f"{where} must be a mapping of run:, fix: and "
                f"an optional timeout:, not {raw!r}"
            )
            continue
        for key in raw:
            if key not in ENTRY_KEYS:
                problems.append(
                    f"{where} names unknown key {key!r} — an "
                    "entry declares only run, fix, timeout"
                )
        run = raw.get("run")
        if not isinstance(run, str) or not run.strip():
            problems.append(
                f"{where} declares no run: — an entry names "
                "the command that runs the check"
            )
            run = ""
        fix = raw.get("fix")
        if not isinstance(fix, str) or not fix.strip():
            problems.append(
                f"{where} declares no fix: — an entry names "
                "the remediation its miss prints; a check "
                "whose miss prints no fix is a paragraph in "
                "data form"
            )
            fix = ""
        timeout = DEFAULT_TIMEOUT
        raw_timeout = raw.get("timeout")
        if raw_timeout is not None:
            try:
                timeout = int(str(raw_timeout).strip())
            except ValueError:
                timeout = 0
            if timeout <= 0:
                problems.append(
                    f"{where} timeout is {raw_timeout!r}; a "
                    "timeout is a positive whole number of "
                    "seconds"
                )
                timeout = DEFAULT_TIMEOUT
        entries.append(
            {
                "name": str(name),
                "run": run.strip(),
                "fix": fix.strip(),
                "timeout": timeout,
            }
        )
    direct = _parse_direct(data.get("direct"), problems)
    declared = {entry["name"] for entry in entries}
    for step in direct:
        if step["name"] in declared:
            problems.append(
                f"step {step['name']!r} is named both as a "
                "declared check and as a direct step — it is "
                "one or the other: a declared check runs in "
                "the gate, a direct step is named as running "
                "outside it"
            )
    if problems:
        return [], [], problems
    return entries, direct, []


def _parse_direct(raw_direct, problems: list[str]) -> list[dict]:
    """The declaration's direct steps: [{name, note}] in
    declaration order. An absent section is an empty
    list, never a problem — declarations written before
    the section existed keep working. A present section
    is a mapping of step name to a single-line note (or
    to nothing, for a name that needs no note); any
    other shape is a problem in plain words, appended
    to ``problems``."""
    if raw_direct is None:
        return []
    if not isinstance(raw_direct, dict):
        problems.append(
            f"direct must be a mapping of step name to the "
            f"note saying why it runs outside the gate, "
            f"not {raw_direct!r}"
        )
        return []
    direct: list[dict] = []
    for name, raw in raw_direct.items():
        if isinstance(raw, str):
            note = raw.strip()
        elif isinstance(raw, dict) and not raw:
            note = ""
        else:
            problems.append(
                f"direct step {name!r} must name a "
                f"single-line note or nothing, not {raw!r}"
            )
            note = ""
        direct.append({"name": str(name), "note": note})
    return direct

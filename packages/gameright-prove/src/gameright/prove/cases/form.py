from __future__ import annotations
from gameright.core import platformfact
from ..ruleset import FAILURE_CLASSES, PROVE_CHECK_NAMES
from .constants import PROVE_CASES_FILE


def _run_form(case_id: str, raw: object) -> tuple[str, str, str]:
    """(run, run_kind, problem): what a case's run names. A
    registered prove check name is the check; anything carrying
    the shape of a command line (arguments, a path, a file name)
    is the project's own command — and a command form is split
    here, once, the way the executor will split it (the
    platform's grammar, platformfact.split_command: POSIX
    quoting off Windows, the Windows argv grammar on it), so
    a command whose quoting does not close is refused at
    declaration rather than failed at run time
    (issues #925, #946); a bare word that is neither is refused — it
    is a check name misspelled or a command half-written, and
    guessing which would run the wrong thing."""
    if not isinstance(raw, str) or not raw.strip():
        return "", "", (
            f"{PROVE_CASES_FILE}: case {case_id!r} sets run to "
            f"{raw!r} — write a registered prove check name "
            f"({', '.join(PROVE_CHECK_NAMES)}) or a project "
            "command line (e.g. run: \"python3 tools/check.py\")"
        )
    run = raw.strip()
    if run in PROVE_CHECK_NAMES:
        return run, "check", ""
    first = run.split()[0]
    if len(run.split()) > 1 or "/" in run or "\\" in run or "." in first:
        try:
            platformfact.split_command(run)
        except ValueError as exc:
            if platformfact.is_windows():
                grammar = (
                    "a command is split the way the platform "
                    "splits it (Windows quoting: a quoted "
                    "stretch is one argument, and a backslash "
                    "is a path character, not an escape)"
                )
            else:
                grammar = (
                    "a command is split the way a shell splits "
                    "it (POSIX quoting: a quoted stretch is one "
                    "argument)"
                )
            return "", "", (
                f"{PROVE_CASES_FILE}: case {case_id!r} sets run to "
                f"{run!r}, whose quoting does not close ({exc}) — "
                f"{grammar}, "
                "and a command that does not split is refused here, "
                "at declaration, rather than failed at run time; "
                "close the quote, or write the command so its "
                "arguments need no quoting"
            )
        return run, "command", ""
    return "", "", (
        f"{PROVE_CASES_FILE}: case {case_id!r} sets run to "
        f"{run!r}, which names neither a registered prove check "
        f"({', '.join(PROVE_CHECK_NAMES)}) nor a command line — "
        "a command line carries its arguments or its path "
        '(e.g. run: "python3 tools/check.py"); if you meant a '
        "check, spell its name as registered"
    )

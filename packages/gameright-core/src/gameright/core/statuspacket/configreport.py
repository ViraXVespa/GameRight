from __future__ import annotations
from .configkeys import MECHANISM_KINDS, SIGNAL_MODES, _parse_deadline


def _deadline_map(
    raw: object, where: str, problems: list[str]
) -> dict[str, str]:
    """A ``deadlines:`` setting: a mapping of deadline name to
    the instant it falls at. Every value is validated here, by
    :func:`_parse_deadline`, so an instant the countdown cannot
    stand on is a config problem in plain words — named at load,
    never discovered at packet time."""
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        problems.append(
            f"{where} must be a mapping of deadline name to its "
            f"instant, one `name: instant` line each, not {raw!r}"
        )
        return {}
    deadlines: dict[str, str] = {}
    for name, value in raw.items():
        name = str(name).strip()
        if not name:
            problems.append(f"{where} names a deadline with no name")
            continue
        if not isinstance(value, str) or _parse_deadline(value) is None:
            problems.append(
                f"{where} deadline {name!r} is {value!r}; an instant "
                "is ISO-8601 with its UTC offset "
                "(2027-01-01T00:00:00-06:00) or a local time with "
                "its IANA zone named after it "
                "(2027-01-01 00:00 America/Chicago)"
            )
            continue
        deadlines[name] = value.strip()
    return deadlines


def _path_setting(raw: object, where: str, problems: list[str]) -> str:
    """A single path setting (``checkpoint:`` / ``bullets:``):
    a non-empty string, or a plain-words problem."""
    if raw is None:
        return ""
    if not isinstance(raw, str) or not raw.strip():
        problems.append(f"{where} must be a path, not {raw!r}")
        return ""
    return raw.strip()


def _mechanism_map(
    raw: object, where: str, problems: list[str]
) -> dict[str, str]:
    """A ``mechanisms:`` setting: a mapping of mechanism kind
    to the command that reads that kind's substrate for the
    checkpoint mechanism gate (issue #505) — the laptop
    queue's status command under ``queue``, a cron listing
    under ``cron``, a running-worker listing under
    ``worker``. A kind the gate does not know, or a command
    that is not a non-empty string, is a config problem in
    plain words: a substrate declared in a shape the gate
    cannot run would read as silence at check time, and
    silence is exactly what the gate exists to refuse."""
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        problems.append(
            f"{where} must be a mapping of mechanism kind to "
            f"the command that reads its substrate, one "
            f"`kind: command` line each, not {raw!r}"
        )
        return {}
    mechanisms: dict[str, str] = {}
    for kind, command in raw.items():
        kind = str(kind).strip()
        if kind not in MECHANISM_KINDS:
            problems.append(
                f"{where} names mechanism kind {kind!r}; the "
                f"kinds the gate can stand behind are "
                f"{', '.join(MECHANISM_KINDS)}"
            )
            continue
        if not isinstance(command, str) or not command.strip():
            problems.append(
                f"{where} mechanism {kind!r} is {command!r}; "
                "a mechanism declares the command that reads "
                "its substrate (for the queue, its status "
                "command; for cron and worker, a command "
                "printing the live set, one entry per line)"
            )
            continue
        mechanisms[kind] = command.strip()
    return mechanisms


def _signal_setting(raw: object, where: str, problems: list[str]) -> str:
    """A ``signal:`` setting: a mapping carrying one key,
    ``mode``, whose value is one of the signal gate's
    modes (``shadow`` or ``binding``). Returns the mode,
    or "" when the level declares none. Any other shape
    is a problem in plain words: the setting decides
    whether a go-signal binds, so a value the gate cannot
    read must never default silently — least of all to
    binding."""
    if raw is None:
        return ""
    if not isinstance(raw, dict):
        problems.append(
            f"{where} must be a mapping carrying mode: "
            f"({' or '.join(SIGNAL_MODES)}), not {raw!r}"
        )
        return ""
    for key in raw:
        if key != "mode":
            problems.append(
                f"{where} names unknown key {key!r} — a signal "
                "setting declares only mode"
            )
    mode = raw.get("mode")
    if mode is None:
        return ""
    if not isinstance(mode, str) or mode.strip() not in SIGNAL_MODES:
        problems.append(
            f"{where} mode is {mode!r}; the signal modes are "
            f"{' and '.join(SIGNAL_MODES)} — shadow advises and "
            "never binds, binding makes the printed signal text "
            "the signal"
        )
        return ""
    return mode.strip()


def _path_list(raw: object, where: str, problems: list[str]) -> list[str]:
    """A list of paths from the parsed config: a list of
    non-empty strings (the ``claims:`` sources the
    verify check reads; the ``receipts:`` sources the
    bullets gather reads). Any other shape is a problem
    in plain words."""
    if raw is None:
        return []
    if not isinstance(raw, list):
        problems.append(
            f"{where} must be a list of paths, one `- <path>` "
            f"line each (or a flow list), not {raw!r}"
        )
        return []
    paths: list[str] = []
    for entry in raw:
        if not isinstance(entry, str) or not entry.strip():
            problems.append(
                f"{where} names {entry!r}; a source is a path "
                "to a file that carries its records"
            )
            continue
        if entry.strip() not in paths:
            paths.append(entry.strip())
    return paths


def _report_settings(
    raw: dict, where: str, problems: list[str]
) -> tuple[dict[str, str], str, str, dict[str, str], str, str, str, list[str], str, str, list[str], str, str]:
    """The report wiring one config level declares: its
    (deadlines, checkpoint, bullets, mechanisms, gates,
    dispatch, signal mode, claims sources, decisions,
    landing declaration path, receipts batch sources,
    seat-span store path, stand-down record path), each
    parsed by the same helpers at the top level and
    inside a profile, so the two levels can never
    drift into different shapes."""
    return (
        _deadline_map(raw.get("deadlines"), f"{where} deadlines", problems),
        _path_setting(raw.get("checkpoint"), f"{where} checkpoint", problems),
        _path_setting(raw.get("bullets"), f"{where} bullets", problems),
        _mechanism_map(raw.get("mechanisms"), f"{where} mechanisms", problems),
        _path_setting(raw.get("gates"), f"{where} gates", problems),
        _path_setting(raw.get("dispatch"), f"{where} dispatch", problems),
        _signal_setting(raw.get("signal"), f"{where} signal", problems),
        _path_list(raw.get("claims"), f"{where} claims", problems),
        _path_setting(raw.get("decisions"), f"{where} decisions", problems),
        _path_setting(raw.get("landing"), f"{where} landing", problems),
        _path_list(raw.get("receipts"), f"{where} receipts", problems),
        _path_setting(raw.get("seat_spans"), f"{where} seat spans", problems),
        _path_setting(raw.get("stand_downs"), f"{where} stand downs", problems),
    )

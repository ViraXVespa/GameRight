"""prove cases — a tree's own prove cases, declared as data (issue #545).

The prove programme's first slice: a project declares its own
prove cases in ``design/prove_cases.yaml`` — each case names the
code-map areas it covers, the route that selects it, what runs,
and the judge kind that reads the result. This module is the
declaration and its validation only: nothing here runs a case
(the runner is the programme's second slice). The listing and
the coverage read live in ``casecoverage``.

The grammar is the routes-subset YAML every GameRight
declaration already uses, parsed by core's ``parse_routes`` and
guarded by the shared subset scan, so a present-but-unreadable
file refuses in plain words rather than reading as a partial
declaration — the ruleset's discipline (``ruleset.py``), carried
over wholesale. Stdlib only, like the rest of the family.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from gameright.core import platformfact
from gameright.core.found import _subset_scan_problem, parse_routes

from .ruleset import FAILURE_CLASSES, PROVE_CHECK_NAMES
from gameright.core.doclayout import tree_path


PROVE_CASES_FILE = "design/prove_cases.yaml"
CODE_MAP_FILE = "design/code-map.md"
CM_MAP_FILE = "design/codemap.md"
_CM_ID_RE = re.compile(r"^CM-[a-z0-9]+(-[a-z0-9]+)*$")

# The judge kinds a case can declare — a closed, harness-
# implemented vocabulary (design §1a): exit (the exit code is
# the verdict), result (the command speaks the RESULT grammar;
# its line is the verdict), expect (named lines must be present
# or absent in the output), shot (a shot flow's marks and frames
# are the evidence — the flow runs through the godot-shot
# adapter, slice S3).
JUDGE_KINDS = ("exit", "result", "expect", "shot")

# The git-status triggers a case can route on (the demo's
# when_status): D a deletion, R a rename — the changes whose
# paths a `when` pattern over the diff cannot see, because the
# file is gone or has moved.
STATUS_TRIGGERS = ("D", "R")

# Where a case in the universe comes from: declared (the
# tree wrote it in prove_cases.yaml) or derived (slice S4 —
# the harness derived it from a registry the tree carries,
# casederive). Provenance is metadata, like `why`: it decides
# nothing about what runs or how it is judged, so it stays
# out of the fingerprint (caseledger._declaration_form).
CASE_ORIGINS = ("declared", "derived")

_CASE_ENTRY_KEYS = (
    "covers",
    "when",
    "when_status",
    "run",
    "judge",
    "expect_present",
    "expect_absent",
    "flow",
    "why",
    "classes",
    "exclusive",
    "enabled",
    "skip",
)


@dataclass(frozen=True)
class Case:
    """One prove case: declared in the tree's file and
    validated here, or derived by ``casederive`` from a
    registry the tree carries (``origin`` says which).
    ``run_kind`` says what ``run`` names: "check" (a
    registered prove check), "command" (a project command
    line), or "shot" (no run of its own — the shot
    protocol's runner, named by ``flow``)."""

    id: str
    covers: tuple[str, ...]
    when: tuple[str, ...]
    when_status: tuple[str, ...]
    run: str
    run_kind: str
    judge: str
    expect_present: tuple[str, ...]
    expect_absent: tuple[str, ...]
    flow: str
    why: str
    classes: tuple[str, ...]
    exclusive: bool
    enabled: bool
    skip: str
    origin: str = "declared"

    @property
    def state(self) -> str:
        """skipped (a skip with its reason stands), disabled
        (enabled: false), or live — the coverage read's three
        buckets; a skipped or disabled case earns no credit."""
        if self.skip:
            return "skipped"
        if not self.enabled:
            return "disabled"
        return "live"


def _cases_problem(text: str) -> str:
    """The first line of prove-cases text the subset parser
    cannot use, or '' — the shared subset scan under
    prove-cases' own noun (see ruleset._prove_rules_problem)."""
    return _subset_scan_problem(text, "prove-cases", lambda line: line[:80])


def _pattern_list(case_id: str, key: str, raw: object) -> tuple[tuple[str, ...] | None, str]:
    if not isinstance(raw, list) or not all(
        isinstance(item, str) and item.strip() for item in raw
    ):
        return None, (
            f"{PROVE_CASES_FILE}: case {case_id!r} sets {key} to "
            f"{raw!r} — write a list of path patterns "
            f'(e.g. {key}: ["src/*", "design/*.md"])'
        )
    return tuple(item.strip() for item in raw), ""


def _needle_list(case_id: str, key: str, raw: object) -> tuple[tuple[str, ...] | None, str]:
    if not isinstance(raw, list) or not all(
        isinstance(item, str) and item.strip() for item in raw
    ):
        return None, (
            f"{PROVE_CASES_FILE}: case {case_id!r} sets {key} to "
            f"{raw!r} — write a list of output lines the judge "
            "looks for, one line per entry"
        )
    return tuple(item.strip() for item in raw), ""


def _bool_setting(case_id: str, key: str, raw: object, default: bool) -> tuple[bool, str]:
    if raw is None:
        return default, ""
    text = str(raw).strip().lower()
    if text not in ("true", "false"):
        return default, (
            f"{PROVE_CASES_FILE}: case {case_id!r} sets {key} to "
            f"{raw!r} — write true or false"
        )
    return text == "true", ""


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


def _case_entry(case_id: str, spec: object) -> tuple[Case | None, str]:
    """One declared case, validated, or a plain-words problem.
    Anything the format cannot carry is refused here, in words,
    rather than ignored in silence downstream (the ruleset's
    _rules_entry discipline)."""
    if (
        not isinstance(case_id, str)
        or not case_id.strip()
        or case_id.split() != [case_id]
        or ":" in case_id
    ):
        return None, (
            f"{PROVE_CASES_FILE}: a case is named {case_id!r} — "
            "write each case's name as one word (letters, digits, "
            "hyphens; a kind rides inside the word — shot-pause, "
            "never shot:pause, because the grammar reads a colon "
            "as the split between a key and its value)"
        )
    if not isinstance(spec, dict):
        if isinstance(spec, str) and spec.rstrip().endswith(":"):
            return None, (
                f"{PROVE_CASES_FILE}: the entry for case "
                f"{case_id!r} is the text {spec!r} — the tail of "
                f"a colon name ({case_id}:{spec}), and a case "
                "name is one word: write it hyphenated "
                f"({case_id}-{spec.rstrip(':')}) and indent its "
                "settings under that name"
            )
        return None, (
            f"{PROVE_CASES_FILE}: the entry for case {case_id!r} "
            f"is {spec!r}, not a mapping of settings — write it "
            "as a mapping (covers / when / run / judge / ...)"
        )
    for key in spec:
        if key not in _CASE_ENTRY_KEYS:
            return None, (
                f"{PROVE_CASES_FILE}: case {case_id!r} declares "
                f"{key!r}, which is not a prove-case setting (the "
                f"settings are {', '.join(_CASE_ENTRY_KEYS)})"
            )
    covers_raw = spec.get("covers")
    if not isinstance(covers_raw, list) or not covers_raw or not all(
        isinstance(item, str) and item.strip() for item in covers_raw
    ):
        return None, (
            f"{PROVE_CASES_FILE}: case {case_id!r} sets covers "
            f"to {covers_raw!r} — write the code-map areas the "
            "case stands for, as a list of their slugs "
            '(e.g. covers: [combat, boot]); a case that covers '
            "nothing proves nothing"
        )
    covers = tuple(item.strip() for item in covers_raw)
    when: tuple[str, ...] = ()
    if "when" in spec:
        parsed, problem = _pattern_list(case_id, "when", spec["when"])
        if problem:
            return None, problem
        when = parsed or ()
    when_status: tuple[str, ...] = ()
    if "when_status" in spec:
        raw_status = spec["when_status"]
        if not isinstance(raw_status, list) or not all(
            isinstance(item, str) and item.strip() for item in raw_status
        ):
            return None, (
                f"{PROVE_CASES_FILE}: case {case_id!r} sets "
                f"when_status to {raw_status!r} — write a list "
                "of git-status triggers (D for a deletion, R "
                "for a rename)"
            )
        triggers = tuple(item.strip().upper() for item in raw_status)
        for item in triggers:
            if item not in STATUS_TRIGGERS:
                return None, (
                    f"{PROVE_CASES_FILE}: case {case_id!r} names "
                    f"status trigger {item!r}, which is not one "
                    f"of the triggers ({', '.join(STATUS_TRIGGERS)}: "
                    "D a deletion, R a rename — the changes a "
                    "path pattern cannot see)"
                )
        when_status = triggers
    judge_raw = spec.get("judge")
    judge = str(judge_raw).strip().lower() if judge_raw is not None else ""
    if judge not in JUDGE_KINDS:
        return None, (
            f"{PROVE_CASES_FILE}: case {case_id!r} sets judge "
            f"to {judge_raw!r} — write one of the judge kinds "
            f"({', '.join(JUDGE_KINDS)}): exit (the exit code is "
            "the verdict), result (the command speaks the RESULT "
            "grammar), expect (named lines present or absent in "
            "the output), shot (a shot flow's evidence)"
        )
    flow = ""
    if judge == "shot":
        flow_raw = spec.get("flow")
        if not isinstance(flow_raw, str) or not flow_raw.strip():
            return None, (
                f"{PROVE_CASES_FILE}: case {case_id!r} is judged "
                "by shot but names no flow — write flow: <name>, "
                "the shot flow whose marks and frames are the "
                "case's evidence"
            )
        flow = flow_raw.strip()
    elif "flow" in spec:
        return None, (
            f"{PROVE_CASES_FILE}: case {case_id!r} declares a "
            "flow, but only a shot-judged case carries one — "
            "the flow is that judge's evidence"
        )
    run, run_kind = "", ""
    if "run" in spec:
        run, run_kind, problem = _run_form(case_id, spec["run"])
        if problem:
            return None, problem
    elif judge != "shot":
        return None, (
            f"{PROVE_CASES_FILE}: case {case_id!r} declares no "
            "run — write what runs: a registered prove check "
            "name or a project command line"
        )
    else:
        run_kind = "shot"
    expect_present: tuple[str, ...] = ()
    expect_absent: tuple[str, ...] = ()
    if "expect_present" in spec:
        parsed, problem = _needle_list(case_id, "expect_present", spec["expect_present"])
        if problem:
            return None, problem
        expect_present = parsed or ()
    if "expect_absent" in spec:
        parsed, problem = _needle_list(case_id, "expect_absent", spec["expect_absent"])
        if problem:
            return None, problem
        expect_absent = parsed or ()
    if judge == "expect" and not expect_present and not expect_absent:
        return None, (
            f"{PROVE_CASES_FILE}: case {case_id!r} is judged by "
            "expect but names no lines — write expect_present "
            "and/or expect_absent: the lines the judge requires "
            "or forbids in the run's output"
        )
    if judge != "expect" and (expect_present or expect_absent):
        return None, (
            f"{PROVE_CASES_FILE}: case {case_id!r} declares "
            "expect lines, but only an expect judge reads them — "
            "the lines are that judge's parameters"
        )
    classes: tuple[str, ...] = ()
    if "classes" in spec:
        raw_classes = spec["classes"]
        if not isinstance(raw_classes, list) or not all(
            isinstance(item, str) for item in raw_classes
        ):
            return None, (
                f"{PROVE_CASES_FILE}: case {case_id!r} sets "
                f"classes to {raw_classes!r} — write a list of "
                f"failure classes (any of: {', '.join(FAILURE_CLASSES)}), "
                "or [] for none"
            )
        lowered = tuple(item.strip().lower() for item in raw_classes)
        for item in lowered:
            if item not in FAILURE_CLASSES:
                return None, (
                    f"{PROVE_CASES_FILE}: case {case_id!r} names "
                    f"failure class {item!r}, which is not one "
                    f"of the classes ({', '.join(FAILURE_CLASSES)})"
                )
        classes = lowered
    exclusive, problem = _bool_setting(case_id, "exclusive", spec.get("exclusive"), False)
    if problem:
        return None, problem
    enabled, problem = _bool_setting(case_id, "enabled", spec.get("enabled"), True)
    if problem:
        return None, problem
    skip = ""
    if "skip" in spec:
        raw_skip = spec["skip"]
        if not isinstance(raw_skip, str) or not raw_skip.strip():
            return None, (
                f"{PROVE_CASES_FILE}: case {case_id!r} declares "
                "a skip with no reason — a skip must carry its "
                "reason, in words, where coverage prints it "
                '(e.g. skip: "the fixture tree is not built yet")'
            )
        skip = raw_skip.strip()
    why = spec.get("why")
    if why is not None and not isinstance(why, str):
        return None, (
            f"{PROVE_CASES_FILE}: case {case_id!r} sets why to "
            f"{why!r} — write one line of plain words, or no "
            "why at all"
        )
    return Case(
        id=case_id,
        covers=covers,
        when=when,
        when_status=when_status,
        run=run,
        run_kind=run_kind,
        judge=judge,
        expect_present=expect_present,
        expect_absent=expect_absent,
        flow=flow,
        why=(why or "").strip(),
        classes=classes,
        exclusive=exclusive,
        enabled=enabled,
        skip=skip,
    ), ""


def prove_cases(root: Path) -> tuple[list[Case] | None, str]:
    """(cases, problem) for a tree's design/prove_cases.yaml.

    The cases in declaration order (declaration order is run
    order). cases is None when the tree carries no cases file —
    the reads then say so plainly. A present but unreadable or
    malformed file gives cases None and a plain-words problem:
    the reads refuse over it rather than judge a declaration
    the tree did not make."""
    path = tree_path(root, PROVE_CASES_FILE)
    if not path.exists():
        return None, ""
    if not path.is_file():
        return None, f"{PROVE_CASES_FILE} is a directory, not a file: no cases were read"
    try:
        raw = path.read_bytes()
    except OSError as exc:
        return None, f"{PROVE_CASES_FILE} cannot be read: {exc.strerror or exc}"
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return None, f"{PROVE_CASES_FILE} is not readable UTF-8 text"
    problem = _cases_problem(text)
    if problem:
        return None, f"{PROVE_CASES_FILE} is not readable prove cases: {problem}"
    data = parse_routes(text)
    for key in data:
        if key != "cases":
            return None, (
                f"{PROVE_CASES_FILE}: the top level declares "
                f"{key!r} — the only top-level key is 'cases', "
                "the mapping of case names to their settings"
            )
    declared = data.get("cases")
    if not isinstance(declared, dict):
        return None, (
            f"{PROVE_CASES_FILE}: 'cases' is {declared!r}, not a "
            "mapping of case names to settings"
            if "cases" in data
            else f"{PROVE_CASES_FILE}: no 'cases' mapping — the "
            "declaration declares its cases under a top-level "
            "'cases:' mapping of case names to their settings"
        )
    cases: list[Case] = []
    for case_id, spec in declared.items():
        case, problem = _case_entry(case_id, spec)
        if problem:
            return None, problem
        cases.append(case)
    return cases, ""


def _slugify(system: str) -> str:
    """A code-map system name in slug form: the name before
    any ` — ` description, lowercased, every run of
    non-alphanumerics collapsed to one hyphen — the form
    roadmap_rows.slugify derives (read here because
    gameright-prove carries no gameright-doc dependency;
    core's statusrows reads the same vocabulary the same
    way)."""
    name = system.split(" — ", 1)[0].strip().lower()
    return re.sub(r"[^a-z0-9]+", "-", name).strip("-")


def _cm_vocabulary(root: Path) -> tuple[list[str] | None, bool]:
    """(slugs, map_present): the CM- codemap's vocabulary —
    the row IDs of design/codemap.md's table (header
    ``| ID | Area | ...``), in the map's own order, slug
    form being the IDs' own form. The second declared form
    of the code map (issue #1473): a game tree carries its
    map in the CM- grammar, and the coverage read consumes
    it — the rows design docs cite by ID are the areas a
    case can stand for. Read in this module's light form,
    like the carried grammar's read below: rows whose
    first cell is no CM- ID are not rows of the map."""
    path = tree_path(root, CM_MAP_FILE)
    if not path.is_file():
        return None, False
    try:
        text = path.read_bytes().decode("utf-8-sig", errors="replace")
    except OSError:
        return None, True
    slugs: list[str] = []
    seen_header = False
    for line in text.splitlines():
        if not line.lstrip().startswith("|"):
            if seen_header:
                break
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 2:
            continue
        if (
            not seen_header
            and cells[0].lower() == "id"
            and cells[1].lower() == "area"
        ):
            seen_header = True
            continue
        if not seen_header:
            continue
        slug = _slugify(cells[0])
        if _CM_ID_RE.match(cells[0]) and slug not in slugs:
            slugs.append(slug)
    return (slugs or None), True


def code_map_vocabulary(root: Path) -> tuple[list[str] | None, bool]:
    """(slugs, map_present): the code-map areas a tree
    declares, in the map's own order — the systems table's
    first cells, in slug form. slugs is None when no
    vocabulary can be read: no design/code-map.md
    (map_present False), or a map carrying no systems table
    a vocabulary can be read from (map_present True). A
    tree carrying its map in the CM- grammar instead
    (design/codemap.md, issue #1473) reads its vocabulary
    from that table's row IDs."""
    path = tree_path(root, CODE_MAP_FILE)
    if not path.is_file():
        return _cm_vocabulary(root)
    try:
        text = path.read_bytes().decode("utf-8-sig", errors="replace")
    except OSError:
        return None, True
    slugs: list[str] = []
    seen_header = False
    for line in text.splitlines():
        if not line.lstrip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 2:
            continue
        left, right = cells[0], cells[1]
        if left.lower() == "system" and "live" in right.lower():
            seen_header = True
            continue
        if not seen_header:
            continue
        if not left or set(left.replace("-", "")) == set():
            continue
        slug = _slugify(left)
        if slug and slug not in slugs:
            slugs.append(slug)
    return (slugs or None), True


def cases_map_problem(cases: list[Case], vocabulary: list[str]) -> str:
    """The first case whose covers names an area the tree's
    code map does not declare, as a plain-words problem, or
    ''. A case standing for an area that does not exist is a
    drift defect in the declaration, refused here rather
    than credited by the coverage read."""
    known = set(vocabulary)
    for case in cases:
        for slug in case.covers:
            if slug not in known:
                return (
                    f"{PROVE_CASES_FILE}: case {case.id!r} covers "
                    f"{slug!r}, which {CODE_MAP_FILE} does not "
                    "declare — the areas are "
                    f"{', '.join(vocabulary)}; name the area the "
                    "case stands for, or add its row to the map"
                )
    return ""

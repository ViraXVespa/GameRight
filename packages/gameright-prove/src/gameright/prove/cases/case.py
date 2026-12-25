from __future__ import annotations
from ..ruleset import FAILURE_CLASSES, PROVE_CHECK_NAMES
from .constants import Case, JUDGE_KINDS, PROVE_CASES_FILE, STATUS_TRIGGERS, _CASE_ENTRY_KEYS, _bool_setting, _needle_list, _pattern_list
from .form import _run_form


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

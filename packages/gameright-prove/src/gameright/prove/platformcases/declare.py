"""Read and validate ``design/platform_cases.yaml``."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from gameright.core.platformfact import NAMED_PLATFORMS
from gameright.core.platformtests import (
    PLATFORM_CASES_FILE, PlatformTestsError, read_declaration)
from ..cases import Case, PROVE_CASES_FILE, _case_entry

_SHARED = ("covers", "run", "judge", "expect_present", "expect_absent", "why")
_OWN = ("tests", "platforms", "needs", "known", "timeout")
_KNOWN_RE = re.compile(r"^([a-z]+)=([\w.-]+/[\w.-]+)#(\d+)$")


@dataclass(frozen=True)
class PlatformCase:
    case: Case
    tests: tuple[str, ...] = ()
    platforms: tuple[str, ...] = NAMED_PLATFORMS
    known: dict[str, tuple[str, ...]] = field(default_factory=dict)
    timeout: int = 0
    needs: tuple[str, ...] = ()

    @property
    def id(self) -> str:
        return self.case.id


def _problem(case_id: str, text: str) -> str:
    return f"{PLATFORM_CASES_FILE}: case {case_id!r} {text}"


def _strings(raw: object) -> tuple[str, ...] | None:
    if not isinstance(raw, list) or not raw or not all(
            isinstance(i, str) and i.strip() for i in raw):
        return None
    return tuple(i.strip() for i in raw)


def _entry(root: Path, case_id: str, spec: object) -> tuple[PlatformCase | None, str]:
    if not isinstance(spec, dict):
        return None, _problem(case_id, "is not a mapping of settings")
    for key in spec:
        if key not in _SHARED + _OWN:
            return None, _problem(
                case_id, f"declares {key!r}; the settings are {', '.join(_SHARED + _OWN)}")
    tests: tuple[str, ...] = ()
    if "tests" in spec:
        if "run" in spec:
            return None, _problem(case_id, "declares both run and tests; declare one")
        listed = _strings(spec["tests"])
        if listed is None:
            return None, _problem(case_id, "needs tests as a list of test module paths")
        tests = tuple(t.replace("\\", "/") for t in listed)
        for entry in tests:
            rel, _, part = entry.partition("::")
            if not rel.endswith(".py") or not (root / rel).is_file():
                return None, _problem(case_id, f"lists {rel}, which is not a test module in the tree")
            if part and Path(rel).name.startswith("test"):
                return None, _problem(
                    case_id, f"lists part of {rel}; a suite module moves whole, and only a "
                    "module outside suite discovery can be named by part")
    shared = {k: spec[k] for k in _SHARED if k in spec}
    shared.setdefault("judge", "exit")
    if tests:
        shared["run"] = "python -m unittest"
    case, problem = _case_entry(case_id, shared)
    if problem:
        return None, problem.replace(PROVE_CASES_FILE, PLATFORM_CASES_FILE)
    if case.judge == "shot" or case.run_kind != "command":
        return None, _problem(case_id, "must run a command line or tests, judged by exit, result or expect")
    if not case.why:
        return None, _problem(case_id, "has no why; state in one line what the case proves")
    platforms = NAMED_PLATFORMS
    if "platforms" in spec:
        named = _strings(spec["platforms"])
        if named is None or any(p not in NAMED_PLATFORMS for p in named):
            return None, _problem(case_id, f"needs platforms from {', '.join(NAMED_PLATFORMS)}")
        platforms = named
    known: dict[str, tuple[str, ...]] = {}
    if "known" in spec:
        for item in _strings(spec["known"]) or ("",):
            match = _KNOWN_RE.match(item)
            if not match or match[1] not in platforms:
                return None, _problem(
                    case_id, f"has known entry {item!r}; write <platform>=<owner>/<repo>#<issue> "
                    "for a platform the case runs on")
            ref = f"{match[2]}#{match[3]}"
            known[match[1]] = known.get(match[1], ()) + (ref,)
    timeout = 0
    if "timeout" in spec:
        raw = str(spec["timeout"]).strip()
        if not raw.isdigit() or int(raw) <= 0:
            return None, _problem(case_id, "needs timeout as a whole number of seconds above 0")
        timeout = int(raw)
    needs: tuple[str, ...] = ()
    if "needs" in spec:
        listed = _strings(spec["needs"])
        if listed is None:
            return None, _problem(case_id, "needs needs as a list of programs")
        needs = listed
    return PlatformCase(case, tests, tuple(platforms), known, timeout, needs), ""


def load_platform_cases(root: Path) -> tuple[list[PlatformCase] | None, dict[str, str], str]:
    """(cases, scope, problem). cases is None with no problem when
    the tree declares no platform cases."""
    try:
        data = read_declaration(root)
    except PlatformTestsError as exc:
        return None, {}, str(exc)
    if data is None:
        return None, {}, ""
    extra = [k for k in data if k not in ("scope", "cases")]
    if extra:
        return None, {}, f"{PLATFORM_CASES_FILE}: unknown top-level key {extra[0]!r}; use scope and cases"
    scope = data.get("scope")
    if not isinstance(scope, dict) or set(scope) != set(NAMED_PLATFORMS) or not all(
            isinstance(v, str) and v.strip() for v in scope.values()):
        return None, {}, (f"{PLATFORM_CASES_FILE}: scope must state what the sweep covers on each of "
                          f"{', '.join(NAMED_PLATFORMS)}")
    declared = data.get("cases")
    if not isinstance(declared, dict) or not declared:
        return None, {}, f"{PLATFORM_CASES_FILE}: no cases are declared under cases"
    cases: list[PlatformCase] = []
    seen: dict[str, str] = {}
    for case_id, spec in declared.items():
        case, problem = _entry(root, case_id, spec)
        if problem:
            return None, {}, problem
        for rel in case.tests:
            if rel in seen:
                return None, {}, _problem(case_id, f"lists {rel}, already held by {seen[rel]!r}")
            seen[rel] = case_id
        cases.append(case)
    return cases, {k: v.strip() for k, v in scope.items()}, ""

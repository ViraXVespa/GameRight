from __future__ import annotations
import re
from dataclasses import dataclass
from gameright.core.found import _subset_scan_problem, parse_routes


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

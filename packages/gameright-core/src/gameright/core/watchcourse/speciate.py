from __future__ import annotations
import re
from .. import suiterun, watch, watchact, watchverdict


# The staleness tells, drawn from the standing tools'
# own vocabularies, each paired with the species it
# names. A tell is a line-shape the staleness class
# states in its own words; a line carrying none is
# not the class, however the check is named.
STALE_TELLS: tuple[tuple[str, str], ...] = (
    ("baselines only ever move down", "baseline banking"),
    ("RESULT FAIL baselines=", "baseline banking"),
    ("baseline-beyond-growth", "baseline banking"),
    ("standing heads", "baseline banking"),
    ("would rise", "baseline banking"),
    ("STALE\t", "baseline banking"),
    ("DUPE-STALE\t", "baseline banking"),
    ("is stale against", "stale generated surface"),
    ("stale generated", "stale generated surface"),
    ("derived content: the landing regeneration",
     "stale generated surface"),
    ("carries no row for", "stale generated surface"),
    ("stale: the ", "stale generated surface"),
)


# Lines that state no ground and are never judged:
# the runner's carriage, the workflow commands, the
# suite headings (judged by their bodies), and the
# bare verdict lines (the verdict, not the reason —
# a verdict line carrying a tell is judged by it).
_CARRIAGE_PREFIXES = (
    "Process completed with exit code",
    "SUITE FAIL:",
    "SUITE PASS:",
    "Failing suites:",
    "Node.js 20 is deprecated",
    "::",
)


_ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


_TIMESTAMP_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z\s+"
)


_CASE_FAIL_RE = re.compile(r"^case \S+: (FAIL|UNRUNNABLE)\b")


_CHECK_HEADING_RE = re.compile(r"^check \S+: (FAIL|PASS|SKIP)\b")


_FAILURE_LINE_RE = re.compile(
    r"^(FAIL\b|FAIL\t|ERROR\b|RESULT FAIL|problem:|stale:)"
)


_DOTTED_RE = re.compile(r"\(([\w.]+)\)")


def _clean_lines(raw: list[str]) -> list[str]:
    """One check's raw board lines in judged form:
    ANSI carriage stripped, the log's timestamp
    prefixes stripped, blank lines dropped."""
    out: list[str] = []
    for line in raw:
        line = _ANSI_RE.sub("", line)
        line = _TIMESTAMP_RE.sub("", line).rstrip()
        if line.strip():
            out.append(line)
    return out


def _is_carriage(line: str) -> bool:
    if line.startswith(_CARRIAGE_PREFIXES):
        return True
    if _CHECK_HEADING_RE.match(line):
        return True
    if line.startswith("RESULT ") and not _tells_in(line):
        return True
    return False


def _tells_in(line: str) -> list[str]:
    return [species for tell, species in STALE_TELLS if tell in line]


def speciate_check(name: str, raw_lines: list[str]) -> dict:
    """Speciate one failing check from its own lines.
    Returns ``{name, species, tests, stop, lines}``:
    on a staleness read, ``species`` names the class
    (the distinct tell species, in tell order) and
    ``tests`` carries the board-named failing tests
    the re-proof re-runs; on a stop, ``stop`` names
    the species the red speciated as — "real defect"
    when a failure block or line states a ground no
    tell names, "indeterminate" when the lines carry
    no failure ground to judge at all — and ``lines``
    carries the grounds read, for the stop's record.
    A failed case speciates as a real defect on the
    prove triage's own rule, before any tell is
    weighed."""
    lines = _clean_lines(raw_lines)
    judged = [line for line in lines if not _is_carriage(line)]
    for line in judged:
        if _CASE_FAIL_RE.match(line):
            return {
                "name": name, "species": None, "tests": [],
                "stop": "real defect", "lines": [line],
            }
    blocks = suiterun.parse_failure_blocks("\n".join(judged))
    tests: list[str] = []
    species: list[str] = []
    if blocks:
        for _kind, test, exc in blocks:
            match = _DOTTED_RE.search(test)
            if match:
                tests.append(match.group(1))
            found = _tells_in(exc)
            if not found:
                return {
                    "name": name, "species": None, "tests": tests,
                    "stop": "real defect", "lines": [exc],
                }
            for item in found:
                if item not in species:
                    species.append(item)
        return {
            "name": name, "species": ", ".join(species),
            "tests": tests, "stop": None, "lines": [],
        }
    failure_lines = [
        line for line in judged
        if _FAILURE_LINE_RE.match(line) or "refus" in line
    ]
    if not failure_lines:
        return {
            "name": name, "species": None, "tests": [],
            "stop": "indeterminate",
            "lines": judged[:5],
        }
    for line in failure_lines:
        found = _tells_in(line)
        if not found:
            return {
                "name": name, "species": None, "tests": [],
                "stop": "real defect", "lines": [line],
            }
        for item in found:
            if item not in species:
                species.append(item)
    return {
        "name": name, "species": ", ".join(species),
        "tests": tests, "stop": None, "lines": [],
    }


def speciate(failing: list[dict]) -> tuple[list[dict] | None, dict | None]:
    """Speciate a settled-red PR's failing set whole.
    Returns (speciated, None) when every failing check
    speciates as the staleness class — the speciated
    rows in the read's recorded form — or (None, stop)
    at the first check that does not, the stop naming
    the check, its species, and the lines read."""
    speciated: list[dict] = []
    for check in failing:
        read = speciate_check(check.get("name") or "", check.get("lines") or [])
        if read["stop"]:
            return None, {
                "check": read["name"],
                "species": read["stop"],
                "lines": read["lines"],
            }
        speciated.append({
            "name": read["name"],
            "species": read["species"],
            "tests": read["tests"],
        })
    return speciated, None

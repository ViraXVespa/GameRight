"""The prove failures' speciation (issue #728).

``gameright prove triage`` performs the protocol the retired
triage-prove-failures skill carried as prose: run the
umbrella the way the failure arrived, read each failing
check's own lines, name every failure's species over the
closed four — real defect, baseline banking, stale
generated surface, registry divergence — and take only the
remedy that species names. The shape audit denominated the
skill mechanical: speciation over a closed taxonomy, the
classification reading the failing checks' own lines
against fixed tells, the tie-breakers stated, not
improvised. This module classifies; ``triagereport.py``
composes the report and ``prove.py`` runs the umbrella. A
species is never invented: a failure no tell names is
reported indeterminate, its lines carried verbatim.

The stated tie-breakers, in the order they are applied:

- A size check (file-cap, docs-size, script-cap) whose
  ratchet lines stand is baseline banking, denominated by
  its rows. A stray (script-cap) is a placement error,
  never baselined, and speciates as a real defect in any
  company; a size failure with no ratchet engaged is the
  change set's own over-cap debt — a real defect, since
  there is no baseline standing to bank against.
- A catalogs stale line is a stale generated surface —
  unless the tree's generated catalog denominates commands
  the running build's registry does not carry. Then the
  running build lags the tree's registry and the species
  is registry divergence: the tree build's verdict judges,
  and the surfaces are never regenerated with the lagging
  build, which would stamp them with the smaller registry.
  A doc reference naming a command the catalog denominates
  but the running registry lacks speciates the same way;
  one no registry denominates is a real defect.
- Every other failing check, and every failed or
  unrunnable case, is a real defect.

The command performs no remedy: the remedies are the
owning surfaces' acts (a re-save, a regeneration, a fix),
and a raise is a deliberately recorded act. Triage names
the species and the remedy; the close-out is a re-run.
"""

from __future__ import annotations

import re
from pathlib import Path

DEFECT = "real defect"
BANKING = "baseline banking"
STALE_SURFACE = "stale generated surface"
DIVERGENCE = "registry divergence"
INDETERMINATE = "indeterminate"

_SPECIES_ORDER = (BANKING, STALE_SURFACE, DIVERGENCE, DEFECT, INDETERMINATE)

_SIZE_CHECKS = ("file-cap", "docs-size", "script-cap")
_STALE_ROWS = ("STALE\t", "DUPE-STALE\t")
_UNBASELINED_ROWS = ("NEW\t", "GREW\t", "DUPE-NEW\t", "DUPE-GREW\t")
_RATCHET_HEADS = ("baseline: ", "baseline dupes: ")
_ROW_RE = re.compile(r"^[A-Z][A-Z-]*\t")

_CHECK_HEADING = re.compile(
    r"^check ([a-z0-9-]+): (PASS|FAIL|INFO)(?: \((.+)\))?$"
)
_CASE_HEADING = re.compile(
    r"^case (.+): (PASS|FAIL|UNRUNNABLE|SKIPPED)(?: \((.+)\))?"
    r"(?: — (.+))?$"
)
_CATALOG_HEADING = re.compile(
    r"^### `gameright ([a-z][a-z0-9-]*) ([a-z][a-z0-9-]*)`", re.M
)
_STALE_PROBLEM = re.compile(
    r"^generated/(\S+) is stale against the registry \(regenerate it\)$"
)
_BAD_REF_PROBLEM = re.compile(
    r"`gameright ([a-z][a-z0-9-]*) ([a-z][a-z0-9-]*)` "
    r"is not a registered command$"
)


def surface_commands(root: Path) -> set[tuple[str, str]] | None:
    """The command set the tree's generated catalog
    denominates, or None when no catalog stands to read."""
    path = root / "generated" / "catalog.md"
    if not path.is_file():
        return None
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    return {(m.group(1), m.group(2)) for m in _CATALOG_HEADING.finditer(text)}


def _sections(lines: list[str]):
    """The umbrella's printed failures, lifted back into
    per-check sections: [(name, body lines)] for the FAIL
    checks (their bodies stand indented two spaces on the
    umbrella's face), [(id, verdict, detail)] for the FAIL
    and UNRUNNABLE cases."""
    checks: list[tuple[str, list[str]]] = []
    cases: list[tuple[str, str, str]] = []
    current: list[str] | None = None
    for line in lines:
        match = _CHECK_HEADING.match(line)
        if match:
            current = [] if match.group(2) == "FAIL" else None
            if current is not None:
                checks.append((match.group(1), current))
            continue
        match = _CASE_HEADING.match(line)
        if match:
            current = None
            if match.group(2) in ("FAIL", "UNRUNNABLE"):
                cases.append(
                    (match.group(1), match.group(2), match.group(4) or "")
                )
            continue
        if line.startswith("cases:"):
            current = None
            continue
        if current is not None and line.startswith("  "):
            current.append(line[2:])
    return checks, cases


def _problems(lines: list[str]) -> list[str]:
    """A check's FAIL problem lines, the tab marker stripped."""
    return [ln[5:] for ln in lines if ln.startswith("FAIL\t")]


def _classify_size(name: str, lines: list[str]):
    """A size check's entries, denominated by its rows."""
    entries = []
    strays = [ln for ln in lines if ln.startswith("STRAY\t")]
    if strays:
        entries.append((DEFECT, strays, "a stray is a placement "
                        "error, never baselined debt"))
    ratchet = any(ln.startswith(_RATCHET_HEADS) for ln in lines)
    if ratchet:
        stale = [ln for ln in lines if ln.startswith(_STALE_ROWS)]
        unbaselined = [ln for ln in lines
                       if ln.startswith(_UNBASELINED_ROWS)]
        record = [
            ln for ln in lines
            if "baseline" in ln
            and not _ROW_RE.match(ln)
            and not ln.startswith(_RATCHET_HEADS)
            and not ln.startswith("The baseline is the standing debt")
        ]
        rows = stale + unbaselined + record
        if rows:
            parts = []
            if stale:
                parts.append(
                    f"{len(stale)} stale entr"
                    f"{'y' if len(stale) == 1 else 'ies'} bank on a "
                    "plain re-save"
                )
            if unbaselined:
                parts.append(
                    f"{len(unbaselined)} unbaselined (new or grown) "
                    "— pay down, or a recorded raise"
                )
            if record:
                parts.append(
                    f"{len(record)} baseline-record problem(s)"
                )
            entries.append((BANKING, rows, "; ".join(parts)))
        else:
            entries.append((INDETERMINATE, lines, "the ratchet "
                            "stands engaged but names no row"))
    elif not strays:
        debt = [
            ln for ln in lines
            if ln.startswith(("OVER\t", "DUPE\t", "OVER "))
            or " bytes=" in ln
        ]
        if debt:
            entries.append((DEFECT, debt, "over-cap debt with no "
                            "baseline standing to bank against"))
        else:
            entries.append((INDETERMINATE, lines, "no tell names "
                            "a species in its own lines"))
    return entries


def _classify_catalogs(lines, surface, running):
    """Catalogs' two problem shapes, each speciated by its
    own lines: the stale files (a stale surface, or the
    running build's lag when the catalog denominates
    commands it does not carry) and the bad references."""
    entries = []
    problems = _problems(lines)
    extras = sorted(surface - running) if surface is not None else []
    stale_files = []
    other = []
    for problem in problems:
        match = _STALE_PROBLEM.match(problem)
        if match:
            stale_files.append(match.group(1))
        else:
            other.append(problem)
    if stale_files:
        rows = [
            f"generated/{name} is stale against the registry"
            for name in stale_files
        ]
        if extras:
            ids = ", ".join(f"gameright {g} {n}" for g, n in extras)
            entries.append((
                DIVERGENCE, rows,
                f"the generated catalog denominates "
                f"{len(extras)} command(s) this build does not "
                f"carry ({ids}) — this build lags the tree's "
                "registry, so its catalogs verdict cannot judge "
                "the change set",
            ))
        else:
            entries.append((
                STALE_SURFACE, rows,
                f"{len(stale_files)} generated surface(s) stale "
                "against the registry",
            ))
    defects, diverged = [], []
    for problem in other:
        match = _BAD_REF_PROBLEM.search(problem)
        if match and surface is not None and (
            (match.group(1), match.group(2)) in surface
            and (match.group(1), match.group(2)) not in running
        ):
            diverged.append(problem)
        else:
            defects.append(problem)
    if diverged:
        entries.append((
            DIVERGENCE, diverged,
            "docs name commands the tree's catalog denominates "
            "and this build does not carry",
        ))
    if defects:
        entries.append((
            DEFECT, defects,
            "the check names something the change set itself "
            "broke",
        ))
    if not entries:
        entries.append((INDETERMINATE, lines, "no tell names a "
                        "species in its own lines"))
    return entries


def classify_check(name, lines, surface, running):
    """One failing check → its entries: [(species, evidence
    rows, detail)]. A check can carry two species."""
    if name in _SIZE_CHECKS:
        return _classify_size(name, lines)
    if name == "catalogs":
        return _classify_catalogs(lines, surface, running)
    problems = _problems(lines)
    return [(
        DEFECT, problems if problems else lines,
        "the check names something the change set itself broke",
    )]

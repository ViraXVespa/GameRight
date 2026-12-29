from __future__ import annotations
from pathlib import Path
from ..ciworkflow import (
    NO_JOB_SURFACES,
    SURFACE_ORDER,
    SURFACE_TOOLSETS,
    _job_setup_steps,
    _plain_job,  # re-exported: the test suite pins its step shape
    _run_lines,
    BASELINE_BASE_CHECKS,
    gated_surfaces,
    render_workflow,
    surface_command,
    unwired_surfaces,
)
from ..found import Found, _git, _missing_root, _root, _subset_holds_entries, _subset_scan_problem, _walk, check_fragments_beside, code_roots, compose_check_fragments, file_types, git_stand_down, github_stand_down, parse_routes, read_routes
from ..doclayout import tree_path
from .doc_2 import PROVE_RULES_REL


def _ruleset_checks(root: Path) -> tuple[dict, list[str]]:
    """(checks, problems): the tree's composed per-check
    entries — the prove ruleset file's 'checks' mapping with
    the per-check fragments under design/prove_rules.d/
    composed in (GR #2474), through the found layer's one
    composition, the same one the prove package's ruleset
    loader reads. These readers stand below prove in the
    stack and subset-parse the same file; the fragments are
    part of that file's declaration now, and a composition
    problem stands in the returned problems, never dropped:
    a declaration lost in silence here would read in the
    generated workflow as a judgement the tree never made —
    these readers' standing refusal, kept. A tree with
    neither the file nor fragments declares no checks."""
    path = tree_path(root, PROVE_RULES_REL)
    fragments, problem = check_fragments_beside(path)
    if problem:
        return {}, [problem]
    if not path.is_file():
        if not fragments:
            return {}, []
        data, problem = compose_check_fragments({}, fragments)
        if problem:
            return {}, [problem]
        return data["checks"], []
    try:
        text = path.read_bytes().decode("utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        return {}, [f"{PROVE_RULES_REL} cannot be read: {exc}"]
    problem = _subset_scan_problem(text, "prove-rules", lambda line: line[:80])
    if problem and (not fragments or _subset_holds_entries(text)):
        return {}, [f"{PROVE_RULES_REL} is not readable prove rules: {problem}"]
    # An entries-less file with fragments standing is the
    # fragment form's own shape (GR #2474), as in the ruleset
    # loader's read: the empty refusal is answered by the
    # fragments the composition below reads whole.
    data, problem = compose_check_fragments(parse_routes(text), fragments)
    if problem:
        return {}, [problem]
    checks = data.get("checks")
    return (checks if isinstance(checks, dict) else {}), []


def read_baseline_bases(root: Path) -> tuple[dict[str, str], list[str]]:
    """(baseline bases, problems) for a tree: the per-check
    `baseline-base` refs its prove ruleset declares (issue
    #828), keyed by check name, for the checks that take the
    flag (BASELINE_BASE_CHECKS). The generator reads the
    declaration the prove package's ruleset reader validates
    — core stands below prove in the stack, so the read here
    is the subset parse of the same file, and a declaration
    in a shape that parse cannot carry (a baseline-base on a
    check that takes no such flag, a value that is not one
    ref) stands as a problem in plain words, never silently
    dropped from the generated workflow: a dropped flag
    would read as a wired judgement that is not wired.
    A tree with no ruleset file declares no bases."""
    checks, problems = _ruleset_checks(root)
    bases: dict[str, str] = {}
    for name, spec in checks.items():
        if not isinstance(spec, dict) or "baseline-base" not in spec:
            continue
        raw = spec["baseline-base"]
        if name not in BASELINE_BASE_CHECKS:
            problems.append(
                f"{PROVE_RULES_REL}: check {name!r} declares a "
                "baseline-base, but only docs-size, file-cap and "
                "script-cap take --baseline-base"
            )
        elif not isinstance(raw, str) or not raw.strip() or len(raw.strip().split()) != 1:
            problems.append(
                f"{PROVE_RULES_REL}: check {name!r} sets "
                f"baseline-base to {raw!r} — write one git ref"
            )
        else:
            bases[name] = raw.strip()
    return bases, problems


def read_change_bases(root: Path) -> tuple[dict[str, str], list[str]]:
    """(change bases, problems) for a tree: the per-check
    `change-base` refs its prove ruleset declares (issue
    #873), keyed by check name — read_baseline_bases' read
    for the change judgement, on the same terms: the subset
    parse of the same file, and a declaration in a shape
    that parse cannot carry stands as a problem in plain
    words, never silently dropped from the generated
    workflow. A tree with no ruleset file declares no
    change bases."""
    checks, problems = _ruleset_checks(root)
    bases: dict[str, str] = {}
    for name, spec in checks.items():
        if not isinstance(spec, dict) or "change-base" not in spec:
            continue
        raw = spec["change-base"]
        if name not in BASELINE_BASE_CHECKS:
            problems.append(
                f"{PROVE_RULES_REL}: check {name!r} declares a "
                "change-base, but only docs-size, file-cap and "
                "script-cap take --change-base"
            )
        elif not isinstance(raw, str) or not raw.strip() or len(raw.strip().split()) != 1:
            problems.append(
                f"{PROVE_RULES_REL}: check {name!r} sets "
                f"change-base to {raw!r} — write one git ref"
            )
        else:
            bases[name] = raw.strip()
    return bases, problems


def _surface_config_declared(root: Path) -> bool:
    """Whether the tree declares `surface_config` in
    design/routes.yaml with at least one surface's
    size_enforcement stated — the prove package's
    surfacegate read, mirrored here on the same subset
    parse (core stands below prove in the stack, so this
    read cannot ride the prove package's own). An
    unreadable routes file declares nothing the
    generation can read, and the fallback keys stand."""
    path = tree_path(root, "design/routes.yaml")
    if not path.is_file():
        return False
    try:
        data = parse_routes(path.read_text(encoding="utf-8"))
    except Exception:
        return False
    block = data.get("surface_config") if isinstance(data, dict) else None
    if not isinstance(block, dict):
        return False
    return any(
        isinstance(spec, dict) and "size_enforcement" in spec
        for spec in block.values()
    )


def read_gate_offs(root: Path) -> tuple[frozenset[str], list[str]]:
    """(gate-off checks, problems) for a tree: the size
    checks the tree's prove ruleset stands down as gates
    through its `gate:` keys (issue #1751), read on
    the change-bases read's terms — the subset parse of the
    same file the prove package's ruleset reader
    validates, and a declaration in a shape that parse
    cannot carry (a gate on a check that carries none, a
    value that is not on or off) stands as a problem in
    plain words, never silently dropped from the
    generated workflow: a dropped declaration would wire
    a blocking job the tree declared non-blocking. A tree
    with no ruleset file stands no gate down.

    The keys are the fallback form (issue #1942): where
    the tree declares `surface_config` in
    design/routes.yaml, that declaration governs the
    size checks' enforcement per surface — the run-time
    read (the prove ruleset's gate-off read) consults the
    keys only where no surface_config stands — so the
    generation wires no tree-wide stand-down either, and
    the offs read empty: each check's own verdict carries
    the surface form at run time. A malformed gate
    declaration stands as a problem either way — the
    ruleset loader refuses it whichever declaration
    governs."""
    checks, problems = _ruleset_checks(root)
    offs: set[str] = set()
    for name, spec in checks.items():
        if not isinstance(spec, dict) or "gate" not in spec:
            continue
        raw = spec["gate"]
        if name not in BASELINE_BASE_CHECKS:
            problems.append(
                f"{PROVE_RULES_REL}: check {name!r} declares a "
                "gate, but only docs-size, file-cap and "
                "script-cap carry a gate the configuration "
                "can stand down"
            )
        elif not isinstance(raw, str) or raw.strip().lower() not in ("on", "off"):
            problems.append(
                f"{PROVE_RULES_REL}: check {name!r} sets "
                f"gate to {raw!r} — write on or off"
            )
        elif raw.strip().lower() == "off":
            offs.add(name)
    if _surface_config_declared(root):
        offs = set()
    return frozenset(offs), problems

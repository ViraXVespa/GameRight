from __future__ import annotations
from pathlib import Path
from gameright.core.found import (
    Found,
    _subset_holds_entries,
    _subset_scan_problem,
    check_fragments_beside,
    compose_check_fragments,
    parse_routes,
)
from gameright.core.doclayout import tree_path
from .vocabulary import DEFAULT_PROVE_RULES, PROVE_CHECK_NAMES, PROVE_RULES_FILE
from .rules import _prove_rules_problem
from .entry import _rules_entry


def gate_off_by(root: Path, name: str) -> str | None:
    """Which declaration stands check ``name``'s gate down
    (issues #1751, #1942): "surface" where the tree's
    surface_config declaration governs and this run's
    surface does not enforce, "ruleset" where the tree
    declares no surface_config and its ruleset entry stands
    the check down — by its `gate: off`, or by its
    `enabled: false` (GR #2967: a size check the tree
    disables stands down in every course, not only in the
    umbrella's selection; the selection is one, and the
    standalone surfaces that consult this read — the
    baselines render, the plain judges — honour the same
    declaration the umbrella reads), None where the gate
    stands. The one
    composition the gate-off decision reads by and the verdict lines
    that name the configuration read by, so a naming never
    diverges from the decision it names."""
    if name not in SIZE_CHECKS:
        return None
    from ..surfacegate import surface_enforces

    rules, problem = prove_ruleset(root)
    entry = None
    if not problem and rules is not None:
        entry = rules.get(name)
    if entry and entry.get("enabled") is False:
        # The tree's total stand-down (GR #2967): a
        # disabled size check has no enforcement on any
        # surface — the surface_config declaration below
        # governs the gates of checks the tree leaves
        # enabled, and a declaration that cannot be read
        # stands nothing down (the read above fails
        # toward blocking, as it always has).
        return "ruleset"
    enforces = surface_enforces(Path(root))
    if enforces is not None:
        # Per-surface enforcement (issue #1942): the
        # surface_config declaration decides, and the
        # tree-wide gate key stands only where no
        # surface_config is declared.
        return None if enforces else "surface"
    if problem or rules is None:
        return None
    if entry and entry.get("gate") == "off":
        return "ruleset"
    return None


def gate_off(root: Path, name: str) -> bool:
    """Whether the tree's ruleset stands check ``name``'s gate
    down (issue #1751): the entry's declared `gate: off`, or
    its `enabled: false` (GR #2967 — the one stand-down, read
    at every surface), read
    through the one ruleset reader. A tree with no ruleset
    stands no gate down, and a ruleset that cannot be read
    stands none down either — the declaration must read clean
    to take a gate off, so a broken declaration fails toward
    blocking, never toward silence (the umbrella refuses over
    an unreadable ruleset outright; the standalone surfaces
    that consult this helper keep their standing verdicts
    and simply never stand a gate down they cannot read).
    Where the tree declares surface_config, that declaration
    decides instead (issue #1942) — the companion read
    above states which
    declaration stands the gate down."""
    return gate_off_by(root, name) is not None


SIZE_CHECKS = ("file-cap", "docs-size", "script-cap")


def measured_not_blocking(found: Found, name: str, root: Path) -> Found:
    """``found`` with check ``name``'s gate stood down (issue
    #1751): the check's lines stand whole — the measurement
    is the record — and a closing line names the
    configuration that stands the gate down, so the green
    reads as off-by-configuration, never as a pass the check
    earned or a failure skipped by hand. The naming reads
    through the companion read above: where the surface_config
    declaration stood the gate down it is named, and only
    where the ruleset's own key did is the key named — a
    surface-governed stand-down never cites a key that did
    not stand it down. The status becomes
    PASS and the fields carry the measured verdict beside
    the gate's state. A found that did not fail stands as it
    is: there is no failure for the gate to stand down. A
    refusal stands as it is too: an ``error`` field means
    the instrument never judged, and the setting stands
    down size verdicts, not the instrument — a check that
    cannot judge at all still fails."""
    if found.status != "FAIL" or "error" in found.fields:
        return found
    if gate_off_by(root, name) == "surface":
        naming = (
            "the surface_config declaration in "
            "design/routes.yaml leaves this run's surface "
            f"unenforcing for {name}"
        )
    else:
        naming = (
            "the tree's prove ruleset stands "
            f"{name}'s gate down ({PROVE_RULES_FILE})"
        )
    return Found(
        lines=[
            *found.lines,
            f"{name}: the failure above is measured, not "
            f"blocking — {naming}, so "
            "the check stands off by configuration, not "
            "skipped by hand; its measurements stand as "
            "reported.",
        ],
        status="PASS",
        fields={**found.fields, "gate": "off", "measured_status": "FAIL"},
    )


def prove_ruleset(root: Path) -> tuple[dict | None, str]:
    """(ruleset, problem) for a tree's design/prove_rules.yaml.

    The ruleset is the default ruleset with the file's per-check
    overrides merged over it, keyed by check name; each entry is
    {enabled, when, classes, limit, tiers, allow, always,
    components, baseline_base, change_base, gate} (when/limit/
    baseline_base/change_base
    None when the check or the file does not set them; the
    file's entries compose with the per-check fragments under
    design/prove_rules.d/ at this read (GR #2474 — one file per
    check, carrying that check's entry; a check declared in
    both forms is refused), and a tree carrying fragments but
    no file composes its ruleset from the fragments alone;
    gate is
    the check's gate state, "on" unless a size check (docs-size
    / file-cap / script-cap) declares `gate: off` (issue
    #1751) — off leaves the check measuring and reporting in
    full and takes only its power to fail a run; tiers is
    docs-size's declared tier tuple, empty when undeclared;
    allow is diff-drift's confessed file|symbol pairs, empty
    when undeclared; always is the check's always-run
    stated form, False unless the tree declares it — issue
    #747; components is docs-size's declared
    component tuple for the component tier, empty when
    undeclared; baseline_base is the ref a baseline check
    (docs-size / file-cap / script-cap) judges its standing
    baseline against, declared per check (issue #828), None
    when undeclared; change_base is the ref a baseline check
    judges the change against, declared per check (issue
    #873), None when undeclared). ruleset is None
    when the tree
    carries no ruleset file — the umbrella then runs the defaults
    with exactly its long-standing behaviour and output. A present
    but unreadable or malformed file gives ruleset None and a
    plain-words problem: the umbrella refuses over it rather than
    run a selection the tree did not declare."""
    path = tree_path(root, PROVE_RULES_FILE)
    fragments, problem = check_fragments_beside(path)
    if problem:
        return None, problem
    if not path.exists():
        if not fragments:
            return None, ""
        # The fragment form standing alone (GR #2474): the
        # tree declares its checks wholly as per-check
        # fragments, and the ruleset composes from them over
        # the defaults, as it does when the file stands.
        data, problem = compose_check_fragments({}, fragments)
        if problem:
            return None, problem
        return _merged_ruleset(data["checks"])
    if not path.is_file():
        return None, f"{PROVE_RULES_FILE} is a directory, not a file: no rules were read"
    try:
        raw = path.read_bytes()
    except OSError as exc:
        return None, f"{PROVE_RULES_FILE} cannot be read: {exc.strerror or exc}"
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return None, f"{PROVE_RULES_FILE} is not readable UTF-8 text"
    problem = _prove_rules_problem(text)
    if problem and (not fragments or _subset_holds_entries(text)):
        return None, f"{PROVE_RULES_FILE} is not readable prove rules: {problem}"
    # An entries-less file (the header alone) with fragments
    # standing is the fragment form's own shape (GR #2474):
    # the scan's empty refusal is answered by the fragments,
    # and the composition below reads the declarations whole.
    data = parse_routes(text)
    for key in data:
        if key != "checks":
            return None, (
                f"{PROVE_RULES_FILE}: the top level declares {key!r} "
                "— the only top-level key is 'checks', the mapping "
                "of check names to their settings"
            )
    if "checks" not in data and not fragments:
        return None, (
            f"{PROVE_RULES_FILE}: no 'checks' mapping and no "
            "per-check fragments under design/prove_rules.d/ — the "
            "ruleset declares its checks under a top-level 'checks:' "
            "mapping of check names to their settings, or as "
            "per-check fragments, one file per check (GR #2474)"
        )
    data, problem = compose_check_fragments(data, fragments)
    if problem:
        return None, problem
    return _merged_ruleset(data["checks"])


def _merged_ruleset(checks: dict) -> tuple[dict | None, str]:
    """(ruleset, problem): the defaults with the composed
    per-check entries merged over them, each entry validated
    in the standing form, and a name the checks do not carry
    refused in the standing words."""
    merged: dict[str, dict] = {}
    for name in PROVE_CHECK_NAMES:
        entry, problem = _rules_entry(name, checks.get(name, {}))
        if problem:
            return None, problem
        merged[name] = entry
    for name in checks:
        if name not in DEFAULT_PROVE_RULES:
            return None, (
                f"{PROVE_RULES_FILE}: 'checks' names {name!r}, which "
                "is not a prove check (the checks are "
                f"{', '.join(PROVE_CHECK_NAMES)})"
            )
    return merged, ""

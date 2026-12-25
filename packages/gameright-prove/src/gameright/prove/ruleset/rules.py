from __future__ import annotations
from gameright.core.found import Found, _subset_scan_problem, parse_routes
from .vocabulary import PROVE_RULES_FILE


# The checks whose ruleset entry may carry a `baseline-base`
# ref (issue #828): the three checks that take the flag
# standalone (#472) — docs-size, file-cap and script-cap each
# judge their standing size baseline against its version at
# the ref. No other check takes the flag, so a declaration
# on any other check is refused, in the allow/tiers shape.
# The same three checks carry a `change-base` declaration
# (issue #873): the ref their change judgement anchors on,
# the pull-request form's anchor. And the same three carry
# a `gate` declaration (issue #1751): the size checks are
# the checks a tree can stand down as gates — `gate: off`
# leaves the check measuring and reporting in full, and
# takes only its power to fail a run, everywhere the check
# gates (the umbrella's tally, the standalone command's
# verdict, the baselines read's member verdicts, and the
# generated CI jobs the generator wires from the same
# declaration). No other check carries a gate declaration:
# a general failure-silencer is not the setting's shape.
_BASELINE_BASE_CHECKS = ("docs-size", "file-cap", "script-cap")


# The checks whose ruleset entry may carry an `allow` list
# (issue #546): diff-drift's confessed file|symbol pairs — a
# surviving naming the tree knows is deliberate (a test fixture
# naming the old form to reject it) and does not report. The
# demo carried the same confession as drift_allow in its rules
# file.
_ALLOW_CHECKS = ("diff-drift",)


def _prove_rules_problem(text: str) -> str:
    """The first line of prove-rules text the subset parser cannot
    use, or ''. The shared subset scan (found._subset_scan_problem)
    under prove-rules' own noun and clipping: parse_routes skips
    lines it cannot use, so a present-but-unreadable ruleset would
    otherwise read as a partial selection and the umbrella would
    run checks the tree never declared, over a file it never read.
    The scan used to be this file's hand copy of the routes scan;
    the copy is gone, the wording is unchanged."""
    return _subset_scan_problem(text, "prove-rules", lambda line: line[:80])


def _rules_components(spec: object) -> tuple[tuple | None, str]:
    """docs-size's declared components, validated, or a
    plain-words problem. Each component is (name, patterns)
    in declaration order: a named subsystem — a package or
    directory set of docs — whose total size the component
    tier banks and judges as a whole (issue #748). A
    component carries no limit: its budget is the total
    banked in the size baseline, under the baseline's raise
    discipline, so the declaration is only the name and the
    path patterns that claim its docs."""
    if not isinstance(spec, dict) or not spec:
        return None, (
            f"{PROVE_RULES_FILE}: docs-size declares components "
            f"as {spec!r} — write a mapping of component names "
            "to their settings (when), or no components key at "
            "all for no component tier"
        )
    components = []
    for name, comp_spec in spec.items():
        if not isinstance(name, str) or not name.strip():
            return None, (
                f"{PROVE_RULES_FILE}: docs-size declares a "
                f"component named {name!r} — write each "
                "component's name as a plain word (e.g. manuals, "
                "guides, records)"
            )
        name = name.strip()
        if not isinstance(comp_spec, dict):
            return None, (
                f"{PROVE_RULES_FILE}: docs-size component "
                f"{name!r} is {comp_spec!r}, not a mapping of "
                "settings — write it as a mapping (when)"
            )
        for key in comp_spec:
            if key != "when":
                return None, (
                    f"{PROVE_RULES_FILE}: docs-size component "
                    f"{name!r} declares {key!r}, which is not a "
                    "component setting (the only setting is "
                    "when — a component's budget is the total "
                    "banked in the size baseline, not a number "
                    "declared here)"
                )
        when = comp_spec.get("when")
        if (
            not isinstance(when, list)
            or not when
            or not all(isinstance(item, str) and item.strip() for item in when)
        ):
            return None, (
                f"{PROVE_RULES_FILE}: docs-size component "
                f"{name!r} sets when to {when!r} — write a "
                "non-empty list of path patterns naming the "
                'docs the component totals (e.g. when: '
                '["docs/*.md"]); a component that names no '
                "paths totals no docs"
            )
        components.append((name, tuple(item.strip() for item in when)))
    return tuple(components), ""

"""conditional-deps — the prove half (issue #2121).

The declaration's completeness, judged statically: every
conditional import in the product carries a declared dep.
An import in a distribution's sources of a third-party
module (outside the standard library) must be attributed to
a distribution that same package declares — in its base
dependencies, or in one of its extras, which is the
conditional form. An import attributed to a distribution
the package does not declare, or to nothing the derived
sources can name, fails here by name: the file, the module,
and what would carry it.

Federation-internal imports (``gameright.*`` across
distributions) stand outside this judgement: their
declaration vehicle is the federated registry itself,
judged by contracts and load-graph. The sets themselves —
every extra declared across the tree's packages — are
enumerated from the declarations and named on the output,
each with the components under it, so the record shows
what the tests CI's exercise stands on.
"""
from __future__ import annotations

from pathlib import Path

from gameright.core.found import Found

from .declarations import Attribution, read_distributions
from .scan import components_under, declared_sets, scan_distribution


# This check's default ruleset entry (GR #2474): the failure
# classes its failures carry by default, stated here — in the
# check's own module — and composed into DEFAULT_PROVE_RULES
# by the ruleset's vocabulary at load. A tree's ruleset
# (design/prove_rules.yaml, and its per-check fragments under
# design/prove_rules.d/) overrides it per check.
DEFAULT_RULE = {"classes": ("drift",)}


def conditional_deps_check(root: Path) -> Found:
    dists = read_distributions(root)
    if not dists:
        # A tree that declares no distributions declares no
        # conditional sets: nothing stands to judge, and the
        # check passes naming the fact — the umbrella runs
        # over fixture trees that are not distribution trees
        # at all, and an empty declaration set is a true
        # read of them, not a failure to read.
        return Found(
            lines=[
                "conditional-deps: no distribution declarations "
                "stand in this tree (no pyproject with a project "
                "name at the root or under packages/) — no "
                "conditional sets stand to judge."
            ],
            status="PASS",
            fields={"sets": 0, "undeclared": 0},
        )
    attribution = Attribution(root, dists)
    lines: list[str] = []
    problems: list[str] = []
    conditional_count = 0
    for dist in dists:
        scan = scan_distribution(root, dist, attribution)
        conditional_count += len(scan.conditional)
        for use, provider in scan.undeclared:
            if provider is None:
                problems.append(
                    f"{use.rel}:{use.line}: {dist.name} imports "
                    f"{use.module}, which no distribution the "
                    "derived sources can name provides — no "
                    "declared dep carries it"
                )
            else:
                problems.append(
                    f"{use.rel}:{use.line}: {dist.name} imports "
                    f"{use.module} (provided by {provider}), "
                    "which this package does not declare — "
                    "declare it in base, or in the extra that "
                    "names this surface"
                )
    sets = declared_sets(dists)
    for cset in sets:
        components = components_under(root, cset, attribution)
        lines.append(
            f"set {cset.name}: {len(cset.specs)} dep(s), "
            f"{len(components)} component(s) under it"
        )
    lines.append(
        f"conditional imports carried by an extra: {conditional_count}"
    )
    if problems:
        lines = [
            "conditional-deps: undeclared conditional imports stand:",
            *problems,
            *lines,
        ]
        return Found(
            lines=lines,
            status="FAIL",
            fields={"sets": len(sets), "undeclared": len(problems)},
        )
    lines.insert(
        0,
        "conditional-deps: every conditional import carries a "
        "declared dep; the standing sets, from the declarations:",
    )
    return Found(
        lines=lines,
        status="PASS",
        fields={"sets": len(sets), "undeclared": 0},
    )

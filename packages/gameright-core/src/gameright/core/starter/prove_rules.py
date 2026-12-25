from __future__ import annotations


def _prove_rules_text() -> str:
    """design/prove_rules.yaml as the starter lays it down:
    the prove umbrella's default selection (issue #277)
    declared in full — every check on its built-in trigger,
    the default failure-class mapping, the docs-size limit —
    in the subset shape the umbrella reads. The text mirrors
    the defaults gameright-prove carries; a test in that
    package's suite holds the two to the same selection, so
    a default that moves moves both or fails."""
    return """# This tree's prove ruleset: the selection the
# `gameright prove prove` umbrella runs over this repo,
# declared as data in the same subset shape as
# design/routes.yaml. Written by `gameright setup starter`;
# kept by hand from here.
#
# Each entry under `checks:` overrides the built-in default
# for that check; an absent check (or an empty entry) keeps
# its default. The settings are:
#
#   enabled: false   the check never runs under the umbrella
#   when: [patterns] replaces the check's built-in trigger
#                    with fnmatch path patterns over the
#                    changed paths (* spans folders);
#                    gd-load still also needs the umbrella's
#                    --gates switch
#   classes: [...]   the failure classes the check's
#                    failures carry — drift (a derived
#                    surface no longer matches its source),
#                    claim (a doc's claim about itself
#                    disagrees with its own record), stale
#                    (a surface names a superseded or
#                    retired thing); a failing check's
#                    verdict line carries them
#   limit: N         docs-size only: its byte limit for
#                    this tree
#   allow: [...]     diff-drift only: file|symbol pairs the
#                    check does not report — a surviving
#                    naming the tree knows is deliberate (a
#                    test fixture naming the old form to
#                    reject it)
#   tiers:           docs-size only: named budgets by kind
#                    of doc — each tier a mapping with its
#                    own limit and the path patterns (when:)
#                    claiming its docs; a doc is judged
#                    under the first tier that claims it,
#                    and the limit above judges the rest
#                    (the default tier). Declaring tiers
#                    makes docs-size a budget: it fails
#                    while a doc stands over its tier
#   baseline-base:   docs-size / file-cap / script-cap only:
#     REF              the git ref the check's standing size
#                    baseline is judged against (its
#                    --baseline-base, issue #828) — under the
#                    umbrella and in the CI jobs `gameright
#                    setup ci` generates for the plain checks
#   gate: on|off     docs-size / file-cap / script-cap only:
#                    the check's gate state (issue #1751) —
#                    off leaves the check measuring and
#                    reporting in full and takes only its
#                    power to fail a run, on every surface
#                    (the umbrella, the standalone command,
#                    the baselines read, the generated CI
#                    jobs); on (the default) is the standing
#                    blocking form. The temporary form: a
#                    tree stands a gate down for a window it
#                    names, and stands it back up by the
#                    flip and a regeneration
#
# This file declares the default selection: every check on
# its built-in trigger, the docs-size limit the caps have
# always used, and the default failure-class mapping —
# catalogs' retired command references are drift (its
# generated surfaces' freshness is a regeneration note,
# never a failure), load-graph's status-truthfulness
# failures are claim, contracts' parser/registry
# mismatches are drift. The caps carry no class: a size
# failure is a plain failure.
checks:
  contracts:
    classes: [drift]
  catalogs:
    classes: [drift]
  load-graph:
    classes: [claim, drift]
  docs-size:
    limit: 8000
  file-cap:
  script-cap:
  gd-load:
  diff-drift:
    classes: [drift]
  diff-claim:
    classes: [claim]
  diff-stale:
    classes: [stale]
  selftests:
"""

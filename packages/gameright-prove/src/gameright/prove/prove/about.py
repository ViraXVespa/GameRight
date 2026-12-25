"""    cases       the tree's own prove cases — declared in
                design/prove_cases.yaml and derived from the
                shot flows on disk (issue #545, slice S4) —
                rendered as the routing table (slice S1)
    coverage    the case universe counted against the tree's
                code map and its verdict ledger: uncovered
                areas, unrouted cases, unproved cases (never
                run, stale, standing failures — a standing
                failure naming the failure classes its verdict
                carried), the judge kinds in use, and the shot
                states — reached, skipped with a reason, or
                unreached (issue #545, slices S1–S4)
    prove       diff-driven: pick the checks a change set needs, run
                them, one verdict (demo: prove) — the selection is
                the tree's own data where the tree declares it:
                design/prove_rules.yaml overrides the built-in
                default ruleset (issue #277), and under a declared
                ruleset a failing check's verdict line carries its
                failure class (drift / claim / stale — the demo's
                check_prove failure classes). Among the checks the
                umbrella selects are the diff-semantic detectors
                themselves (issue #546): diff-drift, diff-claim and
                diff-stale judge the change set — what it removed
                that a file still names, what its new comments
                claim about untouched modules, which untouched
                dependents repeat its changed docstrings' words.
                The prove cases
                whose routes fire over the same change set —
                declared and derived alike — run after the
                built-in checks, judged and recorded in the
                verdict ledger, a failed case's classes joining
                the run's aggregate; --case runs one named case
                alone (issue #545, slices S2/S4). The run
                discipline (issue #747) stands over the
                selection: an always-run set stated per
                tree (a ruleset entry's `always`; a case
                route carrying the bare `*`), the reached set
                derived from the tree's code map over the
                diff, one identical rerun of a failed case
                with a pass on rerun recorded as flaky on its
                ledger row, and reds that stand at the change
                set's base carried rather than taxed. Beside the
                classes, every verdict line the umbrella prints —
                a check's, a case's — carries its owning address
                where the tree's routes state one: the join
                over the system the check lives in, or over the
                areas a case covers (issue #1008), at the job
                the work answers to where the joined door
                carries it (issue #1227) — the whole door.job,
                the form the map and the skills carry — so a
                report routes a verdict from the verdict's own
                fields instead of joining by hand. The ledger
                rows the cases record carry the same address.
                And the selection itself can key on the
                address: --job runs the checks and cases whose
                verdicts carry the named door.job (or every
                address under a bare door), no change set read
                (issue #1227, jobrun)

The prove group's Godot half lives in the Godot toolset
(``gameright.godot``, step 5): ``script-cap`` and the godot-qa
bridges (``dupes`` / ``unused``) in ``gameright.godot.prove``, and
the Godot-runtime gates (gd-load, import, smoke, warnscan, build)
in ``gameright.godot.gates``. The umbrella below still *selects*
script-cap (and gd-load, under ``--gates``) for .gd changes, but
both checks live on the Godot side, so it reaches them through a
lazy, optional import of ``gameright.godot`` — with the Godot
toolset absent they degrade to a plain-words INFO result, the same
shape as the godot-qa bridges' missing-package result. This package
stands on gameright-core alone; the Godot checks must not become a
hard dependency of it.

Rebuilt, not copied: the demo's modules lean on its boot/agent_log stack,
and several of its checks are married to that repo's own routing
machinery (citation budgets, parked jobs, boot chains). What carries
over is each check's *question*, asked generically of any tree passed
with ``--root``: a target that legitimately lacks the thing being
checked degrades to a plain-words INFO result with exit 0; real
violations are FAIL with exit 1. The builders are pure (tree in, lines
out) so they are testable without the CLI; the handlers at the bottom
are thin registry adapters.

Layout (issue #307): each check family lives in its own module
under this package — ``baselines`` (the size-baseline ratchet the
two size checks share), ``docssize`` (docs-size and its --dupes
mode), ``filecap``, ``loadgraph``, ``contracts``, ``catalogs``,
``selftests``, ``ruleset`` (the prove ruleset reader),
``diffprove`` (the diff-driven selection engine),
``jobrun`` (the selection by address), ``doorjoin``
(the row→door join the verdict stamps and the address
selection both read),
``diffsemantics`` (the diff-semantic detectors),
``captioncorr`` / ``captionparse`` (caption-correspondence,
the rendered-vs-stated equality check over a built
artefact and its rendered-text extraction half, issue #640),
``messagescan`` (message-scan, the armed-string judgement over
commit messages, issue #839), ``wordban`` (word-ban, the
banned-word census over a tree's hand text, issue #1900),
``cases`` (the prove-cases declaration and its validation),
``casecoverage`` (the cases listing and the coverage read),
``caseledger`` (the verdict ledger, the case fingerprints
and staleness), ``casederive`` (case derivation and the
universe the declared and derived cases compose) and
``caserunner`` / ``caseexec`` (case
selection, execution and judging), ``casereach`` (the
reached set — the cases the tree's code map reaches from
a change set, and the code-map coverage it is derived
from; the run discipline of issue #747), and ``triage`` /
``triagereport`` (the prove failures' speciation — the
retired triage-prove-failures skill's protocol performed as
machinery, issue #728). This module is
the thin composition: it re-exports every check and helper the
families define, so the import paths this module has always
offered keep working, and it holds the registry handlers at the
bottom.
"""

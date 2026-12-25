"""``gameright prove`` static checks, generic half: the engine-free checks.

Extracted from the root distribution's prove module (GameRight
reorganization, step 4) — the checks that ask their question of any
tree, with no Godot runtime:

    contracts   the CLI contract (demo: tool-cli) — every registered
                command's handler resolves, the CLI parser carries
                every command, MCP tool names are unique, help exists
    catalogs    catalog vs definitions (demo: tool-docs) — a tree's
                generated surfaces match the registry, and ``gameright ...``
                command references in its docs name real commands
    mcp-parity  the MCP parity check (issue #1191): over the status,
                signal and watch roots — served ≡ registry, every op
                classified in the server's ACCESS table, the dispatch
                refusal set exact, and every op exercised through an
                in-process read-only server
    load-graph  design/routes.yaml vs the design docs it routes,
                and the design/protocol folder indexes vs the
                filesystem (demo: load-graph, its generic core)
    docs-size   the doc size sweep (demo: docs-size) — its --dupes
                mode is the repeated-sentence half of the demo's
                doc signal-to-noise sweep (issue #282): sentences
                standing in two or more docs, each a candidate for
                one canonical home
    file-cap    per-file-type size cap and duplicate basenames over
                the tree's code roots, the types declared as a
                ``file_types`` section in design/routes.yaml (or the
                python + gdscript defaults) — the generic answer to
                the Godot toolset's script-cap (issue #101)
    message-scan
                commit messages in a git range judged for armed
                strings (issue #839): the built-in classes refuse
                the CI-skip directive's bracketed and trailer
                forms, a tree's own classes stand in
                design/message-scan.toml, a hit names its class
                only and a carrying subject is quoted redacted —
                the generic answer to DepthDriver's local
                tools/message_scan.py
    facade-graph
                the facade-aware dependency graph (issue #1406):
                a facade and the pieces it fronts analyzed as one
                functional whole — a reachability verdict per unit
                (live / string-reached / test-only / dead) and the
                whole's shape read (facade layering, hollow pieces,
                code repeated inside the unit, function families
                implemented in parallel), the analysis the size
                sweep's honing acts on
    floor-check the tree's declared language-version floors
                honored (issue #843): pyproject requires-python
                floors judge their subtrees' code (the floor's
                grammar plus the catalogued post-floor stdlib
                names and kwargs), project.godot feature floors
                are reported, and the workflow files' version
                pins are judged against the lowest declared
                floors — the generic answer to DepthDriver's
                local tools/floor_check.py
    selftests   run a target repo's own selftests (demo: selftests)
    affected    affected-test selection for adopter CI (issue #844):
                the tests a change set touches, derived from the
                tree's own import graph and its design/affected.yaml
                declaration, each selected test named with its
                derivation; the guard and e2e gates the placeholder
                tools/affected_tests.py answered, and the generated
                CI surface (--emit-ci) that replaces the copied tool
    cases       the tree's own prove cases — declared in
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

from __future__ import annotations

from gameright.core.found import Found, _root, git_stand_down

from .baselines import (
    FILE_CAP_BASELINE,
    DOCS_BASELINE,
    _load_size_baseline,
    _write_size_baseline,
    _baseline_split,
    _baseline_fields,
    _baseline_lines,
)
from .docssize import (
    DOCS_SIZE_BYTES,
    DOC_SKIP_PREFIXES,
    _doc_files,
    _doc_tier,
    docs_size,
    DOC_DUPES_MIN_CHARS,
    DOC_DUPES_ALLOW,
    _SENTENCE_SPLIT,
    _NON_WORD,
    _normalize_sentence,
    _doc_sentences,
    _load_doc_dupes_allow,
    doc_dupes,
)
from .filecap import (
    _typed_files,
    file_cap,
)
from .loadgraph import (
    _ROUTE_REF_RE,
    _HEADING_RE,
    _BACKTICK_RE,
    _PARENS_RE,
    _status_key_span,
    _status_key_paragraphs,
    _declared_words,
    _index_vocabulary,
    _status_header,
    _status_table_rows,
    _index_status_rows,
    _status_vocabulary_problems,
    _TRIGGER_STOP,
    _TRIGGER_TOKEN_RE,
    _NEGATE_LINE_RE,
    _CITE_RE,
    _stem_token,
    _phrase_tokens,
    _routed_paths,
    _named_docs,
    _resolve_route_ref,
    _conflict_bucket_fails,
    _boot_citations,
    _missing_doc_fail,
    _boot_bucket_fails,
    _fetch_bucket_fails,
    _bucket_fails,
    _NOT_STARTED_WORDS,
    _DECIDED_HEADING_RE,
    _HEADING_RE,
    _STATUS_LINE_RE,
    _DATE_RE,
    _PLACEHOLDER_RE,
    _LIST_ITEM_RE,
    _BACKTICK_RE,
    _norm_word,
    _status_key_section,
    _declared_vocabulary,
    _index_lifecycle_rows,
    _status_line_word,
    _decided_rulings,
    _status_truth_fails,
    load_graph,
    _INDEX_FOLDERS,
    _INDEX_EXEMPT_BUCKETS,
    _INDEX_REF_RE,
    _INDEX_LINK_RE,
    _index_tables,
    _index_ref,
    _index_ref_column,
    _resolve_index_ref,
    _index_agreement,
)
from .contracts import (
    contracts_check,
)
from .catalogs import (
    _ref_re,
    _RELEASE_HEADING_RE,
    _changelog_current,
    catalogs_check,
)
from .mcpparity import (
    mcp_parity_check,
)
from .selftests import (
    _RESULT_RE,
    _DISCOVER_MAX_BYTES,
    _DECLARE_RE,
    _MAIN_GUARD_RE,
    _SELFTEST_FLAG_RE,
    _DISPATCHER_RE,
    _declared,
    _traceback_exception,
    _classify,
    _run,
    discover_selftests,
    _git_status,
    _negative_timeout,
    selftests_run,
)
from .ruleset import (
    PROVE_RULES_FILE,
    FAILURE_CLASSES,
    PROVE_CHECK_NAMES,
    DEFAULT_PROVE_RULES,
    _RULE_ENTRY_KEYS,
    _ALLOW_CHECKS,
    _BASELINE_BASE_CHECKS,
    _prove_rules_problem,
    _rules_entry,
    _rules_tiers,
    gate_off,
    measured_not_blocking,
    prove_ruleset,
)
from .cases import (
    PROVE_CASES_FILE,
    CODE_MAP_FILE,
    CASE_ORIGINS,
    JUDGE_KINDS,
    STATUS_TRIGGERS,
    Case,
    _cases_problem,
    _case_entry,
    prove_cases,
    code_map_vocabulary,
    cases_map_problem,
)
from .casederive import (
    case_universe,
    derive_cases,
)
from .casecoverage import (
    cases_listing,
    prove_coverage,
)
from .caseledger import (
    PROVE_LEDGER_FILE,
    CASE_VERDICTS,
    CASE_MARKS,
    LedgerRow,
    append_rows,
    case_fingerprint,
    case_inputs,
    latest_by_case,
    now_stamp,
    read_ledger,
    tree_files,
)
from .caseexec import (
    CaseOutcome,
    execute_case,
)
from .caserunner import (
    changed_statuses,
    execute_cases,
    outcome_lines,
    plan_cases,
    run_one_case,
)
from .casereach import (
    code_map_coverage,
    reached_areas,
    reached_cases,
)
from .diffprove import (
    _godot_tool,
    _godot_missing,
    _changed_paths,
    prove_diff,
)
from .jobrun import prove_job
from .diffsemantics import (
    diff_claim,
    diff_drift,
    diff_stale,
)
from .captioncorr import caption_correspondence
from .messagescan import (
    MESSAGE_SCAN_CONFIG,
    Refusal,
    default_classes,
    load_config_classes,
    message_scan,
    redact,
    scan_message,
)
from .floorcheck import floor_check
from .wordban import WORD_BAN_CONFIG, WordClass, load_config, word_ban
from .facadegraph import facade_graph
from .affected import (
    AFFECTED_FILE,
    Declaration,
    Selection,
    all_test_files,
    e2e_needed,
    guard_needed,
    load_declaration,
    needed_guards,
    select_affected,
)
from .affectedmap import module_name, test_module
from .affectedrun import affected, changed_files, render_ci_workflow
from .triage import surface_commands
from .triagereport import triage_report


def _emit(ctx, found: Found) -> tuple[str, dict]:
    ctx.out.extend(found.lines)
    return found.status, found.fields


def _raise_allowance(
    ctx, save_baseline: str | None
) -> tuple[tuple[str, str] | None, Found | None]:
    """(allowance, refusal) — the #472 raise flags, validated at
    the command boundary: --allow-raise and --raise-issue are a
    pair, and the pair only means anything with --save-baseline
    (it authorises a re-save's upward moves, recorded on the
    entries it moves)."""
    reason = getattr(ctx.args, "allow_raise", None)
    issue = getattr(ctx.args, "raise_issue", None)
    if reason is None and issue is None:
        return None, None
    if not save_baseline:
        return None, Found(
            lines=[
                "--allow-raise authorises a re-save's upward "
                "moves and records them on the entries it moves; "
                "without --save-baseline there is no re-save for "
                "it to authorise. Nothing was written."
            ],
            status="FAIL",
            fields={"error": "allow-raise-without-save"},
        )
    if reason is None or issue is None:
        return None, Found(
            lines=[
                "--allow-raise and --raise-issue are a pair: the "
                "reason the raise is deliberate and the issue "
                "that authorises it are both recorded on the "
                "entry. Supply both. Nothing was written."
            ],
            status="FAIL",
            fields={"error": "allow-raise-incomplete"},
        )
    return (reason, issue), None


def _landing_ref(
    ctx, save_baseline: str | None
) -> tuple[str | None, Found | None]:
    """(ref, refusal) — the #661 landing flag, validated at the
    command boundary: --landing-with names the incoming side
    of the merge a baseline save lands with, and it only means
    anything with --save-baseline (the derivation it selects
    is a save)."""
    ref = getattr(ctx.args, "landing_with", None) or None
    if ref is None:
        return None, None
    if not save_baseline:
        return None, Found(
            lines=[
                "--landing-with names the incoming ref a "
                "baseline save is derived at landing with; "
                "without --save-baseline there is no save for "
                "it to derive. Nothing was written."
            ],
            status="FAIL",
            fields={"error": "landing-without-save"},
        )
    return ref, None


# --------------------------------------------------------------------------
# handlers — thin registry adapters
# --------------------------------------------------------------------------


def contracts(ctx) -> tuple[str, dict]:
    return _emit(ctx, contracts_check(ctx.registry))


def catalogs(ctx) -> tuple[str, dict]:
    return _emit(ctx, catalogs_check(_root(ctx), ctx.registry))


def mcp_parity(ctx) -> tuple[str, dict]:
    return _emit(ctx, mcp_parity_check(ctx.registry))


def message_scan_cmd(ctx) -> tuple[str, dict]:
    return _emit(
        ctx,
        message_scan(
            _root(ctx),
            getattr(ctx.args, "range", None),
            getattr(ctx.args, "config", None),
        ),
    )


def floor_check_cmd(ctx) -> tuple[str, dict]:
    return _emit(ctx, floor_check(_root(ctx)))


def word_ban_cmd(ctx) -> tuple[str, dict]:
    return _emit(
        ctx, word_ban(_root(ctx), getattr(ctx.args, "config", None))
    )


def facade_graph_cmd(ctx) -> tuple[str, dict]:
    return _emit(
        ctx,
        facade_graph(
            _root(ctx), show_all=bool(getattr(ctx.args, "all", False))
        ),
    )


def load_graph_cmd(ctx) -> tuple[str, dict]:
    return _emit(ctx, load_graph(_root(ctx)))


def docs_size_cmd(ctx) -> tuple[str, dict]:
    save_baseline = getattr(ctx.args, "save_baseline", None) or None
    allowance, refused = _raise_allowance(ctx, save_baseline)
    if refused is not None:
        return _emit(ctx, refused)
    landing_with, refused = _landing_ref(ctx, save_baseline)
    if refused is not None:
        return _emit(ctx, refused)
    if bool(getattr(ctx.args, "dupes", False)):
        if save_baseline:
            return _emit(
                ctx,
                Found(
                    lines=[
                        "--save-baseline does not apply to --dupes: the "
                        "repeated-sentence sweep keeps its confessions in "
                        "its allow file (design/doc-dupes-allow.json), "
                        "not in a size baseline. Nothing was written."
                    ],
                    status="FAIL",
                    fields={"error": "save-baseline-with-dupes"},
                ),
            )
        dupes = doc_dupes(
            _root(ctx),
            min_chars=int(
                getattr(ctx.args, "min_chars", DOC_DUPES_MIN_CHARS)
                or DOC_DUPES_MIN_CHARS
            ),
            allow_rel=getattr(ctx.args, "allow", None) or DOC_DUPES_ALLOW,
        )
        if gate_off(_root(ctx), "docs-size"):
            dupes = measured_not_blocking(dupes, "docs-size")
        return _emit(ctx, dupes)
    if save_baseline:
        # A size baseline records debt judged under the tree's
        # budgets, so saving one runs the tier judgement the
        # umbrella runs — the flat standalone sweep judges nothing.
        rules, problem = prove_ruleset(_root(ctx))
        if problem:
            return _emit(
                ctx,
                Found(
                    lines=[
                        "docs-size: the tree's prove ruleset could not "
                        f"be used: {problem}",
                        "A size baseline records the debt the ruleset's "
                        "tiers judge; fix the ruleset (or remove it) "
                        "before saving one. Nothing was written.",
                    ],
                    status="FAIL",
                    fields={"error": "prove-rules-unusable"},
                ),
            )
        if rules is None:
            return _emit(
                ctx,
                Found(
                    lines=[
                        f"docs-size: this tree declares no prove ruleset "
                        f"({PROVE_RULES_FILE}), so its docs are judged "
                        "under no tiers and there is no budget debt for "
                        "a baseline to record. Declare the ruleset "
                        "first. Nothing was written."
                    ],
                    status="FAIL",
                    fields={"error": "no-ruleset"},
                ),
            )
        entry = rules["docs-size"]
        return _emit(
            ctx,
            docs_size(
                _root(ctx),
                limit=entry["limit"],
                tiers=entry["tiers"],
                components=entry["components"],
                save_baseline=save_baseline,
                allow_raise=allowance,
                landing_with=landing_with,
            ),
        )
    # The standalone listing judges under the tree's declared
    # budgets, the same tiers the umbrella reads (issue #1942).
    rules, rules_problem = prove_ruleset(_root(ctx))
    entry = (rules or {}).get("docs-size", {}) if not rules_problem else {}
    declared_limit = int(getattr(ctx.args, "limit", 0) or 0)
    found = docs_size(
        _root(ctx),
        limit=declared_limit or int(entry.get("limit", DOCS_SIZE_BYTES)),
        tiers=tuple(entry.get("tiers", ()) or ()),
        components=tuple(entry.get("components", ()) or ()),
        list_all=bool(getattr(ctx.args, "all", False)),
        baseline=getattr(ctx.args, "baseline", None),
        baseline_base=getattr(ctx.args, "baseline_base", None) or None,
        change_base=getattr(ctx.args, "change_base", None) or None,
    )
    if gate_off(_root(ctx), "docs-size"):
        found = measured_not_blocking(found, "docs-size")
    return _emit(ctx, found)


def file_cap_cmd(ctx) -> tuple[str, dict]:
    raw_limit = getattr(ctx.args, "limit", None)
    type_name = getattr(ctx.args, "type", None) or None
    limit = int(raw_limit) if raw_limit is not None else None
    save_baseline = getattr(ctx.args, "save_baseline", None) or None
    allowance, refused = _raise_allowance(ctx, save_baseline)
    if refused is not None:
        return _emit(ctx, refused)
    landing_with, refused = _landing_ref(ctx, save_baseline)
    if refused is not None:
        return _emit(ctx, refused)
    if save_baseline and (type_name is not None or limit is not None):
        return _emit(
            ctx,
            Found(
                lines=[
                    "--save-baseline does not take a --type/--limit "
                    "slice: the baseline records the whole standing "
                    "debt under the declared caps, and a slice would "
                    "record only part of it as if it were the whole. "
                    "Re-run without --type/--limit. Nothing was written."
                ],
                status="FAIL",
                fields={"error": "save-baseline-with-slice"},
            ),
        )
    found = file_cap(
        _root(ctx),
        type_name=type_name,
        limit=limit,
        baseline=getattr(ctx.args, "baseline", None),
        save_baseline=save_baseline,
        allow_raise=allowance,
        baseline_base=getattr(ctx.args, "baseline_base", None) or None,
        landing_with=landing_with,
        change_base=getattr(ctx.args, "change_base", None) or None,
    )
    # A save is an act, not a gate: the gate-off wrap stands
    # only on the read form (issue #1751).
    if not save_baseline and gate_off(_root(ctx), "file-cap"):
        found = measured_not_blocking(found, "file-cap")
    return _emit(ctx, found)


def selftests(ctx) -> tuple[str, dict]:
    return _emit(
        ctx, selftests_run(_root(ctx), timeout=int(getattr(ctx.args, "timeout", 120) or 120))
    )


def prove(ctx) -> tuple[str, dict]:
    return _emit(
        ctx,
        prove_diff(
            _root(ctx),
            range_spec=getattr(ctx.args, "range", None),
            timeout=int(getattr(ctx.args, "timeout", 120) or 120),
            registry=ctx.registry,
            gates=bool(getattr(ctx.args, "gates", False)),
            case_id=getattr(ctx.args, "case", None) or None,
            job=getattr(ctx.args, "job", None) or None,
            baseline_base=getattr(ctx.args, "baseline_base", None) or None,
            change_base=getattr(ctx.args, "change_base", None) or None,
        ),
    )


def triage_cmd(ctx) -> tuple[str, dict]:
    root = _root(ctx)
    umbrella = prove_diff(
        root,
        range_spec=getattr(ctx.args, "range", None),
        timeout=int(getattr(ctx.args, "timeout", 120) or 120),
        registry=ctx.registry,
        gates=bool(getattr(ctx.args, "gates", False)),
    )
    running = {(c.group, c.name) for c in ctx.registry.commands()}
    return _emit(ctx, triage_report(umbrella, surface_commands(root), running))


def cases_cmd(ctx) -> tuple[str, dict]:
    return _emit(ctx, cases_listing(_root(ctx)))


def coverage_cmd(ctx) -> tuple[str, dict]:
    return _emit(ctx, prove_coverage(_root(ctx)))


def classify_cmd(ctx) -> tuple[str, dict]:
    down = git_stand_down(
        _root(ctx), "The CI classify derivation",
        "the derivation of the change set from the tree's "
        "revisions — there is no git history to derive it "
        "from",
    )
    if down is not None:
        return _emit(ctx, down)
    from .ciclassify import classify_found

    return _emit(
        ctx,
        classify_found(
            _root(ctx),
            event=getattr(ctx.args, "event", None) or None,
            base_ref=getattr(ctx.args, "base", None) or None,
            files_arg=getattr(ctx.args, "files", None) or None,
        ),
    )


def affected_cmd(ctx) -> tuple[str, dict]:
    down = git_stand_down(
        _root(ctx), "The affected-tests selection",
        "the derivation of the change set from the tree's "
        "revisions — there is no git history to derive it "
        "from",
    )
    if down is not None:
        return _emit(ctx, down)
    return _emit(
        ctx,
        affected(
            _root(ctx),
            base=getattr(ctx.args, "base", None) or None,
            files_arg=getattr(ctx.args, "files", None) or None,
            pr=bool(getattr(ctx.args, "pr", False)),
            all_tests=bool(getattr(ctx.args, "all", False)),
            run=bool(getattr(ctx.args, "run", False)),
            guard=getattr(ctx.args, "guard", None) or None,
            guards=bool(getattr(ctx.args, "guards", False)),
            e2e=bool(getattr(ctx.args, "e2e_needed", False)),
            emit_ci=getattr(ctx.args, "emit_ci", None) or None,
            suites_out=getattr(ctx.args, "suites_out", None) or None,
            misses=bool(getattr(ctx.args, "misses", False)),
            failed_suites=getattr(ctx.args, "failed_suites", None) or None,
            misses_out=getattr(ctx.args, "misses_out", None) or None,
        ),
    )


def caption_correspondence_cmd(ctx) -> tuple[str, dict]:
    from pathlib import Path

    return _emit(
        ctx,
        caption_correspondence(
            Path(ctx.args.artefact),
            Path(ctx.args.card_texts),
            card_attr=getattr(ctx.args, "card_attr", None) or "data-card",
            population=bool(getattr(ctx.args, "population", False)),
        ),
    )

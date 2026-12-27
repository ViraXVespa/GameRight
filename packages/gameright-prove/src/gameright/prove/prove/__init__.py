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
    conditional-deps
                the declared conditional dependency sets
                (issue #2121): every conditional import in
                the product carries a declared dep — each
                distribution's third-party imports attributed
                to a distribution it declares in base or in
                an extra, the sets enumerated from the
                declarations themselves; its --exercise mode
                is the tests half, installing each set in an
                isolated venv and loading it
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
"""
from __future__ import annotations
from gameright.core.found import Found, _root, git_stand_down
from ..docssize import (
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
from ..filecap import (
    _typed_files,
    file_cap,
)
from ..loadgraph import (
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
from ..contracts import (
    contracts_check,
)
from ..catalogs import (
    _ref_re,
    _RELEASE_HEADING_RE,
    _changelog_current,
    catalogs_check,
)
from ..selftests import (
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
from ..ruleset import (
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
from ..cases import (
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
from ..casederive import (
    case_universe,
    derive_cases,
)
from ..casecoverage import (
    cases_listing,
    prove_coverage,
)
from ..caseledger import (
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
from ..caserunner import (
    changed_statuses,
    execute_cases,
    outcome_lines,
    plan_cases,
    run_one_case,
)
from ..casereach import (
    code_map_coverage,
    reached_areas,
    reached_cases,
)
from ..diffprove import (
    _godot_tool,
    _godot_missing,
    _changed_paths,
    prove_diff,
)
from .allowance import (
    _emit,  # noqa: F401
    catalogs,  # noqa: F401
    conditional_deps,  # noqa: F401
    contracts,  # noqa: F401
    facade_graph_cmd,  # noqa: F401
    floor_check_cmd,  # noqa: F401
    load_graph_cmd,  # noqa: F401
    mcp_parity,  # noqa: F401
    message_scan_cmd,  # noqa: F401
    word_ban_cmd,  # noqa: F401
)
from .cmd import (
    docs_size_cmd,  # noqa: F401
    file_cap_cmd,  # noqa: F401
    prove,  # noqa: F401
    selftests,  # noqa: F401
)
from .cmdaffected import (
    affected_cmd,  # noqa: F401
    caption_correspondence_cmd,  # noqa: F401
    cases_cmd,  # noqa: F401
    classify_cmd,  # noqa: F401
    coverage_cmd,  # noqa: F401
    triage_cmd,  # noqa: F401
)

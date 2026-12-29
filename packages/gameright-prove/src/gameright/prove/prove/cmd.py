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
from ..diffprove import (
    _godot_tool,
    _godot_missing,
    _changed_paths,
    prove_diff,
)
from .allowance import _emit, _landing_ref, _raise_allowance
from .bodyform import exceptions_body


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
            dupes = measured_not_blocking(dupes, "docs-size", _root(ctx))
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
        found = measured_not_blocking(found, "docs-size", _root(ctx))
    # The served body is the exceptions form (GR #2718); --all
    # serves the judge's whole listing, as it always has.
    if not bool(getattr(ctx.args, "all", False)):
        found = exceptions_body(found, check="docs-size")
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
        found = measured_not_blocking(found, "file-cap", _root(ctx))
    # The served body is the exceptions form (GR #2718); --all
    # serves the whole standing body. A save's body is its act's
    # own record and stands as the judge composed it.
    if not save_baseline and not bool(getattr(ctx.args, "all", False)):
        found = exceptions_body(found, check="file-cap")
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

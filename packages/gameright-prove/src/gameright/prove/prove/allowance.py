from __future__ import annotations
from gameright.core.found import Found, _root, git_stand_down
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
from ..mcpparity import (
    mcp_parity_check,
)
from ..conddeps import (
    conditional_deps_check,
    exercise_conditional_deps,
)
from ..messagescan import (
    MESSAGE_SCAN_CONFIG,
    Refusal,
    default_classes,
    load_config_classes,
    message_scan,
    redact,
    scan_message,
)
from ..floorcheck import floor_check
from ..wordban import WORD_BAN_CONFIG, WordClass, load_config, word_ban
from ..facadegraph import facade_graph
from .wordbanform import verdict_body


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


def contracts(ctx) -> tuple[str, dict]:
    return _emit(ctx, contracts_check(ctx.registry))


def catalogs(ctx) -> tuple[str, dict]:
    return _emit(ctx, catalogs_check(_root(ctx), ctx.registry))


def conditional_deps(ctx) -> tuple[str, dict]:
    if bool(getattr(ctx.args, "exercise", False)):
        raw = str(getattr(ctx.args, "sets", "") or "").strip()
        only = (
            [name.strip() for name in raw.split(",") if name.strip()]
            if raw
            else None
        )
        return _emit(ctx, exercise_conditional_deps(_root(ctx), only=only))
    return _emit(ctx, conditional_deps_check(_root(ctx)))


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
    found = word_ban(_root(ctx), getattr(ctx.args, "config", None))
    # The served body is the verdict form (GR #2725); --all
    # serves the whole census, as it always has.
    if not bool(getattr(ctx.args, "all", False)):
        found = verdict_body(found)
    return _emit(ctx, found)


def facade_graph_cmd(ctx) -> tuple[str, dict]:
    return _emit(
        ctx,
        facade_graph(
            _root(ctx),
            show_all=bool(getattr(ctx.args, "all", False)),
            unit=getattr(ctx.args, "unit", None),
        ),
    )


def load_graph_cmd(ctx) -> tuple[str, dict]:
    return _emit(ctx, load_graph(_root(ctx)))

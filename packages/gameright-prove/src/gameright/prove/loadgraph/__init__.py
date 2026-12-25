"""load-graph — routes.yaml vs the design docs it routes.

The routes half, the status vocabularies, the routes buckets,
the status-truthfulness read, and the folder-index agreement.
Split out of ``prove.py`` along the check boundaries (issue
#307); semantics unchanged.
"""
from __future__ import annotations
from .agreement import _index_agreement  # noqa: F401
from .bucket import (
    _boot_bucket_fails,  # noqa: F401
    _fetch_bucket_fails,  # noqa: F401
    _missing_doc_fail,  # noqa: F401
)
from .graph import load_graph  # noqa: F401
from .index import (
    _DATE_RE,  # noqa: F401
    _DECIDED_HEADING_RE,  # noqa: F401
    _LIST_ITEM_RE,  # noqa: F401
    _NOT_STARTED_WORDS,  # noqa: F401
    _PLACEHOLDER_RE,  # noqa: F401
    _STATUS_LINE_RE,  # noqa: F401
    _bucket_fails,  # noqa: F401
    _decided_rulings,  # noqa: F401
    _declared_vocabulary,  # noqa: F401
    _index_lifecycle_rows,  # noqa: F401
    _norm_word,  # noqa: F401
    _status_key_section,  # noqa: F401
    _status_line_word,  # noqa: F401
)
from .indexfails import (
    _INDEX_EXEMPT_BUCKETS,  # noqa: F401
    _INDEX_FOLDERS,  # noqa: F401
    _INDEX_LINK_RE,  # noqa: F401
    _INDEX_REF_RE,  # noqa: F401
    _index_ref,  # noqa: F401
    _index_ref_column,  # noqa: F401
    _index_tables,  # noqa: F401
    _resolve_index_ref,  # noqa: F401
    _status_truth_fails,  # noqa: F401
)
from .ref import (
    _CITE_RE,  # noqa: F401
    _NEGATE_LINE_RE,  # noqa: F401
    _boot_citations,  # noqa: F401
    _conflict_bucket_fails,  # noqa: F401
    _named_docs,  # noqa: F401
    _phrase_tokens,  # noqa: F401
    _resolve_route_ref,  # noqa: F401
    _routed_paths,  # noqa: F401
    _stem_token,  # noqa: F401
)
from .status import (
    _BACKTICK_RE,  # noqa: F401
    _HEADING_RE,  # noqa: F401
    _PARENS_RE,  # noqa: F401
    _ROUTE_REF_RE,  # noqa: F401
    _declared_words,  # noqa: F401
    _index_vocabulary,  # noqa: F401
    _status_header,  # noqa: F401
    _status_key_paragraphs,  # noqa: F401
    _status_key_span,  # noqa: F401
)
from .statusproblems import (
    _TRIGGER_STOP,  # noqa: F401
    _TRIGGER_TOKEN_RE,  # noqa: F401
    _index_status_rows,  # noqa: F401
    _status_table_rows,  # noqa: F401
    _status_vocabulary_problems,  # noqa: F401
)

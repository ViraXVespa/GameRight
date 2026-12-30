"""docs-size — the doc size sweep, and its --dupes mode.

The size half lists docs at or over their tier budgets; the
--dupes half (issue #282) is the repeated-sentence sweep. Split
out of ``prove.py`` along the check boundaries (issue #307);
semantics unchanged.
"""
from __future__ import annotations
from .doc import (
    DOC_DUPES_ALLOW,  # noqa: F401
    _NON_WORD,  # noqa: F401
    _SENTENCE_SPLIT,  # noqa: F401
    _doc_sentences,  # noqa: F401
    _load_doc_dupes_allow,  # noqa: F401
    _normalize_sentence,  # noqa: F401
)
from .docdupes import doc_dupes  # noqa: F401
from .docs import (
    DOCS_SIZE_BYTES,  # noqa: F401
    DOC_DUPES_MIN_CHARS,  # noqa: F401
    DOC_SKIP_PREFIXES,  # noqa: F401
    _doc_files,  # noqa: F401
    _doc_tier,  # noqa: F401
    docs_size,  # noqa: F401
)
from ..baselines import DOCS_BASELINE  # noqa: F401
from gameright.core.found import Found  # noqa: F401
from pathlib import Path  # noqa: F401
from ..baselines import _baseline_fields  # noqa: F401
from ..baselines import _baseline_lines  # noqa: F401
from ..baselines import _baseline_split  # noqa: F401
from ..baselines import _change_baseline_lines  # noqa: F401
from ..baselines import _change_component_baseline_lines  # noqa: F401
from ..baselines import _component_baseline_fields  # noqa: F401
from ..baselines import _component_baseline_lines  # noqa: F401
from ..baselines import _load_size_baseline  # noqa: F401
from gameright.core.found import _missing_root  # noqa: F401
from gameright.core.found import _rel  # noqa: F401
from ..baselines import _write_size_baseline  # noqa: F401
from ..baselines import _landing_size_payload, _store_baseline, _write_size_baseline_at_landing  # noqa: F401
from ..baselines import baseline_base_problems  # noqa: F401
from ..baselines import change_baseline  # noqa: F401
import fnmatch  # noqa: F401
from ..baselines import change_claims, landing_claims  # noqa: F401

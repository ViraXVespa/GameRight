from __future__ import annotations
from .doc import TEXT as _DOC_0
from .doc_rest import TEXT as _DOC_1
from .doc_rest2 import TEXT as _DOC_2

__doc__ = _DOC_0 + _DOC_1 + _DOC_2
import subprocess
from ..domainwrite import (
    DESIGN_DOCUMENTS, DomainWriter, upsert_repo_document,
)
from .assignments import (
    carry_assignment_record,  # noqa: F401
    carry_desk_declaration,  # noqa: F401
    render_assignment_manifest,  # noqa: F401
)
from .corpus import (
    COMMENTS_ENDPOINT,  # noqa: F401
    CorpusFetcher,  # noqa: F401
    DomainInitError,  # noqa: F401
    ENDPOINTS,  # noqa: F401
    ISSUES_ENDPOINT,  # noqa: F401
    OPEN_SET_ENDPOINT,  # noqa: F401
    PULL_COMMITS_ENDPOINT,  # noqa: F401
    PULL_ENDPOINT,  # noqa: F401
    SPECIMEN_FIGURE,  # noqa: F401
    SUB_ISSUES_ENDPOINT,  # noqa: F401
)
from .fetch import GhCorpusFetcher  # noqa: F401
from .initialize import (
    apply_read_layer_or_refuse,  # noqa: F401
    initialize,  # noqa: F401
    names_domain_database,  # noqa: F401
)
from .manifest import (
    manifest_for,  # noqa: F401
    render_manifest,  # noqa: F401
)
from .populate import (
    commit_named_cards,  # noqa: F401
    complete_divergence,  # noqa: F401
    complete_heal,  # noqa: F401
    complete_landings,  # noqa: F401
    complete_relations,  # noqa: F401
    divergence_reconciliation,  # noqa: F401
    gap_reconciliation,  # noqa: F401
    heal_reconciliation,  # noqa: F401
    landings_reconciliation,  # noqa: F401
    populate,  # noqa: F401
    relations_reconciliation,  # noqa: F401
)
from .pull import (
    LANDINGS_PER_RUN,  # noqa: F401
    _iso,  # noqa: F401
    pull_board_relations,  # noqa: F401
    pull_corpus,  # noqa: F401
    pull_entryless_landings,  # noqa: F401
    pull_open_set,  # noqa: F401
    pull_undated,  # noqa: F401
    read_divergent_numbers,  # noqa: F401
    read_divergent_relations,  # noqa: F401
    read_entryless_landings,  # noqa: F401
    read_open_numbers,  # noqa: F401
    read_standing_relations,  # noqa: F401
    read_undated_numbers,  # noqa: F401
    read_watermark,  # noqa: F401
)

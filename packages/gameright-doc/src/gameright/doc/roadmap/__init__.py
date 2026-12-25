"""``gameright doc roadmap``: a project's roadmap, one source of truth.

The full module documentation lives in ``about_format`` and ``about_board``;
``__doc__`` joins them back into the original text.
"""

from __future__ import annotations

from . import about_board, about_format
from gameright.core import judge as _judge
from .board_claims import (
    _derived,  # noqa: F401
    _derived_status,  # noqa: F401
)
from .board_read import (
    GROUP_LABEL_PREFIX,  # noqa: F401
    GROUP_LABEL_PREFIXES,  # noqa: F401
    ORIGIN_RE,  # noqa: F401
    REPO_RE,  # noqa: F401
    _repo_from_origin,  # noqa: F401
)
from .constants import (
    ACTIONS,  # noqa: F401
    BADGE_REL,  # noqa: F401
    BEGIN,  # noqa: F401
    CODEMAP_REL,  # noqa: F401
    DATE_RE,  # noqa: F401
    DOC_REL,  # noqa: F401
    END,  # noqa: F401
    GROUP_KEYS,  # noqa: F401
    ID_RE,  # noqa: F401
    ITEM_KEYS,  # noqa: F401
    MID_RE,  # noqa: F401
    MILESTONE_KEYS,  # noqa: F401
    MODES,  # noqa: F401
    PILLAR_KEYS,  # noqa: F401
    PILLAR_SCAFFOLD,  # noqa: F401
    README_REL,  # noqa: F401
    ROADMAP_REL,  # noqa: F401
    ROUTES_REL,  # noqa: F401
    SCAFFOLD,  # noqa: F401
    SCALAR_TOP_KEYS,  # noqa: F401
    SECTION_TOP_KEYS,  # noqa: F401
    STATE_LABELS,  # noqa: F401
    STATUSES,  # noqa: F401
    TOP_KEYS,  # noqa: F401
    _Refused,  # noqa: F401
)
from .derive import (
    Derivation,  # noqa: F401
    _derive,  # noqa: F401
)
from .derived_state import (
    _counts,  # noqa: F401
    item_weight,  # noqa: F401
    milestone_state,  # noqa: F401
    pace_lines,  # noqa: F401
)
from .dispatch import (
    build_roadmap,  # noqa: F401
    roadmap,  # noqa: F401
)
from .model import (
    Item,  # noqa: F401
    Roadmap,  # noqa: F401
)
from .model_citations import (
    ALSO_CITES_RE,  # noqa: F401
    PROSE_FIELDS,  # noqa: F401
    prose_citation_problems,  # noqa: F401
)
from .model_groups import (
    Milestone,  # noqa: F401
    Pillar,  # noqa: F401
)
from .parser import parse_roadmap  # noqa: F401
from .render_doc import roadmap_doc  # noqa: F401
from .render_readme import (
    _pen_split,  # noqa: F401
    _progress_line,  # noqa: F401
    badge_text,  # noqa: F401
    readme_block,  # noqa: F401
)
from .validate import (
    citation_problems,  # noqa: F401
    roadmap_problems,  # noqa: F401
)

__doc__ = about_format.__doc__ + about_board.__doc__

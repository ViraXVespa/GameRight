from __future__ import annotations

from .docstring import DOC

__doc__ = DOC  # the module docstring, kept whole
from .build import build_starter  # noqa: F401
from .checks import (
    _result_line,  # noqa: F401
    _run_cli,  # noqa: F401
)
from .classify import classify_tree  # noqa: F401
from .constants import (
    AGENTS_REL,  # noqa: F401
    CHANGELOG_README_REL,  # noqa: F401
    CORPUS_EXEMPT_PREFIXES,  # noqa: F401
    FINISHING_CHECKS,  # noqa: F401
    KEBAB_RE,  # noqa: F401
    MODULES,  # noqa: F401
    MODULE_PARAMS,  # noqa: F401
    PHASES,  # noqa: F401
    README_REL,  # noqa: F401
    REQUIRED_COMMANDS,  # noqa: F401
    ROADMAP_BEGIN,  # noqa: F401
    ROADMAP_END,  # noqa: F401
    SETUP_NOTES_REL,  # noqa: F401
    STARTER_BEGIN,  # noqa: F401
    STARTER_END,  # noqa: F401
    STARTER_TASK_ID,  # noqa: F401
    STARTER_TASK_TITLE,  # noqa: F401
    STARTING_VERSION,  # noqa: F401
    UNRELEASED_REL,  # noqa: F401
    _DECIDED_SECTION,  # noqa: F401
)
from .design_files import _route_files  # noqa: F401
from .handler import starter  # noqa: F401
from .jobs import MAINTENANCE_JOBS  # noqa: F401
from .plan import (
    _Plan,  # noqa: F401
    _agents_section,  # noqa: F401
)
from .prove_rules import _prove_rules_text  # noqa: F401
from .maintenance import _maintenance_doc  # noqa: F401

"""Shared lookup helpers: the ``Found`` result type and tree walking.

These began life inside ``wdbtools.look`` and were imported by every
other toolset module — the de-facto shared library. Step 4.0 of the
reorganization moves them here, into core, so no toolset ever imports
a sibling toolset for them: ``Found`` (the result every lookup-style
builder returns), the root/relative-path/walk helpers, the ``git``
and ``gh`` runners, and the routes.yaml subset parser (consumers on
both the generic and the Godot side of the toolsets). The
``gameright look`` builders themselves stay with the look toolset;
only the shared machinery moved.
"""
from __future__ import annotations
import shutil
import subprocess
from .buckets import (
    BootBudgets,  # noqa: F401
    boot_budgets,  # noqa: F401
    boot_max,  # noqa: F401
    conflicts_with,  # noqa: F401
    fetch_ban,  # noqa: F401
)
from .coderoots import (
    DEFAULT_CODE_ROOTS,  # noqa: F401
    code_roots,  # noqa: F401
    stray_ok,  # noqa: F401
)
from .components import (
    FileComponent,  # noqa: F401
    file_components,  # noqa: F401
)
from .filetype_read import file_types  # noqa: F401
from .filetypes import (
    DEFAULT_FILE_TYPES,  # noqa: F401
    DUPE_SCOPES,  # noqa: F401
    FILE_CAP_BYTES,  # noqa: F401
    FileType,  # noqa: F401
    band_floor,  # noqa: F401
    default_file_types,  # noqa: F401
)
from .gh import (
    _gh,  # noqa: F401
    _gh_json,  # noqa: F401
    _gh_on_path,  # noqa: F401
)
from .ghledger import (
    GhLedger,  # noqa: F401
    GhLedgerError,  # noqa: F401
)
from .git import (
    _git,  # noqa: F401
    _ignored_paths,  # noqa: F401
)
from .owners import (
    OWNER_NAME_RE,  # noqa: F401
    task_owners,  # noqa: F401
)
from .posture import (
    _posture_refusal,  # noqa: F401
    git_stand_down,  # noqa: F401
    github_stand_down,  # noqa: F401
    read_only_stand_down,  # noqa: F401
)
from .roots import (
    Found,  # noqa: F401
    MAX_LINE_CHARS,  # noqa: F401
    PRUNE_DIRS,  # noqa: F401
    RootRefusal,  # noqa: F401
    _action_result,  # noqa: F401
    _clip,  # noqa: F401
    _fail,  # noqa: F401
    _missing_root,  # noqa: F401
    _pass,  # noqa: F401
    _rel,  # noqa: F401
    _root,  # noqa: F401
    _tree_root_from,  # noqa: F401
    _tree_root_or_refuse,  # noqa: F401
    _walk,  # noqa: F401
)
from .routes import (
    ROUTES_FRAGMENT_DIR,  # noqa: F401
    _routes_problem,  # noqa: F401
    _subset_holds_entries,  # noqa: F401
    _subset_scan_problem,  # noqa: F401
    _yaml_scalar,  # noqa: F401
    compose_door_fragments,  # noqa: F401
    parse_routes,  # noqa: F401
    read_routes,  # noqa: F401
)
from .proverules import (  # noqa: F401
    PROVE_RULES_FRAGMENT_DIR,
    check_fragments_beside,
    compose_check_fragments,
)
from .routesdata import _routes_data  # noqa: F401
from .routesread import (
    _content_line,  # noqa: F401
    _folded_block,  # noqa: F401
    routes_jobs,  # noqa: F401
)
from .ship import (
    SHIP_DEFAULT_PRESET,  # noqa: F401
    SHIP_TARGETS,  # noqa: F401
)
from .ship_config import ship_config  # noqa: F401

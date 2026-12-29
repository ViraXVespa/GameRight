"""prove — diff-driven selection over the check families.

The engine behind the ``prove`` umbrella command: pick the
checks a change set needs, run them, one verdict. Split out of
``prove.py`` along the check boundaries (issue #307); semantics
unchanged.
"""
from __future__ import annotations
from ..loadgraph import load_graph
from .base import (
    _changed_paths,  # noqa: F401
    _godot_missing,  # noqa: F401
    _godot_tool,  # noqa: F401
)
from .diff import prove_diff  # noqa: F401
from ..caserunner import CaseOutcome  # noqa: F401
from gameright.core.found import Found  # noqa: F401
from ..ruleset import PROVE_RULES_FILE  # noqa: F401
from pathlib import Path  # noqa: F401
from gameright.core.registry import Registry  # noqa: F401
from ..ruleset import SIZE_CHECKS  # noqa: F401
from .base import _base_tree  # noqa: F401
from gameright.core.found import _git  # noqa: F401
from gameright.core.found import _missing_root  # noqa: F401
from ..selftests import _negative_timeout  # noqa: F401
from ..doorjoin import case_addresses  # noqa: F401
from ..casederive import case_universe  # noqa: F401
from ..catalogs import catalogs_check  # noqa: F401
from ..conddeps import conditional_deps_check  # noqa: F401
from ..caserunner import changed_statuses  # noqa: F401
from ..doorjoin import check_addresses  # noqa: F401
from ..casereach import code_map_coverage  # noqa: F401
from ..contracts import contracts_check  # noqa: F401
from gameright.core.found import default_file_types  # noqa: F401
from ..diffsemantics import diff_claim  # noqa: F401
from ..diffsemantics import diff_drift  # noqa: F401
from ..diffsemantics import diff_stale  # noqa: F401
from ..diffsemantics import _load_diff  # noqa: F401
from ..docssize import docs_size  # noqa: F401
from ..caserunner import execute_cases  # noqa: F401
from ..filecap import file_cap  # noqa: F401
from gameright.core.found import file_types  # noqa: F401
from ..floorcheck import floor_check  # noqa: F401
import fnmatch  # noqa: F401
from ..ruleset import gate_off as gate_off_for  # noqa: F401
from gameright.core.registry import load_registry  # noqa: F401
from ..caserunner import outcome_lines  # noqa: F401
from ..caserunner import plan_cases  # noqa: F401
from ..ruleset import prove_ruleset  # noqa: F401
from ..casereach import reached_cases  # noqa: F401
from ..doorjoin import routes_jobs_by_door  # noqa: F401
from ..doorjoin import routes_join  # noqa: F401
from ..caserunner import run_one_case  # noqa: F401
from ..selftests import selftests_run  # noqa: F401
from ..surfacegate import surface_quiet  # noqa: F401
from ..wordban import word_ban  # noqa: F401

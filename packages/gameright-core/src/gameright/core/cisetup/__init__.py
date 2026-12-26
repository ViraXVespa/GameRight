from __future__ import annotations

from .doc_2 import DOC

__doc__ = DOC  # the module docstring, kept whole
from ..ciworkflow import (
    NO_JOB_SURFACES,
    SURFACE_ORDER,
    SURFACE_TOOLSETS,
    _job_setup_steps,
    _plain_job,  # re-exported: the test suite pins its step shape
    _run_lines,
    BASELINE_BASE_CHECKS,
    gated_surfaces,
    render_workflow,
    surface_command,
    unwired_surfaces,
)
from ..found import Found, _git, _missing_root, _root, _subset_scan_problem, _walk, code_roots, file_types, git_stand_down, github_stand_down, parse_routes, read_routes
from .build_ci import build_ci  # noqa: F401
from .declares_routes import (
    discover_default_branch,  # noqa: F401
    job_surfaces,  # noqa: F401
    renderable_surfaces,  # noqa: F401
)
from .detect_surfaces import detect_surfaces  # noqa: F401
from .doc_0 import DOC_0  # noqa: F401
from .doc_1 import DOC_1  # noqa: F401
from .doc_2 import (
    AUTORENDER_WORKFLOW_REL,  # noqa: F401
    BASELINE_RECORDS_REL,  # noqa: F401
    BASELINE_RELS,  # noqa: F401
    CHANGELOG_REL,  # noqa: F401
    CI_STAND_DOWN_DISABLES,  # noqa: F401
    CI_WORKFLOW_RELS,  # noqa: F401
    CLAIMS_SWEEP_CONFIG_REL,  # noqa: F401
    CLAIMS_SWEEP_WORKFLOW_REL,  # noqa: F401
    CODE_MAP_REL,  # noqa: F401
    DEPS_REL,  # noqa: F401
    DOC,  # noqa: F401
    DOC_2,  # noqa: F401
    ISSUE_SORT_CONFIG_REL,  # noqa: F401
    ISSUE_SORT_WORKFLOW_REL,  # noqa: F401
    PROVE_RULES_REL,  # noqa: F401
    ROADMAP_REL,  # noqa: F401
    ROUTES_REL,  # noqa: F401
    SHOWCASE_SCRIPT_REL,  # noqa: F401
    SHOWCASE_SITE_REL,  # noqa: F401
    STATUS_CONFIG_REL,  # noqa: F401
    SWEEP_CONFIG_REL,  # noqa: F401
    SWEEP_WORKFLOW_REL,  # noqa: F401
    TASKS_REL,  # noqa: F401
    UNRELEASED_REL,  # noqa: F401
    WORKFLOW_REL,  # noqa: F401
    baseline_records_stand,  # noqa: F401
)
from .form_name import (
    RENDER_COMMANDS,  # noqa: F401
    RENDER_TOOLSETS,  # noqa: F401
    SCRIPT_RENDER_COMMANDS,  # noqa: F401
    TREE_RENDER_SURFACES,  # noqa: F401
    WORKFLOWS_RENDER_SURFACES,  # noqa: F401
    render_display,  # noqa: F401
    render_toolset,  # noqa: F401
)
from .handlers import (
    ci,  # noqa: F401
    main,  # noqa: F401
)
from .read_baseline_bases import (
    read_baseline_bases,  # noqa: F401
    read_change_bases,  # noqa: F401
    read_gate_offs,  # noqa: F401
)
from .regenerate_workflows import regenerate_workflows  # noqa: F401
from .render_claims_sweep_workflow import render_claims_sweep_workflow  # noqa: F401
from .render_invocation import render_invocation  # noqa: F401
from .render_issue_sort_workflow import render_issue_sort_workflow  # noqa: F401
from .render_sweep_workflow import render_sweep_workflow  # noqa: F401
from .run_tree_workflows import (
    ABSENT_DIGEST,  # noqa: F401
    COMMIT_EMAIL,  # noqa: F401
    COMMIT_NAME,  # noqa: F401
    _file_digest,  # noqa: F401
    run_tree_workflows,  # noqa: F401
)
from .surface_titles import (
    BASELINES_NOTE,  # noqa: F401
    CLAIMS_SWEEP_NOTE,  # noqa: F401
    COUPLED_NOTE,  # noqa: F401
    DEPS_NOTE,  # noqa: F401
    HOME_NOTE,  # noqa: F401
    ISSUE_SORT_NOTE,  # noqa: F401
    PR_SWEEP_NOTE,  # noqa: F401
    SHOWCASE_NOTE,  # noqa: F401
    SURFACE_TITLES,  # noqa: F401
    WORKFLOWS_NOTE,  # noqa: F401
)

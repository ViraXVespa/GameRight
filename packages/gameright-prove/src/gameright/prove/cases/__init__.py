"""prove cases — a tree's own prove cases, declared as data (issue #545).

The prove programme's first slice: a project declares its own
prove cases in ``design/prove_cases.yaml`` — each case names the
code-map areas it covers, the route that selects it, what runs,
and the judge kind that reads the result. This module is the
declaration and its validation only: nothing here runs a case
(the runner is the programme's second slice). The listing and
the coverage read live in ``casecoverage``.

The grammar is the routes-subset YAML every GameRight
declaration already uses, parsed by core's ``parse_routes`` and
guarded by the shared subset scan, so a present-but-unreadable
file refuses in plain words rather than reading as a partial
declaration — the ruleset's discipline (``ruleset.py``), carried
over wholesale. Stdlib only, like the rest of the family.
"""
from __future__ import annotations
from .constants import (
    CASE_ORIGINS,  # noqa: F401
    CM_MAP_FILE,  # noqa: F401
    CODE_MAP_FILE,  # noqa: F401
    Case,  # noqa: F401
    JUDGE_KINDS,  # noqa: F401
    PROVE_CASES_FILE,  # noqa: F401
    STATUS_TRIGGERS,  # noqa: F401
    _cases_problem,  # noqa: F401
)
from .case import _case_entry  # noqa: F401
from .vocabulary import (
    _slugify,  # noqa: F401
    cases_map_problem,  # noqa: F401
    code_map_vocabulary,  # noqa: F401
    prove_cases,  # noqa: F401
)

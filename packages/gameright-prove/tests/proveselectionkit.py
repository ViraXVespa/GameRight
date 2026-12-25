"""Prove selection discipline tests (issue #747): the
always-run set stated per tree, the reached set
derived from the code map, one identical rerun of a
failure with a pass recorded as flaky on the row, and
reds that stand at the base carried rather than taxed.

The discipline is Atlas ADE's test-stage shape rebuilt
over this tree's own derivations; the fixtures are the
case family's (test_caserunner), reused.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.prove.prove import (
    code_map_coverage,
    execute_cases,
    plan_cases,
    prove_diff,
    prove_ruleset,
    read_ledger,
    reached_areas,
    reached_cases,
)
from test_caserunner import (
    FAKE_JUDGE,
    PY,
    git,
    git_tree,
    make_tree,
    parse,
    run,
    write,
)

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.prove.prove import (
    code_map_coverage,
    execute_cases,
    plan_cases,
    prove_diff,
    prove_ruleset,
    read_ledger,
    reached_areas,
    reached_cases,
)
from test_caserunner import (
    FAKE_JUDGE,
    PY,
    git,
    git_tree,
    make_tree,
    parse,
    run,
    write,
)

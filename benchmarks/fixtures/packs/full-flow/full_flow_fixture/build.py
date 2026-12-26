from __future__ import annotations
import json
import os
import subprocess
import sys
from pathlib import Path
from .texts import CHANGELOG_MD, CHARTCHECK_PY, CHARTS_PY, CODE_MAP_MD, FLOW_YAML, GIT_ENV, LANDING_YAML, PROVE_CASES_YAML, PY_FILLER, README_MD, ROUTES_YAML, SAILS_PY, SIGNALCHECK_PY, SIGNALS_PY, SIZES, STANDING_FIX, STATUS_YAML, _pad


def _write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _git(root: Path, *argv: str) -> None:
    env = dict(os.environ)
    env.update(GIT_ENV)
    subprocess.run(
        ["git", "-C", str(root), *argv],
        check=True, env=env, capture_output=True, text=True)


def _gameright() -> Path:
    candidate = Path(sys.executable).parent / "gameright"
    if not candidate.is_file():
        raise SystemExit(
            "build_fixture: no `gameright` executable stands "
            "beside this Python — build the fixture with the "
            "tree's own install (its venv), so the fixture's "
            "states stand under the product's judgement")
    return candidate


def build(target: Path) -> dict:
    """Build the fixture tree; return the stated sizes."""
    _gameright()
    if target.exists():
        raise SystemExit(
            f"build_fixture: {target} already exists — a fixture "
            "build never overwrites a standing tree")
    target.mkdir(parents=True)

    charts = _pad(CHARTS_PY, SIZES["src/charts.py"], PY_FILLER)
    sails = _pad(SAILS_PY, SIZES["src/sails.py"], PY_FILLER)

    _write(target, "src/charts.py", charts)
    _write(target, "src/sails.py", sails)
    # The signals module is written as authored — its
    # standing size is its own content, never padded (the
    # #817 repair stated at SIZES above).
    _write(target, "src/signals.py", SIGNALS_PY)
    _write(target, "tools/signalcheck.py", SIGNALCHECK_PY)
    _write(target, "tools/chartcheck.py", CHARTCHECK_PY)
    _write(target, "README.md", README_MD)
    _write(target, "CHANGELOG.md", CHANGELOG_MD)
    _write(target, "changelog/mode", "mode: pooled\n")
    _write(target, "changelog/unreleased/1.3.3-standing-fix.md",
           STANDING_FIX)
    _write(target, "design/flow.yaml", FLOW_YAML)
    _write(target, "design/code-map.md", CODE_MAP_MD)
    _write(target, "design/routes.yaml", ROUTES_YAML)
    _write(target, "design/prove_cases.yaml", PROVE_CASES_YAML)
    _write(target, "design/landing.yaml", LANDING_YAML)
    _write(target, "design/status.yaml", STATUS_YAML)
    cap_baseline = [
        {"path": "src/signals.py",
         "bytes": SIZES["src/signals.py@standing"]},
    ]
    _write(target, "design/file-cap-baseline.json",
           json.dumps(cap_baseline, indent=1) + "\n")

    _git(target, "init", "-b", "main")
    _git(target, "add", "-A")
    _git(target, "commit", "-m",
         "Waymark: an adopted tree, its flow declared")
    _git(target, "switch", "-c", "gale-warning")
    return dict(SIZES)

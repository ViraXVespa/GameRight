from __future__ import annotations
import json
import os
import subprocess
import sys
from pathlib import Path
from .texts import CODE_MAP_MD, GIT_ENV, LOGBOOK_TWICE, MD_FILLER, PROVE_CASES_YAML, PROVE_RULES_YAML, ROUTES_YAML, SIZES, _pad
from .sources import BELLCARD_PY, BELLS_MD, BELLS_PY, FOGCARD_PY, LOGBOOK_PY, REPORT_PY, STORMCARD_PY, WEATHER_MD, WEATHER_PY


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

    bells = BELLS_MD
    weather = _pad(WEATHER_MD, SIZES["docs/weather.md"], MD_FILLER)

    _write(target, "src/weather.py", WEATHER_PY)
    _write(target, "src/bells.py", BELLS_PY)
    _write(target, "src/logbook.py", LOGBOOK_PY)
    _write(target, "tools/bellcard.py", BELLCARD_PY)
    _write(target, "tools/stormcard.py", STORMCARD_PY)
    _write(target, "tools/fogcard.py", FOGCARD_PY)
    _write(target, "tools/report.py", REPORT_PY)
    _write(target, "docs/bells.md", bells)
    _write(target, "docs/logbook.md", LOGBOOK_TWICE)
    _write(target, "docs/weather.md", weather)
    _write(target, "design/code-map.md", CODE_MAP_MD)
    _write(target, "design/routes.yaml", ROUTES_YAML)
    _write(target, "design/prove_rules.yaml", PROVE_RULES_YAML)
    _write(target, "design/prove_cases.yaml", PROVE_CASES_YAML)
    docs_baseline = [
        {"path": "docs/bells.md", "bytes": SIZES["docs/bells.md@recorded"]},
        {"path": "docs/weather.md", "bytes": SIZES["docs/weather.md"]},
    ]
    _write(target, "design/docs-baseline.json",
           json.dumps(docs_baseline, indent=1) + "\n")

    _git(target, "init", "-b", "main")
    _git(target, "add", "-A")
    _git(target, "commit", "-m",
         "Gullhaven: an adopted tree, its prove state standing")
    return dict(SIZES)

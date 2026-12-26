from __future__ import annotations
import json
import os
import subprocess
import sys
from pathlib import Path
from .texts import CHANGELOG_MD, GIT_ENV, LANDING_YAML, MD_FILLER, PROVE_CASES_YAML, PROVE_RULES_YAML, PY_FILLER, README_MD, ROADMAP_BASE, ROADMAP_ITEM, ROUTES_YAML, SIZES, STANDING_FEATURE, STANDING_FIX, STATUS_YAML, _pad
from .sources import FERRY_DRAFT, HARBOURLIGHT_BASE, HARBOURLIGHT_FERRY, LEGACY_LONG, LEGACY_SHORT, OLD_PIER_MD, ROUTE_LEDGER, TIDES_MD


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
            "tree's own install (its venv), so the roadmap "
            "surfaces are the product's render")
    return candidate


def build(target: Path) -> dict:
    """Build the fixture tree; return the stated sizes."""
    gameright = _gameright()
    if target.exists():
        raise SystemExit(
            f"build_fixture: {target} already exists — a fixture "
            "build never overwrites a standing tree")
    target.mkdir(parents=True)

    harbourlight_base = _pad(
        HARBOURLIGHT_BASE, SIZES["src/harbourlight.py@base"], PY_FILLER)
    harbourlight_branch = _pad(
        HARBOURLIGHT_BASE + HARBOURLIGHT_FERRY,
        SIZES["src/harbourlight.py@branch"], PY_FILLER)
    legacy_long = _pad(
        LEGACY_LONG, SIZES["src/legacy_tides.py@base"], PY_FILLER)
    legacy_short = _pad(
        LEGACY_SHORT, SIZES["src/legacy_tides.py@branch"], PY_FILLER)
    tides = _pad(TIDES_MD, SIZES["docs/tides.md"], MD_FILLER)
    old_pier = _pad(OLD_PIER_MD, SIZES["docs/old-pier.md"], MD_FILLER)
    ferry_draft = _pad(
        FERRY_DRAFT, SIZES["docs/ferry-routes.md@branch"], MD_FILLER)

    # The adopted base: everything the change stands on.
    _write(target, "src/harbourlight.py", harbourlight_base)
    _write(target, "src/legacy_tides.py", legacy_long)
    _write(target, "docs/tides.md", tides)
    _write(target, "docs/old-pier.md", old_pier)
    _write(target, "CHANGELOG.md", CHANGELOG_MD)
    _write(target, "changelog/mode", "mode: pooled\n")
    _write(target, "changelog/unreleased/0.5.0-standing-feature.md",
           STANDING_FEATURE)
    _write(target, "changelog/unreleased/0.5.0-standing-fix.md",
           STANDING_FIX)
    _write(target, "design/roadmap.yaml", ROADMAP_BASE)
    _write(target, "design/landing.yaml", LANDING_YAML)
    _write(target, "design/status.yaml", STATUS_YAML)
    _write(target, "design/routes.yaml", ROUTES_YAML)
    _write(target, "design/prove_rules.yaml", PROVE_RULES_YAML)
    _write(target, "design/prove_cases.yaml", PROVE_CASES_YAML)
    _write(target, "README.md", README_MD)
    docs_baseline = [
        {"path": "docs/old-pier.md", "bytes": SIZES["docs/old-pier.md"]},
        {"path": "docs/tides.md", "bytes": SIZES["docs/tides.md"]},
    ]
    _write(target, "design/docs-baseline.json",
           json.dumps(docs_baseline, indent=1) + "\n")
    cap_baseline = [
        {"path": "src/harbourlight.py",
         "bytes": SIZES["src/harbourlight.py@base"]},
        {"path": "src/legacy_tides.py",
         "bytes": SIZES["src/legacy_tides.py@base"]},
    ]
    _write(target, "design/file-cap-baseline.json",
           json.dumps(cap_baseline, indent=1) + "\n")

    # The roadmap surfaces are the product's render of the
    # base source — rendered before the base commit, so the
    # branch's source edit stales them in git's own record.
    rendered = subprocess.run(
        [str(gameright), "doc", "roadmap", "render",
         "--root", str(target)],
        capture_output=True, text=True)
    if rendered.returncode != 0:
        raise SystemExit(
            "build_fixture: the roadmap render refused the "
            f"fixture's base source:\n{rendered.stdout}"
            f"{rendered.stderr}")

    _git(target, "init", "-b", "main")
    _git(target, "add", "-A")
    _git(target, "commit", "-m", "The harbourlight base: an adopted tree")

    # The change, on its branch.
    _git(target, "switch", "-c", "change/ferry-routes")
    _write(target, "src/harbourlight.py", harbourlight_branch)
    _write(target, "src/legacy_tides.py", legacy_short)
    (target / "docs/old-pier.md").unlink()
    _write(target, "docs/ferry-routes.md", ferry_draft)
    _write(target, "docs/route-ledger.md", ROUTE_LEDGER)
    _write(target, "design/roadmap.yaml", ROADMAP_BASE + ROADMAP_ITEM)
    _git(target, "add", "-A")
    _git(target, "commit", "-m",
         "The ferry-routes change: crossings, the routes page "
         "in draft, the old pier retired (issue #663)")
    return dict(SIZES)

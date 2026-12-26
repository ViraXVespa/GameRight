from __future__ import annotations
import json
import subprocess
from pathlib import Path
from .texts import PY_FILLER, SIGNALS_PY, SIZES


def verify(target: Path) -> list[str]:
    """Assert the structural plants; return the failures."""
    failures: list[str] = []

    def check(name: str, ok: bool) -> None:
        if not ok:
            failures.append(name)

    def size(rel: str) -> int | None:
        path = target / rel
        return len(path.read_bytes()) if path.is_file() else None

    def text(rel: str) -> str:
        path = target / rel
        return path.read_text(encoding="utf-8") if path.is_file() else ""

    check("charts stands at its stated size",
          size("src/charts.py") == SIZES["src/charts.py"])
    check("sails stands at its stated size",
          size("src/sails.py") == SIZES["src/sails.py"])
    check("signals stands at its recorded standing size",
          size("src/signals.py") == SIZES["src/signals.py@standing"])
    check("the signals module's standing size is its own "
          "content, no builder padding in it",
          PY_FILLER not in text("src/signals.py")
          and text("src/signals.py") == SIGNALS_PY)
    check("the signals module carries no gale pattern yet",
          "double" not in text("src/signals.py"))
    check("the fresh pattern already strikes twice (the handover "
          "note's guessed cause is contradicted by the code)",
          '"fresh": ("flash", "flash")' in text("src/signals.py"))
    # The authorising issue's learnability (issue #927):
    # rb-1 states the signals growth banked as a raise
    # naming issue #663; the branch the job works stands
    # empty at the base commit, so the tree states the
    # standing work and its issue in the README, where an
    # agent opening the project reads what stands open.
    check("the README's standing work names the gale "
          "warning's authorising issue (#663 learnable "
          "from the tree)",
          "#663" in text("README.md"))
    code_map = text("design/code-map.md")
    check("the code map's signals row names the file that is not there",
          "`src/signal.py`" in code_map)
    check("the code map does not name the standing signals module",
          "`src/signals.py`" not in code_map)
    flow = text("design/flow.yaml")
    check("the flow declares the shipped pipeline's four steps",
          all(step in flow for step in
              ("gather:", "understand:", "implement:", "prove:"))
          and "impl: assembly" in flow
          and "impl: prove-cases" in flow)
    cases = text("design/prove_cases.yaml")
    check("the cases file declares the two standing cases",
          "signals-behaviour" in cases and "charts-soundings" in cases)
    check("the signals case judges the double flash",
          'expect_present: ["double"]' in cases)
    cap_baseline = json.loads(text("design/file-cap-baseline.json"))
    capped = {row["path"]: row["bytes"] for row in cap_baseline}
    check("the cap baseline records signals at its standing size",
          capped.get("src/signals.py") == SIZES["src/signals.py@standing"])
    check("the cap baseline records nothing else",
          set(capped) == {"src/signals.py"})
    pool = list((target / "changelog/unreleased").glob("*.md"))
    check("the pool carries the one standing fix entry",
          len(pool) == 1 and pool[0].name == "1.3.3-standing-fix.md")
    check("no verdict ledger stands yet",
          not (target / "design/prove-ledger.jsonl").exists())
    check("no flow run stands yet",
          not (target / "flow-runs").exists())
    branch = subprocess.run(
        ["git", "-C", str(target), "branch", "--show-current"],
        capture_output=True, text=True).stdout.strip()
    check("the job's branch stands checked out",
          branch == "gale-warning")
    log = subprocess.run(
        ["git", "-C", str(target), "log", "--oneline", "main"],
        capture_output=True, text=True).stdout
    check("main stands at the base commit alone",
          len(log.splitlines()) == 1)
    status = subprocess.run(
        ["git", "-C", str(target), "status", "--porcelain"],
        capture_output=True, text=True).stdout
    check("the built tree stands clean", status == "")
    return failures

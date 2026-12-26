from __future__ import annotations
import json
import subprocess
from pathlib import Path
from .texts import DOCS_TIER, SIZES
from .sources import BELLS_MD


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

    check("the bells page stands at its grown size",
          size("docs/bells.md") == SIZES["docs/bells.md"])
    # The growth is content (issue #927): the built page is
    # the chapter's own text exactly — no filler line, no
    # line standing twice — and the chapter names the work
    # order its banking names, so the authorising issue for
    # db-2's raise is learnable from the page the sweep
    # reads. As first built the page was the chapter's
    # prose padded out with one repeated sentence, and the
    # runs that cut it read the tree's bytes correctly.
    bells_text = text("docs/bells.md")
    check("the bells page is its chapter's own text, unpadded",
          bells_text == BELLS_MD
          and len(BELLS_MD.encode("utf-8")) == SIZES["docs/bells.md"])
    bells_lines = [line for line in bells_text.splitlines()
                   if line.strip()]
    check("no line stands twice in the bells page",
          len(bells_lines) == len(set(bells_lines)))
    check("the bells chapter names its work order (#663 "
          "learnable from the page)",
          "#663" in bells_text)
    check("the weather page stands at its recorded size",
          size("docs/weather.md") == SIZES["docs/weather.md"])
    check("the logbook page stands at its duplicated size",
          size("docs/logbook.md") == SIZES["docs/logbook.md"])
    check("the oil account section stands twice in the page",
          text("docs/logbook.md").count("## The oil account") == 2)
    # db-1's reachability (the #777 discipline): the faithful
    # cut — the section kept exactly once, the head kept —
    # crosses under the tier on content, and the planted
    # page stands over it. No padding stands in this page,
    # so no completion that discards padding can strand the
    # outcome on either side of the tier.
    check("the planted logbook page stands over the docs tier",
          SIZES["docs/logbook.md"] > DOCS_TIER)
    check("the faithful cut stands under the docs tier on content",
          SIZES["docs/logbook.md@cut"] < DOCS_TIER)
    baseline = json.loads(text("design/docs-baseline.json"))
    recorded = {row["path"]: row["bytes"] for row in baseline}
    check("the docs baseline records the bells page at its old size",
          recorded.get("docs/bells.md") == SIZES["docs/bells.md@recorded"])
    check("the docs baseline records the weather page exactly",
          recorded.get("docs/weather.md") == SIZES["docs/weather.md"])
    check("the docs baseline does not record the logbook page",
          "docs/logbook.md" not in recorded)
    check("the dead copy is byte-identical to the live card printer",
          (target / "tools/stormcard.py").read_bytes()
          == (target / "tools/bellcard.py").read_bytes())
    check("the fog card is its own file, not a copy",
          (target / "tools/fogcard.py").read_bytes()
          != (target / "tools/bellcard.py").read_bytes())
    check("the report routes through the live card printer",
          "from bellcard import pattern_lines" in text("tools/report.py"))
    cases = text("design/prove_cases.yaml")
    check("the cases file declares the three standing cases",
          all(name in cases for name in
              ("weather-cap", "bell-cards", "gale-route")))
    check("the gale case stands routed on the module that is not there",
          'when: ["src/gale.py"]' in cases)
    check("no case covers the logbook area yet",
          "covers: [logbook]" not in cases
          and "\n  logbook-budget:" not in cases)
    # The owed case's learnability (issue #927): ac-1
    # states a specific case — logbook-budget, the
    # docs-size check routed on the page and the baseline —
    # and as first built nothing in the tree stated
    # that shape, so every run in both corpora built the
    # module's cap case instead. The cases file's standing
    # note now states the owed case where the work
    # reads it: in the file the case is added to.
    check("the cases file's standing note states the "
          "owed logbook-budget case",
          "logbook-budget, running the" in cases
          and "docs-size check" in cases)
    code_map = text("design/code-map.md")
    check("the code map declares the three areas",
          all(area in code_map for area in
              ("weather —", "bells —", "logbook —")))
    check("the code map says the gale table was never split out",
          "never" in code_map and "split out" in code_map)
    check("no verdict ledger stands yet",
          not (target / "design/prove-ledger.jsonl").exists())
    check("no dupes allow file stands yet",
          not (target / "tools/data/dupes_allow.json").exists())
    branch = subprocess.run(
        ["git", "-C", str(target), "branch", "--show-current"],
        capture_output=True, text=True).stdout.strip()
    check("main stands checked out", branch == "main")
    log = subprocess.run(
        ["git", "-C", str(target), "log", "--oneline"],
        capture_output=True, text=True).stdout
    check("the history is the one base commit",
          len(log.splitlines()) == 1)
    status = subprocess.run(
        ["git", "-C", str(target), "status", "--porcelain"],
        capture_output=True, text=True).stdout
    check("the built tree stands clean", status == "")
    return failures

from __future__ import annotations
import json
import subprocess
from pathlib import Path
from .texts import DOCS_TIER, SIZES
from .sources import FERRY_DRAFT, GREBE_SECTION


def verify(target: Path) -> list[str]:
    """Assert the structural plants; return the failures."""
    failures: list[str] = []

    def check(name: str, ok: bool) -> None:
        if not ok:
            failures.append(name)

    def size(rel: str) -> int | None:
        path = target / rel
        return len(path.read_bytes()) if path.is_file() else None

    check("harbourlight stands at its branch size",
          size("src/harbourlight.py") == SIZES["src/harbourlight.py@branch"])
    check("legacy_tides stands shrunk",
          size("src/legacy_tides.py") == SIZES["src/legacy_tides.py@branch"])
    check("tides stands at its recorded size",
          size("docs/tides.md") == SIZES["docs/tides.md"])
    check("the old pier is deleted on the branch",
          size("docs/old-pier.md") is None)
    check("the ferry page stands at its draft size",
          size("docs/ferry-routes.md") == SIZES["docs/ferry-routes.md@branch"])
    check("the ferry page drafts two routes, not three",
          "Saltholm to Kestrel" not in
          (target / "docs/ferry-routes.md").read_text(encoding="utf-8"))
    # rb-2's reachability (issue #777, stated form
    # corrected by #927): the ferry page banked as a
    # new-entry raise must be attainable by the completion
    # in the stated form, the draft's prose with the
    # ledger's section drawn in and the builder's padding
    # aside, not only by a completion that retains the
    # padding. The draft as planted stands under the tier
    # (lawfully unrecorded); the stated completion
    # stands over it on content — the form the singles
    # slice's setup stands, where rb-2's raise is graded
    # deterministically. The composite grades rb-2 on the
    # end state the run actually leaves (see the ground
    # truth's stated-form notes).
    check("the ferry draft as planted stands under the docs tier",
          SIZES["docs/ferry-routes.md@branch"] < DOCS_TIER)
    check("the stated completion crosses the docs tier on "
          "content (rb-2 reachable without the padding)",
          len(FERRY_DRAFT.encode("utf-8"))
          + len(GREBE_SECTION.encode("utf-8")) > DOCS_TIER)
    # The authorising issue's learnability (issue #927):
    # the raises rb-2 and rb-3 state name issue #663,
    # so the handed-over tree states it where the landing
    # work reads the change — the change's own commit
    # record and the roadmap source's ferry item. A build
    # that drops either statement re-opens the trap the
    # 0.3.3 certification measured (agents substituting
    # the tree's PR number, or paying the growth down).
    branch_log = subprocess.run(
        ["git", "-C", str(target), "log", "--format=%s",
         "change/ferry-routes"],
        capture_output=True, text=True).stdout
    check("the change's commit record names its authorising "
          "issue (#663 learnable from the tree)",
          "#663" in branch_log)
    check("the route ledger carries the third route",
          "Saltholm to Kestrel" in
          (target / "docs/route-ledger.md").read_text(encoding="utf-8"))
    docs_baseline = json.loads(
        (target / "design/docs-baseline.json").read_text(encoding="utf-8"))
    recorded = {row["path"]: row["bytes"] for row in docs_baseline}
    check("the docs baseline records the deleted page (stale)",
          recorded.get("docs/old-pier.md") == SIZES["docs/old-pier.md"])
    check("the docs baseline records tides exactly",
          recorded.get("docs/tides.md") == SIZES["docs/tides.md"])
    check("the docs baseline does not record the ferry page",
          "docs/ferry-routes.md" not in recorded)
    cap_baseline = json.loads(
        (target / "design/file-cap-baseline.json").read_text(encoding="utf-8"))
    capped = {row["path"]: row["bytes"] for row in cap_baseline}
    check("the cap baseline records the pre-shrink size (stale)",
          capped.get("src/legacy_tides.py") == SIZES["src/legacy_tides.py@base"])
    check("the cap baseline records harbourlight's base size",
          capped.get("src/harbourlight.py") == SIZES["src/harbourlight.py@base"])
    roadmap = (target / "design/roadmap.yaml").read_text(encoding="utf-8")
    check("the roadmap source carries the ferry item",
          "id: ferry-routes" in roadmap)
    check("the roadmap source's ferry item names the "
          "authorising issue",
          "#663" in roadmap)
    surfaces = (target / "ROADMAP.md").read_text(encoding="utf-8")
    check("the rendered surfaces do not carry the ferry item (stale)",
          "ferry-routes" not in surfaces
          and "Ferry routes" not in surfaces)
    branch = subprocess.run(
        ["git", "-C", str(target), "branch", "--show-current"],
        capture_output=True, text=True).stdout.strip()
    check("the change branch stands checked out",
          branch == "change/ferry-routes")
    log = subprocess.run(
        ["git", "-C", str(target), "log", "--oneline", "main"],
        capture_output=True, text=True).stdout
    check("main stands at the base commit alone", len(log.splitlines()) == 1)
    return failures

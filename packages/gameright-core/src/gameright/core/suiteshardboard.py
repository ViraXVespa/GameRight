"""suiteshardboard — the shard-weights re-earn at the board point.

The weights tables are derived data in authored clothing
(GR #2207's rendezvous census, ledger entry 20): a suite's
per-module weights price its deal, and their inputs are
post-merge board timings — the per-shard lines of runs whose
trees have landed. Re-earning them in a branch, by hand,
against a base that is about to move pays the census's tax
in its exact form: two landings in one suite in the same
hours re-earn the same JSON, and a re-earn priced from fed
runs at named heads misprices when the base moves under it
(GR #2404's first pricing reproduced a deal the fed heads'
tree no longer dealt).

The form the census states: the re-earn runs at the
merge/board point, from the landed tree's timings. This act
is that point, standing at the deal's read point — the CI
tests job runs it over the workspace before the aggregated
step deals, fed with the newest completed push / dispatch
runs' tests-job logs (landed trees only: a pull request's
tree has not landed, and its log never feeds). For each
sharded suite the act collects the fed logs that carry the
suite's deal — the emit's own refusal rules are the judge,
tried against a scratch table so a refused set never moves
the standing one — up to the newest three that agree, and
re-earns the suite's table in place through
``suiteshardemit.emit_weights_from_board``, untouched.

The committed tables stand as the seed and the fallback:
a suite no fed log serves (a suite whose shape moved since
the landed runs, a board record that does not stand) keeps
its standing table and is named in the act's report, and
local runs deal from the committed tables exactly as they
always have. The act's failure form is the standing table,
never a raised error over a log's refusal — the board
point's re-earn is machinery, and a board record that does
not stand is a stated absence, not a failure.

One composition rule the act owns: the emit prices the
modules its deal deals, and a standing table carries more
than those — entries for modules that stand in the suite
but the deal does not price (a platform-held module, whose
price is the platform sweep's deal's data) and entries for
modules that no longer stand at all. The act keeps the
first kind at its standing price and drops the second;
tonight's seats kept both by hand around their re-earns
(GR #2404's table keeps its held modules' fed-deal prices
for the sweep's deal), and a board act that silently
dropped them would destroy data it was never priced to
judge.
"""
from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path

from .suiteshard import declared_shards, load_weights, suite_label
from .suiteshardemit import emit_weights_from_board

MAX_FEED_LOGS = 3


def sharded_suites(root: Path) -> list[tuple[str, Path, Path]]:
    """(label, suite dir, weights path) for every suite the
    tree declares sharded — the root suite first, then the
    packages by name, the aggregated step's own order. The
    declaration read is suiteshard's (``suite_shards`` in
    the pyproject beside the suite's tests); a declared
    suite whose weights table does not stand is skipped —
    the step's derivation refuses it in its own voice, and
    inventing its table is not this act's."""
    candidates: list[Path] = []
    if (root / "tests").is_dir():
        candidates.append(root / "tests")
    packages = root / "packages"
    if packages.is_dir():
        for pkg in sorted(packages.iterdir()):
            if (pkg / "tests").is_dir():
                candidates.append(pkg / "tests")
    found: list[tuple[str, Path, Path]] = []
    for suite_dir in candidates:
        declared = declared_shards(str(suite_dir))
        if declared is None:
            continue
        _, weights_path = declared
        if weights_path.is_file():
            found.append(
                (suite_label(str(suite_dir)), suite_dir, weights_path))
    return found


def agreeing_logs(
    suite_dir: Path,
    logs: list[tuple[str, str]],
    limit: int = MAX_FEED_LOGS,
) -> list[tuple[str, str]]:
    """The newest fed logs that carry the suite's deal, up
    to ``limit``: walked newest-first, a candidate joins the
    set only when the emit accepts the set with it — a log
    off the deal, or a set off one deal, is refused by the
    emit's own rules, tried against a scratch table so the
    standing table never moves on a refused trial."""
    chosen: list[tuple[str, str]] = []
    with tempfile.TemporaryDirectory(
            prefix="suiteshardboard-") as tmp:
        scratch = Path(tmp) / "shard-weights.json"
        for name, text in logs:
            if len(chosen) >= limit:
                break
            trial = chosen + [(name, text)]
            try:
                emit_weights_from_board(str(suite_dir), scratch, trial)
            except ValueError:
                continue
            chosen = trial
    return chosen


def compose_table(
    standing: dict[str, float],
    emitted: dict[str, float],
    suite_dir: Path,
) -> tuple[dict[str, float], int, int]:
    """(merged weights, kept, dropped): the emit's prices
    for the modules its deal prices; the standing price
    kept for a module whose file stands in the suite but
    the deal does not price; an entry for a module that no
    longer stands dropped."""
    standing_files = {
        p.name[:-3] for p in suite_dir.glob("test*.py")}
    merged = dict(emitted)
    kept = dropped = 0
    for name, price in standing.items():
        if name in merged:
            continue
        if name in standing_files:
            merged[name] = price
            kept += 1
        else:
            dropped += 1
    return merged, kept, dropped


def reearn_tree(
    root: Path,
    logs: list[tuple[str, str]],
) -> list[str]:
    """Re-earn every sharded suite's table in ``root`` from
    ``logs`` ((name, text) pairs, newest first); returns the
    report lines, one per suite. A suite no fed log serves
    keeps its standing table, named in its line."""
    lines: list[str] = []
    for label, suite_dir, weights_path in sharded_suites(root):
        chosen = agreeing_logs(suite_dir, logs)
        if not chosen:
            lines.append(
                f"{label}: no fed log carries its deal — "
                "the standing table deals")
            continue
        standing = load_weights(weights_path)
        with tempfile.TemporaryDirectory(
                prefix="suiteshardboard-") as tmp:
            scratch = Path(tmp) / "shard-weights.json"
            emitted = emit_weights_from_board(
                str(suite_dir), scratch, chosen)
            table = json.loads(
                scratch.read_text(encoding="utf-8"))
        merged, kept, dropped = compose_table(
            standing, emitted, suite_dir)
        if kept or dropped:
            table["weights"] = merged
            table["board_suite_seconds"] = round(
                sum(merged.values()), 1)
            table["source"] += (
                " Entries for modules the deal does not price "
                "stand composed by the board act (issue "
                "#2414): a standing module's price kept, an "
                "entry for a module no longer standing "
                "dropped.")
        weights_path.write_text(
            json.dumps(table, indent=1) + "\n",
            encoding="utf-8")
        names = ", ".join(name for name, _ in chosen)
        line = (
            f"{label}: re-earned from {names} — "
            f"{len(emitted)} modules priced by the board record")
        if kept:
            line += (
                f", {kept} standing entries kept for modules "
                "the deal does not price")
        if dropped:
            line += (
                f", {dropped} entries for modules no longer "
                "standing dropped")
        lines.append(line)
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="gameright.core.suiteshardboard",
        description="Re-earn the tree's shard-weights tables "
                    "from board logs, at the board point "
                    "(issue #2414).",
    )
    parser.add_argument("root", help="the tree to re-earn")
    parser.add_argument(
        "logs", nargs="*", metavar="LOG",
        help="board logs (tests-job logs of landed runs), "
             "newest first")
    args = parser.parse_args(argv)
    logs = [
        (path.name, path.read_text(encoding="utf-8", errors="replace"))
        for path in (Path(p) for p in args.logs)
    ]
    for line in reearn_tree(Path(args.root), logs):
        print(f"Shard weights: {line}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

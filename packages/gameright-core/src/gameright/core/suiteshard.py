"""suiteshard — deal a suite into weighted shards, run them at once.

A suite whose mass is breadth — hundreds of files, no one of them
the story (gameright-core: 3,243 cases in 332 files, 623.1s of the
board's 912.2s corpus, GR #2090) — is paid whole by every change
that keys to it, serially, because the runners run suites whole.
This module is the partition both runners share: the suite's test
files dealt into k shards by committed per-file weights (greedy
longest-first, deterministic, union-exact — every file in exactly
one shard), the shards run concurrently as suiterun modules-form
children, their outputs and failure summaries replayed in shard
order, so a sharded suite reports as a whole one does, at a
shard's wall instead of the suite's. The table is re-earned
locally by ``--emit-weights`` (a timing run's shares) and from
the board by ``--emit-weights-from-board`` (the per-shard
lines of board logs, issue #2130).

The weights live beside the suite's pyproject, in its
``shard-weights.json`` (at the tree root for the tree's own
suite, issue #2202): per-module seconds, measured, provenance
stated in the file — DepthDriver's shard-table discipline carried
here (its matrix-job form does not: this tree's tests verdict is
one job, one context, the install chain paid once). A suite
declares its shard count where its duration already lives,
``[tool.gameright] suite_shards`` in its pyproject; a file with
no recorded weight takes the table's median. Consumers:
ci.yml's aggregated step (this CLI) and prove's affected-tests
--run (the same functions, in-process).
"""
from __future__ import annotations

import argparse
import json
import os
import statistics
import subprocess
import sys
import tempfile
import time
import tomllib
from pathlib import Path

WEIGHTS_NAME = "shard-weights.json"


def package_root(suite_dir: str) -> Path:
    return Path(suite_dir).parent


def suite_label(suite_dir: str) -> str:
    """The suite's name where suites are named — the CI
    derivation's form: a package suite takes its package's
    name; the tree's own suite, whose root is the tree
    itself (it carries ``packages/``), is named "root".
    The weights tables carry this label, and the board
    re-earn matches a suite's group in the board log by
    it — by package_root's name the root suite's group
    would never be found, the checkout's directory being
    named for the tree, not the suite (issue #2202)."""
    root = package_root(suite_dir)
    if (root / "packages").is_dir():
        return "root"
    return root.name


def _gameright_table(suite_dir: str) -> dict:
    pyproject = package_root(suite_dir) / "pyproject.toml"
    try:
        data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    table = data.get("tool", {}).get("gameright", {})
    return table if isinstance(table, dict) else {}


def load_weights(path: Path) -> dict[str, float]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    weights = data.get("weights")
    if not isinstance(weights, dict):
        return {}
    return {str(k): float(v) for k, v in weights.items()
            if isinstance(v, (int, float))}


def declared_shards(suite_dir: str) -> tuple[int, Path] | None:
    """(shard count, weights path) when the suite's package
    declares suite_shards > 1, else None."""
    count = _gameright_table(suite_dir).get("suite_shards")
    if isinstance(count, int) and count > 1:
        return count, package_root(suite_dir) / WEIGHTS_NAME
    return None


def declared_seconds(suite_dir: str) -> float | None:
    seconds = _gameright_table(suite_dir).get("suite_seconds")
    return float(seconds) if isinstance(seconds, (int, float)) else None


def suite_modules(suite_dir: str) -> list[str]:
    from .platformtests import held_in_suite

    held = held_in_suite(suite_dir)
    return sorted(p.name[:-3] for p in Path(suite_dir).glob("test*.py")
                  if p.name[:-3] not in held)


def deal(modules: list[str], weights: dict[str, float],
         count: int) -> list[list[str]]:
    """Deal modules into at most ``count`` shards, heaviest
    first onto the lightest shard; deterministic (weight, then
    name) and union-exact — every module in exactly one shard."""
    if count <= 1 or len(modules) <= 1:
        return [sorted(modules)] if modules else []
    median = statistics.median(weights.values()) if weights else 1.0
    order = sorted(modules, key=lambda m: (-weights.get(m, median), m))
    shards: list[list[str]] = [[] for _ in range(count)]
    loads = [0.0] * count
    for name in order:
        idx = min(range(count), key=lambda j: (loads[j], j))
        shards[idx].append(name)
        loads[idx] += weights.get(name, median)
    return [sorted(s) for s in shards if s]


def _append_file(source: Path, target: str | None) -> None:
    if target and source.is_file():
        text = source.read_text(encoding="utf-8", errors="replace")
        if text:
            with open(target, "a", encoding="utf-8") as fh:
                fh.write(text)


def run_shards(
    start_dir: str,
    modules: list[str],
    count: int,
    weights: dict[str, float],
    *,
    label: str = "suite",
    environ: dict[str, str] | None = None,
    timeout: int | None = None,
    cwd: str | None = None,
) -> tuple[int, list[str]]:
    """Run ``modules`` of one suite in concurrent shards;
    returns (exit, per-shard output texts in shard order), the
    exit 0 only when every shard passed. Each shard's text
    is headed by a membership line naming the modules that
    shard ran (issue #2520), so a log carrying the texts
    records which modules stood in which shard — the board
    re-earn prices a module by the shard it sat in, and a
    record that names only per-shard totals cannot say.
    Each shard child is the timing form (issue #2539), so
    its text also carries one seconds line per module the
    run attributed time to — the re-earn's seconds form
    prices a module by its own seconds, and a pile's total
    cannot price its members.
    Each shard is a
    suiterun modules-form child with its own summary files;
    the summaries append, in shard order, to the caller's
    GAMERIGHT_FAILURE_SUMMARY / GITHUB_STEP_SUMMARY targets
    when named. The caller's GAMERIGHT_FAILURE_DETAILS, when
    named, passes through untouched (issue #2107): each shard
    child writes its own label-keyed detail file into that
    directory — the shard suffix in its label keeps every
    writer's file its own — and holds its blocks back from
    the output texts this function returns. A deal exceeding ``timeout`` (seconds, whole)
    stops its remaining children, named in their own texts."""
    if environ is None:
        environ = dict(os.environ)
    parts = deal(modules, weights, count)
    tmp = Path(tempfile.mkdtemp(prefix="suiteshard-"))
    procs: list[subprocess.Popen] = []
    handles = []
    for idx, part in enumerate(parts):
        modfile = tmp / f"modules-{idx}.txt"
        modfile.write_text("\n".join(part) + "\n", encoding="utf-8")
        out = open(tmp / f"out-{idx}.txt", "wb")
        handles.append(out)
        env = dict(environ)
        env["GAMERIGHT_FAILURE_SUMMARY"] = str(tmp / f"sum-{idx}.txt")
        env["GITHUB_STEP_SUMMARY"] = str(tmp / f"md-{idx}.md")
        procs.append(subprocess.Popen(
            [sys.executable, "-m", "gameright.core.suiterun",
             "-s", start_dir, "--label",
             f"{label} [shard {idx + 1}/{len(parts)}]",
             "--modules-from", str(modfile), "--module-times"],
            stdout=out, stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL, env=env, cwd=cwd,
        ))
    deadline = None if timeout is None else time.monotonic() + timeout
    exit_code = 0
    stopped: set[int] = set()
    for idx, proc in enumerate(procs):
        wait = None if deadline is None else max(
            0.0, deadline - time.monotonic())
        try:
            rc = proc.wait(timeout=wait)
        except subprocess.TimeoutExpired:
            proc.terminate()
            rc = proc.wait()
            stopped.add(idx)
            exit_code = 1
        if rc != 0:
            exit_code = 1
    for handle in handles:
        handle.close()
    texts: list[str] = []
    for idx in range(len(parts)):
        text = (tmp / f"out-{idx}.txt").read_text(
            encoding="utf-8", errors="replace")
        text = (f"Shard modules {idx + 1}/{len(parts)}: "
                f"{' '.join(parts[idx])}\n" + text)
        if idx in stopped:
            text += (f"\nthe shard's run exceeded {timeout}s and "
                     "was stopped.\n")
        # The replay this function promises (a sharded suite
        # reports as a whole one does): under the details form
        # (issue #2107) a child holds its failure summary back
        # from its own stream when a summary target is named —
        # and this function's per-shard staging file is always
        # named — so the staged summary is replayed into the
        # shard's text here, once, when the stream lacks it.
        staged = tmp / f"sum-{idx}.txt"
        if staged.is_file():
            summary = staged.read_text(
                encoding="utf-8", errors="replace")
            if summary.strip() and summary.strip() not in text:
                text += summary
        texts.append(text)
        _append_file(tmp / f"sum-{idx}.txt",
                     environ.get("GAMERIGHT_FAILURE_SUMMARY"))
        _append_file(tmp / f"md-{idx}.md",
                     environ.get("GITHUB_STEP_SUMMARY"))
    return exit_code, texts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="gameright.core.suiteshard",
        description="Run one suite as concurrent weighted "
                    "shards (issue #2090).",
    )
    parser.add_argument("-s", "--start-dir", required=True)
    parser.add_argument("--label", default=None)
    parser.add_argument("--shards", type=int, default=None,
                        help="shard count (default: the declared "
                             "suite_shards, else 1)")
    parser.add_argument("--weights", default=None,
                        help="weights table (default: the "
                             "package's shard-weights.json)")
    parser.add_argument("--modules-from", default=None,
                        help="deal only the modules this file names")
    parser.add_argument("--emit-weights", action="store_true",
                        help="re-earn the weights table from a "
                             "timing run, then exit")
    parser.add_argument("--emit-weights-from-board", nargs="+",
                        metavar="LOG", default=None,
                        help="re-earn the weights table from "
                             "board logs' per-shard lines, "
                             "then exit")
    args = parser.parse_args(argv)
    declared = declared_shards(args.start_dir)
    weights_path = Path(args.weights) if args.weights else (
        declared[1] if declared else
        package_root(args.start_dir) / WEIGHTS_NAME)
    if args.emit_weights:
        from .suiteshardemit import emit_weights
        emit_weights(args.start_dir, weights_path)
        return 0
    if args.emit_weights_from_board:
        from .suiteshardemit import emit_weights_from_board
        logs = [
            (str(Path(path)),
             Path(path).read_text(encoding="utf-8",
                                  errors="replace"))
            for path in args.emit_weights_from_board
        ]
        emit_weights_from_board(args.start_dir, weights_path, logs)
        return 0
    count = args.shards or (declared[0] if declared else 1)
    modules = suite_modules(args.start_dir)
    if args.modules_from is not None:
        named = Path(args.modules_from).read_text().split()
        keep = set(modules)
        modules = [m for m in named if m in keep]
    label = args.label if args.label is not None else args.start_dir
    exit_code, texts = run_shards(
        args.start_dir, modules, count, load_weights(weights_path),
        label=label)
    for text in texts:
        sys.stderr.write(text)
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())

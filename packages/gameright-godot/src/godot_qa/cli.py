"""The godot-qa command line: `godot-qa <checker> [--root DIR] [options]`
or `python -m godot_qa ...`. Also `godot-qa all` to run every checker.

Output is summary-first (counts, then the top rows) and ends with one
RESULT line per checker run. Exit status is 1 when any run FAILs, else
0. Nothing is written into the target tree.
"""
from __future__ import annotations

import argparse
import importlib
import inspect
import sys
from pathlib import Path

from . import checkers


def _add_dupes(ap: argparse.ArgumentParser) -> None:
    ap.add_argument("--lang", choices=("gd", "py", "all"), default="all", help="Which sources to scan (default all).")
    ap.add_argument("--min-lines", type=int, default=4, help="Min function body lines for exact/shape/near groups.")
    ap.add_argument("--min-block", type=int, default=8, help="Min consecutive repeated code lines for block clones.")
    ap.add_argument("--min-run", type=int, default=4, help="Min adjacent literal-only call repeats for a run.")
    ap.add_argument("--min-clone", type=int, default=6, help="Min consecutive loose lines for a clone.")
    ap.add_argument("--gate", action="store_true", help="FAIL on a gated row not in the allow file (or a stale entry).")
    ap.add_argument("--gate-score", type=int, default=12, help="Non-run rows at or above this score are gated.")
    ap.add_argument("--top", type=int, default=40, help="Ranked rows printed after the summary.")


def _add_unused(ap: argparse.ArgumentParser) -> None:
    ap.add_argument("--limit", type=int, default=24, help="Max finding rows printed (the counts always cover all).")


def _add_depgraph(ap: argparse.ArgumentParser) -> None:
    ap.add_argument("--limit", type=int, default=24, help="Max finding rows printed (the counts always cover all).")


_BUILDERS = {"dupes": _add_dupes, "unused": _add_unused, "depgraph": _add_depgraph}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="godot-qa", description="Standalone GDScript hygiene checkers (dupes, unused, depgraph).")
    sub = ap.add_subparsers(dest="checker", required=True)
    for name in checkers.names() + ["all"]:
        sp = sub.add_parser(name, help=checkers.CHECKERS[name].purpose if name != "all" else "Run every checker.")
        sp.add_argument("--root", default=".", help="Project tree to check (default: current directory).")
        if name in _BUILDERS:
            _BUILDERS[name](sp)
        elif name == "all":
            _add_dupes(sp)
            _add_unused(sp)
            # depgraph's only option is the --limit _add_unused
            # already put on this parser (argparse refuses the
            # same option twice); the shared value reaches both
            # checkers through the signature filter below.
    args = ap.parse_args(argv)
    root = Path(args.root)
    if not root.is_dir():
        print("godot-qa: %s is not a directory" % root, file=sys.stderr)
        return 2
    wanted = checkers.names() if args.checker == "all" else [args.checker]
    opts = {k: v for k, v in vars(args).items() if k not in ("checker", "root")}
    failed = False
    for name in wanted:
        checker = checkers.get(name)
        mod = importlib.import_module(checker.module)
        params = inspect.signature(mod.run).parameters
        mine = {k: v for k, v in opts.items() if k in params}
        report = mod.run(root, **mine)
        print("\n".join(report.lines))
        print(report.result_line())
        failed = failed or report.status == "FAIL"
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())

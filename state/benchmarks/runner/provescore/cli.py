from __future__ import annotations
import argparse
from .prep import cmd_prep
from .score import cmd_score


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="provescore",
                                     description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    prep = sub.add_parser("prep", help="Prepare one run tree.")
    prep.add_argument("--subject-dir", required=True)
    prep.add_argument("--scenario", required=True,
                      choices=("shared", "solo"))
    prep.add_argument("--dest", required=True)
    prep.set_defaults(fn=cmd_prep)

    score = sub.add_parser("score", help="Score a finished run.")
    score.add_argument("--tree", required=True)
    score.add_argument("--custody", required=True)
    score.add_argument("--gameright", default="gameright")
    score.add_argument("--json-out")
    score.set_defaults(fn=cmd_score)

    args = parser.parse_args(argv)
    return args.fn(args)

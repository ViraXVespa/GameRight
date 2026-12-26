from __future__ import annotations
import argparse
from . import rows as _pkg  # noqa: E402
from .rows import ARMS, COMPLETIONS, RESULTS, ROUTES, STATES, cmd_add, cmd_coverage
from .render import cmd_render


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="skillrecord", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    add = sub.add_parser("add", help="Append one skill-run row.")
    add.add_argument("--operation", required=True)
    add.add_argument("--arm", required=True, choices=ARMS)
    add.add_argument("--completion", required=True, choices=COMPLETIONS)
    add.add_argument("--gameright-version", required=True)
    add.add_argument("--provenance", required=True)
    add.add_argument("--skill")
    add.add_argument("--skill-version", type=int)
    add.add_argument("--agent-id")
    add.add_argument("--model")
    add.add_argument("--input-tokens", type=int)
    add.add_argument("--output-tokens", type=int)
    add.add_argument("--total-tokens", type=int)
    add.add_argument("--skill-tokens", type=int)
    add.add_argument("--tool-calls", type=int)
    add.add_argument("--reads", type=int)
    add.add_argument("--steps", type=int)
    add.add_argument("--instrument")
    add.add_argument("--route", choices=ROUTES)
    add.add_argument("--date")
    add.add_argument("--notes")
    add.set_defaults(fn=cmd_add)

    coverage = sub.add_parser("coverage", help="Append one coverage row.")
    coverage.add_argument("--operation", required=True)
    coverage.add_argument("--state", required=True, choices=STATES)
    coverage.add_argument("--skill")
    coverage.add_argument("--provenance", required=True)
    coverage.add_argument("--date")
    coverage.set_defaults(fn=cmd_coverage)

    render = sub.add_parser("render", help="Regenerate SKILLS-SUMMARY.md.")
    render.set_defaults(fn=cmd_render)

    args = parser.parse_args(argv)
    return args.fn(args, _pkg.RESULTS)

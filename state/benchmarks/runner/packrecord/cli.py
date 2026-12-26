from __future__ import annotations
import argparse
from . import rows as _pkg  # noqa: E402
from .rows import ARMS, COMPLETIONS, DRAIN_ARMS, RESULTS, ROUTES, cmd_add
from .compare import cmd_compare
from .drain import cmd_drain, cmd_probe
from .render import cmd_render


def _token_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--agent-id")
    parser.add_argument("--model")
    parser.add_argument("--input-tokens", type=int)
    parser.add_argument("--output-tokens", type=int)
    parser.add_argument("--total-tokens", type=int)
    parser.add_argument("--steps", type=int)
    parser.add_argument("--graded-scored", type=int)
    parser.add_argument("--graded-of", type=int)
    parser.add_argument("--instrument")
    parser.add_argument("--route", choices=ROUTES)
    parser.add_argument("--date")
    parser.add_argument("--notes")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="packrecord", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    add = sub.add_parser("add", help="Append one pack-run row.")
    add.add_argument("--pack", required=True)
    add.add_argument("--pack-version", type=int, required=True)
    add.add_argument("--fixture", required=True)
    add.add_argument("--arm", required=True, choices=ARMS)
    add.add_argument("--member")
    add.add_argument("--configuration", required=True)
    add.add_argument("--modifications")
    add.add_argument("--completion", required=True, choices=COMPLETIONS)
    add.add_argument("--gameright-version", required=True)
    add.add_argument("--provenance", required=True)
    add.add_argument("--tool-calls", type=int)
    add.add_argument("--reads", type=int)
    add.add_argument("--steering", type=int)
    add.add_argument("--stops", type=int)
    add.add_argument("--downstream")
    add.add_argument("--interactions")
    _token_args(add)
    add.set_defaults(fn=cmd_add)

    drain = sub.add_parser("drain", help="Append one pack-drain row.")
    drain.add_argument("--subject", required=True)
    drain.add_argument("--subject-kind", required=True,
                       choices=("pack", "skill"))
    drain.add_argument("--pack-version", type=int)
    drain.add_argument("--configuration", required=True)
    drain.add_argument("--modifications")
    drain.add_argument("--arm", required=True, choices=DRAIN_ARMS)
    drain.add_argument("--gameright-version", required=True)
    drain.add_argument("--provenance", required=True)
    drain.add_argument("--bleed")
    _token_args(drain)
    drain.set_defaults(fn=cmd_drain)

    compare = sub.add_parser(
        "compare", help="Print one pack cell's conjunction read.")
    compare.add_argument("--pack", required=True)
    compare.add_argument("--fixture", required=True)
    compare.add_argument("--configuration", required=True)
    compare.add_argument("--members", required=True)
    compare.set_defaults(fn=cmd_compare)

    probe = sub.add_parser(
        "probe", help="Write the fixed probe set v1 for a batch.")
    probe.add_argument("--out", required=True)
    probe.set_defaults(fn=cmd_probe)

    render = sub.add_parser("render", help="Regenerate PACKS-SUMMARY.md.")
    render.set_defaults(fn=cmd_render)

    args = parser.parse_args(argv)
    return args.fn(args, _pkg.RESULTS)

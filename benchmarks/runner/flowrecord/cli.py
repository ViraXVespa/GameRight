from __future__ import annotations
import argparse
from . import rows as _pkg  # noqa: E402
from .rows import COMPLETIONS, G_SCENARIOS, QUALITY_VERDICTS, RESULTS, USABILITIES, cmd_add, cmd_validate
from .render import cmd_render


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="flowrecord", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    add = sub.add_parser("add", help="Append one flow-run row.")
    add.add_argument("--subject", required=True)
    add.add_argument("--task", required=True)
    add.add_argument("--arm", required=True)
    add.add_argument("--pipeline", required=True,
                     help="JSON descriptor: per-step enabled/impl/"
                          "language/version")
    add.add_argument("--g-scenario", choices=G_SCENARIOS)
    add.add_argument("--completion", required=True, choices=COMPLETIONS)
    add.add_argument("--quality-verdict", required=True,
                     choices=QUALITY_VERDICTS)
    add.add_argument("--quality-checks", required=True)
    add.add_argument("--usability", required=True, choices=USABILITIES)
    add.add_argument("--unusable-reason")
    add.add_argument("--gameright-version", required=True)
    add.add_argument("--provenance", required=True)
    add.add_argument("--agent-id")
    add.add_argument("--model")
    add.add_argument("--input-tokens", type=int)
    add.add_argument("--output-tokens", type=int)
    add.add_argument("--total-tokens", type=int)
    add.add_argument("--tool-calls", type=int)
    add.add_argument("--reads-beyond-packet", type=int)
    add.add_argument("--steps", type=int)
    add.add_argument("--duration-seconds", type=float)
    add.add_argument("--instrument")
    add.add_argument("--date")
    add.add_argument("--notes")
    add.set_defaults(fn=cmd_add)

    validate = sub.add_parser("validate", help="Re-validate every row.")
    validate.set_defaults(fn=cmd_validate)

    render = sub.add_parser("render", help="Regenerate FLOW-SUMMARY.md.")
    render.set_defaults(fn=cmd_render)

    args = parser.parse_args(argv)
    return args.fn(args, _pkg.RESULTS)

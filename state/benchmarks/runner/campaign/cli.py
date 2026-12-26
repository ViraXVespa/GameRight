from __future__ import annotations
import argparse
from .derivecmd import cmd_derive
from .preflight import cmd_preflight


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("derive")
    p.add_argument("--staged-root", required=True,
                   help="the campaign's staged root (holds runs/)")
    p.add_argument("--campaign", required=True,
                   help="the campaign declaration JSON (subject, "
                        "gameright_version, cells matrix)")
    p.add_argument("--note", action="append",
                   help="<arm>/<prompt>/run-<N>=<text> — the "
                        "runner's per-cell note, carried beside "
                        "the derived state (repeatable)")
    p.add_argument("--notes", default=None,
                   help="a JSON file mapping cell -> note text")
    p.add_argument("--verdict", action="append",
                   help="<arm>/<prompt>/run-<N>=yes|no — the "
                        "scorer's verdict for a cell (repeatable); "
                        "a row appends only for a verdicted cell")
    p.add_argument("--record", action="store_true",
                   help="append the derived rows through recordadd "
                        "to the campaign rows file")
    p.add_argument("--rows", default=None,
                   help="the campaign rows file (default: "
                        "<staged-root>/campaign-rows.jsonl)")
    p.add_argument("--work-root", default=None,
                   help="the runner's work root, holding the "
                        "subject's goldens the contamination "
                        "verdict checks against (default: the "
                        "runner's own work root)")
    p.add_argument("--out", default=None,
                   help="write the campaign-state record here "
                        "instead of stdout")
    p.set_defaults(fn=cmd_derive)
    p = sub.add_parser("preflight")
    p.add_argument("--staged-root", required=True,
                   help="the campaign's staged root (holds runs/)")
    p.add_argument("--campaign", required=True,
                   help="the campaign declaration JSON (subject, "
                        "gameright_version, cells matrix)")
    p.add_argument("--work-root", default=None,
                   help="the runner's work root, holding the "
                        "subject's goldens (default: the "
                        "runner's own work root)")
    p.add_argument("--probe-command", default=None,
                   help="the campaign's named mediation, as one "
                        "string: the forbidden reads are "
                        "exercised through it (the target path "
                        "is appended; its stdout is the read "
                        "content). Default: bare — the "
                        "preflight's own process reads")
    p.add_argument("--out", default=None,
                   help="write the preflight record here "
                        "(default: <staged-root>/preflight.json)")
    p.set_defaults(fn=cmd_preflight)
    args = parser.parse_args(argv)
    return args.fn(args)

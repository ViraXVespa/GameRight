from __future__ import annotations
import argparse
from pathlib import Path
from .subjects import ARMS, CLONE_SUBJECTS, SUBJECTS, TIERS, default_work_root
from .checkenv import cmd_check_env
from .clone import cmd_clone, cmd_prepare, cmd_snapshot_setup, cmd_verify


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work-root", type=Path, default=default_work_root())
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("clone")
    p.add_argument("--subject", required=True, choices=sorted(CLONE_SUBJECTS))
    p.add_argument("--dest", required=True)
    p.set_defaults(fn=cmd_clone)

    p = sub.add_parser("prepare")
    p.add_argument("--subject", required=True, choices=sorted(SUBJECTS))
    p.add_argument("--arm", required=True, choices=ARMS)
    p.add_argument("--dest", default=None,
                   help="default: <work-root>/<subject>/run-tree — the "
                        "fixed path the job prompt names; wiped and "
                        "re-prepared each run")
    p.set_defaults(fn=cmd_prepare)

    p = sub.add_parser("snapshot-setup")
    p.add_argument("--subject", required=True, choices=sorted(SUBJECTS))
    p.add_argument("--tier", required=True, choices=TIERS)
    p.add_argument("--from", dest="from_dir", required=True)
    p.add_argument("--arena-path", default=None,
                   help="arena path if this tier relocated it")
    p.set_defaults(fn=cmd_snapshot_setup)

    p = sub.add_parser("verify")
    p.add_argument("--subject", required=True, choices=sorted(SUBJECTS))
    p.add_argument("--tier", choices=TIERS, default=None)
    p.set_defaults(fn=cmd_verify)

    p = sub.add_parser("check-env")
    # with-boot uses the same CLI-present rule as the other with-arms.
    # The with arms also verify the topology (issue #568): --subject
    # names the run, so check-env can find the run environment under
    # the work root and the version the subject's record pins. The
    # MCP half is the probe's evidence (mcpprobe.py), produced
    # against the configured server — by default the CLI on PATH
    # serving `doc mcp`; --mcp-server names another configured
    # server command when the run environment configures one.
    p.add_argument("--subject", default=None,
                   choices=sorted(CLONE_SUBJECTS),
                   help="the run's subject — required for the with "
                        "arms (their topology is per-run); for the "
                        "without arm it names the run environment the "
                        "CLI must not resolve into")
    p.add_argument("--arm", required=True, choices=ARMS + ("with-boot",))
    p.add_argument("--expected-version", default=None,
                   help="the version the run declares, overriding the "
                        "subject record's pin (a run that re-pins "
                        "declares its version this way)")
    p.add_argument("--mcp-server", default=None,
                   help="the configured MCP server command, as one "
                        "string (default: \"<gameright on PATH> doc "
                        "mcp\")")
    p.set_defaults(fn=cmd_check_env)

    args = parser.parse_args()
    return args.fn(args)

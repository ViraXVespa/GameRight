from __future__ import annotations
import argparse
from .remote import Remote, Signal
from .update import update


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="signal-update",
        description="Update the signal endpoint on the gpu-host as "
                    "one act: verify, stop, pull, reinstall, restart, "
                    "verify — signalling at the first failed check.")
    parser.add_argument("--ssh", default="ssh")
    parser.add_argument("--ssh-config", default="~/.ssh/config",
                        help="The ssh config to read (empty string: none).")
    parser.add_argument("--target", default="gpu-host",
                        help="The ssh target the deployment lives on.")
    parser.add_argument("--base", default=r"C:\Users\Vira\GameRight\signal",
                        help="The deployment's base directory on the host.")
    parser.add_argument("--task-name", default="GameRight Signal Serve",
                        help="The scheduled task that supervises the endpoint.")
    parser.add_argument("--port", type=int, default=8790)
    args = parser.parse_args(argv)

    import os
    config = os.path.expanduser(args.ssh_config) if args.ssh_config else ""
    remote = Remote(args.ssh, config, args.target)
    try:
        result = update(remote, args.base, args.task_name, args.port)
    except Signal as sig:
        print(f"SIGNAL: step {sig.step} — {sig.evidence}")
        print("Nothing past this step was moved. The judgment "
              "residue is the desk's, woken by this signal.")
        return 1
    print(f"RESULT PASS head={result['head']} "
          f"signal={result['version']} "
          f"journal={result['total_before']}->{result['total_after']}")
    return 0

from __future__ import annotations
import argparse
import tempfile
from pathlib import Path
from .reads import Signal
from .judge import land_pr
from .release import release_steps


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="landing-run",
        description="Land a PR (and, in release form, cut its release) "
                    "as one scripted procedure that signals at the "
                    "first failed check.")
    parser.add_argument("--repo", required=True)
    parser.add_argument("--pr", required=True, type=int)
    parser.add_argument("--release",
                        help="The release version (X.Y.Z) the landing cuts.")
    parser.add_argument("--notes-file",
                        help="The release notes file (release form).")
    parser.add_argument("--root", default=".",
                        help="The tree the distribution list is read from "
                             "(release form; default: the working directory).")
    parser.add_argument("--gameright", default="gameright")
    parser.add_argument("--gh", default="gh")
    parser.add_argument("--pypi-base", default="https://pypi.org/pypi")
    parser.add_argument("--settle-timeout", type=int, default=1800,
                        help="Seconds a wait may run before it signals.")
    parser.add_argument("--poll", type=float, default=30.0,
                        help="Seconds between re-reads while waiting.")
    args = parser.parse_args(argv)
    if args.release and not args.notes_file:
        parser.error("--release requires --notes-file")

    try:
        with tempfile.TemporaryDirectory(prefix="landing-run-") as td:
            workdir = Path(td)
            merge_sha = land_pr(args.gh, args.gameright, args.repo, args.pr,
                                workdir, args.settle_timeout, args.poll)
            if args.release:
                release_steps(args.gh, args.gameright, args.repo, args.pr,
                              merge_sha, args.release, Path(args.root),
                              args.notes_file, workdir, args.settle_timeout,
                              args.poll, args.pypi_base)
    except Signal as sig:
        print(f"SIGNAL: step {sig.step} — {sig.evidence}")
        print("Nothing past this step was moved. The judgment "
              "residue is the desk's, woken by this signal.")
        return 1
    print(f"RESULT PASS pr={args.pr} merge={merge_sha}"
          + (f" release=v{args.release}" if args.release else ""))
    return 0

from __future__ import annotations
import argparse
import subprocess
import sys
from pathlib import Path
from .partners import partner_path
from .gitops import _git
from .packages import path_set


def _set_config(root: Path, key: str, value: str) -> None:
    """Set a per-clone config key and verify the read-back. Some
    hosts wrap git and quarantine keys they do not recognise
    (this VM's agent shells are one — the hub repo's PR #170 note): there
    the write reports success and the key is gone. Setup names
    what actually stands instead of claiming the write."""
    _git(root, "config", key, value)
    rc, out = _git(root, "config", key)
    if rc == 0 and out == value:
        print(f"coupling: {key} set to {value}")
    else:
        print(f"coupling: {key}: the write did not stand on this "
              f"host (a git wrapper quarantines it?) — the declared "
              f"defaults carry this clone; see protocol/coupling.md")


def cmd_setup(root: Path, partners: list[dict], args: argparse.Namespace) -> int:
    if not args.no_config:
        _set_config(root, "core.hooksPath", ".githooks")
    for partner in partners:
        name = partner["name"]
        tree = (Path(args.partner_path).expanduser()
                if args.partner_path else partner_path(root, partner))
        if not (tree / ".git").exists():
            tree.parent.mkdir(parents=True, exist_ok=True)
            try:
                run = subprocess.run(
                    ["git", "clone", "--quiet", partner["url"], str(tree)],
                    capture_output=True, text=True, timeout=900)
                ok = run.returncode == 0
            except (OSError, subprocess.SubprocessError):
                ok = False
            print(f"coupling: {name}: cloned into {tree}"
                  if ok else f"coupling: {name}: clone into {tree} FAILED")
            if not ok:
                continue
        if not args.no_config:
            _set_config(root, f"coupling.{name}.path", str(tree))
        _, head = _git(tree, "rev-parse", "--short", "HEAD")
        print(f"coupling: {name}: partner ready at {tree} ({head})")
        if partner.get("packages"):
            # Consumption is the path form (GR #2924): no venv
            # is built and nothing is installed — setup states
            # the path set the tree's own declaration derives,
            # the line a consumer's shim puts on its import
            # path. The declared list is the check read against
            # the tree (issue #1004), its notes printed here.
            joined, notes = path_set(partner, tree)
            for note in notes:
                print(f"coupling: {name}: {note}")
            print(f"coupling: {name}: consume by path — "
                  f"PYTHONPATH={joined}")
    return 0


def cmd_path(root: Path, partners: list[dict], args: argparse.Namespace) -> int:
    """The ``path`` verb: print the one path-set line for a
    consumed partner, and nothing else on stdout — a shim
    consumes it verbatim:

        PYTHONPATH=$(python3 tools/coupling.py path --partner gameright) \\
            <consumer-python> -m gameright

    Notes and refusals go to stderr, so the line a shell
    captures is never polluted by them.
    """
    consumed = [p for p in partners if p.get("packages")]
    if args.partner is not None:
        consumed = [p for p in consumed if p.get("name") == args.partner]
        if not consumed:
            print(f"coupling: no consumed partner named {args.partner} "
                  f"is declared", file=sys.stderr)
            return 1
    if len(consumed) != 1:
        names = ", ".join(p.get("name", "?") for p in consumed) or "none"
        print(f"coupling: the path verb names one consumed partner "
              f"(--partner); declared consumed partners: {names}",
              file=sys.stderr)
        return 1
    partner = consumed[0]
    tree = (Path(args.partner_path).expanduser()
            if args.partner_path else partner_path(root, partner))
    if not (tree / ".git").exists():
        print(f"coupling: {partner['name']}: no checkout at {tree} — "
              f"run tools/coupling.py setup", file=sys.stderr)
        return 1
    joined, notes = path_set(partner, tree)
    for note in notes:
        print(f"coupling: {partner['name']}: {note}", file=sys.stderr)
    if not joined:
        print(f"coupling: {partner['name']}: the tree at {tree} "
              f"derives an empty path set", file=sys.stderr)
        return 1
    print(joined)
    return 0


def cmd_status(root: Path, partners: list[dict]) -> int:
    for partner in partners:
        name = partner["name"]
        branch = partner.get("branch", "main")
        tree = partner_path(root, partner)
        if not (tree / ".git").exists():
            print(f"{name}: no checkout at {tree}")
            continue
        _, head = _git(tree, "rev-parse", "--short", "HEAD")
        _git(tree, "fetch", "--quiet", "origin", branch, timeout=120)
        _, remote = _git(tree, "rev-parse", "--short", f"origin/{branch}")
        _, dirty = _git(tree, "status", "--porcelain")
        if head == remote:
            relation = f"at {branch}"
        else:
            rc, count = _git(tree, "rev-list", "--count",
                             f"HEAD..origin/{branch}")
            relation = (f"behind {branch} by {count}" if rc == 0
                        else "diverged")
        print(f"{name}: {tree} — HEAD {head}, origin/{branch} {remote} "
              f"({relation})" + ("; uncommitted work present" if dirty else ""))
    return 0

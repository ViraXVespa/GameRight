#!/usr/bin/env python3
"""Benchmark runner mechanics: clone, prepare, snapshot, verify.

Automates only the mechanical steps of the benchmark protocol (see
../README.md). Dispatching agents and reading their token usage are hub
steps and are deliberately not faked here.

Work area: the suite is self-contained with this repo (the owner's
architecture ruling, 2026-12-13: "all of this benchmark stuff should be
specific to the GameRight repo"). Golden setup snapshots, subject trees,
run state, and the scorer-side key custody live in the repo-defined work
area, benchmarks/work/ under the repo root — never committed (gitignored),
and never scattered across a machine's home directories. The subject game
is still never committed here (fetch-don't-vendor); it lives in the work
area as state, not in the tree as content.
Default work root: <repo root>/benchmarks/work, derived from this file's
location so any clone on any machine resolves its own; override with
--work-root or $GAMERIGHT_BENCH_WORK (a deliberate override is named
configuration, not sprawl).

Commands:
  clone          --subject S --dest DIR     pristine clone at the pinned commit
  prepare        --subject S --arm A [--dest DIR]
                                            a fresh starting tree for one run:
                                            without = pristine clone;
                                            with-simple/with-full = copy of the
                                            tier's golden snapshot. Default
                                            dest is the fixed run-tree path
                                            the job prompt names.
  snapshot-setup --subject S --tier T --from DIR [--arena-path P]
                                            record a setup session's tree as
                                            the tier's golden snapshot
  verify         --subject S [--tier T]     check golden snapshots against the
                                            setup manifest's basics
  check-env      --arm A                    the per-arm environment check
                                            (README: Environment control):
                                            the CLI half, and for the with
                                            arms the MCP attach evidence,
                                            produced by probing the server
                                            (mcpprobe.py) — never a manual
                                            assertion
"""

from __future__ import annotations

import argparse
import json
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

# The probe lives in a sibling module, as the recorder's parts do
# (record.py's split under #309): make it importable both when this
# file runs as a script and when the benchmark suites load it by path.
_RUNNER_DIR = str(Path(__file__).resolve().parent)
if _RUNNER_DIR not in sys.path:
    sys.path.insert(0, _RUNNER_DIR)

import mcpprobe

SUBJECTS = {
    "open-rpg-guard": {
        "repo": "https://github.com/gdquest-demos/godot-open-rpg.git",
        "sha": "d59f2f71bc046ac53239a4e590861269e7100a36",
        "expected_gameright": "0.1.1",
        "default_arena_path": "overworld/maps/town/battles/test_combat_arena.tscn",
    },
    # microverse's arena_path slot carries its script root (see the
    # subject's job.md): the subject has no arena; the slot names the
    # one path the job check needs re-pointed after a relocation.
    "microverse": {
        "repo": "https://github.com/KsanaDock/Microverse.git",
        "sha": "7a061d41ed67825496588e39ca37b0b2b7465fb2",
        "expected_gameright": "0.2.5",
        "default_arena_path": "script",
    },
}

# attrs-boot is cloneable at its pin. It is not in SUBJECTS: prepare,
# snapshot, and verify are the open-rpg-guard golden-tree flow, and a
# pristine attrs clone is not the adopted starting tree those commands
# assume. The adopted tree lives outside the repo (subject record).
CLONE_SUBJECTS = {
    **SUBJECTS,
    "attrs-boot": {
        "repo": "https://github.com/python-attrs/attrs.git",
        "sha": "024bf0140284fa1c8134d3b0e2d950438c54ee4a",
    },
}

ARMS = ("without", "with-simple", "with-full")
TIERS = ("simple", "full")
ARM_TO_TIER = {"with-simple": "simple", "with-full": "full"}


def default_work_root() -> Path:
    env = os.environ.get("GAMERIGHT_BENCH_WORK")
    if env:
        return Path(env).expanduser()
    # The repo root is three levels up from this file
    # (benchmarks/runner/runner.py); the work area lives under it.
    return Path(__file__).resolve().parents[2] / "benchmarks" / "work"


def fail(msg: str) -> int:
    print(f"runner: FAIL: {msg}")
    return 1


def clone_at_pin(subject: dict, dest: Path) -> int:
    """Fetch the subject repo at its pinned commit into dest."""
    if dest.exists() and any(dest.iterdir()):
        return fail(f"destination already exists and is not empty: {dest}")
    dest.mkdir(parents=True, exist_ok=True)
    sha, repo = subject["sha"], subject["repo"]

    def run(*args: str) -> subprocess.CompletedProcess:
        return subprocess.run(args, cwd=dest, capture_output=True, text=True)

    run("git", "init", "-q")
    run("git", "remote", "add", "origin", repo)
    # Fast path: fetch just the pinned commit.
    got = run("git", "fetch", "-q", "--depth", "1", "origin", sha)
    if got.returncode != 0:
        # Fallback: full clone history, then check the commit out.
        got = run("git", "fetch", "-q", "origin")
    if got.returncode != 0:
        return fail(f"git fetch failed: {got.stderr.strip()}")
    out = run("git", "checkout", "-q", sha)
    if out.returncode != 0:
        return fail(f"git checkout {sha} failed: {out.stderr.strip()}")
    head = run("git", "rev-parse", "HEAD").stdout.strip()
    if head != sha:
        return fail(f"HEAD is {head}, expected the pin {sha}")
    print(f"runner: cloned {repo} at {sha} -> {dest}")
    return 0


def golden_dir(work_root: Path, subject_id: str, tier: str) -> Path:
    return work_root / subject_id / "golden" / tier


def snapshot_record_path(work_root: Path, subject_id: str, tier: str) -> Path:
    return work_root / subject_id / "golden" / f"{tier}.json"


def cmd_clone(args) -> int:
    return clone_at_pin(CLONE_SUBJECTS[args.subject], Path(args.dest))


def cmd_prepare(args) -> int:
    subject = SUBJECTS[args.subject]
    if args.dest:
        dest = Path(args.dest)
        replace = False
    else:
        # The job prompt names this exact path, byte-identical across arms
        # and runs, so the default destination is fixed — and disposable.
        dest = args.work_root / args.subject / "run-tree"
        replace = True
    if args.arm == "without":
        if replace and dest.exists():
            shutil.rmtree(dest)
        return clone_at_pin(subject, dest)
    tier = ARM_TO_TIER[args.arm]
    golden = golden_dir(args.work_root, args.subject, tier)
    if not golden.is_dir():
        return fail(
            f"no golden snapshot for tier '{tier}' at {golden} — "
            "run the setup phase first (see setup-prompt.md)"
        )
    if replace and dest.exists():
        shutil.rmtree(dest)
    if dest.exists() and any(dest.iterdir()):
        return fail(f"destination already exists and is not empty: {dest}")
    shutil.copytree(golden, dest, symlinks=True)
    record = snapshot_record_path(args.work_root, args.subject, tier)
    arena = subject["default_arena_path"]
    if record.is_file():
        try:
            arena = json.loads(record.read_text()).get("arena_path", arena)
        except (OSError, ValueError):
            return fail(f"golden snapshot record {record} is not readable "
                        "JSON — re-run the setup snapshot for this tier")
    print(f"runner: prepared {args.arm} tree -> {dest}")
    print(f"runner: check with: checks/check.sh {dest} {arena} <custody-file>")
    return 0


def cmd_snapshot_setup(args) -> int:
    subject = SUBJECTS[args.subject]
    src = Path(args.from_dir)
    if not src.is_dir():
        return fail(f"no such tree: {src}")
    golden = golden_dir(args.work_root, args.subject, args.tier)
    if golden.exists():
        shutil.rmtree(golden)
    golden.parent.mkdir(parents=True, exist_ok=True)

    def ignore(_dir, names):
        return [n for n in names if n in (".godot", ".bench-import.log",
                                          ".bench-boot.log", ".bench-driver.log")]

    shutil.copytree(src, golden, symlinks=True, ignore=ignore)
    record = {
        "subject": args.subject,
        "tier": args.tier,
        "arena_path": args.arena_path or subject["default_arena_path"],
        "source_tree": str(src),
    }
    snapshot_record_path(args.work_root, args.subject, args.tier).write_text(
        json.dumps(record, indent=2) + "\n"
    )
    print(f"runner: snapshot for tier '{args.tier}' -> {golden}")
    print(f"runner: arena path recorded: {record['arena_path']}")
    return 0


def cmd_verify(args) -> int:
    tiers = [args.tier] if args.tier else list(TIERS)
    rc = 0
    for tier in tiers:
        golden = golden_dir(args.work_root, args.subject, tier)
        if not golden.is_dir():
            print(f"verify: tier {tier}: no golden snapshot at {golden}")
            rc = 1
            continue
        problems = []
        for rel in ("SETUP_NOTES.md", "design/routes.yaml",
                    "design/code-map.md", "changelog/README.md"):
            if not (golden / rel).is_file():
                problems.append(f"missing {rel}")
        if not (golden / "changelog" / "unreleased").is_dir():
            problems.append("missing changelog/unreleased/")
        if not (golden / "_logs").is_dir():
            problems.append("missing _logs/")
        if problems:
            print(f"verify: tier {tier}: INCOMPLETE — " + "; ".join(problems))
            rc = 1
        else:
            print(f"verify: tier {tier}: snapshot basics present "
                  "(full yardstick: setup-manifest.md)")
    return rc


def cmd_check_env(args) -> int:
    cli = shutil.which("gameright")
    if args.arm == "without":
        if cli:
            return fail(f"WITHOUT arm contaminated: gameright CLI on PATH "
                        f"at {cli}")
        print("check-env: CLI absent — OK for WITHOUT")
        print("check-env: MANUAL — assert no GameRight MCP server is "
              "configured or connected in the run environment, then record "
              "--env-cli absent --env-mcp absent")
        return 0
    if not cli:
        return fail(f"{args.arm} arm: gameright CLI not on PATH — install "
                    "from PyPI at the pinned version first")
    version = subprocess.run(
        [cli, "--version"], capture_output=True, text=True
    ).stdout.strip()
    print(f"check-env: CLI present ({version or 'version unknown'}) — OK "
          f"for {args.arm}")
    # The MCP half is evidence, not assertion (issue #480): probe the
    # configured server — attach, read the catalog, dispatch a call —
    # and print the bundle the recorder accepts, so a verified row is
    # recorded from this output, not from the operator's word.
    if args.mcp_server:
        server_cmd = shlex.split(args.mcp_server)
    else:
        server_cmd = [cli, "doc", "mcp"]
    try:
        evidence = mcpprobe.probe_mcp(server_cmd)
    except mcpprobe.ProbeError as exc:
        return fail(
            f"{args.arm} arm: MCP surface NOT verified — {exc}. "
            "A run on an unverified surface is invalid and is "
            "re-run, not recorded; fix the attach and re-check "
            "BEFORE the job prompt is given")
    print(f"check-env: MCP evidence — server: "
          f"{evidence['server_command']} "
          f"({evidence['server_name']} {evidence['server_version']}, "
          f"protocol {evidence['protocol_version']})")
    call_name = evidence['call_tool']
    if evidence.get('call_op'):
        call_name += f" (op {evidence['call_op']})"
    print(f"check-env: MCP evidence — catalog: "
          f"{evidence['catalog_count']} tools discoverable "
          f"(surface: {evidence['surface_shape']}), "
          f"{call_name} among them")
    print(f"check-env: MCP evidence — call: {call_name} "
          f"{json.dumps(evidence['call_arguments'])} -> "
          f"{evidence['call_result']} "
          f"(sha256 {evidence['call_result_sha256'][:12]}…, "
          f"{evidence['call_result_bytes']} bytes)")
    bundle = json.dumps(evidence, sort_keys=True)
    print(f"check-env: MCP evidence JSON: {bundle}")
    print(f"check-env: MCP verified (mechanism: "
          f"{evidence['mechanism']}) — record --env-cli present "
          f"--env-mcp verified --env-mcp-mechanism "
          f"\"{evidence['mechanism']}\" --env-mcp-evidence '{bundle}'")
    return 0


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
    # The MCP half is the probe's evidence (mcpprobe.py), produced
    # against the configured server — by default the CLI on PATH
    # serving `doc mcp`; --mcp-server names another configured
    # server command when the run environment configures one.
    p.add_argument("--arm", required=True, choices=ARMS + ("with-boot",))
    p.add_argument("--mcp-server", default=None,
                   help="the configured MCP server command, as one "
                        "string (default: \"<gameright on PATH> doc "
                        "mcp\")")
    p.set_defaults(fn=cmd_check_env)

    args = parser.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())

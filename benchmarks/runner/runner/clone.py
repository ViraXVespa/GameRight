from __future__ import annotations
import json
import shutil
import subprocess
from pathlib import Path
from .subjects import ARM_TO_TIER, CLONE_SUBJECTS, SUBJECTS, TIERS, fail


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

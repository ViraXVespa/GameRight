from __future__ import annotations
import json
import shutil
import subprocess
from pathlib import Path


GIT_IDENTITY = ["-c", "user.name=Marty (Muse for Vira)",
                "-c", "user.email=muse@viraxvespa.local"]


SCENARIO_BLOCKS = {
    "shared": (
        "Scenario: shared — several agents and the operator work "
        "this tree in turn. The prove declarations are the shared "
        "contract: another agent must be able to re-run the whole "
        "suite from the declarations alone, and the verdict "
        "ledger is the tree's shared record of what stands "
        "proved."
    ),
    "solo": (
        "Scenario: solo — one operator works this tree. The "
        "coordination surfaces (sessions, worker, automation) "
        "are deliberately not laid out; the skip is recorded "
        "here rather than left ambiguous. The prove declarations "
        "serve the operator alone."
    ),
}


UNDECLARED = (
    "Scenario: undeclared — the run's preparation declares the\n"
    "profile this tree is being stood up under."
)


SHARED_SURFACES = {
    "sessions/README.md": "# Sessions\n\nShared-scenario surface: "
                          "one note per working session in this tree.\n",
    "worker/README.md": "# Worker\n\nShared-scenario surface: the "
                        "worker contract for agents working this tree.\n",
    "automation/README.md": "# Automation\n\nShared-scenario surface: "
                            "the tree's scheduled and triggered jobs.\n",
}


GITIGNORE = "_logs/\n.godot/\n__pycache__/\n*.pyc\n"


def _run(argv: list[str], cwd: Path | None = None,
         timeout: int = 900) -> subprocess.CompletedProcess:
    return subprocess.run(argv, cwd=cwd, capture_output=True,
                          text=True, timeout=timeout)


def _git(repo: Path, *args: str, timeout: int = 120) -> str:
    proc = _run(["git", *GIT_IDENTITY, "-C", str(repo), *args],
                timeout=timeout)
    if proc.returncode != 0:
        raise SystemExit(
            f"provescore: git {' '.join(args)} failed in {repo}: "
            f"{proc.stderr.strip()}")
    return proc.stdout.strip()


def cmd_prep(args) -> int:
    subject_dir = Path(args.subject_dir)
    src = subject_dir / "tree"
    dest = Path(args.dest)
    if dest.exists() and any(dest.iterdir()):
        raise SystemExit(f"provescore: {dest} exists and is not empty")
    shutil.copytree(src, dest, dirs_exist_ok=True)
    notes = dest / "SETUP_NOTES.md"
    text = notes.read_text(encoding="utf-8")
    if UNDECLARED not in text:
        raise SystemExit("provescore: the subject's SETUP_NOTES.md "
                         "carries no undeclared-scenario block to "
                         "declare over")
    notes.write_text(text.replace(UNDECLARED,
                                  SCENARIO_BLOCKS[args.scenario]),
                     encoding="utf-8")
    if args.scenario == "shared":
        for rel, body in SHARED_SURFACES.items():
            path = dest / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(body, encoding="utf-8")
    (dest / ".gitignore").write_text(GITIGNORE, encoding="utf-8")
    _git(dest, "init", "-q")
    _git(dest, "add", "-A")
    _git(dest, "commit", "-qm",
         f"pristine subject tree (scenario: {args.scenario})")
    sha = _git(dest, "rev-parse", "HEAD")
    record = {
        "subject": subject_dir.name, "scenario": args.scenario,
        "tree": str(dest), "pristine_sha": sha,
    }
    record_path = dest.parent / (dest.name + ".prep.json")
    record_path.write_text(json.dumps(record, indent=2) + "\n",
                           encoding="utf-8")
    print(json.dumps(record))
    return 0

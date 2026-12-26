from __future__ import annotations
import os
import re
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


WORKFLOWS = ROOT / ".github" / "workflows"


GIT_ENV = {
    "GIT_AUTHOR_NAME": "Marty (Muse for Vira)",
    "GIT_AUTHOR_EMAIL": "muse@viraxvespa.local",
    "GIT_COMMITTER_NAME": "Marty (Muse for Vira)",
    "GIT_COMMITTER_EMAIL": "muse@viraxvespa.local",
}


def git(cwd: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", *args], cwd=cwd, env={**os.environ, **GIT_ENV},
        check=True, capture_output=True, text=True,
    )
    return proc.stdout.strip()


def extract_run_block(text: str, step_name: str) -> str:
    """One step's ``run: |`` block from a workflow, dedented."""
    lines = text.splitlines()
    start = next(
        i for i, ln in enumerate(lines) if ln.strip() == f"- name: {step_name}"
    )
    for j in range(start, len(lines)):
        if lines[j].strip().startswith("run: |"):
            indent = len(lines[j]) - len(lines[j].lstrip())
            block = []
            for k in range(j + 1, len(lines)):
                ln = lines[k]
                if ln.strip() and (len(ln) - len(ln.lstrip())) <= indent:
                    break
                block.append(ln)
            base = min(len(ln) - len(ln.lstrip()) for ln in block if ln.strip())
            return "\n".join(
                ln[base:] if ln.strip() else "" for ln in block
            ) + "\n"
    raise AssertionError(f"step {step_name!r} has no run block")


def extract_driver(text: str) -> str:
    """The watch driver program from its workflow heredoc."""
    match = re.search(r"<<'DRIVER_EOF'\n(.*?)\n\s*DRIVER_EOF", text, re.S)
    assert match, "the watch-reconcile workflow carries no driver heredoc"
    body = match.group(1)
    base = min(len(ln) - len(ln.lstrip()) for ln in body.splitlines() if ln.strip())
    return "\n".join(
        ln[base:] if ln.strip() else "" for ln in body.splitlines()
    ) + "\n"

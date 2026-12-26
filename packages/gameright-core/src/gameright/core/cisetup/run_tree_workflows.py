from __future__ import annotations
import hashlib
import os
import subprocess
import sys
from pathlib import Path
from .. import generate, platformfact, scenarioprofile
from .regenerate_workflows import regenerate_workflows


def run_tree_workflows(root: Path) -> tuple[bool, list[str]]:
    """Regenerate the CI workflows from a tree's own
    generator, the landing machinery's dispatch (issue
    #738).

    Where the tree carries the generator's source, the
    regeneration runs the tree's own code as a subprocess
    with the tree's source dirs on PYTHONPATH — the
    registry render's invocation shape — so the workflows
    a landing produces are the landed tree's generator's,
    stamped with its version: an installed gameright
    generating them would stamp its own version in the
    header and render its own job shapes. Where the tree
    carries no generator source — an adopter tree carries
    the generated pair, never the generator — the running
    code is the generator of record and the regeneration
    runs in process. Returns (True, the runs' output
    lines) on success; (False, plain-words problem lines)
    when the regeneration fails or does not verify
    clean."""
    source_dirs = [
        path
        for path in generate.tree_source_paths(root)
        if (path / "gameright" / "core" / "cisetup.py").is_file()
        or (path / "gameright" / "core" / "cisetup" / "__init__.py").is_file()
    ]
    if not source_dirs:
        found = regenerate_workflows(root)
        return found.status == "PASS", list(found.lines)
    env = dict(os.environ)
    paths = [str(path) for path in source_dirs]
    if env.get("PYTHONPATH"):
        paths.append(env["PYTHONPATH"])
    env["PYTHONPATH"] = os.pathsep.join(paths)
    proc = subprocess.run(
        [
            sys.executable, "-m", "gameright.core.cisetup",
            "workflows", "--root", str(root),
        ],
        capture_output=True, text=True, env=env, cwd=root,
    )
    lines = [
        line
        for line in (proc.stdout + proc.stderr).splitlines()
        if line.strip()
    ]
    return proc.returncode == 0, lines


# The identity the tool's own git acts are made under (the
# commit-time hook's staged renders ride the committer's own
# commit; the name stands for the tool's bookkeeping reads).
COMMIT_NAME = "gameright setup ci"


COMMIT_EMAIL = "setup-ci@localhost"


ABSENT_DIGEST = "<absent>"


def _file_digest(root: Path, rel: str) -> str:
    """One path's content digest, for the idempotence reads.

    An absent path digests as its absence, so a render that
    deletes a file and a render that re-creates it read
    differently. The merge resolver's per-surface digests
    (mergeregen) read through this.
    """
    path = root / rel
    if not path.is_file():
        return ABSENT_DIGEST
    return hashlib.sha256(path.read_bytes()).hexdigest()

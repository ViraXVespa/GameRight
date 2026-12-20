"""The warm-venv materialize half: copy, rewrite,
editable loop, proof (issue #1480).

Split from ``setupwarm`` at the file cap's seam: that
module carries the template — the fingerprint, the
build, the retirement — and this one carries what a
seat's own venv is made of once the template stands:
a copy of it with the template's path rewritten to
the copy's own, the tree's packages editable-installed
against the seat's tree, and the import proof. The
functions are imported back into ``setupwarm``'s
namespace, so the command's surface is one module to
its callers and its tests.
"""
from __future__ import annotations

import os
from pathlib import Path

from .setupwarm import IMPORT_NAMES, Refusal, _run, _scripts_dir, _venv_python


def _rewrite_prefix(source: Path, target: Path) -> int:
    """The copy's path cure: every text file under the
    scripts directory that names the template's path
    names the copy's instead. Returns the files
    rewritten. A file that does not decode as UTF-8 is
    a binary and carries no path text."""
    rewritten = 0
    scripts = _scripts_dir(target)
    old = str(source)
    new = str(target)
    if not scripts.is_dir():
        return 0
    for path in sorted(scripts.iterdir()):
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        if old in text:
            path.write_text(text.replace(old, new), encoding="utf-8")
            rewritten += 1
    pyvenv = target / "pyvenv.cfg"
    if pyvenv.is_file():
        try:
            text = pyvenv.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            text = ""
        if old in text:
            pyvenv.write_text(text.replace(old, new), encoding="utf-8")
            rewritten += 1
    return rewritten


def _editable_loop(python: Path, tree: Path) -> list[str]:
    """The seat-specific step, unchanged from the seat
    form's standing loop: every packages/*/ tree the
    tree carries, then the root, editable and
    dependency-free — the payload already stands in the
    template half of the venv. The loop's own cost
    stands measured on this command's face (46.0s of
    its second live run, the builds themselves —
    per-target build isolation included — not pip's
    startup: a single batched invocation measured the
    same, and was reverted); cutting it is a later
    filing's work, and the span table is what will
    keep it visible until then."""
    targets: list[Path] = []
    packages = tree / "packages"
    if packages.is_dir():
        targets.extend(
            sorted(
                child
                for child in packages.iterdir()
                if child.is_dir() and (child / "pyproject.toml").is_file()
            )
        )
    targets.append(tree)
    installed: list[str] = []
    for target in targets:
        _run(
            [
                str(python),
                "-m",
                "pip",
                "install",
                "--quiet",
                "--no-deps",
                "-e",
                str(target),
            ],
            f"the editable install of {target}",
        )
        installed.append(str(target))
    return installed


def _seat_proves(out: Path, extras: list[str]) -> None:
    python = _venv_python(out)
    _run(
        [str(python), "-c", "import gameright.core"],
        "the seat venv's proof import of gameright.core",
    )
    script = _scripts_dir(out) / ("gameright.exe" if os.name == "nt" else "gameright")
    if not script.exists():
        raise Refusal(
            "proof-failed",
            f"the seat venv at {out} carries no gameright console "
            "script after its editable loop — the tree's packages "
            "did not install whole",
        )
    for extra in extras:
        module = IMPORT_NAMES.get(
            extra.lower(), extra.lower().replace("-", "_")
        )
        _run(
            [str(python), "-c", f"import {module}"],
            f"the seat venv's proof import of {module} (for {extra})",
        )

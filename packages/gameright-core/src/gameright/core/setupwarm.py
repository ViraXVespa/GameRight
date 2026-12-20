"""``gameright setup warm-venv``: the shared warm
tree-venv (issue #1480).

The seat leg's second measured cost, after contention:
every seat built its environment from scratch — a venv
created, ten packages editable-installed, the image
wheels downloaded and built — before writing a line,
and the next seat repeated it identically. The filing
names the leg what it is: pure repetition. Nothing in a
seat's setup is seat-specific except the tree its
editable installs point at; the interpreter and the
third-party payload are the same for every seat on a
repo.

This command splits the two:

- **The template** — one venv per (repo, interpreter,
  extras) fingerprint, standing under
  ``~/.venvs/.warm/<repo>-<fingerprint>``, holding the
  interpreter and the extras payload (Pillow by
  default), built once and reused by every seat whose
  fingerprint matches. A fingerprint that moves (a new
  interpreter, a changed extras set) builds a new
  template beside the old and retires the old only
  after the new one proves — materialized seat venvs
  are copies, so a template's retirement can never
  reach into a standing seat.
- **The materialization** — a seat's own venv is a copy
  of the template with the template's path rewritten to
  its own (the console scripts' shebangs and the
  activate scripts carry the prefix; the copy rewrites
  exactly those), then only the seat-specific step
  runs: the tree's own packages editable-installed
  against the seat's tree, the standing loop, and an
  import proof.

The command reports its own spans — template, copy,
editable, proof, total — on its face: setup is a
measured act now, and a seat that takes the warm path
can state what it cost against the from-scratch figure
its predecessor paid.

The extras are the seat form's dependency payload for
the repo, named by the caller (the GameRight seat
form's is Pillow); the tree's own packages are never
extras — they are the editable loop, always run
against the seat's own tree, so a seat's code is its
own tree's, never the template's.

MCP classification (see ``gameright.core.mcp.ACCESS``):
**write** — it builds venvs on disk.
"""
from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

WARM_HOME = Path("~/.venvs/.warm")
MARKER = ".warm-fingerprint"
DEFAULT_EXTRAS = ("Pillow",)
STEP_TIMEOUT = 900

# The import name an extra is proved under, where it
# differs from the distribution name: the seat form's
# standing payload, named once here.
IMPORT_NAMES = {
    "pillow": "PIL",
    "opencv-python-headless": "cv2",
    "opencv-python": "cv2",
}

_NAME_RE = re.compile(r"^name\s*=\s*\"([^\"]+)\"", re.MULTILINE)
_SAFE_RE = re.compile(r"[^A-Za-z0-9._-]+")


class Refusal(Exception):
    """A plain-words refusal: a slug for the fields, a
    message for the reader."""

    def __init__(self, slug: str, message: str):
        super().__init__(message)
        self.slug = slug
        self.message = message


def _repo_key(tree: Path) -> str:
    """The repo a tree belongs to, for the template's
    name: the root pyproject's project name where the
    tree declares one, else the tree's directory name."""
    pyproject = tree / "pyproject.toml"
    if pyproject.is_file():
        try:
            match = _NAME_RE.search(pyproject.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError):
            match = None
        if match:
            return _SAFE_RE.sub("-", match.group(1))
    return _SAFE_RE.sub("-", tree.name)


def _fingerprint(repo: str, extras: list[str]) -> str:
    payload = "\n".join(
        [
            repo,
            f"python {sys.version_info.major}.{sys.version_info.minor}."
            f"{sys.version_info.micro} {sys.implementation.name}",
            *sorted(extra.lower() for extra in extras),
        ]
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _scripts_dir(venv: Path) -> Path:
    return venv / ("Scripts" if os.name == "nt" else "bin")


def _venv_python(venv: Path) -> Path:
    return _scripts_dir(venv) / ("python.exe" if os.name == "nt" else "python")


def _run(command: list[str], what: str) -> None:
    try:
        done = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=STEP_TIMEOUT,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise Refusal(
            "step-failed", f"{what} could not run: {exc}"
        ) from None
    if done.returncode != 0:
        tail = (done.stderr or done.stdout or "").strip().splitlines()
        raise Refusal(
            "step-failed",
            f"{what} failed (exit {done.returncode})"
            + (f": {tail[-1]}" if tail else ""),
        )


def _template_proves(template: Path, extras: list[str]) -> None:
    python = _venv_python(template)
    for extra in extras:
        module = IMPORT_NAMES.get(
            extra.lower(), extra.lower().replace("-", "_")
        )
        _run(
            [str(python), "-c", f"import {module}"],
            f"the template's proof import of {module} (for {extra})",
        )


def _build_template(template: Path, fingerprint: str, extras: list[str]) -> float:
    started = time.monotonic()
    if template.exists():
        shutil.rmtree(template)
    template.parent.mkdir(parents=True, exist_ok=True)
    _run(
        [sys.executable, "-m", "venv", str(template)],
        "the template venv's creation",
    )
    if extras:
        _run(
            [str(_venv_python(template)), "-m", "pip", "install", *extras],
            "the template's extras install",
        )
    _template_proves(template, extras)
    (template / MARKER).write_text(fingerprint + "\n", encoding="utf-8")
    return time.monotonic() - started


def _template_stands(template: Path, fingerprint: str) -> bool:
    marker = template / MARKER
    if not marker.is_file():
        return False
    try:
        return marker.read_text(encoding="utf-8").strip() == fingerprint
    except (OSError, UnicodeDecodeError):
        return False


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


def warm_venv(ctx) -> tuple[str, dict]:
    """Handler for ``gameright setup warm-venv``."""
    try:
        return _warm_venv(ctx)
    except Refusal as refusal:
        ctx.out.line(f"Warm venv refused: {refusal.message}")
        return "FAIL", {"state": "refused", "error": refusal.slug}


def _warm_venv(ctx) -> tuple[str, dict]:
    args = ctx.args
    from .found import _root

    tree = _root(ctx)
    if not tree.is_dir():
        raise Refusal("no-tree", f"the tree {tree} does not stand")
    out_raw = str(getattr(args, "out", "") or "").strip()
    if not out_raw:
        raise Refusal(
            "no-out",
            "no seat venv path is named — pass --out PATH for the "
            "venv this seat will use",
        )
    out = Path(out_raw).expanduser().resolve()
    if out.exists():
        raise Refusal(
            "out-stands",
            f"a venv already stands at {out} — the materialization "
            "never overwrites a seat's environment; remove it or "
            "name another --out",
        )
    extras = [str(extra) for extra in (getattr(args, "extra", None) or [])]
    if not extras:
        extras = list(DEFAULT_EXTRAS)
    repo = _repo_key(tree)
    fingerprint = _fingerprint(repo, extras)
    warm_home = WARM_HOME.expanduser()
    template = warm_home / f"{repo}-{fingerprint[:12]}"
    rebuild = bool(getattr(args, "rebuild", False))

    total_started = time.monotonic()
    if not rebuild and _template_stands(template, fingerprint):
        template_action = "reused"
        template_s = 0.0
    else:
        template_action = "built"
        template_s = _build_template(template, fingerprint, extras)
        # Retire the repo's superseded templates only now
        # the new one proves: materialized seats are
        # copies, so no standing seat can be reached.
        for sibling in warm_home.glob(f"{repo}-*"):
            if sibling != template and sibling.is_dir():
                shutil.rmtree(sibling, ignore_errors=True)

    started = time.monotonic()
    shutil.copytree(template, out)
    rewritten = _rewrite_prefix(template, out)
    copy_s = time.monotonic() - started

    started = time.monotonic()
    installed = _editable_loop(_venv_python(out), tree)
    editable_s = time.monotonic() - started

    started = time.monotonic()
    _seat_proves(out, extras)
    proof_s = time.monotonic() - started

    total_s = time.monotonic() - total_started
    ctx.out.line(
        f"warm venv materialized: {out} for {repo} "
        f"(fingerprint {fingerprint[:12]})"
    )
    ctx.out.line(
        f"template {template_action}: {template} ({template_s:.1f}s)"
    )
    ctx.out.line(
        f"copy {copy_s:.1f}s ({rewritten} path rewrites), editable loop "
        f"{editable_s:.1f}s over {len(installed)} targets, proof "
        f"{proof_s:.1f}s — total {total_s:.1f}s"
    )
    return "PASS", {
        "state": "materialized",
        "repo": repo,
        "fingerprint": fingerprint[:12],
        "template": str(template),
        "template_action": template_action,
        "template_s": round(template_s, 1),
        "copy_s": round(copy_s, 1),
        "editable_s": round(editable_s, 1),
        "proof_s": round(proof_s, 1),
        "total_s": round(total_s, 1),
        "out": str(out),
    }

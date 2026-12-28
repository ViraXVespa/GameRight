from __future__ import annotations
import argparse
import os
import subprocess
import sys
from pathlib import Path
from .. import __version__, contract
from ..registry import Arg, Command, Registry, load_registry
from .render import _stamp_report, render_all, write_all
from .stamps import producer_stamp, stamp_text


# ---------------------------------------------------------------------------
# regeneration from the tree's own code (the landing machinery, #732)
# ---------------------------------------------------------------------------

#: The file whose presence in a tree says the tree is the
#: registry's own source tree. Only that tree's generated/
#: surfaces are this generator's to regenerate at landing: an
#: adopter tree carries the surfaces' consumers, never their
#: source, and no landing machinery renders there.
SOURCE_MODULE_REL = "packages/gameright-core/src/gameright/core/generate/__init__.py"
# Since generate became a package, its facade is the marker instead.
SOURCE_PACKAGE_REL = "packages/gameright-core/src/gameright/core/generate/__init__.py"


def carries_source(root: Path) -> bool:
    """Whether ``root`` carries the registry's source: the module
    file, or the package facade it became."""
    return (root / SOURCE_MODULE_REL).is_file() or (root / SOURCE_PACKAGE_REL).is_file()


def tree_source_paths(root: Path) -> list[Path]:
    """The checkout's package source dirs, in the order the
    repo's own CI puts them on PYTHONPATH: the root ``src``
    when a tree carries one, then each ``packages/*/src``."""
    paths = []
    if (root / "src").is_dir():
        paths.append(root / "src")
    packages = root / "packages"
    if packages.is_dir():
        paths += sorted(p for p in packages.glob("*/src") if p.is_dir())
    return paths


def run_tree_generate(root: Path) -> tuple[bool, list[str]]:
    """Regenerate the surfaces from the tree's OWN code, then
    verify them with the tree's own ``--check``.

    The landing machinery's regeneration (issue #732): the
    surfaces derive from the running code's registry, so the
    installed gameright that drives a landing — the auto-render
    workflow's latest-published install, the watcher's pinned
    machinery — must not render them: it would render its own
    registry and stamp its own fingerprint, the stale-producer
    failure the producer stamp exists to catch. This runs the
    tree's generator as a subprocess with the tree's source
    dirs on PYTHONPATH — the invocation the repo's CI uses —
    so the registry rendered is the tree's; the installed
    distributions supply only their entry-point metadata and
    third-party deps.

    The verification is the property the landing checks:
    ``--check`` passing on the regenerated tree says the
    regeneration is clean (the committed surfaces equal a
    fresh render) and idempotent (rendering again changes
    nothing — the generator is deterministic, a suite-pinned
    property).

    Returns (True, the runs' output lines) on success;
    (False, plain-words problem lines) when the tree does not
    carry the registry's source — nothing is written then —
    or when either run fails.
    """
    if not carries_source(root):
        return False, [
            f"{root} does not carry the registry's source "
            f"({SOURCE_MODULE_REL}), so its generated surfaces "
            "cannot be regenerated from its own code. Nothing "
            "was written."
        ]
    env = dict(os.environ)
    paths = [str(p) for p in tree_source_paths(root)]
    if env.get("PYTHONPATH"):
        paths.append(env["PYTHONPATH"])
    env["PYTHONPATH"] = os.pathsep.join(paths)
    lines: list[str] = []
    for extra in ([], ["--check"]):
        proc = subprocess.run(
            [
                sys.executable, "-m", "gameright.core.generate",
                "--root", str(root), *extra,
            ],
            capture_output=True, text=True, env=env, cwd=root,
        )
        lines += [
            line
            for line in (proc.stdout + proc.stderr).splitlines()
            if line.strip()
        ]
        if proc.returncode != 0:
            return False, lines
    return True, lines


def repo_root() -> Path | None:
    """The checkout holding this package, or None when there is none.

    Core lives at ``packages/gameright-core`` in the checkout, so the
    root is found by walking up to the nearest ancestor carrying the
    repo's markers (a deps declaration — ``deps.toml``, or the
    ``deps/`` fragment folder of issue #2388 — + the ``packages/``
    tree — the generator's sources; its output home ``generated/``
    is a render's home since GR #2027 and stands only where a
    materialization stands, so it marks nothing), not by
    counting parents — the count changed when this module
    moved out of ``src/wdbtools``.

    There is deliberately no fallback: the old one counted parents
    and landed in the venv's ``site-packages`` for a pip-installed
    package, so ``--check`` reported the checkout's current files
    "stale" against a phantom root and write mode created a
    ``generated/`` folder inside site-packages (round-19 audit
    F6). No markers found means no checkout — the caller refuses
    plainly rather than inventing a root."""
    # The facade's __file__, where tests point the module at a fake
    # installed layout.
    from gameright.core import generate

    here = Path(generate.__file__).resolve()
    for parent in here.parents:
        if (
            (parent / "deps.toml").is_file()
            or (parent / "deps").is_dir()
        ) and (parent / "packages").is_dir():
            return parent
    return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="gameright-generate",
        description="Regenerate the MCP tool list and catalog from the registry.",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Write nothing; fail if a generated file is stale.",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=None,
        help="Repo root (default: the checkout holding this package).",
    )
    args = parser.parse_args(argv)
    root = args.root if args.root is not None else repo_root()
    registry = load_registry()

    def body(out: contract.Reporter) -> tuple[str, dict]:
        if root is None:
            out.line(
                "generate needs a GameRight checkout: no ancestor of this "
                "package carries the checkout markers (a deps declaration + "
                "the packages/ tree), so there is no generated/ folder to check "
                "or write. Run it from inside a checkout, or pass --root "
                "with the checkout path. Nothing was written."
            )
            return "FAIL", {"error": "no-checkout"}
        if args.check:
            report = _stamp_report(root, registry)
            if report:
                for _name, line in report:
                    out.line(line)
                return "FAIL", {"stale": ",".join(name for name, _ in report)}
            out.line(
                "generated surfaces are current — producer: "
                f"{stamp_text(producer_stamp(registry))}"
            )
            return "PASS", {"files": len(render_all(registry))}
        written = write_all(root, registry)
        for name in written:
            out.line(f"wrote generated/{name}")
        return "INFO", {"files": len(written)}

    return contract.run(body)


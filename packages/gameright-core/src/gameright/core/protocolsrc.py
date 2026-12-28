"""Single source of truth for GameRight protocol/ documents.

Canonical templates live under gameright.core/data/protocol/*.md.
Trees laid down by gameright setup starter render from these
templates at the starter act, using the tree's configured owner
(boot.owner in design/routes.yaml, defaulting to 'the project
owner'). In the toolset's own tree the renders stand
unversioned (GR #2493, census stage 11): the `protocol`
surface renders at the Pages publish by `gameright setup
merge-render`, like the registry and the code map, and
materializes on demand in a tree — no committed copy stands
to drift, and a protocol landing edits the template alone.

check_protocol_sync(root) compares every rendered file present
in root/protocol/ against the packaged source so the two
cannot drift: a materialized render that stands is judged,
and one that does not stand is no drift.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from importlib import resources
from pathlib import Path
from .doclayout import relocate_text, tree_path, tree_rel

DEFAULT_OWNER = "the project owner"
OWNERSHIP_LINE = "The agent implements the requested work. {owner} owns design and scope."

PROTOCOL_DOCS: tuple[str, ...] = (
    "worker.md",
    "efficiency.md",
    "guip.md",
    "guip-document.md",
    "guip-specimen.md",
    "slice-cycle.md",
    "handoff.md",
    "surface-local.md",
    "surface-cloud.md",
    "surface-web.md",
    "web-phases.md",
    "pc-offload.md",
)


def configured_owner(root: Path) -> str:
    """Read boot.owner from design/routes.yaml, or DEFAULT_OWNER."""
    routes_path = tree_path(root, 'design') / "routes.yaml"
    if not routes_path.is_file():
        return DEFAULT_OWNER
    in_boot = False
    try:
        lines = routes_path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    except OSError:
        return DEFAULT_OWNER
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if not line.startswith(" "):
            in_boot = stripped == "boot:"
            continue
        if in_boot and line.startswith("  ") and not line.startswith("    "):
            if stripped.startswith("owner:"):
                val = stripped.split(":", 1)[1].strip().strip('"').strip("'")
                if val:
                    return val
    return DEFAULT_OWNER


def ownership_line(owner: str) -> str:
    """The opening design-ownership sentence for every surface."""
    return OWNERSHIP_LINE.format(owner=owner.strip() or DEFAULT_OWNER)


def _template_text(name: str) -> str:
    base = resources.files("gameright.core").joinpath("data", "protocol", name)
    return base.read_text(encoding="utf-8")


def available_docs() -> list[str]:
    """Names of protocol templates currently packaged under data/protocol/."""
    base = resources.files("gameright.core").joinpath("data", "protocol")
    if not base.is_dir():
        return []
    present = {p.name for p in base.iterdir() if p.name.endswith(".md")}
    ordered = [name for name in PROTOCOL_DOCS if name in present]
    extras = sorted(present - set(ordered))
    return ordered + extras


def render_doc(name: str, owner: str) -> str:
    """Render one canonical protocol template for owner."""
    who = owner.strip() or DEFAULT_OWNER
    return _template_text(name).replace("{{owner}}", who)


def render_all(root: Path, owner: str | None = None) -> dict[str, str]:
    """Return {"protocol/<name>": rendered_text} for every packaged doc."""
    who = owner if owner is not None else configured_owner(root)
    return {f"protocol/{name}": render_doc(name, who) for name in available_docs()}


def sync_protocol_docs(root: Path, owner: str | None = None) -> list[str]:
    """Write every packaged protocol doc into root/protocol/."""
    rendered = render_all(root, owner)
    written: list[str] = []
    for rel, text in rendered.items():
        dest = tree_path(root, rel)
        text = relocate_text(root, text)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(text, encoding="utf-8", newline="\n")
        written.append(rel)
    return written


#: The protocol source's witness in a tree: this module's own
#: file, standing only in the toolset's source tree (no adopter
#: tree carries it) — the registry surface's source-witness
#: rule (generate.carries_source) carried to the protocol
#: surface (GR #2493).
SOURCE_MODULE_REL = (
    "packages/gameright-core/src/gameright/core/protocolsrc.py"
)

#: The templates' folder in the source tree: the surface's
#: declaration reads the tree's standing templates from it.
TEMPLATES_DIR_REL = "packages/gameright-core/src/gameright/core/data/protocol"


def carries_source(root: Path) -> bool:
    """Whether the tree carries the protocol's source — the
    witness that earns the protocol surface, as the
    generator's source earns the registry surface."""
    return (root / SOURCE_MODULE_REL).is_file()


def tree_template_names(root: Path) -> list[str]:
    """The template names standing in the tree's own data
    folder, in PROTOCOL_DOCS order with extras sorted — the
    tree's declared set, read from the tree, never from the
    running install."""
    folder = root / TEMPLATES_DIR_REL
    if not folder.is_dir():
        return []
    present = {p.name for p in folder.glob("*.md")}
    ordered = [name for name in PROTOCOL_DOCS if name in present]
    extras = sorted(present - set(ordered))
    return ordered + extras


def _tree_source_paths(root: Path) -> list[Path]:
    """The checkout's package source dirs, in the order the
    repo's own CI puts them on PYTHONPATH: the root ``src``
    when a tree carries one, then each ``packages/*/src`` —
    generate.tree_source_paths' rule, restated here so this
    module's tree run stands on its own."""
    paths = []
    if (root / "src").is_dir():
        paths.append(root / "src")
    packages = root / "packages"
    if packages.is_dir():
        paths += sorted(p for p in packages.glob("*/src") if p.is_dir())
    return paths


def run_tree_protocol_sync(root: Path) -> tuple[bool, list[str]]:
    """Render the tree's protocol docs from the tree's OWN
    templates, then verify them with the tree's own check.

    The registry render's dispatch form (generate's
    run_tree_generate) carried to the protocol surface: the
    surfaces derive from the tree's templates, so the
    installed gameright that drives a publish or a
    materialization must not render them — it would render
    its own templates. This runs the tree's protocolsrc as a
    subprocess with the tree's source dirs on PYTHONPATH, so
    the renders are the tree's; the installed distributions
    supply only their entry-point metadata and third-party
    deps.

    Returns (True, the runs' output lines) on success;
    (False, plain-words problem lines) when the tree does not
    carry the protocol's source — nothing is written then —
    or when either run fails.
    """
    if not carries_source(root):
        return False, [
            f"{root} does not carry the protocol's source "
            f"({SOURCE_MODULE_REL}), so its protocol docs "
            "cannot be rendered from its own templates. "
            "Nothing was written."
        ]
    env = dict(os.environ)
    paths = [str(p) for p in _tree_source_paths(root)]
    if env.get("PYTHONPATH"):
        paths.append(env["PYTHONPATH"])
    env["PYTHONPATH"] = os.pathsep.join(paths)
    lines: list[str] = []
    for extra in ([], ["--check"]):
        proc = subprocess.run(
            [
                sys.executable, "-m", "gameright.core.protocolsrc",
                "--root", str(root), *extra,
            ],
            capture_output=True,
            text=True,
            env=env,
        )
        lines += (proc.stdout + proc.stderr).splitlines()
        if proc.returncode != 0:
            return False, lines
    return True, lines


def main(argv: list[str] | None = None) -> int:
    """The tree-run entry: render the protocol docs into the
    tree, or with --check judge the standing renders against
    the templates and write nothing."""
    parser = argparse.ArgumentParser(prog="gameright.core.protocolsrc")
    parser.add_argument("--root", required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    root = Path(args.root)
    if args.check:
        fails = check_protocol_sync(root)
        for fail in fails:
            print(fail)
        if fails:
            return 1
        print(f"protocol renders in {root} stand against their templates")
        return 0
    written = sync_protocol_docs(root)
    for rel in written:
        print(f"rendered {rel}")
    return 0



def check_protocol_sync(root: Path, owner: str | None = None) -> list[str]:
    """Return failure messages for any protocol doc that drifted from source."""
    who = owner if owner is not None else configured_owner(root)
    fails: list[str] = []
    has_starter_alias = (tree_path(root, 'protocol') / "agent-protocol.md").is_file()
    pairs = [(f"protocol/{name}", name) for name in available_docs() if not (has_starter_alias and name == "worker.md")]
    pairs += [("protocol/agent-protocol.md", "worker.md"), ("protocol/work-cycle.md", "slice-cycle.md")]
    for rel, name in pairs:
        dest = tree_path(root, rel)
        if not dest.is_file():
            continue
        actual = dest.read_text(encoding="utf-8-sig", errors="replace").replace("\r\n", "\n")
        expected = relocate_text(root, render_doc(name, who)).replace("\r\n", "\n")
        if actual != expected:
            fails.append(
                f"protocol sync drift: {tree_rel(root, rel)} differs from packaged data/protocol/{name} "
                f"(owner={who}); regenerate from the single source rather than hand-editing"
            )
    return fails
if __name__ == "__main__":
    raise SystemExit(main())

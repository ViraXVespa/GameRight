"""Single source of truth for GameRight protocol/ documents.

Canonical templates live under gameright.core/data/protocol/*.md.
Both GameRight's own protocol/ directory and trees laid down by
gameright setup starter render from these templates using the tree's
configured owner (boot.owner in design/routes.yaml, defaulting to
'the project owner').

check_protocol_sync(root) compares every rendered file present in
root/protocol/ against the packaged source so the two cannot drift.
"""
from __future__ import annotations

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

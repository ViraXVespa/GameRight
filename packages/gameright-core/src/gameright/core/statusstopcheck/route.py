from __future__ import annotations
from pathlib import Path
from .claims import Reads, _verdict


def _invoking_surfaces(reads: Reads) -> list[Path]:
    """The tree's invoking surfaces: the workflows,
    the generated catalogue, and the routes
    declarations — the paths that invoke a
    derivation, where a stood-down derivation is
    checked (GR #1944's form: on the route, not only
    on the declaration) — plus any surfaces handed
    to the run."""
    surfaces: list[Path] = []
    workflows = reads.tree / ".github" / "workflows"
    if workflows.is_dir():
        surfaces.extend(sorted(workflows.glob("*.yml")))
        surfaces.extend(sorted(workflows.glob("*.yaml")))
    for rel in ("generated/catalog.md", "design/routes.yaml"):
        path = reads.tree / rel
        if path.is_file():
            surfaces.append(path)
    routes_d = reads.tree / "design" / "routes.d"
    if routes_d.is_dir():
        surfaces.extend(
            sorted(p for p in routes_d.iterdir() if p.is_file())
        )
    surfaces.extend(reads.surfaces)
    return surfaces


def check_route(claim: dict, reads: Reads) -> dict:
    """One route claim: no invoking surface standing
    in the tree still invokes the stood-down
    derivation, on any of the claim's stated
    invocation strings."""
    readable: list[tuple[str, str]] = []
    for path in _invoking_surfaces(reads):
        try:
            readable.append(
                (str(path), path.read_text(encoding="utf-8-sig"))
            )
        except (OSError, UnicodeDecodeError):
            continue
    if not readable:
        return _verdict(
            "unverified",
            note="no invoking surface stands readable in "
            "the tree, so the route leg stands unread",
        )
    defects: list[tuple[str, str]] = []
    for invocation in claim.get("invocations") or []:
        needle = str(invocation)
        for surface, text in readable:
            for number, line in enumerate(text.splitlines(), 1):
                if needle in line:
                    defects.append(
                        (
                            "route-still-runs",
                            f"{surface}:{number} still "
                            f"invokes {needle!r}: "
                            f"{line.strip()[:120]}",
                        )
                    )
                    break
    if defects:
        return _verdict("defective", defects)
    return _verdict(
        "stands",
        note=(
            f"no invoking surface standing in the tree "
            f"invokes the derivation, over "
            f"{len(readable)} surface(s)"
        ),
    )

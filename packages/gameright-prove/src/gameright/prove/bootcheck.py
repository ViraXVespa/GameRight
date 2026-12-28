"""Boot-line and protocol single-source checks for gameright prove load-graph."""
from __future__ import annotations

from pathlib import Path

from gameright.core.protocolsrc import (
    check_protocol_sync,
    ownership_line,
)
from gameright.core.surfaceconfig import surface_configuration_problems


def check_boot_ownership(root: Path, data: dict) -> list[str]:
    """Verify boot.owner ownership line in AGENTS.md and protocol/ sync."""
    fails: list[str] = []
    boot = data.get("boot") if isinstance(data.get("boot"), dict) else {}
    raw_owner = boot.get("owner")
    if not (isinstance(raw_owner, str) and raw_owner.strip()):
        return fails
    owner = raw_owner.strip()
    agents_rel = boot.get("agents") if isinstance(boot.get("agents"), str) else "AGENTS.md"
    agents_path = root / agents_rel
    if agents_path.is_file():
        head = "\n".join(
            agents_path.read_text(encoding="utf-8-sig", errors="replace").splitlines()[:15]
        )
        expected = ownership_line(owner)
        if expected not in head:
            fails.append(
                f"boot ownership: {agents_rel} opening lines must state: {expected}"
            )
    fails.extend(check_protocol_sync(root, owner))
    return fails


def check_surface_configuration(root: Path, data: dict) -> list[str]:
    """Verify each surface's boot read set against the protocol
    set its declared setup derives (issue #2049): boot_max is
    the hand-kept composition, the derivation is the setup's
    own, and every difference between them — in either
    direction — is a defect the check names, as is a surface
    carrying configuration with no declared set."""
    return surface_configuration_problems(data)

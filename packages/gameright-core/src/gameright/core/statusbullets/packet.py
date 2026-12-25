from __future__ import annotations
import json
import re
from pathlib import Path
from .. import statuspacket
from ..statuspacket import _parse_ts


def _resolve(root: Path, raw: str) -> Path:
    """A configured path as the packet resolves its checkouts:
    ``~`` expanded, a relative path standing on the root."""
    path = Path(raw).expanduser()
    if not path.is_absolute():
        path = root / path
    return path.resolve()


def _display(repo: str) -> str:
    """A repo's display name: the name half of owner/name —
    the name the report's sections and the desks' receipts
    name it by."""
    return repo.rsplit("/", 1)[-1]


def _attribute(text: str, repos: list[str]) -> str:
    """The watched repo a receipts paragraph belongs to: the
    one whose name (display name, or owner/name) the
    paragraph names first. A paragraph naming none belongs
    to no repo and stands in the brief's untied material —
    it is in a source, so it appears; it names no repo, so
    it is grouped under none."""
    best: tuple[int, int, str] | None = None
    for order, repo in enumerate(repos):
        for form in (repo, _display(repo)):
            match = re.search(rf"\b{re.escape(form)}\b", text)
            if match is not None:
                candidate = (match.start(), order, repo)
                if best is None or candidate < best:
                    best = candidate
    return best[2] if best is not None else ""


def _packet_candidate(
    root: Path, watch: statuspacket.Watch
) -> tuple[Path | None, dict | None, str]:
    """(path, packet, gap) for the last packet run's output
    for the resolved watch. Rolling mode reads the one
    rolling file; archive mode reads the newest readable
    packet for the requester under the archive folder. A
    packet standing for another requester, or no packet at
    all, is a gap — the gather reads the packet a run
    produced; it never generates one."""
    if watch.mode == "rolling":
        path = root / statuspacket.ROLLING_REL
        if not path.is_file():
            return None, None, (
                f"no packet output stands at {path}: run "
                f"`gameright status packet --requester "
                f"{watch.requester}` first — the gather reads "
                "the packet a run produced, it never generates "
                "one"
            )
        packet = _read_packet_file(path)
        if packet is None:
            return None, None, (
                f"the packet at {path} cannot be read as a "
                "status packet (JSON carrying the packet kind "
                "and a requester)"
            )
        if packet.get("requester") != watch.requester:
            return None, None, (
                f"the packet at {path} is requester "
                f"{packet.get('requester')!r}'s, not "
                f"{watch.requester!r}'s — the gather reads the "
                "requester's own last packet, so bullets and "
                "counts share one read"
            )
        return path, packet, ""
    folder = root / statuspacket.ARCHIVE_DIR_REL
    candidates: list[tuple[object, str, Path, dict]] = []
    if folder.is_dir():
        for path in sorted(folder.glob(f"{watch.requester}-*.json")):
            packet = _read_packet_file(path)
            if packet is None or packet.get("requester") != watch.requester:
                continue
            moment = _parse_ts(packet.get("generated_at"))
            candidates.append(
                (moment is not None, str(packet.get("generated_at") or ""), path, packet)
            )
    if not candidates:
        return None, None, (
            f"no readable packet for requester "
            f"{watch.requester!r} stands under {folder}: run "
            f"`gameright status packet --requester "
            f"{watch.requester}` first — the gather reads the "
            "packet a run produced, it never generates one"
        )
    candidates.sort(key=lambda c: (c[0], c[1], c[2].name))
    _has_moment, _stamp, path, packet = candidates[-1]
    return path, packet, ""


def _read_packet_file(path: Path) -> dict | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, ValueError):
        return None
    if not isinstance(data, dict) or data.get("kind") != statuspacket.PACKET_KIND:
        return None
    if not isinstance(data.get("repos"), list):
        return None
    return data

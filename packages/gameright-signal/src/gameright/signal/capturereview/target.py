from __future__ import annotations
import re
from pathlib import Path
from gameright.core.found import Found, _git
from .. import captureshoot
from gameright.signal import capturecards


PUBLISHED_URL = "https://viraxvespa.github.io/GameRight/signaling/"


TARGET = (720, 1600)


DPR = 2


_HEX = frozenset("0123456789abcdef")


_FOLDER = re.compile(r"[^A-Za-z0-9._-]+")


SETTLE_MS = 700


ShootError = captureshoot.ShootError


slugify = capturecards.slugify


def _fail(text: str) -> Found:
    """A plain-words refusal."""
    return Found(lines=[text], status="FAIL",
                 fields={"problems": 1, "found": 0})


def _folder_name(name: str) -> str:
    """A set's folder name, non-folder characters
    folded to dashes; "" if unusable."""
    folded = _FOLDER.sub("-", name.strip()).strip("-.")
    return "" if folded in (".", "..") else folded


def parse_target(spec: str) -> tuple[int, int] | None:
    """A ``--target`` spec ("720x1600") -> (w, h)."""
    match = re.fullmatch(r"(\d+)x(\d+)", (spec or "").strip())
    if not match:
        return None
    return int(match.group(1)), int(match.group(2))


def _tree_head(root: Path) -> str:
    """A tree's HEAD sha, or "" when it has none."""
    code, out, _err = _git(root, "rev-parse", "HEAD", timeout=30)
    sha = out.strip().lower()
    if code == 0 and len(sha) >= 40 and all(c in _HEX for c in sha):
        return sha
    return ""


def _engine_ready() -> str:
    """The first missing engine piece's refusal text,
    or "" when the engine can run."""
    if not captureshoot.playwright_ready():
        return ("playwright is not installed, so no "
                "browser can be driven and no page can "
                f"be captured. {captureshoot.INSTALL}")
    try:
        import PIL  # noqa: F401
    except ImportError:
        return ("Pillow is not installed, so a capture "
                "cannot carry its stamp. "
                + captureshoot.INSTALL)
    return ""

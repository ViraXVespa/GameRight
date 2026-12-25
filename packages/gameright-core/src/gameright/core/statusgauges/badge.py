from __future__ import annotations
from . import ghseam
import base64
import json
import re
from pathlib import Path
from .. import reachability, scenarioprofile, statuspacket
from ..statuspacket import (
    CONFIG_REL,
    _iso,
)


BADGE_REL = "roadmap-badge.json"


_MESSAGE_RE = re.compile(r"^(\d+) of (\d+) done · (\d+)%$")


def parse_badge(text: object) -> tuple[dict | None, str]:
    """(badge, defect) for one roadmap-badge.json text: the
    render's figures — done, total, percent — out of the
    shields.io message (``<done> of <total> done ·
    <pct>%``), the one shape ``gameright doc roadmap
    render`` writes. Anything else is a defect in plain
    words: the check compares figures, and a badge it
    cannot parse is a badge it cannot compare — named,
    never guessed at."""
    if not isinstance(text, str):
        return None, "it is not text"
    try:
        data = json.loads(text)
    except ValueError:
        return None, "it is not JSON"
    if not isinstance(data, dict):
        return None, "it is not a JSON object"
    message = data.get("message")
    if not isinstance(message, str):
        return None, "it carries no message string"
    match = _MESSAGE_RE.match(message.strip())
    if match is None:
        return None, (
            f"its message ({message!r}) is not the "
            "render's '<done> of <total> done · <pct>%' "
            "shape"
        )
    done, total, percent = (int(group) for group in match.groups())
    return {"done": done, "total": total, "percent": percent}, ""


def _badge_absent_github(repo: str) -> bool:
    """Whether GitHub positively shows the repo carries no
    roadmap-badge.json at its root: the root listing answers
    without the file in it. A listing that does not answer
    proves nothing — absence is claimed only from an answer,
    exactly as the roadmap read claims it."""
    listing = ghseam._gh_json("api", f"repos/{repo}/contents")
    if isinstance(listing, list):
        return all(
            not (isinstance(entry, dict) and entry.get("name") == BADGE_REL)
            for entry in listing
        )
    return False


def _badge_read_github(repo: str) -> tuple[dict | None, str, str]:
    if not ghseam._gh_on_path():
        return None, "failed", (
            "the GitHub CLI (`gh`) is not on PATH; the "
            "badge read goes through it"
        )
    blob = ghseam._gh_json("api", f"repos/{repo}/contents/{BADGE_REL}")
    content = blob.get("content") if isinstance(blob, dict) else None
    if not isinstance(content, str) or (
        not content and isinstance(blob, dict) and blob.get("size")
    ):
        if _badge_absent_github(repo):
            return None, "absent", ""
        return None, "failed", (
            "the GitHub read of roadmap-badge.json failed "
            "(no network, or `gh` is not signed in)"
        )
    try:
        text = base64.b64decode(content).decode("utf-8-sig")
    except (ValueError, UnicodeDecodeError):
        return None, "failed", (
            "the GitHub read of roadmap-badge.json did not "
            "decode as UTF-8 text"
        )
    badge, defect = parse_badge(text)
    if defect:
        return None, "failed", (
            f"the committed roadmap-badge.json does not "
            f"parse: {defect}"
        )
    sha = blob.get("sha")
    if isinstance(sha, str) and sha:
        badge["sha"] = sha
    return badge, "read", ""


def _badge_read_checkout(checkout: Path) -> tuple[dict | None, str, str]:
    source = checkout / BADGE_REL
    if not source.exists():
        return None, "absent", ""
    try:
        text = source.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return None, "failed", f"{source} cannot be read as UTF-8 text"
    badge, defect = parse_badge(text)
    if defect:
        return None, "failed", (
            f"the committed roadmap-badge.json does not "
            f"parse: {defect}"
        )
    return badge, "read", ""


def gauge_entry(
    repo: str,
    roadmap: dict,
    badge: dict | None,
    badge_state: str,
    badge_detail: str,
) -> dict:
    """One repo's gauge verdict: the packet's recomputed
    figures beside the badge's, compared on done and
    total. The packet figure carries its source's words
    (the roadmap section's own provenance), so a named
    divergence says which copies disagree, not just that
    two numbers differ."""
    entry: dict = {
        "repo": repo,
        "packet": {
            "done": roadmap["done"],
            "total": roadmap["total"],
            "percent": roadmap["percent"],
        },
    }
    if "github" in roadmap:
        entry["packet_source"] = statuspacket._github_words(
            roadmap["github"]
        )
    elif "checkout" in roadmap:
        entry["packet_source"] = statuspacket._provenance_words(
            roadmap["checkout"]
        )
    if badge_state == "read" and badge is not None:
        carried = {
            "done": badge["done"],
            "total": badge["total"],
            "percent": badge["percent"],
        }
        if badge.get("sha"):
            carried["sha"] = badge["sha"]
        entry["badge"] = carried
        entry["verdict"] = (
            "agree"
            if (badge["done"], badge["total"])
            == (roadmap["done"], roadmap["total"])
            else "diverged"
        )
    else:
        entry["verdict"] = "unmeasured"
        entry["reason"] = (
            "the repo carries no committed roadmap-badge.json "
            "on the surface its roadmap was read from, so "
            "there is no second figure to reconcile against"
            if badge_state == "absent"
            else badge_detail
        )
    return entry

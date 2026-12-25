from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
from ..found import Found, _root
from ..statuspacket import _gh_json, _iso
from .patterns import STORE_REL
from .parse import parse_entry
from .resolve import resolve_entry


RENDER_PROVENANCE = (
    "rendered from {path} at {at}; the quote resolved "
    "against its cited source in this run"
)


RENDER_REFUSAL_PROVENANCE = (
    "the entry read from {path} at {at}; no brief "
    "stands from this run"
)


def render_entry(entry: dict) -> tuple[Found, dict | None]:
    """(Found, brief) for one parsed + resolved entry.
    The brief is the lines main sends; it is None —
    and the Found a plain-words refusal — when the
    entry is defective or its quote did not resolve
    in this run. The render refuses *before* any
    brief text exists: there is no unchecked brief
    to send."""
    name = entry["name"]
    if entry["defects"]:
        first = entry["defects"][0]
        lines = [
            f"Dispatch render refused for {name}: the entry "
            f"does not stand — {first['detail']}. No brief "
            "was rendered; fix the entry, or record the "
            "dispatch as main's own direction if it carries "
            "no ruling of hers."
        ]
        return (
            Found(lines=lines, status="FAIL", fields={"entry": name}),
            None,
        )
    if entry.get("unverifiable"):
        lines = [
            f"Dispatch render refused for {name}: its cited "
            f"source could not be read ({entry['unverifiable']}), "
            "so its quote did not resolve in this run. No "
            "brief was rendered."
        ]
        return (
            Found(lines=lines, status="FAIL", fields={"entry": name}),
            None,
        )
    brief: list[str] = []
    if entry["own_direction"]:
        brief.append(
            "This dispatch carries no ruling of the Author's "
            "— it is main's own direction, recorded as such."
        )
        brief.append("")
        brief.append(f"Dispatched to: {entry['target']}")
        brief.append("")
        brief.append("Main's brief (the whole of it is main's):")
        brief.append(entry["scope"] or "")
    else:
        brief.append(f"“{entry['quote']}”")
        brief.append("")
        brief.append(f"— the Author, {entry['authority']}")
        brief.append("")
        brief.append(f"Dispatched to: {entry['target']}")
        gates = entry["gates"]
        if gates:
            named = " · ".join(
                f"{gate['id']} {gate['state']}" for gate in gates
            )
            brief.append(f"Gates consulted: {named}")
        else:
            brief.append("Gates consulted: none")
        brief.append("")
        brief.append("Main's gloss — not her words:")
        brief.append(entry["scope"] or "")
    fields = {
        "entry": name,
        "authority": "none" if entry["own_direction"] else "citation",
        "resolved": True,
    }
    return Found(lines=list(brief), status="PASS", fields=fields), {
        "brief": brief,
        "entry": entry,
    }


def run_dispatch_render(
    entry_path: Path,
    root: Path,
    *,
    now: datetime | None = None,
) -> tuple[Found, dict | None]:
    """(Found, brief) for one entry file. A file that
    cannot be read is a refusal, never an empty brief."""
    moment = now if now is not None else datetime.now(timezone.utc)
    if not entry_path.is_file():
        lines = [
            f"Dispatch render refused: {entry_path} is not a "
            "file. No brief was rendered."
        ]
        return (
            Found(
                lines=lines, status="FAIL",
                fields={"entry": entry_path.stem},
            ),
            None,
        )
    try:
        text = entry_path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        lines = [
            f"Dispatch render refused: {entry_path} cannot be "
            "read as UTF-8 text. No brief was rendered."
        ]
        return (
            Found(
                lines=lines, status="FAIL",
                fields={"entry": entry_path.stem},
            ),
            None,
        )
    entry = parse_entry(entry_path.stem, text)
    resolve_entry(entry, root)
    found, brief = render_entry(entry)
    if brief is not None:
        found.lines.append("")
        provenance = RENDER_PROVENANCE
    else:
        provenance = RENDER_REFUSAL_PROVENANCE
    found.lines.append(
        "provenance: "
        + provenance.format(path=str(entry_path), at=_iso(moment))
        + "."
    )
    return found, brief


def dispatch_render(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status dispatch``."""
    args = ctx.args
    entry_arg = str(getattr(args, "entry", "") or "")
    if not entry_arg:
        ctx.out.line(
            "Dispatch render refused: no entry was named. "
            "Name the entry file to render."
        )
        return "FAIL", {"error": "no-entry"}
    entry_path = Path(entry_arg).expanduser()
    if not entry_path.is_absolute():
        entry_path = Path.cwd() / entry_path
    # File citations resolve against the watching tree:
    # the tree that holds the store the entry stands in
    # (its grandparent, when it stands in a dispatch.d),
    # else the tree the working directory is in.
    if entry_path.parent.name == STORE_REL:
        root = entry_path.parent.parent
    else:
        root = _root(ctx)
    found, _brief = run_dispatch_render(entry_path, root)
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)

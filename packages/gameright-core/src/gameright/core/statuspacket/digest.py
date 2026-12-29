"""The packet's digest (issue #2723): the report's ordinary read,
written beside the packet on every run.

The packet file stands whole as the record — per-item lists,
derivation prose, the optional caller sections — and its
standing consumer, the coordinator turning it into a status
report, read it whole each run (78,453 bytes standing) for the
report's figures and the since-last-run deltas. The digest is
the same run's figures in the report form's own terms, at a
digest's size: the two clocks, the tool and posture sections,
per repo the counts the Completed Work block prints, the door
counts the By Door block renders from, the roadmap's headline
figures, and the named exceptions a delivered report carries
on its face.

The derivation is a pure function of the packet dict
(:func:`digest_for_packet`): the run writes it beside the
packet, and a digest lost or never written is re-derived from
the standing packet by the same function — the packet is the
record, the digest is a read of it. What the digest does not
carry is the packet's remainder, priced on the card: the
per-item lists (their standing file reader, the bullets
gather, is a deep-read consumer by design), the roadmap
derivation's reason prose (the packet, on a derivation
dispute — its state rides here, because a not-derived roadmap
is named on a report's face), the door misses' per-issue rows
(here as count and distinct names — the gap named, never
smoothed; the rows are the map-gap course's read), and the
optional caller sections' bodies (named here by presence and
size; their consumer is the caller that asked for them,
holding the packet dict in-process).
"""
from __future__ import annotations
import json
from .configkeys import DIGEST_KIND, DIGEST_VERSION


# The caller sections a report-driven run may attach beside the
# repo sections (issues #493, #505, #508, #511): the digest
# names their presence and size, never their bodies.
_CALLER_SECTIONS = ("active_work", "mechanisms", "claims", "gauges")


def _misses_summary(misses: object) -> dict:
    """The door misses in digest form: how many, and the
    distinct names they name — the gap's size and shape. The
    per-issue rows stand in the packet."""
    rows = misses if isinstance(misses, list) else []
    names: list[str] = []
    for row in rows:
        if isinstance(row, dict):
            name = row.get("names")
            if isinstance(name, str) and name and name not in names:
                names.append(name)
    return {"count": len(rows), "names": names}


def _repo_digest(section: dict) -> dict:
    """One repo's section in the report form's terms: the
    counts, the door block, the roadmap's headline, and the
    named failures — never the item lists."""
    out: dict = {"repo": section.get("repo"), "read": section.get("read")}
    if section.get("problem") is not None:
        out["problem"] = section["problem"]
    window = section.get("window")
    if isinstance(window, dict):
        out["window"] = {
            key: window.get(key) for key in ("since", "until", "baseline")
        }
    issues = section.get("issues")
    if isinstance(issues, dict):
        out["issues"] = {
            "new": issues.get("new_count"),
            "closed": issues.get("closed_count"),
            "remaining_open": issues.get("remaining_open"),
        }
    prs = section.get("prs")
    if isinstance(prs, dict):
        out["prs"] = {
            "merged": prs.get("merged_count"),
            "open": prs.get("open_count"),
        }
    doors = section.get("doors")
    if isinstance(doors, dict):
        out["doors"] = {
            "source": (doors.get("map") or {}).get("source"),
            "counts": doors.get("counts") or {},
            "unaddressed": doors.get("unaddressed") or {},
            "misses": _misses_summary(doors.get("misses")),
        }
    roadmap = section.get("roadmap")
    if isinstance(roadmap, dict):
        entry = {
            key: roadmap.get(key)
            for key in ("mode", "done", "total", "percent", "holding_pen", "stretch")
        }
        derivation = roadmap.get("derivation")
        entry["derivation"] = {
            "state": derivation.get("state")
            if isinstance(derivation, dict)
            else None
        }
        out["roadmap"] = entry
    if section.get("notes"):
        out["notes"] = section["notes"]
    return out


def _exceptions(packet: dict) -> list[dict]:
    """The named exceptions, derived mechanically — the facts a
    delivered report carries on its face: a repo whose read
    failed (its problem, verbatim), a roadmap standing on its
    source's stored status rather than a live derivation
    (``source-state``, the derivation's own term), and the tool
    standing behind the published release. Nothing else is an
    exception; the doors gap stands visible in the doors
    summary itself."""
    out: list[dict] = []
    for section in packet.get("repos") or []:
        if not isinstance(section, dict):
            continue
        repo = section.get("repo")
        if section.get("read") != "ok" and section.get("problem"):
            out.append(
                {
                    "repo": repo,
                    "kind": "read-failed",
                    "detail": section["problem"],
                }
            )
        roadmap = section.get("roadmap")
        if isinstance(roadmap, dict):
            derivation = roadmap.get("derivation")
            state = (
                derivation.get("state")
                if isinstance(derivation, dict)
                else None
            )
            if state == "source-state":
                out.append(
                    {
                        "repo": repo,
                        "kind": "roadmap-not-derived",
                        "detail": state,
                    }
                )
    tool = packet.get("tool")
    if isinstance(tool, dict):
        behind = tool.get("releases_behind")
        if isinstance(behind, int) and behind > 0:
            out.append(
                {
                    "repo": None,
                    "kind": "tool-behind",
                    "detail": (
                        f"{tool.get('package')} {tool.get('version')} "
                        f"stands {behind} release(s) behind "
                        f"{tool.get('published')}"
                    ),
                }
            )
    return out


def digest_for_packet(packet: dict, packet_bytes: int | None = None) -> dict:
    """The digest of one packet dict: the report's ordinary
    read, derived whole from the packet and from nothing else.

    ``packet_bytes`` is the packet file's size as written, when
    the caller stands at a write; a re-derivation from a
    standing packet passes its file's size the same way, or
    leaves it None — the figure names the deep read's cost
    beside the digest's own."""
    digest: dict = {
        "kind": DIGEST_KIND,
        "version": DIGEST_VERSION,
        "requester": packet.get("requester"),
        "mode": packet.get("mode"),
        "generated_at": packet.get("generated_at"),
        "packet_bytes": packet_bytes,
        "clocks": packet.get("clocks"),
        "tool": packet.get("tool"),
        "posture": packet.get("posture"),
        "repos": [
            _repo_digest(section)
            for section in packet.get("repos") or []
            if isinstance(section, dict)
        ],
        "exceptions": _exceptions(packet),
    }
    sections = {
        name: len(json.dumps(packet[name]))
        for name in _CALLER_SECTIONS
        if name in packet
    }
    if sections:
        digest["sections"] = sections
    return digest

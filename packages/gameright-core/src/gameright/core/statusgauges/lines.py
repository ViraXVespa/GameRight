from __future__ import annotations


def _display(repo: str) -> str:
    return repo.rsplit("/", 1)[-1]


def _short(sha: str) -> str:
    return sha[:12]


def section_lines(section: dict) -> list[str]:
    """The gauges' plain-words lines: every divergence
    named with both figures and their provenance, every
    unmeasured gauge named with its reason, every
    configured read path named with its state — and the
    sound state stated as itself. Agreement needs no
    line of its own; the closing line states it."""
    lines: list[str] = []
    for entry in section["repos"]:
        name = _display(entry["repo"])
        verdict = entry["verdict"]
        if verdict == "diverged":
            packet, badge = entry["packet"], entry["badge"]
            source = entry.get("packet_source", "the packet's read")
            lines.append(
                f"Gauges check: {name}'s roadmap figures "
                f"disagree — the packet reads {packet['done']} "
                f"of {packet['total']} done "
                f"({packet['percent']}%) from {source}, but "
                f"the committed badge says {badge['done']} of "
                f"{badge['total']} done ({badge['percent']}%). "
                "The badge is a committed copy, rendered by "
                "`gameright doc roadmap render` from the "
                "source's stored states; the packet's figures "
                "are recomputed in this run. The two surfaces "
                "derive separately, and nothing reconciled "
                "them before this check."
            )
        elif verdict == "unmeasured":
            lines.append(
                f"Gauges check: {name}'s gauge is UNMEASURED "
                f"— {entry['reason']}; no badge figure is "
                "carried for it."
            )
        elif verdict == "unverified":
            lines.append(
                f"Gauges check: {name}'s board could not be "
                f"read ({entry.get('problem', '')}), so its "
                "gauge is unverified — the check cannot say "
                "whether its surfaces agree."
            )
    for entry in section["checkouts"]:
        name = _display(entry["repo"])
        state = entry["state"]
        path = entry["path"]
        if state == "missing":
            lines.append(
                f"Read paths: the configured checkout for "
                f"{name} — {path} — does not exist on this "
                "machine. In checkout read mode its roadmap "
                "would not be read; under github mode the "
                "entry is dormant, and it is named here so "
                "the dormancy is not silent."
            )
        elif state == "unversioned":
            lines.append(
                f"Read paths: the configured checkout for "
                f"{name} — {path} — is not a git checkout, "
                "so how far behind it stands cannot be "
                "measured; a checkout read from it would "
                "stand on an unversioned copy."
            )
        elif state == "behind":
            lines.append(
                f"Read paths: the configured checkout for "
                f"{name} — {path} — stands at "
                f"{_short(entry['head'])}, {entry['behind']} "
                f"commit(s) behind {entry['ref']}@"
                f"{_short(entry['remote_head'])}: a checkout "
                "read from it would report old progress."
            )
        elif state == "ahead":
            lines.append(
                f"Read paths: the configured checkout for "
                f"{name} — {path} — stands at "
                f"{_short(entry['head'])}, {entry['ahead']} "
                f"commit(s) ahead of {entry['ref']}@"
                f"{_short(entry['remote_head'])}: a checkout "
                "read from it would report progress the "
                "default branch does not carry."
            )
        elif state == "diverged":
            lines.append(
                f"Read paths: the configured checkout for "
                f"{name} — {path} — has diverged from "
                f"{entry['ref']}: {entry['ahead']} commit(s) "
                f"ahead, {entry['behind']} behind "
                f"({_short(entry['remote_head'])}): a "
                "checkout read from it would report a "
                "different tree's progress."
            )
        elif state == "unmeasured":
            lines.append(
                f"Read paths: how the configured checkout "
                f"for {name} — {path} — stands could not be "
                f"measured: {entry['reason']}."
            )
    counts = section["counts"]
    state = section["state"]
    if state == "sound":
        if section["checkouts"]:
            lines.append(
                "Gauges check: every watched repo's badge "
                "agrees with the packet's recomputed "
                "figures, and every configured checkout "
                "stands current — the gauges are sound."
            )
        else:
            lines.append(
                "Gauges check: every watched repo's badge "
                "agrees with the packet's recomputed "
                "figures, and no checkout is configured "
                "for the watched repos — the gauges are "
                "sound."
            )
    elif state == "diverged":
        lines.append(
            "Gauges check: the divergences above stand on "
            "the packet's face — a badge that disagrees "
            "with the recomputed figures is a stale copy "
            "until a re-render lands."
        )
    elif state == "flagged":
        lines.append(
            "Gauges check: no gauge that could be read "
            "disagrees; the unmeasured gauges and read "
            "paths above are named, not carried silently."
        )
    else:
        lines.append(
            "Gauges check: every board that could be read "
            "agrees with the lines above; the boards that "
            "could not be read are named there."
        )
    return lines

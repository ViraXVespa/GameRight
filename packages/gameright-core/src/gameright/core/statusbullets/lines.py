from __future__ import annotations


def brief_lines(brief: dict) -> list[str]:
    """The brief as printed lines: the header naming the
    window and the sources that stood, one section per
    watched repo, the untied material, and the gaps —
    every item with its source named."""
    packet = brief["packet"]
    lines = [
        "status bullets-gather for requester "
        f"{brief['requester']!r} — the draft brief for the "
        "Notable Work bullets (the gather drafts; the hand "
        "writes the bullets)"
    ]
    if packet["path"]:
        lines.append(
            f"window: the last packet run's, read from "
            f"{packet['path']} (packet generated "
            f"{packet['generated_at']}); each repo's window "
            "stands under its heading. The gather generated "
            "no packet and moved no watermark."
        )
    else:
        lines.append(
            "window: the last packet run's — no packet output "
            "stands for this requester (see the gaps); the "
            "gather generated no packet and moved no watermark."
        )
    sources = ["the packet's new/closed/merged lists"]
    if brief["receipts_declared"]:
        sources.append(
            f"receipts batches ({len(brief['receipts'])} of "
            f"{brief['receipts_declared']} declared read): "
            + (", ".join(brief["receipts"]) or "none")
        )
    else:
        sources.append("receipts batches: none declared")
    if brief["checkpoint"]:
        sources.append(
            "the checkpoint's Completed Work block: "
            f"{brief['checkpoint']}"
        )
    else:
        sources.append("checkpoint: none configured")
    lines.append("sources: " + "; ".join(sources))
    for entry in brief["repos"]:
        heading = f"## {entry['display']} ({entry['repo']})"
        window = entry["window"]
        if window is not None:
            span = (
                f"{window['since']} .. {window['until']}"
                if window["since"]
                else f"baseline run at {window['until']}"
            )
            heading += f" — window {span}"
        lines += ["", heading]
        for note in entry["notes"]:
            lines.append(f"note: {note}")
        if entry["items"]:
            for item in entry["items"]:
                lines.append(f"- {item['text']} (source: {item['source']})")
        else:
            lines.append(
                "- no material in the window's sources for "
                "this repo"
            )
    if brief["other"]:
        lines += ["", "## material not tied to a watched repo"]
        for item in brief["other"]:
            lines.append(f"- {item['text']} (source: {item['source']})")
    lines.append("")
    if brief["gaps"]:
        lines.append("gaps:")
        lines.extend(f"- {gap}" for gap in brief["gaps"])
    else:
        lines.append("gaps: none — every declared source was read.")
    return lines

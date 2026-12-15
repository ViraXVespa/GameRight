"""``gameright status bullets-gather``: the bullets' raw
material, gathered (issue #665).

The status report's one hand-written input is its bullets
file — each repo's Notable Work for the period. Everything
else the report prints is gathered by a tool from a named
source; the bullets alone were composed from the narrator's
memory of what crossed the desk, with no gather and no
provenance, so a figure in them could be right only by the
accident of a correction arriving before they were written.
This command is the gather the bullets were missing. It
assembles the period's raw material from the window's own
sources and prints a per-repo draft brief the hand then
edits into bullets:

- the **packet's lists** — the new, closed and merged lists
  of the packet the report will render from (the gather
  runs against that run's packet output, so the bullets and
  the counts share one read);
- the **receipts batches** the watch declares (``receipts:``
  in design/status.yaml — each desk's batch file, whose
  contents are that desk's receipts for the period by the
  channel's own accumulation discipline: a batch holds what
  gathered since the desk's last successful send);
- the **checkpoint's Completed Work block** — the driver
  checkpoint's machine-lifted completed-work record, lifted
  exactly as the report lifts its Active Work block, never
  scraped from the checkpoint's prose.

The window is the last packet run's: the per-repo windows
the packet itself recorded (its pre-advance watermark to
its run instant). The gather is **read-only over the
watermarks** — it generates no packet, writes no file and
moves no state, so two runs over one window return the
same brief, and a later packet run's window is exactly
what it would have been had the gather never run.

Every item in the brief carries its source — which list,
which batch, which block — because the discipline the
gather mechanizes is that **a bullet may only state what
the gather surfaced**: anything the narrator knows that
the gather did not surface is either added to the gather's
sources or left out; memory is not a source. A source that
cannot be read stands in the brief as a **named gap** —
never as an empty section presented as complete. A watch
that declares no receipts batches or no checkpoint simply
has no such source; the brief's header names the sources
that stood, so the absence is on its face either way.

The gather drafts; it does not write the bullets. The
bullets file stays the hand's, edited from the brief.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status bullets-gather`` is a **read** — it writes
nothing and moves no watermark.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from . import statuspacket
from .found import Found, _root
from .statuspacket import _parse_ts

_COMPLETED_HEADING_PREFIX = "## Completed Work (machine-lifted"
_ENTRY_RE = re.compile(r"^- (\S+) (?:—|-) (.+)$")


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


# ---------------------------------------------------------------------------
# the checkpoint's Completed Work block — lifted, never scraped,
# in the same shape the report lifts the Active Work block.
# ---------------------------------------------------------------------------


def parse_completed_work(text: str) -> tuple[list[tuple[str, str]], str]:
    """(entries, problem) for the checkpoint's machine-lifted
    Completed Work block: the lines under the ``## Completed
    Work (machine-lifted ...`` heading, up to the next
    heading, each ``- <Repo> - <work>`` (an em dash may stand
    for the second separator). Nothing outside the block is
    read — the checkpoint's prose is the driver's, and the
    gather no more scrapes it for completions than the
    report scrapes it for active work."""
    lines = text.splitlines()
    start = None
    for i, raw in enumerate(lines):
        if raw.strip().startswith(_COMPLETED_HEADING_PREFIX):
            start = i
            break
    if start is None:
        return [], (
            "the checkpoint carries no Completed Work block: "
            f"no line begins {_COMPLETED_HEADING_PREFIX!r}. The "
            "block is the gather's only checkpoint source for "
            "completed work — the driver writes it in the "
            "agreed shape, and the gather never scrapes the "
            "checkpoint's prose instead"
        )
    entries: list[tuple[str, str]] = []
    for raw in lines[start + 1:]:
        stripped = raw.strip()
        if stripped.startswith("#"):
            break
        if not stripped:
            continue
        match = _ENTRY_RE.match(stripped)
        if match is None:
            return [], (
                "the checkpoint's Completed Work block carries "
                f"a line that is not an entry: {stripped!r}. An "
                "entry is '- <Repo> - <the work that landed>'"
            )
        entries.append((match.group(1), match.group(2).strip()))
    if not entries:
        return [], (
            "the checkpoint's Completed Work block names no "
            "entries: it stands empty, and the gather does not "
            "present an empty block as a completed-work record"
        )
    return entries, ""


# ---------------------------------------------------------------------------
# the receipts batches — one desk's batch file, read as the
# paragraphs the channel accumulates.
# ---------------------------------------------------------------------------


def parse_receipts(text: str) -> list[str]:
    """One batch file's receipts: its paragraphs (blank-line
    separated blocks), each collapsed to one line of plain
    text for the brief. A block that is only a markdown
    heading is the file's furniture, not a receipt, and is
    passed over; everything else stands, whole — the brief
    is raw material, and trimming a receipt would lose
    material silently."""
    items: list[str] = []
    for block in re.split(r"\n\s*\n", text):
        stripped = block.strip()
        if not stripped:
            continue
        if "\n" not in stripped and stripped.startswith("#"):
            continue
        items.append(" ".join(stripped.split()))
    return items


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


# ---------------------------------------------------------------------------
# the packet output — the run's own file, read back.
# ---------------------------------------------------------------------------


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


# ---------------------------------------------------------------------------
# the gather.
# ---------------------------------------------------------------------------


def build_brief(
    root: Path,
    *,
    requester: str = statuspacket.DEFAULT_REQUESTER,
    repos_override: list[str] | None = None,
) -> tuple[Found, dict | None]:
    """Assemble one brief over the resolved watch. Returns
    (Found, brief) — the brief dict is None when the run
    refused before gathering (bad config, unreadable state,
    empty pool), mirroring the packet's own refusals.

    The brief: ``requester``, the ``packet`` read (path and
    generation instant, or the gap that stood instead), the
    ``sources`` header facts, one ``repos`` entry per watched
    repo (its window, its items — each ``{text, source}`` —
    and its notes), the ``other`` items no source tied to a
    watched repo, and the ``gaps``: every declared source
    that could not be read, named with its problem."""
    config, problems = statuspacket.load_config(root)
    if problems:
        return Found(
            lines=problems + ["Nothing was written."],
            status="FAIL",
            fields={"requester": requester, "error": "bad-config"},
        ), None
    _marks, _memory, problem = statuspacket.load_state(root)
    if problem:
        return Found(
            lines=[problem],
            status="FAIL",
            fields={"requester": requester, "error": "bad-state"},
        ), None
    watch = statuspacket.resolve_watch(config, requester, repos_override, "")
    if not watch.repos:
        return Found(
            lines=[
                f"no repos are configured for requester "
                f"{watch.requester!r}: pass --repo owner/name, or "
                f"name a pool in {statuspacket.CONFIG_REL} (a "
                "top-level repos: list, or the requester's own). "
                "A brief over an empty pool would say nothing, "
                "so nothing was gathered."
            ],
            status="FAIL",
            fields={"requester": watch.requester, "error": "no-repos"},
        ), None

    gaps: list[str] = []
    per_repo: dict[str, dict] = {
        repo: {
            "repo": repo,
            "display": _display(repo),
            "window": None,
            "items": [],
            "notes": [],
        }
        for repo in watch.repos
    }
    other: list[dict] = []

    # The packet's lists — the brief's spine: the window and
    # the board-derived material, from the run's own output.
    packet_path, packet, packet_gap = _packet_candidate(root, watch)
    packet_info: dict = {"path": "", "generated_at": ""}
    if packet_gap:
        gaps.append(packet_gap)
    else:
        packet_info = {
            "path": str(packet_path),
            "generated_at": str(packet.get("generated_at") or ""),
        }
        sections = {
            section.get("repo"): section
            for section in packet.get("repos", [])
            if isinstance(section, dict)
        }
        for repo in watch.repos:
            entry = per_repo[repo]
            section = sections.get(repo)
            if section is None:
                gaps.append(
                    f"the packet carries no section for {repo} "
                    "— it was not in the pool the packet run "
                    "watched, so its lists are not material here"
                )
                continue
            if section.get("read") != "ok":
                gaps.append(
                    f"{repo}'s packet section records a failed "
                    f"read ({section.get('problem', '')}), so "
                    "its new/closed/merged lists are not "
                    "material here"
                )
                continue
            window = section.get("window") or {}
            entry["window"] = {
                "since": window.get("since"),
                "until": window.get("until"),
                "baseline": bool(window.get("baseline")),
            }
            if window.get("baseline"):
                entry["notes"].append(
                    "the packet run was this requester's "
                    "baseline for this repo — its delta lists "
                    "stand empty by the baseline discipline, "
                    "not as a record that nothing happened"
                )
            issues = section.get("issues") or {}
            prs = section.get("prs") or {}
            for brief in prs.get("merged") or []:
                entry["items"].append({
                    "text": f"PR #{brief['number']} merged — {brief['title']}",
                    "source": f"the packet's merged list for {repo}",
                })
            for brief in issues.get("closed") or []:
                entry["items"].append({
                    "text": f"issue #{brief['number']} closed — {brief['title']}",
                    "source": f"the packet's closed list for {repo}",
                })
            for brief in issues.get("new") or []:
                entry["items"].append({
                    "text": f"issue #{brief['number']} opened — {brief['title']}",
                    "source": f"the packet's new list for {repo}",
                })

    # The receipts batches — each declared file is one desk's
    # receipts for the period, by the channel's discipline.
    receipts_read: list[str] = []
    for raw in watch.receipts:
        path = _resolve(root, raw)
        if not path.is_file():
            gaps.append(
                f"the receipts batch {path} is not a file — "
                "the receipts source it declares could not "
                "be read"
            )
            continue
        try:
            text = path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            gaps.append(
                f"the receipts batch {path} cannot be read "
                "as UTF-8 text — the receipts source it "
                "declares could not be read"
            )
            continue
        receipts_read.append(str(path))
        for paragraph in parse_receipts(text):
            item = {"text": paragraph, "source": f"receipts batch {path}"}
            repo = _attribute(paragraph, watch.repos)
            if repo:
                per_repo[repo]["items"].append(item)
            else:
                other.append(item)

    # The checkpoint's Completed Work block — lifted, never
    # scraped, when the watch declares a checkpoint.
    checkpoint_info = ""
    if watch.checkpoint:
        path = _resolve(root, watch.checkpoint)
        checkpoint_info = str(path)
        if not path.is_file():
            gaps.append(
                f"the configured checkpoint {path} is not a "
                "file — its Completed Work block could not "
                "be read"
            )
        else:
            try:
                text = path.read_text(encoding="utf-8-sig")
            except (OSError, UnicodeDecodeError):
                gaps.append(
                    f"the configured checkpoint {path} cannot "
                    "be read as UTF-8 text — its Completed "
                    "Work block could not be read"
                )
            else:
                entries, entry_problem = parse_completed_work(text)
                if entry_problem:
                    gaps.append(entry_problem)
                else:
                    by_display = {
                        _display(repo): repo for repo in watch.repos
                    }
                    for name, work in entries:
                        item = {
                            "text": work,
                            "source": (
                                "the checkpoint's Completed Work "
                                f"block ({path})"
                            ),
                        }
                        repo = by_display.get(name)
                        if repo is not None:
                            per_repo[repo]["items"].append(item)
                        else:
                            other.append({
                                "text": f"{name} — {work}",
                                "source": item["source"],
                            })

    brief = {
        "requester": watch.requester,
        "packet": packet_info,
        "receipts": receipts_read,
        "receipts_declared": len(watch.receipts),
        "checkpoint": checkpoint_info,
        "repos": [per_repo[repo] for repo in watch.repos],
        "other": other,
        "gaps": gaps,
    }
    item_count = sum(len(e["items"]) for e in brief["repos"]) + len(other)
    lines = brief_lines(brief)
    fields = {
        "requester": watch.requester,
        "repos": len(watch.repos),
        "items": item_count,
        "gaps": len(gaps),
        "packet": packet_info["path"],
    }
    status = "PASS" if not gaps else "INFO"
    return Found(lines=lines, status=status, fields=fields), brief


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


def bullets_gather(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status bullets-gather``."""
    found, _brief = build_brief(
        _root(ctx),
        requester=str(
            getattr(ctx.args, "requester", "")
            or statuspacket.DEFAULT_REQUESTER
        ),
        repos_override=getattr(ctx.args, "repo", None) or None,
    )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)

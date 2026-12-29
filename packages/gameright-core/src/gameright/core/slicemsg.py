"""Printed first messages and full start card for gameright slice open / start."""
from __future__ import annotations

from pathlib import Path

from .protocolsrc import configured_owner, ownership_line


def start_card_lines(root: Path, mode: str = "implement") -> list[str]:
    """Full start card (design rule, ORDER, Q0, CYCLE, COMPACT, VERIFY, FINISH)."""
    owner = configured_owner(root)
    lines = [
        ownership_line(owner),
        "Inside a settled design you decide freely; anything unsettled is asked first and waits for the answer.",
        "DEFAULT: load the existing repository pc-offload skill once after this command (protocol/pc-offload.md owns its runner habits).",
        "IN A WORKTREE: this directory is the slice; do not create another. This tool is the first command; later runs report saved progress.",
    ]
    if mode == "survey":
        lines += [
            "ORDER (survey): inspect text with `gameright look route --digest --door D`. State findings, ask about missing intent and which group first. No edits yet; an absent survey baseline is not a `Did not work` item.",
            "Q0 (only if the task leaves it open): ask for the desired look, reference, and bounds. Do not repeat settled questions.",
            "After the answers, run `gameright slice start --handoff`; fill and validate the task, then stop. protocol/handoff.md owns this procedure.",
        ]
    else:
        label = "ORDER (handoff)" if mode == "handoff" else "ORDER"
        lines += [
            f"{label}: on a new session, read the task file whole once; it stays the assignment. If gather already refined the packet, run `gameright slice expand --all` (the whole packet; do not page it or file-read session-context.md). If this session only has the seed, close the index and write the Approach (`gameright slice adjust approach`) before editing. A missing symbol is one lookup plus `gameright slice adjust` in the same turn. Write Outcome, Open questions, Changed files, and Latest results as facts land.",
        ]
        if mode == "handoff":
            lines.append(
                "Restore only the saved survey context and inspect its listed baselines; do not repeat the survey. Keep prior answers unless new evidence changes them."
            )
        lines += [
            "Q0 (only if the task leaves it open): ask for the desired look, reference, and bounds. Do not repeat settled questions.",
            "CYCLE: understand outcome and cause; prepare missing evidence; implement; verify; finish. Context breaks follow protocol/slice-cycle.md: stop when a compact is safe (before Verify and before a follow-up Gather or Implement), then resume in this same session.",
            "COMPACT: a planned stop is mandatory. session-plan.md is already trimmed and its kept sections already match the turn. Then stop and wait for " + owner + " to compact or say continue. Do not keep working until an automatic compact fires.",
            "VERIFY: run the cheapest falsifying check (`gameright prove`). One small corrective edit and one rerun; still red, stop and report the log path. Read each result via `gameright look summary JOB`. Report 'gates pass', never 'proved'.",
            "FINISH: update docs and task; use `gameright slice start --unit-done` for a unit queue; commit with `gameright slice commit` (refuses without a passing gate newer than edits; never pushes); plain `git push` when authorized. Record red or skipped gates honestly. Do not ask permission just to commit authorized work. Stop after the task.",
        ]
    lines += [
        "DID NOT WORK: put `Did not work: COMMAND REASON` first (`gameright slice start --failed` supplies real failures). ASK BEFORE THE CODE for unsettled design or behavior, even under always-allow access.",
        f"Only {owner} launches implementation sessions (`gameright slice open`). Never fork or edit the main checkout.",
    ]
    return lines


def open_first_message_lines(
    root: Path,
    worktree: Path,
    branch: str,
    door: str,
    job: str,
    task: str,
    packet_ok: bool,
    prompt: tuple[str, str] | None = None,
) -> list[str]:
    """First-message instructions printed by gameright slice open."""
    owner = configured_owner(root)
    addr = f"{door}.{job}" if job else door
    task_hint = f"Read task {task} whole once, and in that same turn run " if task else "First turn: run "
    lines = [
        ownership_line(owner),
        f"Slice opened by `gameright slice open` for {addr}: start already ran for this session.",
        "Do not run `gameright slice start` again except a mid-session subcommand (`--unit-done`, `--failed`, `--handoff`).",
        f"{task_hint}`gameright slice expand --all` (the whole packet; do not page it or file-read session-context.md or session-plan.md).",
        "The Approach is a hypothesis. Check it against the inlined code. If they disagree, trust the code, run `gameright slice adjust approach`, then edit. Opening a candidate is `gameright slice expand --only ID` plus promote in the same turn.",
        "session-context.md is only the mechanical seed unless gather refined it. Close that seed before editing: walk the edit, fix the index with `gameright slice adjust`, and write the Approach. Do not look up as you go.",
        "COMPACT: a planned stop is mandatory; stop and wait for " + owner + " to compact or say continue.",
        f"Only {owner} opens implementation sessions. Do not ask permission just to commit authorized work. Stop after the task.",
    ]
    if not packet_ok:
        lines.append(
            "Packet note: session-context.md was not written cleanly; run `gameright slice expand --check` in the worktree."
        )
    if prompt is not None:
        rel, text = prompt
        lines += [
            "",
            f"First message — the prompt file {rel}, carried whole; it is this session's charge:",
            "",
            *text.splitlines(),
        ]
    return lines

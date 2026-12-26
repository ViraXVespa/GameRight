from __future__ import annotations
from pathlib import Path
from .rows import ROWS_FILE, _die, _load


RELATION_TOLERANCE = 0.01


def _median(values: list[float]) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    mid = len(ordered) // 2
    if len(ordered) % 2:
        return float(ordered[mid])
    return (ordered[mid - 1] + ordered[mid]) / 2


def _arm_figure(rows: list[dict], field: str) -> tuple[float | None, int]:
    """(median over completed runs, run count) for one field.

    Medians stand only at n>=3 completed runs with the figure
    recorded (the corpus rule); below that the count is reported
    and the figure is None.
    """
    done = [r for r in rows if r["completion"] == "complete"
            and r.get(field) is not None]
    if len(done) < 3:
        return None, len(done)
    if field == "graded":
        values = [r["graded_scored"] / r["graded_of"] for r in done]
    else:
        values = [r[field] for r in done]
    return _median(values), len(done)


def _relation(pack: float, summed: float, lower_better: bool) -> str:
    tolerance = abs(summed) * RELATION_TOLERANCE
    if abs(pack - summed) <= tolerance:
        return "additivity (equal, within the stated 1% tolerance)"
    better = pack < summed if lower_better else pack > summed
    return "synergy (better than the sum)" if better \
        else "interference (worse than the sum)"


DIMENSIONS = (
    ("total_tokens", "total tokens", True),
    ("input_tokens", "input tokens", True),
    ("steps", "steps", True),
    ("graded", "graded quality (fraction of ground truth)", False),
    ("stops", "stops", True),
)


def compare_rows(rows: list[dict], pack: str, fixture: str,
                 configuration: str, members: list[str]) -> str:
    """The conjunction read for one pack cell, as text."""
    def cell(arm: str, member: str | None = None) -> list[dict]:
        return [
            r for r in rows
            if r.get("kind") == "pack-run" and r["pack"] == pack
            and r["fixture"] == fixture and r["arm"] == arm
            and r["configuration"] == configuration
            and (member is None or r.get("member") == member)
        ]

    lines = [
        f"pack {pack} — fixture {fixture} — configuration "
        f"{configuration}",
        "",
    ]
    pack_rows = cell("with-pack")
    control_rows = cell("without-pack")
    missing = [
        m for m in members
        if not [r for r in cell("singles", m)
                if r["completion"] == "complete"]
    ]
    for field, label, lower_better in DIMENSIONS:
        pack_fig, pack_n = _arm_figure(pack_rows, field)
        control_fig, control_n = _arm_figure(control_rows, field)
        per_member = [
            _arm_figure(cell("singles", m), field) for m in members
        ]
        summed = None
        if not missing and all(fig is not None for fig, _ in per_member):
            summed = sum(fig for fig, _ in per_member)
        def fmt(fig: float | None, n: int) -> str:
            if fig is None:
                return f"unmeasured ({n} completed run(s), below n=3)"
            return f"{fig:g} (median, n={n})"
        line = (f"- {label}: pack {fmt(pack_fig, pack_n)}; "
                f"no-pack {fmt(control_fig, control_n)}; "
                f"sum of singles "
                + ("incomplete — no completed singles rows for: "
                   + ", ".join(missing) if missing
                   else fmt(summed, min(n for _, n in per_member))))
        if pack_fig is not None and summed is not None:
            line += f" — {_relation(pack_fig, summed, lower_better)}"
        lines.append(line)
    lines.append("")
    lines.append(
        "Drain: recorded as pack-drain rows in this record; the "
        "singles corpus's historical per-skill drain figures live "
        "in skills.jsonl's notes and are not machine-summed here."
    )
    return "\n".join(lines) + "\n"


def cmd_compare(args, results: Path) -> int:
    rows = _load(results / ROWS_FILE)
    members = args.members.split(",") if args.members else []
    if not members:
        _die("compare names the pack's members (--members a,b,c) — "
             "the sum is taken over the pack's declared membership")
    print(compare_rows(rows, args.pack, args.fixture,
                       args.configuration, members), end="")
    return 0

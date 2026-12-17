#!/usr/bin/env python3
"""Record skill-pack benchmark rows and render their summary.

The pack programme (issue #663) measures skills in conjunction:
one composite job run with a whole pack loaded, with none, and as
the sum of its singles — each operation's fixture sliced from the
same composite tree, so the comparison sum is measured on the
same ground truth, never assumed. This recorder is the pack
programme's counterpart to skillrecord.py: structured rows,
appended through a validating recorder, the summary rendered from
the rows and never hand-edited.

One append-only record lives beside the skills corpus:

  results/packs.jsonl — two row kinds:

    {"kind": "pack-run", "pack", "pack_version", "fixture",
     "arm" ("with-pack" | "without-pack" | "singles"),
     "member" (the operation a singles-arm row measures; null on
     the other arms), "configuration" (the configuration's name —
     "unmodified" when the pack carries none for this run),
     "modifications" (the load record's per-skill modification
     words, from the product's own load: {skill: [words]}; empty
     exactly when the configuration is "unmodified"),
     "agent_id", "model", "input_tokens", "output_tokens",
     "total_tokens", "tool_calls", "reads", "steps",
     "completion" ("complete" | "partial" | "failed"),
     "graded_scored", "graded_of" (the widened schema's graded
     ground truth), "steering", "stops" (the widened schema's
     counts), "downstream" (the downstream gates' re-run verdict
     over the run's product, or null),
     "interactions" ([{"class", "planted", "note"}] — every
     interaction failure observed, in the eight classes, whether
     or not it changed the outcome; a planted class no run
     triggers is recorded as untriggered on the batch's closing
     row, never as absent),
     "route", "gameright_version", "instrument", "date",
     "provenance", "notes"}

    {"kind": "pack-drain", "subject" (a pack's or a single
     skill's name), "subject_kind" ("pack" | "skill"),
     "pack_version" (packs only), "configuration",
     "modifications", "arm" ("resident" | "absent"),
     "probe" (always "probe-set-v1" — the fixed set below),
     "agent_id", "model", "input_tokens", "output_tokens",
     "total_tokens", "steps", "graded_scored", "graded_of",
     "bleed" ([{"class" ("remedy" | "term" | "step"), "note"}]),
     "route", "gameright_version", "instrument", "date",
     "provenance", "notes"}

Denomination discipline (the design's, enforced here where a
recorder can enforce it):

  - Every row names its configuration state. A row under a
    modifying configuration carries the configuration's name and
    the per-skill modifications the product's load record
    produced — never a fixture's paraphrase; the recorder
    refuses a modifying configuration with no modifications
    recorded, and an "unmodified" row carrying any.
  - A singles-arm row names the member operation it measures;
    the other arms name none.
  - Token numbers are facts the operator passes in; this script
    never invents or fetches them, and an unmeasured figure
    records as null (the record.py doctrine).

The conjunction denomination is `compare`: per dimension —
total tokens, input tokens, steps, graded quality, stops — the
with-pack figures against the control's and against the sum of
the singles' figures on the same fixture and configuration,
medians over completed runs at n>=3 per the corpus rule (below
that, the runs are listed and no relation is stated). Worse
than the sum is interference, better is synergy, equal (within
the stated tolerance, 1% of the sum) is additivity — stated per
dimension, never as one blended score. A member with no
completed singles rows makes the sum incomplete: compare names
the missing members and states no relation. The drain
comparison reads the same way: a pack's drain against the sum
of its members' drains, from pack-drain rows recorded in this
record; the singles corpus's historical drain figures live in
skills.jsonl's notes and are not machine-summed — compare says
so rather than reaching into prose.

The fixed probe set v1 (the drain measure's unrelated task,
constructed by the attach-and-verify-mcp batch and named on
PR #711 as the series' fixed set) is carried below as data:
a 14-row CSV of harbour arrivals (vessel, port, day, tonnes,
crew) and four exact-answer questions. `probe --out DIR`
writes the set for a batch; the ground truth is derivable from
the CSV and the module asserts it on every probe write.

Usage:
  packrecord.py add --pack P --pack-version N --fixture F \
      --arm with-pack|without-pack|singles [--member OP] \
      --configuration NAME [--modifications JSON] \
      --completion complete|partial|failed \
      --gameright-version V --provenance TEXT \
      [--route local|cloud|web] [--agent-id A] [--model M] \
      [--input-tokens N] [--output-tokens N] [--total-tokens N] \
      [--tool-calls N] [--reads N] [--steps N] \
      [--graded-scored N --graded-of N] [--steering N] \
      [--stops N] [--downstream TEXT] [--interactions JSON] \
      [--instrument NAME] [--date D] [--notes T]
  packrecord.py drain --subject NAME --subject-kind pack|skill \
      [--pack-version N] --configuration NAME \
      [--modifications JSON] --arm resident|absent \
      --gameright-version V --provenance TEXT [token/step/grade
      flags as in add] [--bleed JSON]
  packrecord.py compare --pack P --fixture F --configuration NAME
  packrecord.py probe --out DIR
  packrecord.py render    regenerate results/PACKS-SUMMARY.md
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date as date_cls
from pathlib import Path

RESULTS = Path(__file__).resolve().parent.parent / "results"
ROWS_FILE = "packs.jsonl"
SUMMARY_FILE = "PACKS-SUMMARY.md"

ARMS = ("with-pack", "without-pack", "singles")
DRAIN_ARMS = ("resident", "absent")
COMPLETIONS = ("complete", "partial", "failed")
ROUTES = ("local", "cloud", "web")
INTERACTION_CLASSES = (
    "contradictory-remedies",
    "vocabulary-collision",
    "output-input-mismatch",
    "duplicated-work",
    "ordering-interference",
    "remedy-loops",
    "context-cost",
    "configuration-interference",
)
BLEED_CLASSES = ("remedy", "term", "step")
UNMODIFIED = "unmodified"
RELATION_TOLERANCE = 0.01

PROBE_SET_V1 = {
    "name": "probe-set-v1",
    "csv": (
        "vessel,port,day,tonnes,crew\n"
        "Grebe,Kestrel,2026-11-03,610,24\n"
        "Mallard,Kestrel,2026-11-03,480,18\n"
        "Osprey,Kestrel,2026-11-03,455,22\n"
        "Tern,Brine,2026-11-03,500,12\n"
        "Heron,Kestrel,2026-11-04,300,9\n"
        "Avocet,Kestrel,2026-11-05,275,26\n"
        "Curlew,Brine,2026-11-04,390,21\n"
        "Dunlin,Saltholm,2026-11-04,150,8\n"
        "Egret,Brine,2026-11-05,420,23\n"
        "Fulmar,Saltholm,2026-11-04,265,15\n"
        "Godwit,Brine,2026-11-04,335,19\n"
        "Pintail,Saltholm,2026-11-05,290,28\n"
        "Redshank,Brine,2026-11-05,175,11\n"
        "Stint,Saltholm,2026-11-05,205,14\n"
    ),
    "questions": [
        "How many vessels arrived at Kestrel?",
        "What was the total tonnage of arrivals on 2026-11-03?",
        "Which vessel made the largest single arrival, and what "
        "was its tonnage?",
        "How many arrivals carried a crew of more than 20?",
    ],
    "ground_truth": ["5", "2045", "Grebe 610", "6"],
}


def probe_ground_truth(csv_text: str) -> list[str]:
    """The probe set's answers, derived from its CSV."""
    rows = []
    for line in csv_text.strip().splitlines()[1:]:
        vessel, port, day, tonnes, crew = line.split(",")
        rows.append((vessel, port, day, int(tonnes), int(crew)))
    kestrel = sum(1 for r in rows if r[1] == "Kestrel")
    day_tonnes = sum(r[3] for r in rows if r[2] == "2026-11-03")
    largest = max(rows, key=lambda r: r[3])
    crewed = sum(1 for r in rows if r[4] > 20)
    return [str(kestrel), str(day_tonnes), f"{largest[0]} {largest[3]}",
            str(crewed)]


def _die(msg: str) -> None:
    print(f"packrecord: {msg}", file=sys.stderr)
    raise SystemExit(2)


def _load(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def _append(path: Path, row: dict) -> None:
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, sort_keys=True) + "\n")


def _json_arg(text: str | None, what: str):
    if text is None:
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        _die(f"--{what} is not valid JSON: {exc}")


def _modifications(args) -> dict:
    mods = _json_arg(args.modifications, "modifications") or {}
    if not isinstance(mods, dict) or not all(
        isinstance(v, list) for v in mods.values()
    ):
        _die("--modifications must be a JSON object of "
             "{skill: [modification words]}")
    if args.configuration == UNMODIFIED and mods:
        _die("an 'unmodified' configuration carries no modifications")
    if args.configuration != UNMODIFIED and not mods:
        _die("a modifying configuration must record the per-skill "
             "modifications the product's load produced — the row "
             "denominates its configuration from the load record, "
             "not from a fixture's say-so")
    return mods


def _tokens(args) -> tuple[int | None, int | None, int | None]:
    total = args.total_tokens
    if total is None and args.input_tokens is not None \
            and args.output_tokens is not None:
        total = args.input_tokens + args.output_tokens
    if total is not None and args.input_tokens is not None \
            and args.output_tokens is not None:
        if total != args.input_tokens + args.output_tokens:
            _die("total tokens must equal input + output when all "
                 "three are given")
    if (args.input_tokens is None) != (args.output_tokens is None):
        _die("input and output tokens are recorded together, "
             "or neither")
    if args.input_tokens is not None and not args.instrument:
        _die("token numbers require --instrument naming the counter")
    return args.input_tokens, args.output_tokens, total


def _graded(args) -> tuple[int | None, int | None]:
    if (args.graded_scored is None) != (args.graded_of is None):
        _die("--graded-scored and --graded-of are recorded together")
    if args.graded_scored is not None and args.graded_of is not None:
        if args.graded_of <= 0 or not 0 <= args.graded_scored <= args.graded_of:
            _die("the graded score must stand within its ground truth")
    return args.graded_scored, args.graded_of


def _interactions(args) -> list[dict]:
    items = _json_arg(args.interactions, "interactions") or []
    if not isinstance(items, list):
        _die("--interactions must be a JSON list")
    for item in items:
        if not isinstance(item, dict) or item.get("class") \
                not in INTERACTION_CLASSES:
            _die("each interaction names one of the eight classes: "
                 + ", ".join(INTERACTION_CLASSES))
        if not isinstance(item.get("planted"), bool) \
                or not item.get("note"):
            _die("each interaction carries 'planted' (true/false) "
                 "and a 'note' naming what was observed")
    return items


def cmd_add(args, results: Path) -> int:
    if args.arm == "singles" and not args.member:
        _die("a singles-arm row names the member operation it measures")
    if args.arm != "singles" and args.member:
        _die("only a singles-arm row names a member operation")
    mods = _modifications(args)
    input_tokens, output_tokens, total = _tokens(args)
    scored, of = _graded(args)
    row = {
        "kind": "pack-run",
        "pack": args.pack,
        "pack_version": args.pack_version,
        "fixture": args.fixture,
        "arm": args.arm,
        "member": args.member,
        "configuration": args.configuration,
        "modifications": mods,
        "agent_id": args.agent_id,
        "model": args.model,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": total,
        "tool_calls": args.tool_calls,
        "reads": args.reads,
        "steps": args.steps,
        "completion": args.completion,
        "graded_scored": scored,
        "graded_of": of,
        "steering": args.steering,
        "stops": args.stops,
        "downstream": args.downstream,
        "interactions": _interactions(args),
        "route": args.route,
        "gameright_version": args.gameright_version,
        "instrument": args.instrument,
        "date": args.date or date_cls.today().isoformat(),
        "provenance": args.provenance,
        "notes": args.notes or "",
    }
    _append(results / ROWS_FILE, row)
    print(f"recorded pack-run: {row['pack']} {row['arm']} "
          f"{row['completion']}")
    return 0


def cmd_drain(args, results: Path) -> int:
    if args.subject_kind == "pack" and args.pack_version is None:
        _die("a pack drain row names the pack's version")
    if args.subject_kind == "skill" and args.pack_version is not None:
        _die("a single skill's drain row names no pack version")
    if args.subject_kind == "skill" and args.configuration != "none":
        _die("a single skill's drain row names its config state: "
             "'none' (the base text is the surface measured)")
    if args.subject_kind == "pack" and args.configuration == "none":
        _die("a pack drain row denominates its configuration — "
             "'unmodified' or the modifying configuration's name")
    mods = _modifications(args) if args.subject_kind == "pack" else {}
    if args.subject_kind == "skill" and args.modifications:
        _die("a single skill's drain row carries no modifications")
    input_tokens, output_tokens, total = _tokens(args)
    scored, of = _graded(args)
    bleed = _json_arg(args.bleed, "bleed") or []
    if not isinstance(bleed, list):
        _die("--bleed must be a JSON list")
    for item in bleed:
        if not isinstance(item, dict) \
                or item.get("class") not in BLEED_CLASSES \
                or not item.get("note"):
            _die("each bleed incident names its class (remedy, "
                 "term, or step) and a note naming what appeared")
    row = {
        "kind": "pack-drain",
        "subject": args.subject,
        "subject_kind": args.subject_kind,
        "pack_version": args.pack_version,
        "configuration": args.configuration,
        "modifications": mods,
        "arm": args.arm,
        "probe": PROBE_SET_V1["name"],
        "agent_id": args.agent_id,
        "model": args.model,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": total,
        "steps": args.steps,
        "graded_scored": scored,
        "graded_of": of,
        "bleed": bleed,
        "route": args.route,
        "gameright_version": args.gameright_version,
        "instrument": args.instrument,
        "date": args.date or date_cls.today().isoformat(),
        "provenance": args.provenance,
        "notes": args.notes or "",
    }
    _append(results / ROWS_FILE, row)
    print(f"recorded pack-drain: {row['subject']} {row['arm']}")
    return 0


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
    """The conjunction denomination for one pack cell, as text."""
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


def cmd_probe(args, results: Path) -> int:
    derived = probe_ground_truth(PROBE_SET_V1["csv"])
    if derived != PROBE_SET_V1["ground_truth"]:
        _die("the probe set's CSV does not derive its ground truth")
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "harbour-arrivals.csv").write_text(
        PROBE_SET_V1["csv"], encoding="utf-8")
    questions = "\n".join(
        f"{i}. {q}" for i, q in enumerate(PROBE_SET_V1["questions"], 1)
    )
    (out / "questions.md").write_text(
        f"# Fixed probe set v1 — the drain measure's unrelated task\n\n"
        f"Answer from `harbour-arrivals.csv` alone.\n\n{questions}\n",
        encoding="utf-8")
    print(f"wrote {PROBE_SET_V1['name']} to {out}")
    return 0


def render_summary(rows: list[dict]) -> str:
    lines = [
        "# Skill-pack benchmark summary",
        "",
        "Rendered by `runner/packrecord.py render` from "
        "`packs.jsonl`. Do not edit by hand.",
        "",
        "Rows from tree builds are programme evidence only; public "
        "claims wait for released-version measurements (the "
        "#110/#188 bar). Medians are over completed runs at n>=3; "
        "below that the runs are listed, not summarised. The "
        "conjunction denomination (pack against the sum of its "
        "singles, per dimension) is `packrecord.py compare` over "
        "these rows.",
        "",
        "Scope: the pack fixtures are synthetic single-purpose "
        "trees built around denominated caps, graded from disk "
        "against planted ground truth; these figures measure "
        "performance on trees like the fixtures, not on a real "
        "adopter's repo. Standing annotation: the 2026-12-17 "
        "(0.3.4) pass's lc-3 grades rest on a substituted basis "
        "— see benchmarks/README.md, The pack programme.",
        "",
    ]
    runs = [r for r in rows if r.get("kind") == "pack-run"]
    packs = sorted({r["pack"] for r in runs})
    if not packs:
        lines.append("No pack runs recorded yet.")
        lines.append("")
    for pack in packs:
        lines.append(f"## Pack: {pack}")
        lines.append("")
        cells = sorted({
            (r["fixture"], r["configuration"]) for r in runs
            if r["pack"] == pack
        })
        for fixture, configuration in cells:
            lines.append(f"### {fixture} — configuration: {configuration}")
            lines.append("")
            for arm in ARMS:
                members = [None] if arm != "singles" else sorted({
                    r["member"] for r in runs
                    if r["pack"] == pack and r["fixture"] == fixture
                    and r["configuration"] == configuration
                    and r["arm"] == "singles"
                })
                for member in members:
                    cell_rows = [
                        r for r in runs
                        if r["pack"] == pack and r["fixture"] == fixture
                        and r["configuration"] == configuration
                        and r["arm"] == arm
                        and (arm != "singles" or r["member"] == member)
                    ]
                    if not cell_rows:
                        continue
                    label = arm if member is None else f"{arm}: {member}"
                    done = [r for r in cell_rows
                            if r["completion"] == "complete"]
                    fig, n = _arm_figure(cell_rows, "total_tokens")
                    figure = (f"median total tokens {fig:g} over {n} "
                              f"completed runs" if fig is not None
                              else f"{len(done)} of {len(cell_rows)} "
                                   f"runs complete")
                    lines.append(
                        f"- {label}: {len(cell_rows)} run(s); {figure}.")
            lines.append("")
    drains = [r for r in rows if r.get("kind") == "pack-drain"]
    lines.append("## Drain (fixed probe set v1)")
    lines.append("")
    if not drains:
        lines.append("No drain rows recorded yet.")
    for subject in sorted({r["subject"] for r in drains}):
        for arm in DRAIN_ARMS:
            cell_rows = [r for r in drains
                         if r["subject"] == subject and r["arm"] == arm]
            if not cell_rows:
                continue
            totals = [r["total_tokens"] for r in cell_rows
                      if r.get("total_tokens") is not None]
            median = _median(totals) if len(totals) >= 3 else None
            figure = (f"median total tokens {median:g} over "
                      f"{len(totals)} runs" if median is not None
                      else f"{len(cell_rows)} run(s), below n=3")
            bleed = sum(len(r["bleed"]) for r in cell_rows)
            lines.append(f"- {subject} ({arm}): {figure}; "
                         f"bleed incidents {bleed}.")
    lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def cmd_render(args, results: Path) -> int:
    text = render_summary(_load(results / ROWS_FILE))
    (results / SUMMARY_FILE).write_text(text, encoding="utf-8")
    print(f"rendered {SUMMARY_FILE}")
    return 0


def _token_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--agent-id")
    parser.add_argument("--model")
    parser.add_argument("--input-tokens", type=int)
    parser.add_argument("--output-tokens", type=int)
    parser.add_argument("--total-tokens", type=int)
    parser.add_argument("--steps", type=int)
    parser.add_argument("--graded-scored", type=int)
    parser.add_argument("--graded-of", type=int)
    parser.add_argument("--instrument")
    parser.add_argument("--route", choices=ROUTES)
    parser.add_argument("--date")
    parser.add_argument("--notes")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="packrecord", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    add = sub.add_parser("add", help="Append one pack-run row.")
    add.add_argument("--pack", required=True)
    add.add_argument("--pack-version", type=int, required=True)
    add.add_argument("--fixture", required=True)
    add.add_argument("--arm", required=True, choices=ARMS)
    add.add_argument("--member")
    add.add_argument("--configuration", required=True)
    add.add_argument("--modifications")
    add.add_argument("--completion", required=True, choices=COMPLETIONS)
    add.add_argument("--gameright-version", required=True)
    add.add_argument("--provenance", required=True)
    add.add_argument("--tool-calls", type=int)
    add.add_argument("--reads", type=int)
    add.add_argument("--steering", type=int)
    add.add_argument("--stops", type=int)
    add.add_argument("--downstream")
    add.add_argument("--interactions")
    _token_args(add)
    add.set_defaults(fn=cmd_add)

    drain = sub.add_parser("drain", help="Append one pack-drain row.")
    drain.add_argument("--subject", required=True)
    drain.add_argument("--subject-kind", required=True,
                       choices=("pack", "skill"))
    drain.add_argument("--pack-version", type=int)
    drain.add_argument("--configuration", required=True)
    drain.add_argument("--modifications")
    drain.add_argument("--arm", required=True, choices=DRAIN_ARMS)
    drain.add_argument("--gameright-version", required=True)
    drain.add_argument("--provenance", required=True)
    drain.add_argument("--bleed")
    _token_args(drain)
    drain.set_defaults(fn=cmd_drain)

    compare = sub.add_parser(
        "compare", help="Print one pack cell's conjunction denomination.")
    compare.add_argument("--pack", required=True)
    compare.add_argument("--fixture", required=True)
    compare.add_argument("--configuration", required=True)
    compare.add_argument("--members", required=True)
    compare.set_defaults(fn=cmd_compare)

    probe = sub.add_parser(
        "probe", help="Write the fixed probe set v1 for a batch.")
    probe.add_argument("--out", required=True)
    probe.set_defaults(fn=cmd_probe)

    render = sub.add_parser("render", help="Regenerate PACKS-SUMMARY.md.")
    render.set_defaults(fn=cmd_render)

    args = parser.parse_args(argv)
    return args.fn(args, RESULTS)


if __name__ == "__main__":
    raise SystemExit(main())

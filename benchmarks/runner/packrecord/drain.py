from __future__ import annotations
from datetime import date as date_cls
from pathlib import Path
from .rows import BLEED_CLASSES, ROWS_FILE, _append, _die, _graded, _json_arg, _modifications, _tokens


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


def cmd_drain(args, results: Path) -> int:
    if args.subject_kind == "pack" and args.pack_version is None:
        _die("a pack drain row names the pack's version")
    if args.subject_kind == "skill" and args.pack_version is not None:
        _die("a single skill's drain row names no pack version")
    if args.subject_kind == "skill" and args.configuration != "none":
        _die("a single skill's drain row names its config state: "
             "'none' (the base text is the surface measured)")
    if args.subject_kind == "pack" and args.configuration == "none":
        _die("a pack drain row states its configuration — "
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

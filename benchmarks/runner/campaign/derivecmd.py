from __future__ import annotations
import json
import sys
from pathlib import Path
from .cells import _fail, _load_declaration, expand_cells
from .derive import derive


def _parse_cell_map(pairs, flag: str, values=None) -> dict:
    """--note / --verdict pairs in <cell>=<value> form."""
    out = {}
    for pair in pairs or []:
        key, sep, value = pair.partition("=")
        if not sep or not key.strip() or not value:
            raise ValueError(f"{flag} takes <cell>=<value> pairs, "
                             f"got {pair!r}")
        if values is not None and value not in values:
            raise ValueError(f"{flag} for cell {key} takes one of "
                             f"{sorted(values)}, got {value!r}")
        out[key.strip()] = value
    return out


def cmd_derive(args) -> int:
    staged_root = Path(args.staged_root)
    if not staged_root.is_dir():
        return _fail(f"no staged root at {staged_root} — the "
                     f"derivation reads the campaign's staged "
                     f"root; name the root the campaign staged "
                     f"under")
    try:
        declaration = _load_declaration(args.campaign)
        cells = expand_cells(declaration)
        notes = _parse_cell_map(args.note, "--note")
        verdicts = _parse_cell_map(args.verdict, "--verdict",
                                   values=("yes", "no"))
        if args.notes:
            file_notes = json.loads(
                Path(args.notes).read_text(encoding="utf-8"))
            if not isinstance(file_notes, dict):
                raise ValueError("the notes file is not a JSON "
                                 "object mapping cell -> note")
            for key, value in file_notes.items():
                if not isinstance(value, str):
                    raise ValueError(f"the note for cell {key} is "
                                     f"not text")
                notes.setdefault(key, value)
    except (OSError, ValueError) as exc:
        return _fail(str(exc))
    known = {c["cell"] for c in cells}
    for flag, mapping in (("--note", notes), ("--verdict", verdicts)):
        for key in mapping:
            if key not in known:
                return _fail(f"{flag} names cell {key}, which the "
                             f"declaration does not declare — the "
                             f"note or verdict would ride on no "
                             f"cell; declare the cell or drop the "
                             f"{flag}")
    rows_path = Path(args.rows) if args.rows else \
        staged_root / "campaign-rows.jsonl"
    work_root = Path(args.work_root) if args.work_root else None
    record = derive(staged_root, declaration, notes, verdicts,
                    record=bool(args.record), rows_path=rows_path,
                    work_root=work_root)
    text = json.dumps(record, indent=2, sort_keys=True) + "\n"
    counts = record["counts"]
    summary = (f"campaign: {record['subject']} at "
               f"{record['gameright_version']} — "
               f"{counts['complete']} complete, "
               f"{counts['started_unfinished']} started-unfinished, "
               f"{counts['not_started']} not started, "
               f"{counts['gaps']} gap(s), "
               f"{counts['rows_appended']} row(s) appended, "
               f"isolation {counts['isolation_pass']} pass / "
               f"{counts['isolation_fail']} fail / "
               f"{counts['isolation_unverified']} unverified")
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"{summary} — record at {args.out}")
    else:
        print(summary, file=sys.stderr)
        sys.stdout.write(text)
    return 0

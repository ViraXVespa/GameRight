from __future__ import annotations
import json
import sys
from pathlib import Path
import recordvalidate


ARMS = recordvalidate.ARMS + recordvalidate.BOOT_ARMS


PROMPTS = recordvalidate.PROMPTS


BATTERIES = recordvalidate.BATTERIES


STATE_NOT_STARTED = "not-started"


STATE_UNFINISHED = "started-unfinished"


STATE_COMPLETE = "complete"


def _fail(msg: str) -> int:
    print(f"campaign: FAIL: {msg}", file=sys.stderr)
    return 1


def cell_key(arm: str, prompt: str, run: int) -> str:
    return f"{arm}/{prompt}/run-{run}"


def expand_cells(declaration: dict) -> list[dict]:
    """The declaration's matrix, expanded to one dict per cell.

    Raises ValueError in plain words on any shape the record's
    own vocabulary refuses — a declaration the recorder would
    refuse rows for is refused here, before any derivation."""
    subject = declaration.get("subject")
    if not isinstance(subject, str) or not subject:
        raise ValueError("the campaign declaration names no subject")
    if not declaration.get("gameright_version"):
        raise ValueError("the campaign declaration names no "
                         "gameright_version — the version the "
                         "campaign's cells ran at is a declared "
                         "fact of the campaign, not a derivation")
    raw = declaration.get("cells")
    if not isinstance(raw, list) or not raw:
        raise ValueError("the campaign declaration names no cells")
    cells = []
    seen = set()
    for entry in raw:
        if not isinstance(entry, dict):
            raise ValueError(f"campaign cell entry is not an object: "
                             f"{entry!r}")
        arm, prompt = entry.get("arm"), entry.get("prompt")
        runs, battery = entry.get("runs"), entry.get("battery")
        if arm not in ARMS:
            raise ValueError(f"campaign cell names arm {arm!r}, "
                             f"outside the record's vocabulary {ARMS}")
        if prompt not in PROMPTS:
            raise ValueError(f"campaign cell names prompt {prompt!r}, "
                             f"outside the record's vocabulary {PROMPTS}")
        if battery is not None and battery not in BATTERIES:
            raise ValueError(f"campaign cell names battery {battery!r}, "
                             f"outside the record's vocabulary "
                             f"{BATTERIES}")
        if arm == "with-boot" and not battery:
            raise ValueError("arm with-boot is a battery arm — its "
                             "cells name --battery boot-context in "
                             "the declaration, as the recorder's "
                             "contract requires")
        if battery and arm not in recordvalidate.BOOT_ARMS:
            raise ValueError(f"battery cells run arms "
                             f"{recordvalidate.BOOT_ARMS}, got {arm!r}")
        if not isinstance(runs, int) or isinstance(runs, bool) or runs < 1:
            raise ValueError(f"campaign cell {arm}/{prompt} names runs "
                             f"{runs!r} — a positive replicate count "
                             f"is required")
        for n in range(1, runs + 1):
            key = cell_key(arm, prompt, n)
            if key in seen:
                raise ValueError(f"campaign cell {key} is declared "
                                 f"twice — the matrix names each cell "
                                 f"once")
            seen.add(key)
            cell = {"cell": key, "arm": arm, "prompt": prompt, "run": n}
            if battery:
                cell["battery"] = battery
            cells.append(cell)
    return cells


def _load_declaration(path) -> dict:
    """The campaign declaration, read once for every command
    that takes one. Raises ValueError in plain words."""
    try:
        declaration = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError(f"the campaign declaration at {path} "
                         f"cannot be read ({exc})")
    if not isinstance(declaration, dict):
        raise ValueError("the campaign declaration is not a JSON "
                         "object")
    return declaration

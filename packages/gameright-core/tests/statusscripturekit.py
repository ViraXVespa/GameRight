import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))







NOW = datetime(2026, 12, 15, 8, 0, 0, tzinfo=timezone.utc)


NOTE_1209 = """\
# 2026-12-09

- 04:41 CST — the seven rulings, main chat. On stale
  guidance she said: "Ignore it. It may be stale by
  this point in time, anyway." On the plan she said:
  "I approve the plan."
"""


NOTE_1210 = """\
# 2026-12-10

- 09:12 CST — on branch protection she said: "Not
  until it's ready for it, that's for damn sure."
"""


NOTE_1208 = """\
# 2026-12-08

- 21:03 CST — the studio call, main chat: "Switch to
  a hard delete — old UI removed wholesale, rebuild
  as one cutover" — recorded at the time.
"""


NOTE_1213 = """\
# 2026-12-13

- 06:35 CST — #1886, on the artefact wording: "Yeah,
  I want it edited so it works properly. My words
  were never meant to be locked. They were just a
  suggestion for you to use as a baseline."
"""


DECISIONS_TRUNCATED = """\
# Open decisions — the house's register

## Decided 2026-12-09 04:41 (Vira, main chat — all seven presented items)

- **Stale guidance (DD #201):** on the stale
  instructions standing in an old note, her word
  was "Ignore it." — recorded at the time.
"""


DECISIONS_CLEAN = """\
# Open decisions — the house's register

## Decided 2026-12-08 (Vira, main chat)

1. **Studio rebuild (DD #139):** "Switch to a hard
   delete — old UI removed wholesale, rebuild as
   one cutover" (recorded in
   file:memory/2026-12-08.md).
"""


GATES_MIXED = """\
# Approval Gates — the live registry

## G-2 · The gift PR
- **Held work:** preparing and sending the adopted
  tree upstream.
- **Gate:** her word at send time (Vira,
  2026-12-10).
- **State:** WAITING.

## G-4 · Branch protection
- **Held work:** turning on branch protection.
- **Her word:** "Not until it's ready for it,
  that's for damn sure." (Vira, 2026-12-10)
- **State:** WAITING.

## G-6 · The public push
- **Held work:** the public push.
- *Record form: house gloss only — no verbatim of
  the underlying ruling is preserved in this
  record.*
- **State:** WAITING.

## G-9 · A struck gate
- **Held work:** nothing; the gate is spent.
- **Her word:** "Ship it on Friday." (Vira,
  2026-12-09)
- **State:** RELEASED.
"""


GATES_REMOVED = """\
# Approval Gates — the live registry

## Removed gates

**G-9 — removed 2026-12-09 05:32 CST (no gate on the republication).**
- Her ruling (main chat, 2026-12-09 05:32 CST,
  verbatim): "I approve the plan."
- The republication is **not gated**: this record
  stands only as the removal record.
"""


MEMORY_DROPPED_HEAD = """\
# MEMORY.md

## Her rulings that bind everything
- **Her words are a baseline, never a lock:**
  "My words were never meant to be locked. They
  were just a suggestion for you to use as a
  baseline." (Vira, 2026-12-13 06:35 CST)
"""


def _tree(case: unittest.TestCase) -> Path:
    tmp = tempfile.TemporaryDirectory()
    case.addCleanup(tmp.cleanup)
    root = Path(tmp.name)
    (root / "memory").mkdir()
    return root


def _write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.write_text(text, encoding="utf-8")
    return path

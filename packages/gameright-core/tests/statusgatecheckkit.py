import sys
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))







NOW = datetime(2026, 12, 17, 12, 0, 0, tzinfo=timezone.utc)


SCOPED = """\
# Approval Gates — a synthetic registry

## G-1 · The harbour festival poster
- **Held work:** printing the festival poster.
- **Gate:** the harbour committee's approval of the final proof.
- **Releases on:** the committee's recorded approval of the proof.
- **Scope:** print, poster
- **State:** WAITING.

## G-2 · The lighthouse tour
- **Held work:** opening the lighthouse to tours.
- **Gate:** the keeper's inspection.
- **Releases on:** the keeper's signed inspection note.
- **Scope:** tours, lighthouse
- **State:** WAITING.
"""


UNSCOPED = """\
# Approval Gates — a synthetic registry

## G-1 · The harbour festival poster
- **Held work:** printing the festival poster.
- **Gate:** the harbour committee's approval of the final proof.
- **State:** WAITING.
"""


RELEASED = """\
# Approval Gates — a synthetic registry

## G-1 · The harbour festival poster
- **Held work:** printing the festival poster.
- **Gate:** the harbour committee's approval of the final proof.
- **Scope:** print, poster
- **State:** RELEASED — the committee approved the proof
  on 2026-12-10 (recorded in the harbour log, #12).
"""


RELEASED_UNCITED = """\
# Approval Gates — a synthetic registry

## G-1 · The harbour festival poster
- **Held work:** printing the festival poster.
- **Gate:** the harbour committee's approval of the final proof.
- **Scope:** print, poster
- **State:** RELEASED — the committee approved it, someone said.
"""


OVERRIDDEN = """\
# Approval Gates — a synthetic registry

## G-1 · The harbour festival poster
- **Held work:** printing the festival poster.
- **Gate:** the harbour committee's approval of the final proof.
- **Scope:** print, poster
- **State:** WAITING.
- **Override:** the chair's word of 2026-12-11 (harbour log
  entry #9) releases this gate for the winter-market signal.
"""


OVERRIDE_UNCITED = """\
# Approval Gates — a synthetic registry

## G-1 · The harbour festival poster
- **Held work:** printing the festival poster.
- **Gate:** the harbour committee's approval of the final proof.
- **Scope:** print, poster
- **State:** WAITING.
- **Override:** the chair said this one could go.
"""


ODD_STATE = """\
# Approval Gates — a synthetic registry

## G-1 · The harbour festival poster
- **Held work:** printing the festival poster.
- **Gate:** the harbour committee's approval of the final proof.
- **Scope:** print, poster
- **State:** PENDING, probably.
"""


def write_registry(root: Path, text: str, name: str = "gates.md") -> Path:
    path = root / name
    path.write_text(text, encoding="utf-8")
    return path

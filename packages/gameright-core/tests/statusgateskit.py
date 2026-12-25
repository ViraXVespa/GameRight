import sys
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))







NOW = datetime(2026, 12, 13, 22, 0, 0, tzinfo=timezone.utc)


SOUND = """\
# Approval Gates — the live registry

State vocabulary: WAITING (gate in force, work undone) ·
RELEASED (releasing event on record, with citation) ·
PARKED (held by her word until she calls the moment).

---

## G-1 · The trailer shoot
- **Held work:** the reveal trailer's shoot.
- **Gate:** the Author's certification of the live build.
- **Releases on:** her certification of the live build.
- **State:** WAITING.

## G-2 · The gift PR
- **Held work:** preparing and sending the adopted tree upstream.
- **Gates (two, both required):** (a) STRENGTH — the results
  show a decisive advantage; (b) SAY-SO — her explicit word
  at send time.
- **State:** WAITING — neither gate has released.

## G-3 · The parked scrub
- **Held work:** the history rewrite itself.
- **Gate:** her call of a good moment.
- **State:** PARKED. Local record only.
"""


RELEASED_CITED = """\
## G-1 · The finished thing
- **Held work:** the finished thing's send.
- **Gate:** the Author's word.
- **State:** RELEASED — her ruling, 2026-12-13, on #518.
"""


RELEASED_CITED_URL = """\
## G-1 · The finished thing
- **Held work:** the finished thing's send.
- **Gate:** the Author's word.
- **State:** RELEASED — recorded 2026-12-13 at
  https://example.invalid/record.
"""


RELEASED_UNCITED = """\
## G-1 · The finished thing
- **Held work:** the finished thing's send.
- **Gate:** the Author's word.
- **State:** RELEASED — a desk reported it complete.
"""


RELEASED_DATE_ONLY = """\
## G-1 · The finished thing
- **Held work:** the finished thing's send.
- **Gate:** the Author's word.
- **State:** RELEASED — on 2026-12-13, per the desk.
"""


def write_registry(root: Path, text: str, name: str = "gates.md") -> Path:
    path = root / name
    path.write_text(text, encoding="utf-8")
    return path


def write_config(root: Path, text: str) -> None:
    design = root / "design"
    design.mkdir(parents=True, exist_ok=True)
    (design / "status.yaml").write_text(text, encoding="utf-8")

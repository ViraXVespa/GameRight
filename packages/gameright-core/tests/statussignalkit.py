import sys
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core.statussignal import run_signal






NOW = datetime(2026, 12, 13, 23, 0, 0, tzinfo=timezone.utc)


WAITING = """\
## G-1 · The trailer shoot
- **Held work:** the theoviralogy reveal trailer's shoot
  itself.
- **Gate:** the Author's certification of the current
  playback build.
- **Releases on:** her certification of the current
  playback build, recorded on this entry.
- **State:** WAITING — her verdicts on the playback
  rounds are still negative; certification outstanding.

## G-2 · The gift PR
- **Held work:** preparing and sending the adopted tree
  upstream.
- **Gate:** her explicit word at send time.
- **State:** WAITING — neither gate has released.
"""


RELEASED = """\
## G-1 · The finished thing
- **Held work:** the finished thing's send.
- **Gate:** the Author's word.
- **State:** RELEASED — her ruling, 2026-12-13, on #526.
"""


OVERRIDDEN = """\
## G-1 · The trailer shoot
- **Held work:** the reveal trailer's shoot itself.
- **Gate:** the Author's certification.
- **State:** WAITING — certification outstanding.
- **Override:** her word, 2026-12-13, on #526 — shoot
  this once despite the gate.
"""


UNCITED_OVERRIDE = """\
## G-1 · The trailer shoot
- **Held work:** the reveal trailer's shoot itself.
- **Gate:** the Author's certification.
- **State:** WAITING.
- **Override:** she said go, trust me.
"""


UNCITED_RELEASE = """\
## G-1 · The finished thing
- **Held work:** the finished thing's send.
- **Gate:** the Author's word.
- **State:** RELEASED — a desk reported it complete.
"""


def write_registry(root: Path, text: str, name="gates.md") -> Path:
    path = root / name
    path.write_text(text, encoding="utf-8")
    return path


def run(root, text, kind="shoot", work="trailer shoot", mode="binding"):
    path = write_registry(Path(root), text)
    return run_signal(path, kind, work, mode, now=NOW)

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))







NOW = datetime(2026, 12, 17, 12, 0, 0, tzinfo=timezone.utc)


def registry_specimen() -> str:
    """19 entries, 50 receipts in all, one entry that
    armed never and fired never (the issue's specimen)."""
    counts = [3] * 10 + [2] * 6 + [4] * 2
    entries = []
    for index, count in enumerate(counts):
        entries.append(
            {
                "name": f"mechanism-{index}",
                "receipts": [f"receipt-{n}" for n in range(count)],
                "fired": 1,
            }
        )
    entries.append({"name": "dormant", "receipts": [], "fired": 0})
    return json.dumps({"entries": entries}, indent=1)


TALLY = """\
# Sittings record

| Pass | Fired | Held |
| --- | --- | --- |
| 1 | 12 | 3 |
| 2 | 7 | 2 |

Fired pairs: 19
Total receipts: 50 (30 + 20)
"""


HEADLINE_OFF = """\
# Filing summary

Fired pairs: 20 (10 + 8)
"""


def write(root: Path, name: str, text: str) -> Path:
    path = root / name
    path.write_text(text, encoding="utf-8")
    return path


def figures_by_name(figures):
    return {figure["name"]: figure["value"] for figure in figures}

from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))





R = "ViraXVespa/GameRight"


def _token_from_output(lines: list[str], agent: str) -> str:
    for line in lines:
        if line.strip().startswith(f"{agent}:"):
            return line.split(":", 1)[1].strip()
    raise AssertionError(f"no token line for {agent} in setup output")

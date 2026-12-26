from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))





DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"


def _declares(number):
    return (
        "The landed work.\n\n"
        f"**Successor declaration (§4.2):** #{number} "
        "(owner: GameRight, trigger: on-finish)\n")

from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))





DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"
RESTART_ENV = "GAMERIGHT_TEST_POSTGRES_RESTART_ARGV"

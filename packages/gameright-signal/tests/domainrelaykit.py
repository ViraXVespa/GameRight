from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))





DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"


DESK = "GameRight"


SEAT = "gr-1821-relay-seat"


SEAT2 = "gr-1821-relay-seat-2"


OTHER_DESK = "DepthDriver"


OTHER_SEAT = "dd-1821-seat"


MAIN = "Main Chat"

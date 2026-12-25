import hashlib
import hmac
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import watchserve, watchverdict




FIXTURES = Path(__file__).resolve().parent / "watch_fixtures"


SECRET = "test-watch-secret"  # test-only; never a real custody value


REPO, PR, SHA = "example/repo", 7, "aaa111"


def sign(body: bytes) -> str:
    return "sha256=" + hmac.new(SECRET.encode(), body, hashlib.sha256).hexdigest()


def fixture(name: str) -> list:
    return json.loads((FIXTURES / name).read_text())["events"]


def seeded() -> dict:
    state = watchverdict.new_state()
    watchverdict.register(state, REPO, PR, "test-desk", branch="feature")
    return state


def replay(state: dict, name: str) -> list:
    """Every delivery in a fixture, through the seam,
    each required to answer 200; returns all events."""
    fired = []
    for delivery in fixture(name):
        body = json.dumps(delivery["payload"]).encode()
        status, events, problem = watchserve.handle_delivery(
            state, SECRET, delivery["type"], body, sign(body)
        )
        assert status == 200, (name, status, problem)
        fired.extend(events)
    return fired

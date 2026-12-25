import hashlib
import hmac
import io
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from types import SimpleNamespace
from gameright.core import definitions, watch, watchserve, watchverdict
from gameright.core.contract import Reporter
from gameright.core.registry import Context, Registry




FIXTURES = Path(__file__).resolve().parent / "watch_fixtures"


SECRET = "test-watch-secret"  # test-only; never a real custody value


def sign(body: bytes) -> str:
    return "sha256=" + hmac.new(SECRET.encode(), body, hashlib.sha256).hexdigest()


def ctx_for(group: str, name: str, **args):
    registry = Registry()
    definitions.register(registry)
    command = registry.get(group, name)
    out = Reporter(io.StringIO())
    return Context(command, SimpleNamespace(**args), out, registry), out


def text(out) -> str:
    return "\n".join(out.buffered)

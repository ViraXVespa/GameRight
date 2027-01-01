from __future__ import annotations
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from .. import surfacecredential


#: The environment variable naming the surface's signal
#: deployment directory when it stands outside the
#: guided default place — the watch state path's own
#: idiom ($GAMERIGHT_WATCH_STATE): state the surface's
#: own stand-up sets, never a per-read choice.
DEPLOYMENT_ENV = "GAMERIGHT_SIGNAL_DEPLOYMENT"


#: The guided form's standing deployment directory name
#: (gameright.signal.setup's guided default, stated
#: here as the data fact it is — core never imports a
#: toolset).
DEPLOYMENT_DIR_NAME = "signal-deployment"


#: The enrollment probe's patience: long enough for a
#: local serve to answer its health route, short
#: enough that an unenrolled surface's read is not
#: held up by the asking.
_PROBE_TIMEOUT = 5


def _deployment_dir() -> Path:
    """The surface's signal deployment directory: the
    directory $GAMERIGHT_SIGNAL_DEPLOYMENT names, else
    the guided form's default place in the home
    directory."""
    named = os.environ.get(DEPLOYMENT_ENV, "").strip()
    if named:
        return Path(named).expanduser()
    return Path.home() / DEPLOYMENT_DIR_NAME


def _deployment_endpoint(directory: Path) -> str | None:
    """The serve URL a standing deployment declares, or
    None: deployment.json's host and port, read as data
    — no other field is read, and nothing read is
    printed. A directory without the file, an
    unreadable or misshapen file, or a file declaring
    no endpoint names no chain door: the surface's
    state does not stand enrolled."""
    try:
        config = json.loads(
            (directory / "deployment.json").read_text(encoding="utf-8")
        )
    except (OSError, ValueError):
        return None
    if not isinstance(config, dict):
        return None
    host = config.get("host")
    port = config.get("port")
    if isinstance(port, str) and port.isdigit():
        port = int(port)
    if not isinstance(host, str) or not host.strip():
        return None
    if isinstance(port, bool) or not isinstance(port, int):
        return None
    if not 0 < port < 65536:
        return None
    return f"http://{host.strip()}:{port}"


def _serve_answers(url: str) -> bool:
    """The enrollment probe: the chain's serve answers
    its health route with a JSON object. Any failure —
    unreachable, refused, unparseable — is the serve
    not standing at this read's moment, which is what
    not enrolled means to the derivation."""
    health = f"{url}/health"
    try:
        with surfacecredential.opener_for(health)(
            health, timeout=_PROBE_TIMEOUT
        ) as response:
            answer = json.loads(response.read())
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        return False
    return isinstance(answer, dict)


def derived_serve() -> str | None:
    """The surface's chain door, derived from its
    enrollment at this read's moment (issue #1812):
    the serve URL its standing deployment declares,
    where the deployment stands and its serve answers;
    None where the surface stands unenrolled. Derived
    fresh on every call — nothing is cached and
    nothing is configured, so a surface crossing
    enrollment changes its next read's door without a
    restart or a configuration act."""
    url = _deployment_endpoint(_deployment_dir())
    if url is None:
        return None
    return url if _serve_answers(url) else None

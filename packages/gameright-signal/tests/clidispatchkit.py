from __future__ import annotations
import io
import socket
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import cli  # noqa: E402




R = "ViraXVespa/GameRight"


def _run(argv: list[str], log_root: Path) -> tuple[int, str]:
    stream = io.StringIO()
    code = cli.main(argv, stream=stream, log_root=log_root)
    return code, stream.getvalue()


def _token_from_output(out: str, agent: str) -> str:
    for line in out.splitlines():
        if line.strip().startswith(f"{agent}:"):
            return line.split(":", 1)[1].strip()
    raise AssertionError(f"no token line for {agent} in CLI output")


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]

from __future__ import annotations
import importlib.util
import stat
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


RUNNER_PY = ROOT / "state" / "benchmarks" / "runner" / "runner.py"


SUBJECT = "microverse"  # the runner's table pins 0.2.5 for it


PIN = "0.2.5"


def _load_runner():
    spec = importlib.util.spec_from_file_location("benchmark_runner_env",
                                                  RUNNER_PY)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _evidence_bundle() -> dict:
    """A canned attach-evidence bundle in mcpprobe's shape, so the
    passing topology case can run check-env's MCP half without a
    real server."""
    return {
        "server_command": "gameright doc mcp",
        "server_name": "gameright",
        "server_version": PIN,
        "protocol_version": "2025-03-26",
        "catalog_count": 11,
        "surface_shape": "roots-actions",
        "call_tool": "gameright_doc",
        "call_op": "changelog",
        "call_arguments": {"op": "changelog", "action": "check"},
        "call_result": "RESULT PASS",
        "call_result_sha256": "0" * 64,
        "call_result_bytes": 11,
        "mechanism": "stdio direct attach",
    }


def _fake_cli(path: Path, version: str) -> Path:
    """A stand-in `gameright` executable answering --version."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "#!/bin/sh\n"
        f"if [ \"$1\" = \"--version\" ]; then echo 'gameright {version}'; "
        "exit 0; fi\n"
        "exit 0\n",
        encoding="utf-8",
    )
    path.chmod(path.stat().st_mode | stat.S_IEXEC)
    return path

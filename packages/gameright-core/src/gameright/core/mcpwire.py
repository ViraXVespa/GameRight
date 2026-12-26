"""The wire half of ``gameright doc mcp-verify``: one stdio
session with an MCP server, and the plain-words reading of its
answers.

The session follows the benchmark probe's shape
(``state/benchmarks/runner/mcpprobe.py``): spawn the server command,
send the fixed request set down stdin, close it, and collect the
JSON answers by id — lines that are not JSON (the server prints
its RESULT line after the session ends) are not protocol and are
skipped. The judgement over what the server answered lives in
:mod:`gameright.core.mcpjudge`; the command itself in
:mod:`gameright.core.mcpverify`.
"""

from __future__ import annotations

import json
import subprocess



import json
import shlex
import subprocess
import sys
from pathlib import Path

from . import __version__, generate, mcp
from .found import _root
from .registry import Context

_PROTOCOL_VERSION = "2024-11-05"
_TIMEOUT_SECONDS = 60

#: The dispatch probe: a read-class call, verified as one against
#: the registry's classification before it is ever dispatched —
#: a write-class call is never the probe (a refusal under the
#: read-only posture proves the posture, not the dispatch).
PROBE_ROOT = "gameright_doc"
PROBE_OP = "skills"


class _Refusal(Exception):
    """The surface cannot be read; the words say why, plainly."""


def _request(mid: int, method: str, params: dict | None = None) -> str:
    msg: dict = {"jsonrpc": "2.0", "id": mid, "method": method}
    if params is not None:
        msg["params"] = params
    return json.dumps(msg)


def _session(server_cmd: list[str], cwd: Path) -> dict[int, dict]:
    """One session with the server: send every request, close
    stdin, collect the responses by id.

    The server answers in order. Lines that are not JSON (the
    server prints its RESULT line after the session ends) are
    not protocol and are skipped — the benchmark probe's shape
    (state/benchmarks/runner/mcpprobe.py), kept beside it.
    """
    lines = [
        _request(
            1,
            "initialize",
            {
                "protocolVersion": _PROTOCOL_VERSION,
                "capabilities": {},
                "clientInfo": {"name": "gameright-mcp-verify", "version": "1"},
            },
        ),
        json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
        _request(2, "tools/list"),
        _request(
            3,
            "tools/call",
            {"name": generate.SERVER_ROOT, "arguments": {"op": "server_info"}},
        ),
        _request(
            4,
            "tools/call",
            {"name": generate.SERVER_ROOT, "arguments": {"op": "orient"}},
        ),
        _request(
            5,
            "tools/call",
            {"name": PROBE_ROOT, "arguments": {"op": PROBE_OP}},
        ),
    ]
    try:
        proc = subprocess.Popen(
            server_cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            cwd=cwd,
        )
    except OSError as exc:
        raise _Refusal(
            f"could not start the MCP server ({' '.join(server_cmd)}): {exc}"
        ) from exc
    try:
        out, _err = proc.communicate(
            "\n".join(lines) + "\n", timeout=_TIMEOUT_SECONDS
        )
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.communicate()
        raise _Refusal(
            f"the MCP server did not answer within {_TIMEOUT_SECONDS}s"
        ) from None
    responses: dict[int, dict] = {}
    for line in out.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            continue
        if isinstance(msg, dict) and isinstance(msg.get("id"), int):
            responses[msg["id"]] = msg
    return responses


def _result(responses: dict[int, dict], mid: int) -> dict | None:
    """One request's result object, or None when the request
    errored or was never answered — the caller names the leg
    that failed on its own item line, never silently."""
    msg = responses.get(mid)
    if msg is None or "error" in msg:
        return None
    result = msg.get("result")
    return result if isinstance(result, dict) else None


def _error_words(responses: dict[int, dict], mid: int) -> str:
    msg = responses.get(mid)
    if msg is None:
        return "the server never answered"
    error = msg.get("error") or {}
    return str(error.get("message", "the server answered with an error"))


def _call_text(result: dict | None) -> str:
    if not result:
        return ""
    content = result.get("content")
    if not isinstance(content, list) or not content:
        return ""
    first = content[0]
    if not isinstance(first, dict):
        return ""
    text = first.get("text")
    return text if isinstance(text, str) else ""


def _op_enum(tool: dict) -> list[str]:
    schema = tool.get("inputSchema") or {}
    properties = schema.get("properties") or {}
    op = properties.get("op") or {}
    enum = op.get("enum")
    return [str(name) for name in enum] if isinstance(enum, list) else []


def _catalogue_counts(tools: list) -> dict[str, int]:
    """{tool name: op count} from a tools/list-shaped catalogue —
    the shape both the served list and the tree's generated file
    carry, so one reader serves both sides of the comparison."""
    counts: dict[str, int] = {}
    for tool in tools:
        if isinstance(tool, dict) and isinstance(tool.get("name"), str):
            counts[tool["name"]] = len(_op_enum(tool))
    return counts


def _orient_counts(text: str) -> dict[str, int]:
    """{root: op count} from orient's no-root answer: one line
    per root, ``<name> — <purpose> (<n> ops)`` — the server
    root's line carries no count, by the server's own shape."""
    counts: dict[str, int] = {}
    for line in text.splitlines():
        name, _, rest = line.partition(" — ")
        rest = rest.strip()
        if name.startswith("gameright_") and rest.endswith("ops)"):
            inside = rest.rsplit("(", 1)[-1].removesuffix("ops)").strip()
            if inside.isdigit():
                counts[name] = int(inside)
    return counts

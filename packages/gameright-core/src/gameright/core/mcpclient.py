"""The wire half of the declared-MCP machinery: speaking to a
declared server.

One act, one session: the client opens the declared provider's
endpoint, performs the MCP handshake (``initialize``, the
initialized notification), puts the act's one request, and closes
— the batch shape ``doc mcp-verify``'s wire half established
(:mod:`gameright.core.mcpwire`), over both transports a
declaration may name: stdio (the server command spawned, its
answers collected by id when stdin closes) and streamable HTTP
(one POST per message, the session id the initialize answer
grants carried onward). A server that cannot be reached, never
answers, or answers with a protocol error raises
:class:`WireRefusal` with the plain words — the callers (the
enumeration, the check, the proxy) name that state and fabricate
nothing over an unread server.
"""
from __future__ import annotations

import json
import subprocess
import urllib.error
import urllib.request
from pathlib import Path

from . import platformfact
from .mcpdecl import Provider

PROTOCOL_VERSION = "2024-11-05"
DEFAULT_TIMEOUT = 30.0


class WireRefusal(Exception):
    """The declared server cannot be read; the words say why."""


def _who(provider: Provider) -> str:
    return f"declared MCP provider {provider.name!r} ({provider.owner})"


def _message(mid: int, method: str, params: dict | None = None) -> dict:
    msg: dict = {"jsonrpc": "2.0", "id": mid, "method": method}
    if params is not None:
        msg["params"] = params
    return msg


def _initialize_params() -> dict:
    return {
        "protocolVersion": PROTOCOL_VERSION,
        "capabilities": {},
        "clientInfo": {"name": "gameright-mcp-providers", "version": "1"},
    }


def _result(provider: Provider, responses: dict, mid: int, method: str) -> dict:
    msg = responses.get(mid)
    if msg is None:
        raise WireRefusal(
            f"{_who(provider)} never answered the {method} request"
        )
    error = msg.get("error")
    if isinstance(error, dict):
        raise WireRefusal(
            f"{_who(provider)} answered the {method} request with an "
            f"error: {error.get('message', 'no message given')}"
        )
    result = msg.get("result")
    if not isinstance(result, dict):
        raise WireRefusal(
            f"{_who(provider)} answered the {method} request with no "
            "result object"
        )
    return result


# ---- stdio -------------------------------------------------------

def _stdio_responses(
    provider: Provider, messages: list[dict], timeout: float
) -> dict[int, dict]:
    server_cmd = platformfact.split_command(provider.command)
    if not server_cmd:
        raise WireRefusal(f"{_who(provider)} declares an empty command")
    try:
        proc = subprocess.Popen(
            server_cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            cwd=Path.cwd(),
        )
    except OSError as exc:
        raise WireRefusal(
            f"{_who(provider)} could not be started "
            f"({provider.command}): {exc}"
        ) from exc
    payload = "\n".join(json.dumps(m) for m in messages) + "\n"
    try:
        out, _err = proc.communicate(payload, timeout=timeout)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.communicate()
        raise WireRefusal(
            f"{_who(provider)} did not answer within {timeout:g}s"
        ) from None
    responses: dict[int, dict] = {}
    for line in out.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue  # not protocol (a RESULT line, a stray print)
        try:
            msg = json.loads(line)
        except ValueError:
            continue
        if isinstance(msg, dict) and isinstance(msg.get("id"), int):
            responses[msg["id"]] = msg
    return responses


# ---- streamable HTTP ----------------------------------------------

def _http_post(
    provider: Provider, payload: dict | None, session_id: str | None,
    timeout: float,
) -> tuple[dict | None, str | None]:
    """One POST: (the response message with our id, the session id
    the server grants). A notification (payload None id) answers
    with no message. Raises WireRefusal on any transport failure."""
    body = (
        json.dumps(payload).encode("utf-8") if payload is not None else b""
    )
    request = urllib.request.Request(provider.url, data=body, method="POST")
    request.add_header("Content-Type", "application/json")
    request.add_header("Accept", "application/json, text/event-stream")
    if session_id:
        request.add_header("Mcp-Session-Id", session_id)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            granted = response.headers.get("Mcp-Session-Id") or session_id
            text = response.read().decode("utf-8", errors="replace")
            content_type = response.headers.get("Content-Type", "")
    except urllib.error.HTTPError as exc:
        raise WireRefusal(
            f"{_who(provider)} answered HTTP {exc.code} at {provider.url}"
        ) from exc
    except (urllib.error.URLError, OSError) as exc:
        raise WireRefusal(
            f"{_who(provider)} cannot be reached at {provider.url}: {exc}"
        ) from exc
    if payload is None or payload.get("id") is None:
        return None, granted  # a notification: no answer is owed
    if "text/event-stream" in content_type:
        message = None
        for line in text.splitlines():
            if line.startswith("data:"):
                try:
                    candidate = json.loads(line[5:].strip())
                except ValueError:
                    continue
                if isinstance(candidate, dict) and candidate.get("id") == payload["id"]:
                    message = candidate
        return message, granted
    try:
        message = json.loads(text)
    except ValueError:
        message = None
    if not isinstance(message, dict):
        raise WireRefusal(
            f"{_who(provider)} answered with a body that is not a "
            "JSON-RPC message"
        )
    return message, granted


def _http_result(
    provider: Provider, method: str, params: dict, timeout: float
) -> dict:
    _init, session_id = _http_post(
        provider, _message(1, "initialize", _initialize_params()), None, timeout
    )
    _http_post(
        provider,
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        session_id, timeout,
    )
    message, _ = _http_post(
        provider, _message(2, method, params), session_id, timeout
    )
    if message is None:
        raise WireRefusal(
            f"{_who(provider)} never answered the {method} request"
        )
    return _result(provider, {2: message}, 2, method)


# ---- the acts ------------------------------------------------------

def _act(provider: Provider, method: str, params: dict, timeout: float) -> dict:
    if provider.transport == "http":
        return _http_result(provider, method, params, timeout)
    messages = [
        _message(1, "initialize", _initialize_params()),
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        _message(2, method, params),
    ]
    responses = _stdio_responses(provider, messages, timeout)
    return _result(provider, responses, 2, method)


def list_tools(
    provider: Provider, timeout: float = DEFAULT_TIMEOUT
) -> list[dict]:
    """The declared server's live tool list, from its own handshake."""
    result = _act(provider, "tools/list", {}, timeout)
    tools = result.get("tools")
    if not isinstance(tools, list):
        raise WireRefusal(
            f"{_who(provider)} answered tools/list with no tools list"
        )
    return tools


def call_tool(
    provider: Provider, remote_name: str, arguments: dict,
    timeout: float = DEFAULT_TIMEOUT,
) -> dict:
    """One tools/call against the declared server; its result object."""
    return _act(
        provider, "tools/call",
        {"name": remote_name, "arguments": arguments}, timeout,
    )

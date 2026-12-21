"""``gameright doc mcp-fresh``: attach one serve and apply the form.

The session is one initialize and one ``server_info`` call. The
freshness object on that answer is the read. A serve that names a
version and no freshness object has not reported its distance, and
the form refuses. The command launches its own serve. It does not
attach to a serve already running.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from . import platformfact
from .found import _root
from .mcpfresh import _blank, _one, _sha, apply_form, fast_forward
from .registry import Context


def _normalize(raw: dict) -> dict:
    record = _blank()
    version = raw.get("version")
    record["version"] = version if isinstance(version, str) else ""
    record["read"] = raw.get("read") is True and bool(record["version"])
    if raw.get("basis") in ("checkout", "install"):
        record["basis"] = raw["basis"]
    if raw.get("distance") in ("commits", "provenance") and raw.get("stale") in (True, False):
        record["distance"] = raw["distance"]
        record["stale"] = raw["stale"]
    record["head"] = _sha(raw.get("head"))
    record["origin_main"] = _sha(raw.get("origin_main"))
    for key in ("behind", "ahead"):
        value = raw.get(key)
        if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
            record[key] = value
    checkout = raw.get("checkout")
    if (
        isinstance(checkout, str)
        and checkout.strip()
        and "\n" not in checkout
        and "\r" not in checkout
    ):
        record["checkout"] = checkout
    prov = raw.get("provenance")
    if isinstance(prov, dict):
        for key in record["provenance"]:
            value = prov.get(key)
            if isinstance(value, str):
                record["provenance"][key] = value[:500]
    error = raw.get("error")
    record["error"] = _one(error) if isinstance(error, str) else ""
    return record


def _from_info(info: dict) -> dict:
    fresh = info.get("freshness")
    if isinstance(fresh, dict):
        record = _normalize(fresh)
        if not record["version"] and isinstance(info.get("version"), str):
            record["version"] = info["version"]
            record["read"] = fresh.get("read") is True and bool(record["version"])
        return record
    version = info.get("version")
    if isinstance(version, str) and version:
        record = _blank(version, "the serve named a version and no distance from origin/main")
        record["read"] = True
        return record
    return _blank(error="the serve's server_info carried no version")


def _answer(out: str) -> dict | None:
    for line in out.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            continue
        if not isinstance(msg, dict) or msg.get("id") != 2 or "error" in msg:
            continue
        result = msg.get("result")
        content = result.get("content") if isinstance(result, dict) else None
        if not isinstance(content, list) or not content or not isinstance(content[0], dict):
            return None
        text = content[0].get("text")
        if not isinstance(text, str):
            return None
        try:
            info = json.loads(text)
        except ValueError:
            return None
        return info if isinstance(info, dict) else None
    return None


def _read_attached(server_cmd: list[str], cwd: Path) -> dict:
    if not server_cmd:
        return _blank(error="the server command is empty")
    call = {"name": "gameright_server", "arguments": {"op": "server_info"}}
    requests = [
        json.dumps({
            "jsonrpc": "2.0", "id": 1, "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05", "capabilities": {},
                "clientInfo": {"name": "gameright-mcp-fresh", "version": "1"},
            },
        }),
        json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
        json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": call}),
    ]
    try:
        proc = subprocess.Popen(
            server_cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True, cwd=str(cwd),
        )
    except OSError:
        return _blank(error="the server could not be started")
    try:
        out, err = proc.communicate("\n".join(requests) + "\n", timeout=60)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.communicate()
        return _blank(error="the server did not answer")
    info = _answer(out or "")
    if info is None:
        return _blank(error=_one(err or "") or "the server did not answer")
    return _from_info(info)


def mcp_fresh(ctx: Context) -> tuple[str, dict]:
    """Read one serve, then refuse or refresh for the named form."""
    form = str(getattr(ctx.args, "form", "") or "")
    refresh = bool(getattr(ctx.args, "refresh", False))
    server_arg = str(getattr(ctx.args, "server", "") or "")
    try:
        server_cmd = (
            platformfact.split_command(server_arg) if server_arg
            else [str(platformfact.sibling_program("gameright")), "doc", "mcp"]
        )
    except ValueError as exc:
        record = _blank(error=_one(str(exc)) or "the server command could not be read")
    else:
        record = _read_attached(server_cmd, _root(ctx))
    status, lines, fields = apply_form(
        record, form, refresh=refresh, refresher=fast_forward if refresh else None
    )
    ctx.out.extend(lines)
    return status, fields

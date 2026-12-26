from __future__ import annotations
import hashlib
import json
import tempfile
from pathlib import Path
from .session import CALL_ARGUMENTS, CALL_OP, CALL_TOOL, FLAT_CALL_TOOL, MECHANISM, ProbeError, _PROTOCOL_VERSION, _initialize_line, _request, _result_of, _scratch_tree, _session, _surface


def probe_mcp(server_cmd: list[str]) -> dict:
    """Attach to the server and return the evidence bundle.

    Raises ProbeError (plain words) when any leg of the corrected
    bar fails: no attach, no catalog, the dispatched tool missing
    from the catalog, or the call not round-tripping clean.
    """
    with tempfile.TemporaryDirectory(prefix="gameright-probe-") as tmp:
        scratch = Path(tmp)
        _scratch_tree(scratch)
        hello_responses = _session(server_cmd, scratch, [
            _initialize_line(),
            json.dumps({"jsonrpc": "2.0",
                        "method": "notifications/initialized"}),
            _request(2, "tools/list"),
        ])
        hello = _result_of(hello_responses, 1, "initialize")
        server_info = hello.get("serverInfo") or {}
        catalog = _result_of(hello_responses, 2, "tools/list")
        tools = catalog.get("tools")
        if not isinstance(tools, list) or not tools:
            raise ProbeError("the MCP catalog came back empty — no "
                             "tools were discoverable in the "
                             "session's catalog")
        names = [t.get("name") for t in tools if isinstance(t, dict)]
        shape, roots = _surface(tools)
        if shape == "roots-actions":
            root = next((t for t in tools
                         if isinstance(t, dict)
                         and t.get("name") == CALL_TOOL), None)
            root_ops = []
            if root is not None:
                root_ops = ((root.get("inputSchema") or {})
                            .get("properties", {}).get("op", {})
                            .get("enum") or [])
            if CALL_OP not in root_ops:
                raise ProbeError(
                    f"the MCP catalog's {CALL_TOOL} root does not "
                    f"carry the {CALL_OP} op ({len(names)} tools "
                    "listed) — the surface the run would use is "
                    "not the shipped registry")
            call_tool, call_op = CALL_TOOL, CALL_OP
            call_arguments = {"op": CALL_OP, **CALL_ARGUMENTS}
        else:
            if FLAT_CALL_TOOL not in names:
                raise ProbeError(
                    f"the MCP catalog does not carry "
                    f"{FLAT_CALL_TOOL} ({len(names)} tools listed) "
                    "— the surface the run would use is not the "
                    "shipped registry")
            call_tool, call_op = FLAT_CALL_TOOL, None
            call_arguments = dict(CALL_ARGUMENTS)
        call_responses = _session(server_cmd, scratch, [
            _initialize_line(),
            json.dumps({"jsonrpc": "2.0",
                        "method": "notifications/initialized"}),
            _request(3, "tools/call", {"name": call_tool,
                                       "arguments": call_arguments}),
        ])

    call = _result_of(call_responses, 3, "tools/call")
    if call.get("isError"):
        text = _call_text(call)
        raise ProbeError(
            f"the dispatched call {call_tool} came back as an "
            f"error: {text.splitlines()[0] if text else '(no text)'}")
    text = _call_text(call)
    if not text:
        raise ProbeError(
            f"the dispatched call {call_tool} returned no result "
            "text — no round-trip to record")
    verdict = next((ln for ln in text.splitlines()
                    if ln.startswith("RESULT")), text.splitlines()[0])
    bundle = {
        "server_command": " ".join(server_cmd),
        "server_name": server_info.get("name", ""),
        "server_version": server_info.get("version", ""),
        "protocol_version": hello.get("protocolVersion",
                                      _PROTOCOL_VERSION),
        "catalog_count": len(names),
        "surface_shape": shape,
        "call_tool": call_tool,
        "call_arguments": call_arguments,
        "call_result": verdict,
        "call_result_sha256": hashlib.sha256(
            text.encode("utf-8")).hexdigest(),
        "call_result_bytes": len(text.encode("utf-8")),
        "mechanism": MECHANISM,
    }
    if shape == "roots-actions":
        bundle["surface_roots"] = roots
        bundle["call_op"] = call_op
    return bundle


def _call_text(result: dict) -> str:
    content = result.get("content")
    if not isinstance(content, list) or not content:
        return ""
    first = content[0]
    if not isinstance(first, dict):
        return ""
    text = first.get("text")
    return text if isinstance(text, str) else ""

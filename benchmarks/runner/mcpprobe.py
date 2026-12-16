#!/usr/bin/env python3
"""Produce the MCP attach evidence for `runner.py check-env`.

The corrected bar (README: Environment control; #188 ruling,
2026-12-13) defines `env_mcp: verified` as: the server attached to
the session, its tools discoverable in the session's MCP catalog,
and calls dispatched by the harness to the server with a successful
round-trip as evidence. check-env used to print that definition as a
manual assertion and leave the operator to claim it; this module is
the probe that produces the evidence instead (issue #480).

The probe spawns the configured MCP server (`gameright doc mcp`)
over stdio and speaks the protocol itself: `initialize`, then
`tools/list` for the catalog, then one `tools/call` dispatched
against a scratch changelog tree the probe creates — a real
registry command (`doc changelog check`, a read) whose contract
output proves the round-trip end to end. The returned bundle names
the server command, the server's own info answer, the catalog
result (how many gameright tools, and that the dispatched call was
among them), the surface shape the catalog itself shows
(`surface_shape`: "roots-actions" or "flat", derived from the
catalog the probe is holding — never asserted — with the root
names recorded for the roots-actions shape, issue #524), the
dispatched call and its result (verdict line, byte count and
SHA-256 of the full result text), and the attach mechanism the
probe observed — its own: the catalog listed directly over stdio
and the call dispatched by name, recorded as "stdio direct
attach". `record.py` accepts a `verified` row only with this
bundle recorded on it (--env-mcp-evidence) and the mechanism named
(--env-mcp-mechanism), so the record holds the evidence, not the
operator's word.

The probe speaks to either era's server: the restored
roots×actions surface (the call goes to the `gameright_doc` root
with `op` naming the command) and the flat surface it replaced
(the call goes to the one-per-command tool), because the frozen
campaign server is flat and its rows must be recordable honestly.
Which shape was called is derived from the catalog and named on
the bundle, so the two eras stay distinguishable on the record.

A probe that cannot attach, list, or round-trip returns no bundle:
probe_mcp raises ProbeError with the plain-words reason, and
check-env fails — the run is unverified and is re-run, not
recorded (README: a run whose surface silently failed is invalid).
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

# The mechanism the probe itself attaches by: it holds the catalog
# from its own tools/list and dispatches by tool name over stdio —
# no search layer between the prober and the server. Named on the
# row like every other mechanism (disclosed, never pooled).
MECHANISM = "stdio direct attach"

# The round-trip call: a read that exercises a real registry
# command's full dispatch (parser, handler, contract output)
# against the probe's scratch tree. On the restored roots×actions
# surface the call goes to the doc root with `op` naming the
# command; on the flat surface it goes to the command's own tool.
CALL_TOOL = "gameright_doc"
CALL_OP = "changelog"
FLAT_CALL_TOOL = "gameright_doc_changelog"
CALL_ARGUMENTS = {"action": "check"}

_PROTOCOL_VERSION = "2024-11-05"
_TIMEOUT_SECONDS = 60


class ProbeError(Exception):
    """The probe could not produce evidence; the words say why."""


def _scratch_tree(root: Path) -> None:
    """A minimal changelog tree for the round-trip call: one
    released version, one well-formed pending entry — the same
    fixture shape the MCP server's own tests use."""
    (root / "changelog" / "unreleased").mkdir(parents=True)
    (root / "CHANGELOG.md").write_text(
        "# Changelog\n\n## 0.1.0 — 2026-01-01\n\n- The first release.\n",
        encoding="utf-8",
    )
    (root / "changelog" / "unreleased" / "0.1.1-probe-entry.md").write_text(
        "bump: patch\nship: no\nkind: fixed\n\nA probe entry, checked by check-env.\n",
        encoding="utf-8",
    )


def _request(mid: int, method: str, params: dict | None = None) -> str:
    msg: dict = {"jsonrpc": "2.0", "id": mid, "method": method}
    if params is not None:
        msg["params"] = params
    return json.dumps(msg)


def _initialize_line() -> str:
    return _request(1, "initialize", {
        "protocolVersion": _PROTOCOL_VERSION,
        "capabilities": {},
        "clientInfo": {"name": "gameright-check-env", "version": "1"},
    })


def _session(server_cmd: list[str], cwd: Path,
             lines: list[str]) -> dict[int, dict]:
    """Run one probe session: send the given request lines, close
    stdin, and collect the responses by id.

    The server answers in order. Lines that are not JSON (the CLI
    prints its RESULT line after the session ends) are not protocol
    and are skipped.
    """
    try:
        proc = subprocess.Popen(
            server_cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True, cwd=cwd,
        )
    except OSError as exc:
        raise ProbeError(
            f"could not start the MCP server "
            f"({' '.join(server_cmd)}): {exc}") from exc
    try:
        out, _err = proc.communicate("\n".join(lines) + "\n",
                                     timeout=_TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.communicate()
        raise ProbeError(
            f"the MCP server did not answer within "
            f"{_TIMEOUT_SECONDS}s") from None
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


def _surface(tools: list) -> tuple[str, list[str]]:
    """The surface shape the catalog itself shows, and its roots.

    The eras are told apart by the server root: the restored
    surface always serves `gameright_server` (the generator
    appends it to every registry, partial installs included), and
    the flat surface never had one. A per-tool test would not do:
    the flat catalog carries exactly one tool with an `op` enum —
    `gameright_media_clip`, whose `op` is the command's own
    argument — and would misread the flat era as restored. When
    the server root is present, every listed tool must be a root
    (an `op` enum in its schema); one that is not is a broken
    surface, refused in plain words rather than misnamed. Derived
    from the catalog in hand, never asserted — the same probe
    records honest bundles against either era's server.
    """
    by_name = {t.get("name"): t for t in tools if isinstance(t, dict)}
    if "gameright_server" not in by_name:
        return "flat", []
    roots = []
    for name, tool in by_name.items():
        schema = tool.get("inputSchema") or {}
        properties = schema.get("properties") or {}
        op = properties.get("op") or {}
        if not (isinstance(op.get("enum"), list) and op["enum"]):
            raise ProbeError(
                f"the MCP catalog carries the gameright_server "
                f"root but {name} has no op selector — a broken "
                "roots-actions surface, so no honest shape can "
                "be named for the run")
        roots.append(name)
    return "roots-actions", roots


def _result_of(responses: dict[int, dict], mid: int, what: str) -> dict:
    msg = responses.get(mid)
    if msg is None:
        raise ProbeError(f"the MCP server never answered {what}")
    if "error" in msg:
        error = msg["error"] or {}
        raise ProbeError(
            f"{what} failed: {error.get('message', 'unknown error')}")
    result = msg.get("result")
    if not isinstance(result, dict):
        raise ProbeError(f"the MCP server's {what} answer is malformed")
    return result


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

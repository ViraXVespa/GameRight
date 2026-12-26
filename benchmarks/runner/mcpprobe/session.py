from __future__ import annotations
import json
import subprocess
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

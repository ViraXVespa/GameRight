"""Verify an MCP attachment mechanically: ``gameright doc mcp-verify``.

The attach-and-verify check used to be a bundled skill
(``attach-and-verify-mcp``): an agent launched the server, read
``server_info``'s answers, compared the served catalogue against
the tree's generated one and proved dispatch with one read-class
call — deterministic comparisons carried as agent prose, at token
prices, every time. The Author's denomination (issue #583) named
it a pinning dependent skill — tool-shaped work — and her verdict
(issue #717) mechanized it: this command performs the comparisons
itself and prints the lag verdict, and the skill retired on this
command's landing. The verification survives as machinery, which
is the form it always wanted.

The command launches the named server command (by default this
install's own ``gameright doc mcp``), speaks one stdio session —
``initialize``, ``tools/list``, the ``gameright_server`` root's
``server_info`` and ``orient`` ops, and one read-class dispatch
probe (``gameright_doc`` op ``skills``) — and judges what the
server answered against the tree's side: the running version and
the tree's generated catalogue, ``generated/mcp_tools.json``.
Eight items, each printed on its own line:

- the surface word (``server_info``'s, or the catalogue's own
  shape where no server root answers);
- the server's identity (its name, from ``server_info`` and the
  initialize answer);
- version agreement: the server's version against the tree's;
- the root diff: served roots against the catalogue's, each
  side's extras named;
- the op-count diff: per root, ``orient``'s counts against the
  catalogue's op counts, differing roots named with both counts;
- the server root's own op count, from its catalogue ``op``
  enum (``orient`` prints none for it);
- the dispatch probe: the read-class call answered, and what
  it answered;
- the posture the server was launched in (read-only, or
  ``--write``), and the stale-side diagnosis the comparisons
  support: a version difference names the server as the lagging
  side (another build); a catalogue difference at the same
  version names the tree's generated file as the stale side
  (it disagrees with the live registry of its own version).

A surface that cannot be read at all — the server command does
not start, the server never answers, the tree's catalogue file
is missing or unparseable — refuses in plain words before any
verdict: the command never fabricates a verdict over an unread
surface. Nothing here writes: the launched server is the only
process, and the probe is verified read-class against the
registry's own classification before it is dispatched.
"""

from __future__ import annotations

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
    (benchmarks/runner/mcpprobe.py), kept beside it.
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


def _tree_catalogue(root: Path) -> list:
    """The tree's generated catalogue: the file the tree's own
    generator writes, read as the tree's side of the comparison.
    A file that cannot be read refuses the run in plain words —
    no verdict is ever fabricated over an unread surface."""
    path = root / "generated" / "mcp_tools.json"
    if not path.is_file():
        raise _Refusal(
            f"the tree's generated catalogue is not there: {path} does not "
            "exist. It is generated from the tree's registry "
            "(python3 -m gameright.core.generate); without it there is "
            "no tree side to verify against, and nothing was verified."
        )
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise _Refusal(
            f"the tree's generated catalogue at {path} could not be "
            f"read: {exc}. Nothing was verified."
        ) from exc
    tools = data.get("tools") if isinstance(data, dict) else None
    if not isinstance(tools, list) or not tools:
        raise _Refusal(
            f"the tree's generated catalogue at {path} carries no tools "
            "list — it is not the generated catalogue's shape, and "
            "nothing was verified."
        )
    return tools


def judge(
    responses: dict[int, dict],
    tree_tools: list,
    tree_version: str,
    write: bool,
) -> tuple[list[str], dict]:
    """The eight items, judged from what the server answered.

    Pure: the session's responses in, the report lines and the
    verdict fields out — the planted-fixture tests judge canned
    answers through this, the handler judges the live session's.
    """
    lines: list[str] = []
    problems: list[str] = []

    hello = _result(responses, 1)
    if hello is None:
        raise _Refusal(
            f"the MCP server never completed initialize: "
            f"{_error_words(responses, 1)}. Nothing was verified."
        )
    hello_info = hello.get("serverInfo") or {}

    listing = _result(responses, 2)
    served_tools = listing.get("tools") if listing else None
    if not isinstance(served_tools, list) or not served_tools:
        raise _Refusal(
            "the MCP server's tools/list came back empty or never "
            "answered — no served catalogue stands to verify against, "
            "and nothing was verified."
        )
    served_counts = _catalogue_counts(served_tools)
    tree_counts = _catalogue_counts(tree_tools)

    info: dict = {}
    info_text = _call_text(_result(responses, 3))
    if info_text:
        try:
            parsed = json.loads(info_text)
            if isinstance(parsed, dict):
                info = parsed
        except ValueError:
            info = {}

    # 1 — the surface word.
    surface = str(info.get("surface") or "")
    if not surface:
        # No server root answered: the catalogue's own shape is
        # the evidence — the flat era serves no gameright_server.
        surface = "flat" if generate.SERVER_ROOT not in served_counts else ""
    if surface == mcp.SURFACE:
        lines.append(f"surface: {surface} — this tree's surface shape")
    else:
        problems.append("surface")
        lines.append(
            f"surface: {surface or 'unreadable'} — not {mcp.SURFACE}: "
            "another build's surface, not this tree's"
        )

    # 2 — the server's identity.
    server_name = str(info.get("name") or hello_info.get("name") or "")
    if server_name == "gameright":
        lines.append("identity: gameright — the server names itself gameright")
    else:
        problems.append("identity")
        lines.append(
            f"identity: {server_name or 'unnamed'} — not the gameright server"
        )

    # 3 — version agreement.
    server_version = str(info.get("version") or hello_info.get("version") or "")
    if server_version and server_version == tree_version:
        lines.append(
            f"version: server {server_version} = tree {tree_version} — agreement"
        )
    else:
        problems.append("version")
        lines.append(
            f"version: server {server_version or 'unnamed'} != tree "
            f"{tree_version} — version lag: the attached server is "
            "another build than the tree"
        )

    # 4 — the root diff.
    served_roots = sorted(served_counts)
    tree_roots = sorted(tree_counts)
    if served_roots == tree_roots:
        lines.append(
            f"roots: {len(served_roots)} served, matching the tree's "
            "generated catalogue root for root"
        )
    else:
        problems.append("roots")
        only_served = [r for r in served_roots if r not in tree_counts]
        only_tree = [r for r in tree_roots if r not in served_counts]
        detail = []
        if only_served:
            detail.append(f"served but not in the tree's catalogue: "
                          f"{', '.join(only_served)}")
        if only_tree:
            detail.append(f"in the tree's catalogue but not served: "
                          f"{', '.join(only_tree)}")
        lines.append("roots differ — " + "; ".join(detail))

    # 5 — the op-count diff: orient's counts (the server root's
    # from its served catalogue enum, as orient prints none).
    orient_counts = _orient_counts(_call_text(_result(responses, 4)))
    served_op_counts = dict(served_counts)
    for name, count in orient_counts.items():
        served_op_counts[name] = count
    count_diffs = [
        name
        for name in sorted(set(served_op_counts) & set(tree_counts))
        if served_op_counts[name] != tree_counts[name]
    ]
    if not count_diffs:
        lines.append("op counts: every root's served count matches the "
                     "tree's catalogue")
    else:
        problems.append("op-counts")
        named = "; ".join(
            f"{name}: served {served_op_counts[name]}, catalogue "
            f"{tree_counts[name]}"
            for name in count_diffs
        )
        lines.append(f"op counts differ — {named}")

    # 6 — the server root's own count, from its catalogue enum.
    server_root_count = served_counts.get(generate.SERVER_ROOT)
    tree_server_root_count = tree_counts.get(generate.SERVER_ROOT)
    if server_root_count is not None and server_root_count == tree_server_root_count:
        lines.append(
            f"server root: {generate.SERVER_ROOT} serves "
            f"{server_root_count} ops (from its catalogue op enum — "
            "orient prints no count for it), matching the tree's catalogue"
        )
    else:
        problems.append("server-root")
        lines.append(
            f"server root: {generate.SERVER_ROOT} serves "
            f"{server_root_count if server_root_count is not None else 'no'} "
            f"ops in the served catalogue, the tree's catalogue carries "
            f"{tree_server_root_count if tree_server_root_count is not None else 'no'}"
        )

    # 7 — the dispatch probe.
    probe = _result(responses, 5)
    probe_text = _call_text(probe)
    if probe is not None and not probe.get("isError") and probe_text:
        first = probe_text.splitlines()[0]
        lines.append(
            f"dispatch probe: {PROBE_ROOT} op {PROBE_OP} (read-class) "
            f"answered — {first}"
        )
    else:
        problems.append("probe")
        words = _error_words(responses, 5) if probe is None else (
            probe_text.splitlines()[0] if probe_text else "an empty answer"
        )
        lines.append(
            f"dispatch probe: {PROBE_ROOT} op {PROBE_OP} did not answer "
            f"as a read — {words}"
        )

    # 8 — the posture, and the stale-side diagnosis.
    posture = "write (--write)" if write else "read-only"
    lines.append(f"posture: the server was launched {posture}")
    if "version" in problems:
        lag = "version"
        lines.append(
            "diagnosis: the server is the lagging side — it is another "
            f"build ({server_version or 'unnamed'}) than the tree "
            f"({tree_version}); a tree is never verified against another "
            "build's answers"
        )
    elif any(p in problems for p in ("roots", "op-counts", "server-root")):
        lag = "catalogue"
        lines.append(
            "diagnosis: the tree's generated catalogue is the stale "
            "side — at the same version it disagrees with the live "
            "registry the server dispatches from; regenerate it "
            "(python3 -m gameright.core.generate) rather than trusting "
            "either side silently"
        )
    elif problems:
        lag = "surface"
        lines.append(
            "diagnosis: the served surface is not this tree's — the "
            "differences above name it; no side is reconciled by "
            "trusting the other silently"
        )
    else:
        lag = "none"
        lines.append(
            "diagnosis: no lag — the served surface is this tree's surface"
        )

    fields = {
        "server_version": server_version,
        "tree_version": tree_version,
        "surface": surface,
        "roots": len(served_roots),
        "lag": lag,
        "problems": ",".join(problems) if problems else "none",
    }
    return lines, fields


def _default_server_command(write: bool) -> list[str]:
    """This install's own server: the gameright executable beside
    the running interpreter (the wheelsmoke/watchact shape)."""
    command = [str(Path(sys.executable).with_name("gameright")), "doc", "mcp"]
    if write:
        command.append("--write")
    return command


def mcp_verify(ctx: Context) -> tuple[str, dict]:
    """``gameright doc mcp-verify``: launch the server, judge its
    answers against the tree, print the lag verdict."""
    out = ctx.out
    probe_command = ctx.registry.get("doc", PROBE_OP)
    if mcp.command_writes(probe_command, {}):
        out.line(
            f"the dispatch probe ({PROBE_ROOT} op {PROBE_OP}) is not "
            "read-class in this registry, so it cannot prove dispatch; "
            "nothing was verified."
        )
        return "FAIL", {"error": "probe-not-read-class"}
    root = _root(ctx)
    try:
        tree_tools = _tree_catalogue(root)
    except _Refusal as exc:
        out.line(str(exc))
        return "FAIL", {"error": "catalogue-unreadable"}
    write = bool(getattr(ctx.args, "write", False))
    server_arg = str(getattr(ctx.args, "server", "") or "")
    if server_arg:
        server_cmd = shlex.split(server_arg)
        if write:
            server_cmd.append("--write")
    else:
        server_cmd = _default_server_command(write)
    if not server_cmd:
        out.line("the server command is empty; nothing was verified.")
        return "FAIL", {"error": "no-server-command"}
    try:
        responses = _session(server_cmd, root)
        lines, fields = judge(responses, tree_tools, __version__, write)
    except _Refusal as exc:
        out.line(str(exc))
        return "FAIL", {"error": "server-unreadable"}
    out.line(
        f"Attach and verify: {' '.join(server_cmd)} against the tree "
        f"at {root}"
    )
    for line in lines:
        out.line(line)
    if fields["lag"] == "none" and fields["problems"] == "none":
        out.line(
            "verdict: verified — the attachment serves this tree's surface"
        )
        return "PASS", fields
    out.line(
        "verdict: lag — the attachment does not serve this tree's "
        "surface; the lines above name the differences"
    )
    return "FAIL", fields

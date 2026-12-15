"""The judgement half of ``gameright doc mcp-verify``: what the
server answered, set against the tree's side, as eight printed
items and a lag verdict in plain words.

Pure over its inputs — the session's answers by id, the tree's
generated catalogue, the tree's version — so the planted shapes
are testable without a server. The diagnosis: a version
difference names the server as the lagging side (another build);
a catalogue difference at the same version names the tree's
generated file as the stale side; a surface, identity or probe
disagreement names the surface. An answer set too broken to
judge refuses, through the wire layer's refusal, rather than
fabricating a verdict.
"""

from __future__ import annotations

import json

from . import generate, mcp
from .mcpwire import (
    PROBE_OP,
    PROBE_ROOT,
    _Refusal,
    _call_text,
    _catalogue_counts,
    _error_words,
    _orient_counts,
    _result,
)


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



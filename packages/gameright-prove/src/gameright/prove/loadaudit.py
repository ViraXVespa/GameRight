"""load-audit: how much a Build session read before its first ask.

Restored from the demo's `check load-audit` (tools/lib/checks/
bot_load_audit.py). It reads one session's chat_history.jsonl and
lists the reads before the first ask_user_question (repo docs,
skills, memory topics, scripts, pictures, searches), which of them
the session never named again (a name in later assistant text,
reasoning or call arguments counts as used; a doc that shaped work
silently shows up as unused, so confirm before trimming), the row
of the first start_build_slice / list_route call, and the share of
reads that were pictures. Numbers are characters of tool results;
token figures are not in the logs. An advisory report: it ends
INFO, never a pass. A missing log says so and judges nothing.
"""
from __future__ import annotations

import json
from pathlib import Path

from gameright.core.found import Found

LOG_NAME = "chat_history.jsonl"


def _rows(path: Path) -> list[dict]:
    out = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict):
            out.append(row)
    return out


def _text(v: object) -> str:
    return v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)


def _kind(path: str) -> str:
    p = path.replace("\\", "/").lower()
    if "memory-v2" in p:
        return "memory"
    if "/skills/" in p or p.endswith("skill.md"):
        return "skill"
    if p.endswith((".png", ".jpg", ".jpeg", ".webp")):
        return "image"
    if "/design/" in p or p.endswith(("agents.md", "bot.md")):
        return "doc"
    if "/_logs/" in p:
        return "log"
    if p.endswith((".gd", ".py", ".json", ".yaml", ".tscn")):
        return "code"
    return "other"


def audit(rows: list[dict]) -> dict:
    calls: dict[str, tuple[int, str, dict]] = {}
    results: dict[str, str] = {}
    for i, r in enumerate(rows):
        for tc in r.get("tool_calls") or []:
            try:
                args = json.loads(tc.get("arguments") or "{}")
            except ValueError:
                args = {}
            calls[tc.get("id", "")] = (i, tc.get("name", ""), args if isinstance(args, dict) else {})
        if r.get("type") == "tool_result":
            results[r.get("tool_call_id", "")] = _text(r.get("content"))
    first_ask = next(
        (i for i, r in enumerate(rows) for tc in r.get("tool_calls") or [] if tc.get("name") == "ask_user_question"),
        len(rows),
    )
    reads: list[dict] = []
    xref, order = [0, 0], {}
    for cid, (i, name, a) in sorted(calls.items(), key=lambda kv: kv[1][0]):
        res = results.get(cid, "")
        cmd = str(a.get("command", ""))
        for key in ("start_build_slice", "list_route"):
            if key in cmd and key not in order:
                order[key] = i
        if i > first_ask:
            continue
        if name == "read_file":
            p = str(a.get("target_file") or a.get("path") or "")
            reads.append({"path": p, "kind": _kind(p), "chars": len(res), "row": i})
        elif name == "list_dir":
            reads.append({"path": "list_dir " + str(a.get("target_directory", "")), "kind": "listing", "chars": len(res), "row": i})
        elif name == "run_terminal_command" and "list_xref" in cmd:
            xref[0] += 1
            xref[1] += len(res)
    later = "\n".join(
        _text(r.get("content")) + _text(r.get("tool_calls"))
        for r in rows[first_ask:]
        if r.get("type") in ("assistant", "reasoning")
    )
    after_calls = "\n".join(json.dumps(a) for cid, (i, n, a) in calls.items() if i > first_ask)
    pool = (later + "\n" + after_calls).lower().replace("\\\\", "/").replace("\\", "/")
    for r in reads:
        base = Path(r["path"].replace("\\", "/")).name.lower()
        r["used"] = r["kind"] in ("image", "listing") or base in pool or base.rsplit(".", 1)[0] in pool
    return {
        "first_ask_row": first_ask,
        "asked": first_ask < len(rows),
        "reads": reads,
        "xref": xref,
        "order": order,
        "calls_before_ask": sum(1 for v in calls.values() if v[0] <= first_ask),
    }


def report(res: dict) -> list[str]:
    reads = res["reads"]
    by: dict[str, list[int]] = {}
    for r in reads:
        k = by.setdefault(r["kind"], [0, 0])
        k[0] += 1
        k[1] += r["chars"] if r["kind"] != "image" else 0
    ask = f"first ask at row {res['first_ask_row']}" if res["asked"] else "no ask in this session; every row read"
    lines = [
        f"{ask}; tool calls before it: {res['calls_before_ask']}; reads: {len(reads)}",
        "by kind (count, result chars; pictures counted only): " + ", ".join(f"{k}={v[0]}/{v[1]}" for k, v in sorted(by.items())),
        f"list_xref before the first ask: {res['xref'][0]} calls, {res['xref'][1]} chars",
        "start_build_slice at row %s; list_route at row %s" % (res["order"].get("start_build_slice", "never"), res["order"].get("list_route", "never")),
    ]
    unused = [r for r in reads if not r["used"]]
    lines.append(f"read before the first ask and not named again ({len(unused)}):")
    lines += [f"  row {r['row']}  {r['kind']}  {r['chars']}  {r['path']}" for r in sorted(unused, key=lambda r: -r["chars"])]
    return lines


def load_audit(session: str | None, file: str | None) -> Found:
    if file:
        path = Path(file)
    elif session:
        path = Path(session) / LOG_NAME
    else:
        return Found(
            lines=[f"load-audit: no session named; pass --session DIR (holding {LOG_NAME}) or --file PATH. Nothing was audited."],
            status="FAIL",
        )
    if not path.is_file():
        return Found(
            lines=[f"load-audit: no {LOG_NAME} at {path}; pass --session DIR or --file PATH. Nothing was audited."],
            status="FAIL",
        )
    res = audit(_rows(path))
    return Found(lines=report(res), status="INFO", fields={"reads": len(res["reads"]), "unused": sum(1 for r in res["reads"] if not r["used"])})


def load_audit_cmd(ctx) -> tuple[str, dict]:
    found = load_audit(getattr(ctx.args, "session", None), getattr(ctx.args, "file", None))
    ctx.out.extend(found.lines)
    return found.status, found.fields

"""gameright slice gather-pick: local-model pick of the functions to inline.

Generalized from the demo's `slice.py gather-pick`. The model endpoint is
configured per project (`design/gather.json`: `endpoint`, `model`) or by
`--endpoint`; the default is a local Ollama-compatible server. The picker
offers the scripts the session-plan card names, asks which functions must be
edited, and promotes the accepted ones with the card's own adjust log.
It fails closed: with no model, a bad reply, or nothing accepted, the
mechanical seed stays and the command exits non-zero.
"""
from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from pathlib import Path

from .found import Found, _fail, _root
from .doclayout import tree_path

CONFIG = Path("design") / "gather.json"
DEFAULT_ENDPOINT = "http://127.0.0.1:11434/api/chat"
DEFAULT_MODEL = "gpt-oss:20b"
CARD = "session-plan.md"
PATH_RE = re.compile(r"(?<![\w./-])((?:[\w.-]+/)*[\w.-]+\.(?:py|gd|tscn|js|ts))")
STAYS = "the mechanical seed stays"


def _config(root: Path) -> dict:
    path = root / CONFIG
    if path.is_file():
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}
    return {}


def offered(root: Path) -> list[str]:
    card = root / CARD
    if not card.is_file():
        return []
    text = card.read_text(encoding="utf-8-sig", errors="replace")
    seen: list[str] = []
    for rel in PATH_RE.findall(text):
        if rel not in seen and (root / rel).is_file():
            seen.append(rel)
    return seen[:8]


def ask_model(endpoint: str, model: str, task: str, scripts: list[str], timeout: float = 60.0) -> str:
    system = ('You choose functions whose bodies must be edited. Reply with one JSON object and nothing else: '
              '{"edit":[{"path":"src/a.py","func":"name"}]}. Copy every path from the list.')
    user = "Task:\n" + (task or "(no task text)") + "\n\nScripts:\n" + "\n".join("- " + s for s in scripts)
    body = json.dumps({"model": model, "stream": False,
                       "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}).encode()
    req = urllib.request.Request(endpoint, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        payload = json.loads(resp.read().decode("utf-8", errors="replace"))
    if isinstance(payload, dict):
        msg = payload.get("message")
        if isinstance(msg, dict):
            return str(msg.get("content") or "")
        return str(payload.get("response") or "")
    return ""


def parse_edit(raw: str) -> list[tuple[str, str]] | None:
    text = (raw or "").strip()
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        data = json.loads(text[start:end + 1])
    except ValueError:
        return None
    rows = data.get("edit") if isinstance(data, dict) else None
    if not isinstance(rows, list):
        return None
    out = []
    for row in rows:
        if isinstance(row, dict) and row.get("path"):
            out.append((str(row["path"]), str(row.get("func") or "")))
    return out


def pick(root: Path, endpoint: str, model: str, task: str, dry: bool, complete=None) -> Found:
    if not (root / CARD).is_file():
        return _fail([f"slice gather-pick: no {CARD} in this tree; run gameright slice start first."], error="no-card")
    scripts = offered(root)
    if not scripts:
        return _fail([f"slice gather-pick: the card names no readable script; {STAYS}."], error="nothing-offered")
    task_text = ""
    if task and (tree_path(root, 'design') / "tasks" / f"{task}.md").is_file():
        task_text = (tree_path(root, 'design') / "tasks" / f"{task}.md").read_text(encoding="utf-8-sig", errors="replace")
    try:
        raw = (complete or ask_model)(endpoint, model, task_text, scripts)
    except (urllib.error.URLError, OSError, ValueError, TimeoutError) as exc:
        return _fail([f"picker: model error; {STAYS}", f"  {exc}"], error="model-error", offered=len(scripts))
    edits = parse_edit(raw)
    if edits is None:
        return _fail([f"picker: the reply was not JSON; {STAYS}"], error="reply-not-json")
    accepted = [(p, f) for p, f in edits if p in scripts]
    if not accepted:
        return _fail([f"picker: no listed func was accepted; {STAYS}"], error="none-accepted")
    lines = [f"picker: {len(accepted)} edit(s) accepted from {len(scripts)} offered script(s)"]
    lines += [f"  {p}" + (f" :: {f}" if f else "") for p, f in accepted]
    if not dry:
        log = root / "_logs" / "gather"
        log.mkdir(parents=True, exist_ok=True)
        with (log / "delta.jsonl").open("a", encoding="utf-8") as fh:
            for p, f in accepted:
                fh.write(json.dumps({"op": "promote", "path": p, "func": f, "why": "picker: edit owner"}) + "\n")
        card = root / CARD
        text = card.read_text(encoding="utf-8-sig", errors="replace").rstrip("\n")
        text += "\ngather: agent\n" + "".join(f"- {p}" + (f" :: {f}" if f else "") + " (picker: edit owner)\n" for p, f in accepted)
        card.write_text(text, encoding="utf-8", newline="\n")
    return Found(lines=lines, status="PASS", fields={"accepted": len(accepted), "offered": len(scripts), "dry_run": str(dry).lower()})


def gather_pick(ctx) -> tuple[str, dict]:
    root = _root(ctx)
    args = ctx.args
    cfg = _config(root)
    found = pick(
        root,
        str(getattr(args, "endpoint", "") or cfg.get("endpoint") or DEFAULT_ENDPOINT),
        str(getattr(args, "model", "") or cfg.get("model") or DEFAULT_MODEL),
        str(getattr(args, "task", "") or ""),
        bool(getattr(args, "dry_run", False)),
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields

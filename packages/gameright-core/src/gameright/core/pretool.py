"""Pre-tool denial hook (#1370): deny the default tools pc-offload replaces.

Reads one PreToolUse event as JSON on stdin and prints
{"decision": "allow"|"deny", "reason": ...}; exit 0 allows, 2 denies.
Shipped by GameRight and turned on or off per project by
`gameright setup pretool`. Project settings live in
`design/pretool.json` (enabled, tree_roots, image_reads, roles).
A working directory outside the project is isolated and always allowed.
Role `gather` (GAMERIGHT_ROLE=gather) may not write and may run only
the lookup, doc and slice plan/adjust/expand commands.
"""
from __future__ import annotations

import json
import os
import re
import shlex
import sys
from pathlib import Path

CONFIG = Path("design") / "pretool.json"
DEFAULTS = {
    "enabled": True,
    "tree_roots": ["scripts", "design", "tools", "scenes", "src", "packages", "protocol"],
    "image_reads": "deny",
    "roles": {},
}
MARKERS = (".git", "design", "project.godot")
GREP_TOOLS = {"grep"}
LIST_TOOLS = {"listdir", "list_dir", "glob"}
READ_TOOLS = {"read", "read_file", "readfile"}
WRITE_TOOLS = {"write", "write_file", "writefile", "edit", "edit_file", "search_replace", "multiedit", "delete_file"}
SHELL_TOOLS = {"run_terminal_command", "bash", "shell", "powershell"}
IMAGE_EXT = (".png", ".jpg", ".jpeg", ".webp", ".gif")
SEP = r"(?:^|&&|\|\||;|\|)"
GIT_INVENTORY = re.compile(SEP + r"\s*git(?:\.exe)?(?:\s+-C\s+\S+)?\s+(?:status|log|diff|show)\b", re.I)
SEARCH_CMD = re.compile(SEP + r"\s*(?:rg|grep|findstr|find|Select-String|git\s+grep)(?:\.exe)?\b(?!\.py)", re.I)
PY_C = re.compile(SEP + r"\s*(?:python|python3|py)(?:\.exe)?(?:\s+-\d)?\s+-c\b", re.I)
READ_CMD = re.compile(SEP + r"\s*(?:Get-Content|gc|type|cat|more)\b", re.I)
LIST_CMD = re.compile(SEP + r"\s*(?:Get-ChildItem|gci|ls|dir)(?:\.exe)?\b", re.I)
BARE_LIST = re.compile(SEP + r"\s*(?:Get-ChildItem|gci|ls|dir)(?:\.exe)?(?:\s+-\w+)*\s*$", re.I)
GATHER_OK = re.compile(
    r"^(?:python(?:3)?\s+-m\s+)?gameright\s+(?:look\s+\S+|doc\s+\S+|slice\s+(?:plan|adjust|expand)\b)", re.I
)
CHAIN = re.compile(r"[;&|<>`$\n\r]")


def load_config(repo: Path) -> dict:
    cfg = dict(DEFAULTS)
    path = repo / CONFIG
    if path.is_file():
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
            if isinstance(data, dict):
                cfg.update(data)
        except (OSError, ValueError):
            pass
    return cfg


def _path(value) -> Path | None:
    if not value:
        return None
    try:
        return Path(str(value)).expanduser()
    except (OSError, ValueError):
        return None


def find_repo(start: Path | None) -> Path | None:
    if start is None:
        return None
    try:
        cur = start.resolve()
    except OSError:
        return None
    for parent in (cur, *cur.parents):
        if any((parent / m).exists() for m in MARKERS):
            return parent
    return None


def _inside(path: Path, repo: Path) -> bool:
    try:
        path.resolve().relative_to(repo.resolve())
        return True
    except (OSError, ValueError):
        return False


def _norm(text: str) -> str:
    return str(text).replace("\\", "/").lower()


def _tokens(text: str) -> list[str]:
    return [t.rstrip("/") for t in re.split(r"[\s\"']+", _norm(text)) if t]


def _mentions(text: str, root: str) -> bool:
    root = root.lower().strip("/")
    if f"/{root}/" in f"/{_norm(text)}/":
        return True
    return any(t == root or t.startswith(root + "/") or t.endswith("/" + root) for t in _tokens(text))


def _logs(text: str) -> bool:
    return _mentions(text, "_logs")


def _image(text: str) -> bool:
    return _norm(text).split("?", 1)[0].rstrip("/").endswith(IMAGE_EXT)


def _inputs(inp: dict) -> list[str]:
    out = []
    for key in ("path", "file_path", "filePath", "target_file", "targetFile", "target_directory",
                "targetDirectory", "directory", "glob", "pattern", "paths", "command", "cmd"):
        val = inp.get(key)
        if isinstance(val, list):
            out.extend(str(v) for v in val)
        elif val:
            out.append(str(val))
    return out


def _is_root(text: str, repo: Path, cwd: Path | None) -> bool:
    raw = text.strip().strip('"')
    if raw in ("", ".", "./"):
        return cwd is not None and _inside(cwd, repo) and cwd.resolve() == repo.resolve()
    p = _path(raw)
    if p is None:
        return False
    try:
        base = p if p.is_absolute() else (cwd or repo) / p
        return base.resolve() == repo.resolve()
    except OSError:
        return False


def _unquoted(cmd: str) -> str:
    return re.sub(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'', "", cmd)


def _gather(name: str, inp: dict) -> str:
    low = name.lower()
    if "__" in name or low.startswith("mcp"):
        return "" if re.search(r"(?:lookup|protocol)\b", low) else "gather role: MCP is lookup / protocol only."
    if low in WRITE_TOOLS:
        return "gather role: no edits. Change the index with gameright slice adjust."
    cmd = str(inp.get("command") or inp.get("cmd") or "") if low in SHELL_TOOLS else ""
    if cmd and not (GATHER_OK.match(cmd.strip()) and not CHAIN.search(_unquoted(cmd))):
        return "gather role: shell is gameright look, gameright doc, or gameright slice plan|adjust|expand only (no chaining)."
    return ""


def decide(event: dict, role: str | None = None) -> tuple[str, str]:
    name = str(event.get("toolName") or event.get("tool_name") or event.get("tool") or "")
    inp = event.get("toolInput") or event.get("tool_input") or event.get("input") or {}
    if not isinstance(inp, dict):
        inp = {}
    cwd = _path(event.get("cwd") or event.get("workspaceRoot"))
    repo = find_repo(cwd) or find_repo(_path(event.get("workspaceRoot")))
    if repo is None or (cwd is not None and not _inside(cwd, repo)):
        return "allow", ""
    cfg = load_config(repo)
    if not cfg.get("enabled", True):
        return "allow", ""
    role = role if role is not None else os.environ.get("GAMERIGHT_ROLE", "")
    roles = cfg.get("roles") or {}
    if role and roles.get(role, True) is False:
        role = ""
    if role == "gather":
        why = _gather(name, inp)
        if why:
            return "deny", why
    low = name.lower()
    roots = [str(r) for r in cfg.get("tree_roots") or []]
    if low in GREP_TOOLS:
        path = str(inp.get("path") or inp.get("file_path") or inp.get("filePath") or "")
        base = _norm(path).rstrip("/").split("/")[-1]
        if not path or "." not in base:
            return "deny", "Repo grep of a directory is denied. Use gameright look xref. Grep of one file stays allowed."
    if low in LIST_TOOLS:
        text = next((str(inp[k]) for k in ("target_directory", "targetDirectory", "directory", "path", "glob", "pattern") if inp.get(k)), "")
        if _is_root(text, repo, cwd):
            return "deny", "Listing the repo root is denied. Use gameright look route."
        if any(_mentions(text, r) for r in roots):
            return "deny", "Tree list/grep over the project's source folders is denied. Use gameright look xref or look route."
    if low in READ_TOOLS:
        for item in _inputs(inp):
            if _image(item) and cfg.get("image_reads", "deny") == "deny":
                return "deny", ("Reading an image into this session is denied. Use the isolated shot review "
                                "(gameright shot), which returns a text report. A necessary task reference needs "
                                "the explicit grant described in the reference-access skill.")
            if _logs(item):
                return "deny", "Reading _logs/ is denied. Use gameright look summary JOB."
    cmd = str(inp.get("command") or inp.get("cmd") or "") if low in SHELL_TOOLS else ""
    if cmd:
        if GIT_INVENTORY.search(cmd):
            return "deny", "Git status/log/diff/show is denied. Use gameright look changed."
        if SEARCH_CMD.search(cmd):
            return "deny", "Shell search is denied. Use gameright look xref."
        if PY_C.search(cmd):
            return "deny", "python -c is denied. Write the body to a file, or stage it under _logs/agent-py/ and run gameright slice py."
        if _logs(cmd) and (READ_CMD.search(cmd) or LIST_CMD.search(cmd)):
            return "deny", "Reading _logs/ is denied. Use gameright look summary JOB."
        if LIST_CMD.search(cmd) and "Length" not in cmd:
            if BARE_LIST.search(cmd.strip()):
                return "deny", "Listing the repo root is denied. Use gameright look route."
            if any(_mentions(cmd, r) for r in roots):
                return "deny", "Tree listing over the project's source folders is denied. Use gameright look route or look xref."
        if cfg.get("image_reads", "deny") == "deny" and re.search(r"\.(?:png|jpe?g|webp|gif)\b", cmd, re.I):
            try:
                toks = shlex.split(cmd, posix=False)
            except ValueError:
                toks = []
            managed = (not CHAIN.search(cmd)) and any(t in ("shot", "media", "img") for t in toks[:3]) and "gameright" in " ".join(toks[:3])
            if not managed:
                return "deny", "Shell image readers are not authorized. Use the isolated shot review or a catalogue image command."
    return "allow", ""


def main(argv: list[str] | None = None) -> int:
    raw = sys.stdin.read()
    try:
        event = json.loads(raw) if raw.strip() else {}
    except ValueError:
        event = {}
    decision, reason = decide(event if isinstance(event, dict) else {})
    payload = {"decision": decision}
    if reason:
        payload["reason"] = reason
    sys.stdout.write(json.dumps(payload) + "\n")
    return 0 if decision == "allow" else 2


if __name__ == "__main__":
    raise SystemExit(main())

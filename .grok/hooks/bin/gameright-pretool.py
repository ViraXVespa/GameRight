#!/usr/bin/env python3
"""PreToolUse hook for GameRight. Deny default tools the pc-offload skill replaces.

Grep of one file stays allowed. Reading a file under edit stays allowed.
GAMERIGHT_ROLE=gather: no edits or writes, shell only read-only gameright look/doc/flow
commands without chaining, MCP only gameright__* tools.
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

GREP_TOOLS = {"grep", "Grep"}
LIST_TOOLS = {"list_dir", "ListDir", "glob", "Glob"}
READ_TOOLS = {"read_file", "Read", "ReadFile"}
SHELL_TOOLS = {
    "run_terminal_command",
    "bash",
    "shell",
    "Shell",
    "Bash",
    "powershell",
    "PowerShell",
}
WRITE_TOOLS = {
    "write",
    "write_file",
    "writefile",
    "edit",
    "edit_file",
    "search_replace",
    "multiedit",
    "notebookedit",
    "delete_file",
}
TREE_ROOTS = ("packages", "design", "protocol", "docs", "tests")
_SEP = r"(?:^|&&|\|\||;|\|)"
_GIT = _SEP + r"\s*git(?:\.exe)?(?:\s+-C\s+\S+)?(?:\s+--[\w.-]+)*\s+"
GIT_INVENTORY = re.compile(_GIT + r"(?:status|log|diff|show)\b", re.I | re.M)
GIT_GREP = re.compile(_GIT + r"grep\b", re.I | re.M)
SEARCH_CMD = re.compile(
    _SEP + r"\s*(?:rg|grep|findstr|find|Select-String)(?:\.exe)?\b(?!\.py)",
    re.I | re.M,
)
PY_C = re.compile(
    _SEP + r"\s*(?:python|python3|py)(?:\.exe)?(?:\s+-\d)?\s+-c\b",
    re.I | re.M,
)
LOG_READ = re.compile(
    r"(?:^|&&|\|\||;|\|)\s*(?:Get-Content|gc|type|cat|more)\b",
    re.I | re.M,
)
LIST_CMD = re.compile(
    r"(?:^|&&|\|\||;|\|)\s*(?:Get-ChildItem|gci|ls|dir)(?:\.exe)?\b",
    re.I | re.M,
)
BARE_LIST = re.compile(
    r"(?:^|&&|\|\||;|\|)\s*(?:Get-ChildItem|gci|ls|dir)(?:\.exe)?(?:\s+-\w+)*\s*$",
    re.I | re.M,
)
LENGTH = re.compile(r"\bLength\b")
GATHER_PREFIX = re.compile(
    r"^(?:gameright|gr|(?:python(?:3)?|py)(?:\.exe)?\s+-m\s+gameright)\s+"
    r"(?:look|doc\s+(?:routes|skills|code-map\s+check|roadmap\s+check)|flow\s+slice\s+(?:plan|adjust|expand))\b",
    re.I,
)


def out(decision: str, reason: str = "") -> int:
    payload = {"decision": decision}
    if reason:
        payload["reason"] = reason
    sys.stdout.write(json.dumps(payload) + "\n")
    return 0 if decision == "allow" else 2


def load_event() -> dict:
    raw = sys.stdin.read()
    if not raw.strip():
        return {}
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {}


def as_path(value: object) -> Path | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    try:
        return Path(text).expanduser()
    except OSError:
        return None


def find_repo(start: Path | None) -> Path | None:
    if start is None:
        return None
    try:
        cur = start.resolve()
    except OSError:
        return None
    for parent in (cur, *cur.parents):
        if (parent / "pyproject.toml").is_file() and (parent / "packages" / "gameright-core").is_dir():
            return parent
    return None


def is_isolated(cwd: Path | None, repo: Path | None) -> bool:
    if cwd is None:
        return False
    try:
        resolved = cwd.resolve()
    except OSError:
        return False
    if repo is None:
        return True
    try:
        resolved.relative_to(repo.resolve())
        return False
    except ValueError:
        return True


def tool_blob(event: dict) -> tuple[str, dict]:
    name = str(event.get("toolName") or event.get("tool_name") or event.get("tool") or "")
    inp = event.get("toolInput") or event.get("tool_input") or event.get("input") or {}
    if not isinstance(inp, dict):
        inp = {}
    return name, inp


def input_paths(inp: dict) -> list[str]:
    found: list[str] = []
    for key in (
        "path", "file_path", "filePath", "target_file", "targetFile",
        "target_directory", "targetDirectory", "directory", "glob",
        "pattern", "paths", "command", "cmd",
    ):
        val = inp.get(key)
        if val:
            found.extend(str(v) for v in val) if isinstance(val, list) else found.append(str(val))
    return found


def norm(text: str) -> str:
    return text.replace("\\", "/").lower()


def path_tokens(text: str) -> list[str]:
    return [tok.rstrip("/") for tok in re.split(r"[\s\"']+", norm(text)) if tok]


def mentions_root(text: str, root: str, repo: Path | None) -> bool:
    low = norm(text)
    if f"/{root}/" in f"/{low}/":
        return True
    for token in path_tokens(text):
        if token == root or token.startswith(root + "/") or token.endswith("/" + root):
            return True
    if repo is not None and norm(str(repo)) + "/" + root in low:
        return True
    return False


def hits_tree(text: str, repo: Path | None) -> bool:
    return any(mentions_root(text, root, repo) for root in TREE_ROOTS)


def is_logs_path(text: str) -> bool:
    low = norm(text)
    if "/_logs/" in f"/{low}/" or low.startswith("_logs/"):
        return True
    for token in path_tokens(text):
        if token == "_logs" or token.startswith("_logs/") or token.endswith("/_logs"):
            return True
    return False


def is_one_file(path: str) -> bool:
    low = norm(path).rstrip("/")
    if not low or low.endswith("/"):
        return False
    base = low.split("/")[-1]
    return "." in base


def shell_command(name: str, inp: dict) -> str:
    if name not in SHELL_TOOLS and name.lower() not in {n.lower() for n in SHELL_TOOLS}:
        return ""
    return str(inp.get("command") or inp.get("cmd") or "")


def target_text(inp: dict) -> str:
    for key in ("target_directory", "targetDirectory", "directory", "path", "glob", "pattern"):
        val = inp.get(key)
        if val:
            return str(val)
    return ""


def is_repo_root(text: str, repo: Path | None, cwd: Path | None) -> bool:
    raw = text.strip().strip('"')
    if raw in ("", ".", "./"):
        return cwd is not None and repo is not None and not is_isolated(cwd, repo)
    if repo is None:
        return False
    p = as_path(raw)
    if p is None:
        return False
    try:
        return p.resolve() == repo.resolve()
    except OSError:
        return False


def prefer(cmd: str) -> str:
    return f"Use the gameright__* MCP tool when connected; otherwise `{cmd}`."


def list_reason(text: str, repo: Path | None, cwd: Path | None) -> str:
    if is_repo_root(text, repo, cwd):
        return "Listing the repo root is denied. " + prefer("gameright look route")
    return "Tree list/grep over packages|design|protocol|docs|tests is denied. " + prefer("gameright look xref")


def shell_reason(cmd: str, repo: Path | None, cwd: Path | None) -> str:
    if GIT_INVENTORY.search(cmd):
        return "Git status/log/diff/show is denied. " + prefer("gameright look changed")
    if GIT_GREP.search(cmd) or SEARCH_CMD.search(cmd):
        return "Shell search is denied. " + prefer("gameright look xref")
    if PY_C.search(cmd):
        return "python -c is denied. " + prefer("gameright look stat")
    if is_logs_path(cmd) and (LOG_READ.search(cmd) or LIST_CMD.search(cmd)):
        return "Reading _logs/ is denied. " + prefer("gameright flow session summary")
    if LIST_CMD.search(cmd) and not LENGTH.search(cmd):
        if BARE_LIST.search(cmd.strip()):
            return "Listing the repo root is denied. " + prefer("gameright look route")
        if hits_tree(cmd, repo):
            return list_reason(cmd, repo, cwd)
    return ""


def _outside_quotes(cmd: str) -> str:
    return re.sub(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'', "", cmd)


def gather_shell_ok(cmd: str) -> bool:
    cmd = cmd.strip()
    return bool(GATHER_PREFIX.match(cmd)) and not re.search(r"[;&|<>\`$\n\r]", _outside_quotes(cmd))


def gather_reason(name: str, inp: dict) -> str:
    low = name.lower()
    if "__" in name or low.startswith("mcp"):
        return "" if re.search(r"gameright__[\w-]+", name) else "gather role: MCP is gameright__* only."
    if low in WRITE_TOOLS:
        return "gather role: no edits. Adjust the slice index with gameright flow slice adjust."
    cmd = shell_command(name, inp)
    if cmd and not gather_shell_ok(cmd):
        return "gather role: shell is read-only gameright look/doc/flow commands only (no chaining)."
    return ""


def decide(event: dict) -> tuple[str, str]:
    if os.environ.get("GAMERIGHT_ROLE") == "gather":
        reason = gather_reason(*tool_blob(event))
        if reason:
            return "deny", reason
    cwd = as_path(event.get("cwd") or event.get("workspaceRoot"))
    workspace = as_path(event.get("workspaceRoot") or event.get("cwd"))
    repo = find_repo(cwd) or find_repo(workspace)
    name, inp = tool_blob(event)
    if repo is None or is_isolated(cwd, repo):
        return "allow", ""

    blob = " ".join([name, *input_paths(inp)])
    low_name = name.lower()

    if low_name in {"grep"} or name in GREP_TOOLS:
        path = str(inp.get("path") or inp.get("file_path") or inp.get("filePath") or "")
        if not is_one_file(path):
            return "deny", "Repo grep of a directory is denied. " + prefer("gameright look xref") + " Grep of one file stays allowed."

    if low_name in {"listdir", "glob"} or name in LIST_TOOLS:
        text = target_text(inp) or blob
        if hits_tree(text, repo) or is_repo_root(text, repo, cwd):
            return "deny", list_reason(text, repo, cwd)

    if name in READ_TOOLS or low_name in {"read", "read_file", "readfile"}:
        for item in input_paths(inp):
            if is_logs_path(item):
                return "deny", "Reading _logs/ is denied. " + prefer("gameright flow session summary")

    cmd = shell_command(name, inp)
    if cmd:
        reason = shell_reason(cmd, repo, cwd)
        if reason:
            return "deny", reason

    return "allow", ""


def main() -> int:
    decision, reason = decide(load_event())
    return out(decision, reason)


if __name__ == "__main__":
    raise SystemExit(main())

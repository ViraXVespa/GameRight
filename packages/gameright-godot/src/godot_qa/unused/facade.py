from __future__ import annotations
import re
from collections import Counter, defaultdict
from pathlib import Path
# VIRTUAL is graph's definition, imported not copied (issue #316): the
# name-count sweep and the reference graph must agree on which funcs are
# engine-called entry points, or the sweep flags live hooks as dead.
from ..graph import GraphConfig, VIRTUAL
from .scan import FUNC_RE, files_of, scan


DECL_END = re.compile(
    "^(?P<indent>[ " + chr(9) + "]*)(?:static[ " + chr(9) + "]+)?(?:func|const|var|class_name|enum|signal)[ " + chr(9) + "]+"
)


def span_end(lines: list[str], start: int) -> int:
    base = re.match(r"[ \t]*", lines[start]).group(0)
    end = start + 1
    while end < len(lines):
        raw = lines[end]
        if raw.strip() == "":
            end += 1
            continue
        body = raw.lstrip(" \t")
        indent = raw[: len(raw) - len(body)]
        if indent == base and body.startswith("#") and not body.startswith("##"):
            break
        matched = DECL_END.match(raw)
        if matched and matched.group("indent") == base:
            break
        if len(indent) < len(base) and not body.startswith("#"):
            break
        end += 1
    while end > start + 1 and lines[end - 1].strip() == "":
        end -= 1
    return end


def collapse_blanks(lines: list[str]) -> str:
    out: list[str] = []
    blank = 0
    for line in lines:
        if line.strip() == "":
            blank += 1
            if blank == 1:
                out.append("")
            continue
        blank = 0
        out.append(line)
    while out and out[0] == "":
        out.pop(0)
    text = "\n".join(out)
    if text and not text.endswith("\n"):
        text += "\n"
    return text


def facade_auto(root: Path) -> list[tuple[str, int, str, int]]:
    """One-line private forwarders whose twin in a preloaded sibling is live and never calls back: report only."""
    import re
    from collections import defaultdict
    path_re = re.compile(r"res://([A-Za-z0-9_./]+\.gd)")
    load_re = re.compile(r"(?:preload|load)\(\s*[\"']res://([A-Za-z0-9_./]+\.gd)[\"']")
    method_re = re.compile(r'method="([A-Za-z_][A-Za-z0-9_]*)"')
    alias_re = re.compile(
        r"^(?:static[ \t]+)?(?:const|var)[ \t]+([A-Za-z_][A-Za-z0-9_]*)"
        r"[ \t]*(?::[ \t]*[A-Za-z0-9_., \"\[\]]+)?[ \t]*:?=[ \t]*preload\(\s*[\"']res://([^\"']+\.gd)[\"']"
    )
    class_re = re.compile(r"^class_name[ \t]+([A-Za-z_][A-Za-z0-9_]*)")
    qual_re = re.compile(r"\b([A-Za-z_][A-Za-z0-9_]*)\.([A-Za-z_][A-Za-z0-9_]*)\s*\(")
    pre_call = re.compile(r"preload\(\s*[\"']res://([^\"']+\.gd)[\"']\s*\)\.([A-Za-z_][A-Za-z0-9_]*)")
    callback_line = re.compile(r"connect|Callable|method=|JavaScriptBridge|javascript_bridge", re.I)
    skip_name = re.compile(r"^_(on_|js_|back$|focus|rebuild|play$|wake|wipe$|cap$|joy_)")
    forward = re.compile(r"^[ \t]*(?:return[ \t]+)?[A-Za-z_][A-Za-z0-9_]*\.([A-Za-z_][A-Za-z0-9_]*)\s*\(")
    defs = defaultdict(list)
    by_name = defaultdict(list)
    texts = {}
    alias = defaultdict(dict)
    class_of = {}
    preloads = defaultdict(set)
    quoted_names = set()
    callback_names = set()
    for path in files_of(root):
        blob = path.read_text(encoding="utf-8", errors="replace")
        if path.suffix != ".gd":
            for match in method_re.finditer(blob):
                callback_names.add(match.group(1))
            continue
        rel = path.relative_to(root).as_posix()
        lines = blob.splitlines()
        texts[rel] = lines
        for match in load_re.finditer(blob):
            preloads[rel].add(match.group(1))
        for i, raw in enumerate(lines):
            head = raw.split("#", 1)[0]
            if callback_line.search(head):
                for name, in_quote in scan(raw):
                    if in_quote or name.startswith("_"):
                        callback_names.add(name)
            for name, in_quote in scan(raw):
                if in_quote:
                    quoted_names.add(name)
            matched = FUNC_RE.match(head)
            if matched:
                name = matched.group(1)
                defs[rel].append((i + 1, name, i, span_end(lines, i)))
                by_name[name].append(rel)
            aliased = alias_re.match(head)
            if aliased:
                alias[rel][aliased.group(1)] = aliased.group(2)
                preloads[rel].add(aliased.group(2))
            named = class_re.match(head)
            if named:
                class_of[named.group(1)] = rel
    root_files = set()
    for path in files_of(root):
        blob = path.read_text(encoding="utf-8", errors="replace")
        if path.suffix != ".gd":
            for match in path_re.finditer(blob):
                root_files.add(match.group(1))
            continue
        root_files |= preloads[path.relative_to(root).as_posix()]
    reached = set()
    queue = []

    def add(rel, name):
        key = (rel, name)
        if key in reached or rel not in defs:
            return
        if not any(item[1] == name for item in defs[rel]):
            return
        reached.add(key)
        queue.append(key)

    for rel in root_files:
        for _lineno, name, _start, _end in defs.get(rel, []):
            if name in VIRTUAL or not name.startswith("_"):
                add(rel, name)
    for name in callback_names:
        for rel in by_name.get(name, []):
            add(rel, name)
    while queue:
        rel, name = queue.pop()
        span = next(item for item in defs[rel] if item[1] == name)
        for raw in texts[rel][span[2]:span[3]]:
            head = raw.split("#", 1)[0]
            connectish = callback_line.search(head) is not None
            skipped = False
            matched = FUNC_RE.match(head)
            for called, in_quote in scan(raw):
                if matched and not skipped and not in_quote and called == matched.group(1):
                    skipped = True
                    continue
                if in_quote and not connectish:
                    continue
                if any(item[1] == called for item in defs[rel]):
                    add(rel, called)
                    continue
                owners = by_name.get(called, [])
                if len(owners) == 1:
                    add(owners[0], called)
            for match in pre_call.finditer(head):
                add(match.group(1), match.group(2))
            for match in qual_re.finditer(head):
                target = alias[rel].get(match.group(1)) or class_of.get(match.group(1))
                if target:
                    add(target, match.group(2))
    auto = []
    for rel, items in defs.items():
        if "/ui/" in rel:
            continue
        for lineno, name, start, end in items:
            if not name.startswith("_") or name in VIRTUAL or (rel, name) in reached:
                continue
            if name.startswith("_on_") or name.startswith("_js_") or name in callback_names:
                continue
            if skip_name.search(name) or name in quoted_names:
                continue
            sibling = ""
            for target in preloads.get(rel, ()):
                if (target, name) in reached:
                    sibling = target
                    break
            if not sibling:
                continue
            back = "." + name + "("
            sibling_text = texts.get(sibling, [])
            called_back = False
            for raw in sibling_text:
                head = raw.split("#", 1)[0]
                if back not in head:
                    continue
                alias_call = False
                for alias_name, target in alias.get(sibling, {}).items():
                    if target == rel and (alias_name + back) in head:
                        alias_call = True
                        break
                if not alias_call:
                    called_back = True
                    break
            if called_back:
                continue
            body = [ln.strip() for ln in texts[rel][start + 1:end] if ln.strip()]
            matched = forward.match(body[0]) if len(body) == 1 else None
            if matched and matched.group(1) == name:
                auto.append((rel, lineno, name))
    return [(rel, lineno, name, 0) for rel, lineno, name in sorted(auto)]

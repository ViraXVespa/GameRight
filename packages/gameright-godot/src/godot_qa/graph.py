"""Reference graph behind the godot-qa unused checker: which GDScript funcs, vars and files are reachable from real roots.

Extracted from the demo's tools/lib/lint/unused_graph.py; the analysis
semantics are the demo's, unchanged. The demo's own path conventions
(the debug folder, the shot-flow folder, the hold file, which folders
hold live scripts) are GraphConfig fields with the demo's values as
defaults, so another Godot project can retarget the same engine by
passing a config instead of forking the code.

Roots: project.godot (autoloads, main scene), scenes a root reaches, paths named by tools/CI/flow data (CLI and test
roots), lifecycle hooks of every reached script, scene signal callbacks and flow `"method"` ops.
Edges are file/module aware: `Alias.fn` (const/var preload or load, class_name, autoload, `Dbg.script("x")` locals),
bare and `self.` calls through the extends chain, `super.`, overrides, `"res://dir/" + name` loaders whose stems are
named as strings, and string callbacks (`call("fn")`, `"prefix_" + x`). A call on a receiver we cannot type
(`host.fn`, `x.fn`, `).fn`) first resolves to same-named defs in related files (loaders, loaded files, siblings,
the extends chain: the facade convention) and otherwise reaches every same-named def as an UNRESOLVED edge.
Anything reached only through unresolved or ambiguous dynamic edges is reported `ambiguous`, never dead.
Nothing here deletes; `verified()` picks the rows `--apply` may remove and says why each other row is refused."""
from __future__ import annotations

import json
import re
import subprocess
from bisect import bisect_right
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from .model import DataFileError


@dataclass(frozen=True)
class GraphConfig:
    """A project's layout conventions for the unused graph; defaults are the demo's."""

    script_prefixes: tuple[str, ...] = ("scripts/", "tools/data/", "addons/")
    script_root: str = "scripts"
    debug_dir: str = "scripts/debug"
    flow_dirs: tuple[str, ...] = ("tools/data/shot-flows/",)
    hold_rel: str = "tools/data/unused_hold.json"
    # Text files under these prefixes never hold an apply plan (the demo
    # excluded its own lint sources, whose fixtures name symbols).
    text_skip_prefixes: tuple[str, ...] = ("tools/lib/lint/",)


DEFAULT_CONFIG = GraphConfig()

VIRTUAL = frozenset({
    "_init", "_static_init", "_enter_tree", "_exit_tree", "_ready", "_process", "_physics_process", "_input",
    "_shortcut_input", "_unhandled_input", "_unhandled_key_input", "_gui_input", "_draw", "_notification",
    "_get_configuration_warnings", "_get_property_list", "_validate_property", "_set", "_get",
    "_property_can_revert", "_property_get_revert", "_to_string", "_iter_init", "_iter_next", "_iter_get",
    "_can_drop_data", "_drop_data", "_get_drag_data", "_make_custom_tooltip", "_get_minimum_size", "_has_point",
    "_clips_input", "_mouse_enter", "_mouse_exit", "_import", "_export_begin", "_export_end", "_export_file",
    "_initialize", "_finalize", "_integrate_forces", "_input_event", "_mouse_shape_enter", "_mouse_shape_exit",
    "_get_tooltip", "_structured_text_parser", "_run", "_handles", "_edit", "_make_visible",
    "_get_plugin_name", "_has_main_screen", "_get_import_options", "_get_recognized_extensions",
})
FUNC_RE = re.compile(r"^(?:static[ \t]+)?func[ \t]+([A-Za-z_]\w*)[ \t]*\(")
VAR_RE = re.compile(r"^(?:@\w+(?:\([^)]*\))?[ \t]+)*(?:static[ \t]+)?var[ \t]+([A-Za-z_]\w*)")
ALIAS_RE = re.compile(r"(?:const|var)[ \t]+([A-Za-z_]\w*)[ \t]*(?::[^=]*)?:?=[ \t]*[\w.]*\([ \t]*[\"']res://([^\"']+\.gd)[\"'][ \t]*\)(?=[ \t]*(?:as[ \t]+\w+[ \t]*)?(?:$|[;#]))")
CALL_RES_RE = re.compile(r"\([ \t]*[\"']res://([^\"']+\.gd)[\"'][ \t]*\)[ \t]*(?:as[ \t]+\w+[ \t]*)?$")
DBG_ALIAS_RE = re.compile(r"(?:const|var)[ \t]+([A-Za-z_]\w*)[ \t]*(?::[^=]*)?:?=[ \t]*(?:Dbg\.)?(?:script|make)\([ \t]*\"([\w/]+)\"[ \t]*\)(?=[ \t]*(?:as[ \t]+\w+[ \t]*)?(?:$|[;#]))")
DBG_CALL_RE = re.compile(r"\b(?:Dbg\.)?(?:script|make)\([ \t]*\"([\w/]+)\"")
CLASS_RE = re.compile(r"^class_name[ \t]+([A-Za-z_]\w*)")
EXTENDS_RE = re.compile(r"^extends[ \t]+(?:\"res://([^\"]+\.gd)\"|([A-Za-z_]\w*))")
RES_RE = re.compile(r"res://([\w./-]+\.(?:gd|tscn|tres))")
UID_RE = re.compile(r"uid://[a-z0-9]+")
PATH_RE = re.compile(r"(?<![\w/])((?:scripts|tools/data|scenes)/[\w./-]+\.(?:gd|tscn|tres))")
DIR_PREFIX_RE = re.compile(r"[\"']res://([\w/]+/)[\"']")
TYPE_RE = re.compile(r"(?:\bvar[ \t]+)?([A-Za-z_]\w*)[ \t]*(?::[ \t]*([A-Z]\w*)\b[^=]*=?|:?=[ \t]*([A-Z]\w*)\.new\()")
RETCALL_RE = re.compile(r"(?:const|var)[ \t]+([A-Za-z_]\w*)[ \t]*(?::[^=]*)?:?=[ \t]*(?:pre)?load\([ \t]*[\"']res://([^\"']+\.gd)[\"'][ \t]*\)\.([A-Za-z_]\w*)\([ \t]*\)(?=[ \t]*(?:as[ \t]+\w+[ \t]*)?(?:$|[;#]))")
INNER_RE = re.compile(r"^class[ \t]+([A-Za-z_]\w*)")
INNER_DECL_RE = re.compile(r"^[ \t]+(?:static[ \t]+)?(?:func|var|const|signal)[ \t]+([A-Za-z_]\w*)", re.M)
LOCAL_RE = re.compile(r"\b(?:var|const|for)[ \t]+([A-Za-z_]\w*)")
# `var U = _util()` in a func body: U is whatever script `_util()` returns (`return load("res://..")`).
LOCAL_HELPER_RE = re.compile(r"^[ \t]+var[ \t]+([A-Za-z_]\w*)[ \t]*(?::[ \t]*\w+[ \t]*)?:?=[ \t]*([A-Za-z_]\w*)\([ \t]*\)[ \t]*$")
RET_LOAD_RE = re.compile(r"return[ \t]+(?:pre)?load\([ \t]*[\"']res://([^\"']+\.gd)[\"'][ \t]*\)(?:[ \t]+as[ \t]+\w+)?$")
METHOD_POS_RE = re.compile(r"\b(?:call|call_deferred|callv|has_method|connect|disconnect|is_connected|rpc|rpc_id|emit_signal|tween_method)[ \t]*\([ \t]*[\"'](\w+)[\"']|\bCallable[ \t]*\([^,()]+,[ \t]*[\"'](\w+)[\"']|[\"']method[\"'][ \t]*:[ \t]*[\"'](\w+)[\"']")
CHAIN_RE = re.compile(r"[ \t]*(?:static[ \t]+)?var[ \t]+([A-Za-z_]\w*)[ \t]*(?::[ \t]*\w+[ \t]*)?:?=[ \t]*([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+)[ \t]*$")
LIST_HEAD_RE = re.compile(r"^[ \t]*(?:const|var)[ \t]+([A-Za-z_]\w*)[ \t]*(?::[ \t]*[^=]+)?=?[ \t]*\[(.*)$")
FOR_IN_RE = re.compile(r"\bfor[ \t]+([A-Za-z_]\w*)[ \t]*(?::[ \t]*[A-Za-z_]\w+[ \t]*)?in[ \t]+([A-Za-z_]\w*)\b")
ASSIGN_ALIAS_RE = re.compile(r"\b(?:const|var)[ \t]+([A-Za-z_]\w*)[ \t]*(?::[ \t]*[A-Z]\w+[ \t]*)?:?=[ \t]*([A-Z]\w+)[ \t]*(?:\.new\s*\(|$|[;#])")
REBIND_ALIAS_RE = re.compile(r"^[ \t]*([A-Za-z_]\w*)[ \t]*:?=[ \t]*([A-Z]\w+)[ \t]*(?:\.new\s*\(|$|[;#])")
IDENT_ONLY_RE = re.compile(r"^[A-Za-z_]\w*$")
HOSTS = frozenset({"host", "_host", "h", "fac", "_fac", "p", "pt", "ui", "_ui", "owner_host"})
TOKEN_RE = re.compile(r"[A-Za-z_]\w*")
USE_RE = re.compile(r"(?:([A-Za-z_]\w*)[ \t]*\.[ \t]*|(\.)[ \t]*)?\b([A-Za-z_]\w*)\b")
IDENT = re.compile(r"[A-Za-z_]\w*")
SCHEMA_KEY_RE = re.compile(r'\[\s*["\']([A-Za-z_]\w*)["\']\s*,')
DYN_PROP_RE = re.compile(r"(?:\b(?:host|self)\.)?get\s*\(\s*name\s*\)|\b(?:host|self)\.set\s*\(\s*name\s*,")
STR_RE = re.compile(r"\"([^\"\\\n]*(?:\\.[^\"\\\n]*)*)\"|'([^'\\\n]*(?:\\.[^'\\\n]*)*)'")
# `(load("res://x.gd") as GDScript).call("fn", ..)`: a literal method on a literal-path script resolves to that script.
LOAD_CALL_RE = re.compile(r"\b(?:pre)?load[ \t]*\([ \t]*\"res://([^\"]+\.gd)\"[ \t]*\)(?:[ \t]+as[ \t]+GDScript)?[ \t]*\)?[ \t]*\.[ \t]*"
                          r"(?:call|call_deferred|callv)[ \t]*\([ \t]*[\"'](\w+)[\"']")
# `for skin in (load(FRAME_SET) as GDScript).get("SKINS")`: the loop var walks that script's preload list.
FOR_LOAD_LIST_RE = re.compile(r"\bfor[ \t]+([A-Za-z_]\w*)[ \t]*(?::[ \t]*\w+[ \t]*)?in[ \t]+\(?[ \t]*(?:pre)?load\([ \t]*(?:\"res://([^\"]+\.gd)\"|([A-Za-z_]\w*))[ \t]*\)"
                              r"(?:[ \t]+as[ \t]+GDScript)?[ \t]*\)?[ \t]*\.[ \t]*get\([ \t]*\"([A-Za-z_]\w*)\"[ \t]*\)")
NEW_INIT_RE = re.compile(r"\bvar[ \t]+([A-Za-z_]\w*)[ \t]*:[ \t]*\w+[ \t]*=[ \t]*([A-Z]\w*)\.new\(")
WRAP_LOAD_RE = re.compile(r"\([ \t]*(?:pre)?load\([ \t]*[\"']res://([^\"']+\.gd)[\"'][ \t]*\)[ \t]+as[ \t]+GDScript[ \t]*\)$")  # `(load("res://x.gd") as GDScript).fn(..)`
SELF_NEW_RE = re.compile(r"^[ \t]+var[ \t]+([A-Za-z_]\w*)[ \t]*(?::[ \t]*\w+[ \t]*)?:?=[ \t]*new\(")  # `var ui := new()`: own script
PATH_CONST_RE = re.compile(r"^const[ \t]+([A-Za-z_]\w*)[ \t]*(?::[ \t]*String[ \t]*)?:?=[ \t]*\"res://([^\"]+\.gd)\"[ \t]*$")
# `skin.callv("dress", ..)` on a receiver bound to a known script union: the method on each member that defines it.
RECV_CALL_RE = re.compile(r"\b([A-Za-z_]\w*)[ \t]*\.[ \t]*(?:call|call_deferred|callv)[ \t]*\([ \t]*\"(\w+)\"")
CALLISH = re.compile(r"\b(?:call|call_deferred|callv|Callable|has_method|connect|emit_signal|method|bind|callback|rpc)\b")
PREFIX_RE = re.compile(r"[\"']([A-Za-z_]\w*_)[\"'][ \t]*\+")
SUFFIX_RE = re.compile(r"\+[ \t]*[\"'](_\w+)[\"']")
FMT_RE = re.compile(r"[\"'](\w*)%s(\w*)[\"']")
FLOW_RE = re.compile(r"\"target\"\s*:\s*\"script:([\w/]+)\"[^{}]*?\"method\"\s*:\s*\"(\w+)\"|\"method\"\s*:\s*\"(\w+)\"[^{}]*?\"target\"\s*:\s*\"script:([\w/]+)\"")
FLOW_PROP_RE = re.compile(r"script:([\w/]+)\.(\w+)")  # shot-flow script:debug/foo.plant_x property get
# shot-flow `{"op": "call", "target": "host.ui", "method": "m"}` (a node, not script:): live when m has one def.
FLOW_OBJ_RE = re.compile(r"\{[^{}]*\"method\"\s*:\s*\"(\w+)\"[^{}]*\}")
METHOD_RE = re.compile(r"(?:\bmethod\s*=\s*|\"method\"\s*:\s*)\"(\w+)\"")
WRITE_AFTER = re.compile(r"[ \t]*(?:[-+*/%|&^]|<<|>>)?=(?!=)")
SKIP_PARTS = frozenset({"node_modules", "__pycache__", ".godot", ".git", "_logs", ".archive_worktrees", ".archive_export_cache", "retired"})
STRONG = ("call", "self", "alias", "super", "override", "host", "hook", "scene", "flow", "dynamic", "file", "load_call", "recv_call")
WEAK = ("unresolved", "dynamic_ambiguous", "arity_mismatch")

def code_of(raw: str) -> str:
    """The line with comments cut and string literal contents blanked (quotes and positions kept).

    Deliberately NOT unused.code_of, which shares this scan's
    shape: that one blanks the whole literal including its
    quotes (its callers count names, so a literal must leave no
    trace) and passes triple-quoted lines through untouched.
    This one keeps the quotes and the literal's width because
    the graph's analyses read string positions and shapes.
    Two readers, two truths — the split is a decision, not a
    copy waiting to be merged."""
    out, i, n = [], 0, len(raw)
    while i < n:
        ch = raw[i]
        if ch == "#":
            break
        if ch in "\"'":
            j = i + 1
            while j < n and raw[j] != ch:
                j += 2 if raw[j] == "\\" else 1
            width = min(j, n - 1) + 1 - i
            out.append(ch + " " * (width - 2) + ch if width >= 2 else " " * width)
            i = j + 1
            continue
        out.append(ch)
        i += 1
    return "".join(out)

def mask_multiline(text: str) -> tuple[list[str], set[int], list[tuple[int, str]]]:
    """Lines with every string that spans lines (triple-quoted, or a quote continued by a backslash) blanked to spaces,
    keeping line count and columns. Returns (lines, indices of its continuation lines, [(index, word)] inside them).
    Single-line strings stay as written: code_of/strings_of handle those per line. Comments end at the newline."""
    out, ml, words = [], set(), []
    buf, i, n, line = [], 0, len(text), 0
    while i < n:
        ch = text[i]
        if ch == "\n":
            out.append("".join(buf))
            buf, line, i = [], line + 1, i + 1
            continue
        if ch == "#":
            j = text.find("\n", i)
            j = n if j < 0 else j
            buf.append(text[i:j])
            i = j
            continue
        if ch in "\"'":
            q = text[i:i + 3] if text[i:i + 3] in ('"""', "'''") else ch
            j = i + len(q)
            while j < n and text[j:j + len(q)] != q and (len(q) == 3 or text[j] != "\n"):
                j += 2 if text[j] == "\\" else 1
            end = min(n, j + len(q))
            lit = text[i:end]
            if "\n" not in lit:
                buf.append(lit)
            else:
                first = True
                for part in lit.split("\n"):
                    if not first:
                        out.append("".join(buf))
                        buf, line = [], line + 1
                    if not first:
                        ml.add(line)
                    words.extend((line, w) for w in IDENT.findall(part))
                    keep = part[:len(q)] if first else ""
                    tail = part[-len(q):] if part.endswith(q) and not first else ""
                    buf.append(keep + " " * (len(part) - len(keep) - len(tail)) + tail)
                    first = False
            i = end
            continue
        buf.append(ch)
        i += 1
    out.append("".join(buf))
    if text.endswith("\n"):
        out.pop()
    return out, ml, words

def strings_of(raw: str) -> list[str]:
    head = raw
    cut = code_of(raw)
    if "#" in raw and len(cut) < len(raw):
        head = raw[:len(cut)]
    return [a or b for a, b in STR_RE.findall(head)]

def _split_top(text: str) -> list[str]:
    parts, depth, cur = [], 0, ""
    for ch in text:
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        if ch == "," and depth == 0:
            parts.append(cur)
            cur = ""
        else:
            cur += ch
    if cur.strip():
        parts.append(cur)
    return [x for x in parts if x.strip()]

def _arity(line: str) -> tuple[int, int]:
    """(required, max) params of a one-line def; (0, 99) when it cannot tell."""
    code = code_of(line)
    a = code.find("(")
    depth, b = 0, -1
    for j in range(a, len(code)):
        if code[j] == "(":
            depth += 1
        elif code[j] == ")":
            depth -= 1
            if depth == 0:
                b = j
                break
    if a < 0 or b < 0:
        return (0, 99)
    params = _split_top(code[a + 1:b])
    if any(x.strip().startswith("...") for x in params):
        return (len([x for x in params if "=" not in x and not x.strip().startswith("...")]), 99)
    return (len([x for x in params if "=" not in x]), len(params))

def _call_args(code: str, at: int) -> int:
    """Argument count of the call starting at code[at] ('(' expected), -1 when it is not a call or spans lines."""
    j = at
    while j < len(code) and code[j] in " \t":
        j += 1
    if j >= len(code) or code[j] != "(":
        return -1
    depth = 0
    for k in range(j, len(code)):
        if code[k] in "([{":
            depth += 1
        elif code[k] in ")]}":
            depth -= 1
            if depth == 0:
                return len(_split_top(code[j + 1:k]))
    return -2

def _paren_text(lines: list[str], start_idx: int, start_col: int):
    """Inner text of the '(' at lines[start_idx][start_col], across lines. None if unclosed."""
    depth, inner, i, col = 0, [], start_idx, start_col
    while i < len(lines):
        code = code_of(lines[i])
        j = col if i == start_idx else 0
        while j < len(code):
            ch = code[j]
            if ch in "([{":
                depth += 1
                if depth > 1 or ch != "(":
                    inner.append(ch)
            elif ch in ")]}":
                depth -= 1
                if depth == 0:
                    return i, j + 1, "".join(inner)
                inner.append(ch)
            elif depth:
                inner.append(ch)
            j += 1
        if depth:
            inner.append("\n")
        i += 1
        col = 0
    return None

def _bindable_param_type(typ: str) -> bool:
    """True for params call-site unions may type: GDScript, Array, or Array[T] of those."""
    t = typ.strip()
    if t in ("GDScript", "Array"):
        return True
    if t.startswith("Array[") and t.endswith("]"):
        inner = t[6:-1].strip()
        return inner in ("GDScript", "Array", "")
    return False

def _param_parts(inner: str) -> list[tuple[str, str]]:
    """(name, type-or-empty) for each parameter in a func signature inner string."""
    out = []
    for raw in _split_top(inner):
        bit = raw.strip().lstrip(".")
        if bit.startswith("..."):
            bit = bit[3:].lstrip()
        if not bit or bit in ("self", "cls"):
            continue
        name = bit.split(":")[0].split("=")[0].strip()
        typ = ""
        if ":" in bit:
            typ = bit.split(":", 1)[1].split("=")[0].strip().split()[0] if bit.split(":", 1)[1].split("=")[0].strip() else ""
        if name and IDENT_ONLY_RE.match(name):
            out.append((name, typ))
    return out

def listing(root: Path) -> list[Path]:
    """Every tracked or untracked-but-not-ignored file (git), else a walk that skips vendor/cache folders.
    Directories named like files (node_modules/sql.js) are never returned."""
    try:
        out = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=root, capture_output=True, check=True)
        names = [n for n in out.stdout.decode("utf-8", "replace").split("\0") if n]
        if names:
            return sorted(p for n in names if not SKIP_PARTS.intersection(n.split("/")) for p in [root / n] if p.is_file())
    except (OSError, subprocess.CalledProcessError):
        pass
    return sorted(p for p in root.rglob("*") if p.is_file() and not SKIP_PARTS.intersection(p.relative_to(root).parts))

class Script:
    def __init__(self, rel: str, text: str):
        self.rel = rel
        self.raw = text.splitlines()
        self.lines, self.ml_lines, self.ml_words = mask_multiline(text)
        self.inner: list[tuple[str, int, int, set[str]]] = []  # inner classes: (name, start idx, end idx, names declared inside)
        self.size = len(text.encode("utf-8"))
        self.funcs: dict[str, tuple[int, int, int]] = {}  # name -> (lineno, start idx, end idx)
        self.vars: dict[str, int] = {}
        self.exported: set[str] = set()
        self.parent = ""
        self.klass = ""
        self.aliases: dict[str, str] = {}
        self.dbg_aliases: dict[str, str] = {}
        self.loads: set[str] = set()
        self.dbg_names: set[str] = set()
        self.dir_prefixes: set[str] = set()
        self.uids: set[str] = set()
        self.var_type: dict[str, str] = {}
        self.var_chain: dict[str, str] = {}
        self.alias_targets: set[str] = set()
        self.dbg_targets: set[str] = set()
        self.list_idents: dict[str, list[str]] = {}
        self.path_consts: dict[str, str] = {}
        self.fn_scope: dict[str, dict[str, dict[str, str]]] = {}
        pend = []
        starts = []
        for i, raw in enumerate(self.lines):
            head = raw.split("#", 1)[0]
            m = FUNC_RE.match(head)
            if m:
                starts.append((i, m.group(1)))
            is_func = bool(m)
            m = VAR_RE.match(head)
            if m and not raw[:1].isspace():
                self.vars.setdefault(m.group(1), i + 1)
                if "@export" in head:
                    self.exported.add(m.group(1))
            m = EXTENDS_RE.match(head)
            if m:
                self.parent = m.group(1) or m.group(2)
            m = CLASS_RE.match(head)
            if m:
                self.klass = m.group(1)
            inner = raw[:1].isspace()
            for m in ALIAS_RE.finditer(head):
                self.alias_targets.add(m.group(2))
                if inner:
                    pend.append((i, "alias", m.group(1), m.group(2)))
                else:
                    self.aliases[m.group(1)] = m.group(2)
            for m in RETCALL_RE.finditer(head):
                self.alias_targets.add(m.group(2))
                pend.append((i, "ret", m.group(1), m.group(2) + "::" + m.group(3)))
            m = CHAIN_RE.match(head)
            if m:
                if inner:
                    pend.append((i, "chain", m.group(1), m.group(2)))
                else:
                    self.var_chain.setdefault(m.group(1), m.group(2))
            # Func signatures are parsed into fn_scope after spans are known; do not leak params
            # into file-level var_type (a `pt: Node` parameter must not type every `pt` in the file).
            if not is_func:
                m = NEW_INIT_RE.search(head)  # `var g: Node3D = PickupS.new()`: the instance is PickupS, not just Node3D
                if m:
                    if inner:
                        pend.append((i, "type", m.group(1), m.group(2)))
                    else:
                        self.var_type.setdefault(m.group(1), m.group(2))
                for m in TYPE_RE.finditer(head):
                    if inner:
                        pend.append((i, "type", m.group(1), m.group(2) or m.group(3)))
                    else:
                        self.var_type.setdefault(m.group(1), m.group(2) or m.group(3))
                m = ASSIGN_ALIAS_RE.search(head)
                if m:
                    if inner:
                        pend.append((i, "type", m.group(1), m.group(2)))
                    else:
                        self.var_type.setdefault(m.group(1), m.group(2))
                elif not head.lstrip().startswith(("const", "var", "for")):
                    m = REBIND_ALIAS_RE.match(head)
                    if m and inner:
                        pend.append((i, "type", m.group(1), m.group(2)))
            m = LOCAL_HELPER_RE.match(head) if inner else None
            if m:
                pend.append((i, "helper", m.group(1), m.group(2)))
            m = FOR_IN_RE.search(head)
            if m:
                pend.append((i, "list", m.group(1), m.group(2)))
            m = SELF_NEW_RE.match(head)
            if m:
                pend.append((i, "alias", m.group(1), rel))
            m = FOR_LOAD_LIST_RE.search(head)
            if m:
                pend.append((i, "loadlist", m.group(1), f"{m.group(2) or '@' + m.group(3)}|{m.group(4)}"))
            m = PATH_CONST_RE.match(head)
            if m:
                self.path_consts[m.group(1)] = m.group(2)
            for m in DBG_ALIAS_RE.finditer(head):
                self.dbg_targets.add(m.group(2))
                if inner:
                    pend.append((i, "dbg", m.group(1), m.group(2)))
                else:
                    self.dbg_aliases[m.group(1)] = m.group(2)
            for m in DBG_CALL_RE.finditer(head):
                self.dbg_names.add(m.group(1))
            for m in RES_RE.finditer(raw):
                self.loads.add(m.group(1))
            for m in DIR_PREFIX_RE.finditer(raw):
                self.dir_prefixes.add(m.group(1))
            self.uids.update(UID_RE.findall(raw))
        self.arity: dict[str, tuple[int, int]] = {}
        for i, name in starts:
            self.arity.setdefault(name, _arity(self.lines[i]))
        for i, raw in enumerate(self.lines):
            m = INNER_RE.match(raw)
            if m:
                end = i + 1
                while end < len(self.lines) and (not self.lines[end].strip() or self.lines[end][:1].isspace() or self.lines[end].startswith("#") or end in self.ml_lines):
                    end += 1
                names = set()
                for ln in self.lines[i + 1:end]:
                    names.update(INNER_DECL_RE.findall(ln))
                self.inner.append((m.group(1), i, end, names))
        for k, (i, name) in enumerate(starts):
            end = i + 1
            while end < len(self.lines):
                ln = self.lines[end]
                if ln and not ln[0].isspace() and not ln.startswith("#") and end not in self.ml_lines:
                    break
                end += 1
            self.funcs.setdefault(name, (i + 1, i, end))
        # Lookup indexes for inner_at/owner_of, built once here: the
        # spans are disjoint and start-ordered by construction (each
        # ends at the next top-level line; a masked multiline line
        # never starts one), so lookups bisect instead of scanning.
        self._func_spans = sorted((s, e, n) for n, (_l, s, e) in self.funcs.items())
        self._func_starts = [s for s, _e, _n in self._func_spans]
        self._inner_spans = sorted(self.inner, key=lambda c: c[1])
        self._inner_starts = [c[1] for c in self._inner_spans]
        self._parse_list_idents()
        for i, kind, name, val in pend:
            sc = self.fn_scope.setdefault(self.owner_of(i), {"alias": {}, "chain": {}, "type": {}, "dbg": {}, "ret": {}, "list": {}, "scripts": {}})
            sc.setdefault(kind, {}).setdefault(name, val)
        self.locals: dict[str, set[str]] = {}
        self.func_ret: dict[str, str] = {}
        for name, (_ln, a, e) in self.funcs.items():
            head = code_of(self.lines[a])
            pa = head.find("(")
            got = _paren_text(self.lines, a, pa) if pa >= 0 else None
            inner = got[2] if got else (head[pa + 1:head.rfind(")")] if 0 <= pa < head.rfind(")") else "")
            names = {n for n, _t in _param_parts(inner)}
            sc = self.fn_scope.setdefault(name, {"alias": {}, "chain": {}, "type": {}, "dbg": {}, "ret": {}, "list": {}, "scripts": {}})
            for pname, ptyp in _param_parts(inner):
                if ptyp:
                    sc["type"].setdefault(pname, ptyp)
            body = [code_of(x) for x in self.lines[a + 1:e]]
            for ln in body:
                names.update(LOCAL_RE.findall(ln))
            self.locals[name] = {n for n in names if n}
            real = [x.strip() for x in body if x.strip()]
            if len(real) == 1:
                m = RET_LOAD_RE.match(self.lines[a + 1 + body.index(next(x for x in body if x.strip()))].strip())
                if m:
                    self.func_ret[name] = m.group(1)
            elif real and re.fullmatch(r"return[ \t]+([A-Za-z_]\w*)", real[-1]):
                # lazy cache: `if _s == null: _s = load("res://x.gd")` ... `return _s` (one literal path only)
                var = real[-1].split()[-1]
                raws = [self.lines[a + 1 + k] for k, x in enumerate(body) if x.strip()]
                paths = {m.group(1) for r in raws for m in re.finditer(r"\b" + re.escape(var) + r"[ \t]*=[ \t]*(?:pre)?load\([ \t]*\"res://([^\"]+\.gd)\"", r)}
                if len(paths) == 1 and not any(re.search(r"\b" + re.escape(var) + r"[ \t]*=(?!=)", x) and "load(" not in x for x in real):
                    self.func_ret[name] = paths.pop()

    def _parse_list_idents(self) -> None:
        """Record const/var arrays whose every element is a bare identifier (preload/class aliases later)."""
        i, n = 0, len(self.lines)
        while i < n:
            head = code_of(self.lines[i])
            m = LIST_HEAD_RE.match(head)
            if not m:
                i += 1
                continue
            name, rest = m.group(1), m.group(2)
            depth = 1
            for ch in rest:
                if ch == "[":
                    depth += 1
                elif ch == "]":
                    depth -= 1
            buf, j = rest, i
            while depth > 0 and j + 1 < n:
                j += 1
                nxt = code_of(self.lines[j])
                buf += " " + nxt
                for ch in nxt:
                    if ch == "[":
                        depth += 1
                    elif ch == "]":
                        depth -= 1
            if depth != 0 or "]" not in buf:
                i += 1
                continue
            inner = buf[:buf.rfind("]")]
            elems = [x.strip() for x in _split_top(inner)]
            if elems and all(IDENT_ONLY_RE.match(e) for e in elems):
                self.list_idents.setdefault(name, elems)
            i = j + 1

    def inner_at(self, idx: int):
        i = bisect_right(self._inner_starts, idx) - 1
        if i >= 0:
            c = self._inner_spans[i]
            if c[1] <= idx < c[2]:
                return c
        return None

    def owner_of(self, idx: int) -> str:
        c = self.inner_at(idx)
        if c:
            return f"<class:{c[0]}>"
        i = bisect_right(self._func_starts, idx) - 1
        if i >= 0:
            s, e, name = self._func_spans[i]
            if s <= idx < e:
                return name
        return "<file>"

class Graph:
    def __init__(self, root: Path, files: list[Path] | None = None, config: GraphConfig = DEFAULT_CONFIG):
        self.root = root
        self.config = config
        self.scripts: dict[str, Script] = {}
        self.other: dict[str, str] = {}
        for p in files if files is not None else listing(root):
            rel = p.relative_to(root).as_posix()
            if rel.endswith(".gd"):
                if rel.startswith(config.script_prefixes) or "/" not in rel:
                    self.scripts[rel] = Script(rel, p.read_text(encoding="utf-8", errors="replace"))
            elif p.suffix in (".tscn", ".tres", ".godot", ".py", ".json", ".js", ".html", ".yml", ".yaml", ".cfg", ".uid", ".sh"):
                self.other[rel] = p.read_text(encoding="utf-8", errors="replace")
        self.klass = {s.klass: r for r, s in self.scripts.items() if s.klass}
        self.autoload = {}
        for m in re.finditer(r"^(\w+)=\"\*?res://([^\"]+\.gd)\"", self.other.get("project.godot", ""), re.M):
            self.autoload[m.group(1)] = m.group(2)
        self.uid_file = {}
        for rel, text in self.other.items():
            if rel.endswith(".gd.uid"):
                self.uid_file[text.strip()] = rel[:-4]
        self._near: dict[str, set[str]] = {}
        self.defs = defaultdict(list)
        for rel, s in self.scripts.items():
            for name in s.funcs:
                self.defs[name].append(rel)
        self._build_files()
        self._resolve_lists()
        self._bind_load_lists()
        self._bind_params()
        self._build_edges()

    # ---- files -------------------------------------------------------------------------------------------
    def _parent(self, rel: str) -> str:
        p = self.scripts[rel].parent if rel in self.scripts else ""
        return p if p.endswith(".gd") and p in self.scripts else self.klass.get(p, "")

    def chain(self, rel: str) -> list[str]:
        out = []
        while rel and rel not in out:
            out.append(rel)
            rel = self._parent(rel)
        return out

    def _build_files(self) -> None:
        self.file_edges: dict[str, set[str]] = defaultdict(set)
        self.loaders: dict[str, set[str]] = defaultdict(set)
        stems = defaultdict(set)
        for rel, s in self.scripts.items():
            for lit in (x for raw in s.lines for x in strings_of(raw)):
                stems[lit].add(rel)
        self.dyn_loaded: dict[str, str] = {}
        for rel, s in self.scripts.items():
            tgt = set(s.loads) | s.alias_targets | {self.uid_file[u] for u in s.uids if u in self.uid_file}
            p = self._parent(rel)
            if p:
                tgt.add(p)
            words = set(IDENT.findall("\n".join(code_of(x) for x in s.lines)))
            tgt |= {self.klass[w] for w in words if w in self.klass}
            tgt |= {self.autoload[w] for w in words if w in self.autoload}
            for name in s.dbg_names | s.dbg_targets:
                cand = f"{self.config.debug_dir}/{name}.gd"
                if cand in self.scripts:
                    tgt.add(cand)
            for prefix in s.dir_prefixes:
                for other in self.scripts:
                    if other.startswith(prefix) and other.endswith(".gd"):
                        stem = other[len(prefix):-3]
                        if stem in stems or other in tgt:
                            tgt.add(other)
                            self.dyn_loaded.setdefault(other, rel)
            tgt.discard(rel)
            self.file_edges[rel] = tgt
            for t in tgt:
                self.loaders[t].add(rel)
        for rel, text in self.other.items():
            if rel.endswith((".tscn", ".tres")):
                tgt = set(RES_RE.findall(text)) | {self.uid_file[u] for u in UID_RE.findall(text) if u in self.uid_file}
                self.file_edges[rel] = tgt
        game = set()
        proj = self.other.get("project.godot", "")
        game |= set(RES_RE.findall(proj))
        tools = set()
        for rel, text in self.other.items():
            if rel.endswith((".tscn", ".tres", ".uid")) or rel == "project.godot":
                continue
            found = set(RES_RE.findall(text))
            found |= {f"{self.config.script_root}/{m}.gd" for m in re.findall(r"script:([\w/]+)", text)}
            tools |= {f for f in found if f in self.scripts or f in self.other}
        self.roots_game, self.roots_tool = game, tools
        self.file_reach = self._walk_files(game | tools, set())
        self.file_ship = self._walk_files(game, {r for r in self.scripts if r.startswith(self.config.debug_dir + "/")})
        self.file_game = self._walk_files(game, set())

    def _walk_files(self, start: set[str], block: set[str]) -> set[str]:
        seen, todo = set(), [s for s in start if s not in block]
        while todo:
            f = todo.pop()
            if f in seen:
                continue
            seen.add(f)
            todo.extend(t for t in self.file_edges.get(f, ()) if t not in seen and t not in block)
        return seen

    def related(self, rel: str) -> set[str]:
        if rel in self._near:
            return self._near[rel]
        near = set(self.chain(rel)) | self.file_edges.get(rel, set()) | self.loaders.get(rel, set())
        for up in list(self.loaders.get(rel, ())):
            near |= self.file_edges.get(up, set())
        for other, s in self.scripts.items():
            if rel in self.chain(other):
                near.add(other)
        self._near[rel] = near
        return near

    # ---- edges -------------------------------------------------------------------------------------------
    def find(self, rel: str, name: str) -> str:
        for r in self.chain(rel):
            if name in self.scripts[r].funcs or name in self.scripts[r].vars:
                return r
        return ""

    def _build_edges(self) -> None:
        """edges[(rel, fn)] = [(target_rel, name, kind, lineno)]; fn '<file>' is top-level code."""
        self.edges: dict[tuple[str, str], list] = defaultdict(list)
        self.patterns: list[tuple[str, str, str, str, int]] = []  # (src_rel, src_fn, 'prefix'|'suffix', text, lineno)
        self.weak_strings: dict[str, list[str]] = defaultdict(list)
        self.arity_miss: list = []
        self.var_uses: dict[tuple[str, str], list] = defaultdict(list)  # (rel, var) -> [(src rel, lineno, 'r'|'w')]
        all_names = set(self.defs)
        self.lit_all = {lit for s0 in self.scripts.values() for ln in s0.lines for lit in strings_of(ln) if IDENT.fullmatch(lit)}
        var_owners = defaultdict(set)
        for rel, s in self.scripts.items():
            for v in s.vars:
                var_owners[v].add(rel)
        for rel, s in self.scripts.items():
            for ln, w in s.ml_words:  # names inside multi-line strings (JS/GLSL/text): a mention, never code
                if w in all_names or w in var_owners:
                    self.weak_strings[w].append(f"{rel}:{ln + 1}")
            near = None
            for idx, raw in enumerate(s.lines):
                src = (rel, s.owner_of(idx))
                head = raw.split("#", 1)[0]
                fdef = FUNC_RE.match(head)
                code = code_of(raw)
                callish = CALLISH.search(code) is not None
                mpos = {x for m in METHOD_POS_RE.finditer(raw) for x in m.groups() if x} if callish else set()
                lcall = {m.group(2): m.group(1) for m in LOAD_CALL_RE.finditer(raw)} if callish else {}
                rcall: dict[str, list[str]] = {}
                for m in (RECV_CALL_RE.finditer(raw) if callish else ()):
                    union = self.resolve_all(rel, [m.group(1)], 0, src[1]) if m.group(1) not in ("self", "load", "preload") else None
                    hits = [t for t in (self.find(p, m.group(2)) for p in union or ()) if t]
                    if hits:
                        rcall[m.group(2)] = hits
                for lit in strings_of(raw):
                    if IDENT.fullmatch(lit) and lit in var_owners and lit not in all_names:
                        self.weak_strings[lit].append(f"{rel}:{idx + 1}")
                    if IDENT.fullmatch(lit) and lit in all_names:
                        own = self.find(rel, lit)
                        if own and not callish:
                            # a literal naming a func of its own script (dispatch table, e.g. TABS [..., "_inv"])
                            self.edges[src].append((own, lit, "dynamic", idx + 1))
                        elif callish and lit in rcall:
                            self.edges[src].extend((t, lit, "recv_call", idx + 1) for t in rcall[lit])
                        elif callish and lit in lcall and lcall[lit] in self.scripts and self.find(lcall[lit], lit):
                            self.edges[src].append((self.find(lcall[lit], lit), lit, "load_call", idx + 1))
                        elif callish and (not mpos or lit in mpos):
                            own = self.find(rel, lit)
                            if own:
                                self.edges[src].append((own, lit, "dynamic", idx + 1))
                            else:
                                kind = "dynamic" if len(self.defs[lit]) == 1 else "dynamic_ambiguous"
                                self.edges[src].extend((t, lit, kind, idx + 1) for t in self.defs[lit])
                        else:
                            self.weak_strings[lit].append(f"{rel}:{idx + 1}")
                if callish:
                    for m in PREFIX_RE.finditer(raw):
                        self.patterns.append((rel, src[1], "prefix", m.group(1), idx + 1))
                    for m in SUFFIX_RE.finditer(raw):
                        self.patterns.append((rel, src[1], "suffix", m.group(1), idx + 1))
                    for m in FMT_RE.finditer(raw):
                        if m.group(1):
                            self.patterns.append((rel, src[1], "prefix", m.group(1), idx + 1))
                        if m.group(2):
                            self.patterns.append((rel, src[1], "suffix", m.group(2), idx + 1))
                vdef = VAR_RE.match(head) if not raw[:1].isspace() else None
                toks = [(m.start(), m.end(), m.group(0)) for m in TOKEN_RE.finditer(code)]
                for ti, (a, b, name) in enumerate(toks):
                    if code[a - 1:a].isdigit():
                        continue
                    if fdef and name == fdef.group(1) and a == code.find(fdef.group(1)):
                        continue
                    if vdef and name == vdef.group(1) and a == code.find(name):
                        continue
                    is_fn, is_var = name in all_names, name in var_owners
                    if not (is_fn or is_var):
                        continue
                    recv = self._receiver(code, toks, ti, raw)
                    targets, kind = [], ""
                    if recv is None and name in s.locals.get(src[1], ()):
                        continue
                    if src[1].startswith("<class:") and (recv is None or recv == ["self"]) and name in s.inner_at(idx)[3]:
                        continue
                    if recv is None or recv == ["self"]:
                        t = self.find(rel, name)
                        targets, kind = ([t], "call") if t else ([], "")
                    elif recv == ["super"]:
                        p = self._parent(rel)
                        t = self.find(p, name) if p else ""
                        targets, kind = ([t], "super") if t else ([], "")
                    else:
                        bases = self.resolve_all(rel, recv, 0, src[1])
                        if bases:
                            targets = [t for t in (self.find(base, name) for base in bases) if t]
                            kind = "alias"
                        elif bases is False:
                            targets, kind = [], ""
                        elif bases is None:
                            base = ""
                            nargs = _call_args(code, b)
                            if nargs == -1 and re.match(r"[ \t]*\.[ \t]*(?!(?:bind|unbind|call|call_deferred|callv|get_method|is_valid|get_object)\b)\w", code[b:]):
                                chained = True
                            else:
                                chained = False
                            if nargs == -1 and (chained or (not callish and (is_var or name in self.lit_all))):
                                if not is_var:
                                    continue
                                targets, kind = self._unresolved(rel, name, False, var_owners, recv)
                            else:
                                targets, kind = self._unresolved(rel, name, is_fn, var_owners, recv, nargs)
                    if not targets:
                        continue
                    after = code[b:]
                    for t in targets:
                        t, k2 = (t if isinstance(t, tuple) else (t, kind))
                        if name in self.scripts[t].funcs:
                            self.edges[src].append((t, name, k2, idx + 1))
                        else:
                            w = "w" if WRITE_AFTER.match(after) else "r"
                            self.var_uses[(t, name)].append((rel, idx + 1, w, k2, src[1], bool(re.search(r"\.new\(|instantiate\(|duplicate\(", after)) if w == "w" else False))
        for (src_rel, src_fn, how, text, ln) in self.patterns:
            hits = [(r, n) for n, rs in self.defs.items() for r in rs
                    if (n.startswith(text) if how == "prefix" else n.endswith(text))]
            kind = "dynamic" if len({n for _r, n in hits}) <= 8 else "dynamic_ambiguous"
            self.edges[(src_rel, src_fn)].extend((r, n, kind, ln) for r, n in hits)

        self._mark_schema_uses()
        self._mark_flow_props()

    def _mark_flow_props(self) -> None:
        """Shot-flow `script:debug/foo.plant_x` reads property `plant_x` on scripts/debug/foo.gd (shot_tool get()).

        These are live visual-check getters; without this they look like unused_var even though the flow
        instantiates the script and reads the property (and the getter has side effects).
        """
        for rel, text in self.other.items():
            for ln, line in enumerate(text.splitlines(), 1):
                for m in FLOW_PROP_RE.finditer(line):
                    gd = f"{self.config.script_root}/{m.group(1)}.gd"
                    name = m.group(2)
                    t = self.find(gd, name) if gd in self.scripts else ""
                    if not t:
                        continue
                    if name in self.scripts[t].vars:
                        self.var_uses[(t, name)].append((rel, ln, "r", "flow", "<flow>", False))
                    elif name in self.scripts[t].funcs:
                        self.edges[(rel, "<file>")].append((t, name, "flow", ln))

    def _schema_keys(self, rel: str, depth: int = 0, seen: set | None = None) -> set[str]:
        """String keys from `["name", ...]` rows in this script and its preload aliases (schema facades)."""
        seen = seen if seen is not None else set()
        if not rel or rel in seen or rel not in self.scripts or depth > 3:
            return set()
        seen.add(rel)
        s = self.scripts[rel]
        keys = {m.group(1) for raw in s.lines for m in SCHEMA_KEY_RE.finditer(raw)}
        for tgt in s.aliases.values():
            keys |= self._schema_keys(tgt, depth + 1, seen)
        return keys

    def _has_dyn_prop(self, rel: str) -> bool:
        """True when this script reads or writes a property by a `name` variable (`host.get(name)` / `get(name)`)."""
        if rel not in self.scripts:
            return False
        return any(DYN_PROP_RE.search(code_of(raw)) for raw in self.scripts[rel].lines)

    def _mark_schema_uses(self) -> None:
        """Vars listed as schema row keys are live when a host getv/get(name) (or a preloaded Access helper) reads them.

        This is the Balance / App.bal.getv / snapshot path: keys live in schema_*.gd, values on the vars_*.gd
        chain, and Access.getv does host.get(name). Without this, those vars look unused even though the
        debug menu, telemetry, and Balance.f/getv all go through the schema.
        """
        for rel, s in self.scripts.items():
            keys = self._schema_keys(rel)
            dyn = self._has_dyn_prop(rel) or any(self._has_dyn_prop(t) for t in s.aliases.values())
            if not keys or not dyn:
                continue
            src_ln = next((i + 1 for i, raw in enumerate(s.lines) if DYN_PROP_RE.search(code_of(raw))), 1)
            helper = next((t for t in s.aliases.values() if self._has_dyn_prop(t)), rel)
            if helper in self.scripts:
                src_ln = next((i + 1 for i, raw in enumerate(self.scripts[helper].lines) if DYN_PROP_RE.search(code_of(raw))), src_ln)
            for r in self.chain(rel):
                for v in self.scripts[r].vars:
                    if v in keys:
                        self.var_uses[(r, v)].append((helper, src_ln, "r", "dynamic", "<schema>", False))
            # also mark vars on scripts this one extends *from* already in chain; children that extend H:
            # Balance is the host; vars live on parent files in chain. Good.

    def _unresolved(
self, rel: str, name: str, is_fn: bool, var_owners, recv: list[str], nargs: int = -1) -> tuple[list[str], str]:
        cands = list(self.defs[name]) if is_fn else []
        if nargs >= 0 and cands:
            fit = [c for c in cands if self.scripts[c].arity[name][0] <= nargs <= self.scripts[c].arity[name][1]]
            if not fit:
                # No def takes this many args: an engine/inner-class method of the same name (e.g. Vector3.dot).
                # Only private names are worth a warning; public ones get no edge.
                if name.startswith("_"):
                    self.arity_miss.append((rel, name, nargs, cands))
                    return cands, "arity_mismatch"
                return [], ""
            cands = fit
        cands += [r for r in var_owners.get(name, ()) if r not in cands]
        if not cands:
            return [], ""
        if len(recv) == 1 and recv[0] in HOSTS:
            near = self.related(rel)
            close = [c for c in cands if c in near]
            if close:
                return [(c, "host" if c in close else "unresolved") for c in cands], ""
        return cands, "unresolved"

    @staticmethod
    def _receiver(code: str, toks: list, ti: int, raw: str = ""):
        """None for a bare name; else the dotted receiver chain before it (['?'] when it ends in ) or ])."""
        a = toks[ti][0]
        j = a - 1
        while j >= 0 and code[j] in " \t":
            j -= 1
        if j < 0 or code[j] != ".":
            return None
        chain = []
        k = ti
        pos = j
        while True:
            q = pos - 1
            while q >= 0 and code[q] in " \t":
                q -= 1
            if q < 0 or not (code[q].isalnum() or code[q] == "_"):
                if q >= 0 and code[q] == ")":
                    m = CALL_RES_RE.search(raw[:q + 1]) or WRAP_LOAD_RE.search(raw[:q + 1])
                    if m:
                        return ["@" + m.group(1)] + chain
                    m = re.search(r"(?<![\w.])([A-Za-z_]\w*)[ \t]*\.[ \t]*new\([^()]*\)$", code[:q + 1])
                    if m:
                        return [m.group(1)] + chain
                    m = re.search(r"(?<![\w.])([A-Za-z_]\w*)\(\s*\)$", code[:q + 1])
                    if m:
                        return ["#" + m.group(1)] + chain
                    # `load("res://x.gd")._helper().fn(..)`: whatever x.gd's `_helper()` returns (`return load(..)`).
                    m = re.search(r"\b(?:pre)?load\([ \t]*\"res://([^\"]+\.gd)\"[ \t]*\)[ \t]*\.[ \t]*([A-Za-z_]\w*)\([ \t]*\)$", raw[:q + 1])
                    if m:
                        return ["&" + m.group(1) + "::" + m.group(2)] + chain
                return ["?"] + chain if q >= 0 and code[q] in ")]\"'" else (chain or ["?"])
            k -= 1
            while k >= 0 and toks[k][1] != q + 1:
                k -= 1
            if k < 0:
                return ["?"]
            chain.insert(0, toks[k][2])
            p = toks[k][0] - 1
            while p >= 0 and code[p] in " \t":
                p -= 1
            if p < 0 or code[p] != ".":
                return chain
            pos = p

    def _resolve_lists(self) -> None:
        """Turn identifier arrays into unions of script paths when every element is a known alias/class/autoload."""
        self.script_lists: dict[str, dict[str, list[str]]] = {}
        for rel, s in self.scripts.items():
            out: dict[str, list[str]] = {}
            for name, idents in s.list_idents.items():
                paths = []
                ok = True
                for ident in idents:
                    path = s.aliases.get(ident) or self.klass.get(ident) or self.autoload.get(ident) or ""
                    if not path or path not in self.scripts:
                        ok = False
                        break
                    paths.append(path)
                if ok and paths:
                    out[name] = paths
            self.script_lists[rel] = out

    def _bind_load_lists(self) -> None:
        """`for x in (load(P) as GDScript).get("L")`: bind x to P's resolved preload list L (else leave it unknown)."""
        for rel, s in self.scripts.items():
            for sc in s.fn_scope.values():
                for var, spec in sc.get("loadlist", {}).items():
                    path, lname = spec.split("|", 1)
                    path = s.path_consts.get(path[1:], "") if path.startswith("@") else path
                    paths = self.script_lists.get(path, {}).get(lname)
                    if paths:
                        sc.setdefault("scripts", {}).setdefault(var, list(paths))

    def _arg_scripts(self, rel: str, fn: str, expr: str):
        """Scripts an argument names, or None if the value cannot be typed (taints the callee param)."""
        expr = expr.strip()
        if not expr:
            return set()
        m = re.match(r"(?:pre)?load\([ \t]*[\"']res://([^\"']+\.gd)[\"'][ \t]*\)", expr)
        if m:
            return {m.group(1)} if m.group(1) in self.scripts else None
        if IDENT_ONLY_RE.match(expr):
            if expr == "self":
                return {rel}
            paths = self.script_lists.get(rel, {}).get(expr)
            if paths:
                return set(paths)
            sc = self.scripts[rel].fn_scope.get(fn, {})
            lname = sc.get("list", {}).get(expr)
            if lname:
                paths = self.script_lists.get(rel, {}).get(lname) or sc.get("scripts", {}).get(lname)
                if paths:
                    return set(paths)
            path = self.scripts[rel].aliases.get(expr) or self.klass.get(expr) or self.autoload.get(expr) or ""
            if path in self.scripts:
                return {path}
            bound = sc.get("scripts", {}).get(expr)
            if bound:
                return set(bound)
            typ = sc.get("type", {}).get(expr) or self.scripts[rel].var_type.get(expr) or ""
            if typ:
                path = self.scripts[rel].aliases.get(typ) or self.klass.get(typ) or self.autoload.get(typ) or ""
                return {path} if path in self.scripts else None
            return None
        m = re.match(r"([A-Z]\w+)\.new\s*\(", expr)
        if m:
            path = self.scripts[rel].aliases.get(m.group(1)) or self.klass.get(m.group(1)) or ""
            return {path} if path in self.scripts else None
        return None

    def _bind_params(self) -> None:
        """Bind a GDScript/Array parameter to a script union only when every seen call site passes a resolved script/list value.

        An untyped or string/`call("name")` site for the same function name taints every def: better to leave
        the param unresolved than to treat a real dynamic callee as a known list member. List-valued arguments
        and `for x in list` bindings propagate until stable so `apply(host, SKINS)` can type `skin`.
        """
        sources: dict[tuple[str, str, str], set[str]] = {}
        tainted: set[tuple[str, str, str]] = set()
        sites: list[tuple[str, str, str, str, str, str]] = []
        dyn = set()
        for rel, s in self.scripts.items():
            for raw in s.lines:
                for hit in strings_of(raw):
                    if hit in self.defs and CALLISH.search(code_of(raw)):
                        dyn.add(hit)
        for rel, s in self.scripts.items():
            i, n = 0, len(s.lines)
            while i < n:
                code = code_of(s.lines[i])
                owner = s.owner_of(i)
                if FUNC_RE.match(code.split("#", 1)[0]):
                    i += 1
                    continue
                for m in re.finditer(r"(?:(?P<recv>[A-Za-z_]\w*)[ \t]*\.[ \t]*)?(?P<fn>[A-Za-z_]\w*)[ \t]*\(", code):
                    fname = m.group("fn")
                    if fname not in self.defs or fname in ("if", "elif", "while", "for", "match", "when", "func"):
                        continue
                    paren = _paren_text(s.lines, i, m.end() - 1)
                    if not paren:
                        continue
                    args = _split_top(paren[2])
                    recv_name = m.group("recv")
                    callees: list[tuple[str, str]] = []
                    fn_owner = owner if owner != "<file>" else ""
                    if recv_name:
                        base = self.resolve(rel, [recv_name], 0, fn_owner)
                        if base:
                            callees = [(base, fname)] if fname in self.scripts[base].funcs else []
                        elif base == "":
                            for t in self.defs[fname]:
                                for pname in self.scripts[t].locals.get(fname, ()):
                                    tainted.add((t, fname, pname))
                            continue
                        else:
                            continue
                    else:
                        t = self.find(rel, fname)
                        callees = [(t, fname)] if t else []
                    if fname in dyn:
                        for t, fn in (callees or [(d, fname) for d in self.defs[fname]]):
                            for pname in self.scripts[t].locals.get(fn, ()):
                                tainted.add((t, fn, pname))
                    for t, fn in callees:
                        head = code_of(self.scripts[t].lines[self.scripts[t].funcs[fn][1]])
                        pa = head.find("(")
                        got = _paren_text(self.scripts[t].lines, self.scripts[t].funcs[fn][1], pa) if pa >= 0 else None
                        # Call-site unions are only for GDScript/Array params (preload skin lists).
                        # A `pt: Node` annotation stays unresolved even if every visible site passes a script value.
                        parts = _param_parts(got[2] if got else "")
                        for idx, arg in enumerate(args):
                            if idx >= len(parts):
                                break
                            pname, ptyp = parts[idx]
                            if not _bindable_param_type(ptyp):
                                continue
                            sites.append((rel, fn_owner, t, fn, pname, arg))
                i += 1

        def lookup(rel: str, fn: str, expr: str):
            got = self._arg_scripts(rel, fn, expr)
            if got is not None:
                return got
            name = expr.strip()
            if not IDENT_ONLY_RE.match(name):
                return None
            sc = self.scripts[rel].fn_scope.get(fn, {}) if fn else {}
            keys = []
            if fn:
                keys.append((rel, fn, name))
                lname = sc.get("list", {}).get(name)
                if lname:
                    keys.append((rel, fn, lname))
            acc: set[str] = set()
            wait = False
            for key in keys:
                if key in tainted:
                    return None
                if key in sources:
                    acc.update(sources[key])
                elif key[2] in self.script_lists.get(rel, {}):
                    acc.update(self.script_lists[rel][key[2]])
                else:
                    wait = True
            if acc:
                return acc
            return "pending" if wait else None

        def propagate() -> bool:
            changed = False
            for rel, s in self.scripts.items():
                for fn, sc in s.fn_scope.items():
                    for local, lname in sc.get("list", {}).items():
                        src, dst = (rel, fn, lname), (rel, fn, local)
                        if src in tainted:
                            if dst not in tainted:
                                tainted.add(dst)
                                changed = True
                            continue
                        acc = set(sources.get(src, ()))
                        acc.update(self.script_lists.get(rel, {}).get(lname, ()))
                        if not acc:
                            continue
                        before = len(sources.get(dst, ()))
                        sources.setdefault(dst, set()).update(acc)
                        if len(sources[dst]) > before:
                            changed = True
            return changed

        changed = True
        while changed:
            changed = propagate()
            for rel, owner, t, fn, pname, arg in sites:
                key = (t, fn, pname)
                if key in tainted:
                    continue
                got = lookup(rel, owner, arg)
                if got == "pending":
                    continue
                if got is None:
                    tainted.add(key)
                    changed = True
                elif got:
                    before = len(sources.get(key, ()))
                    sources.setdefault(key, set()).update(got)
                    if len(sources[key]) > before:
                        changed = True
            if propagate():
                changed = True

        for (t, fn, pname), acc in sources.items():
            if (t, fn, pname) in tainted or not acc:
                continue
            sc = self.scripts[t].fn_scope.setdefault(fn, {"alias": {}, "chain": {}, "type": {}, "dbg": {}, "ret": {}, "list": {}, "scripts": {}})
            sc.setdefault("scripts", {})[pname] = sorted(p for p in acc if p in self.scripts)

    def resolve_all(self, rel: str, recv: list[str], depth: int = 0, fn: str = ""):
        """Scripts a receiver may name: a list of paths, None if unknown, False if a known non-script."""
        if not recv or recv[0] == "?":
            return None
        s = self.scripts[rel]
        head = recv[0]
        if fn and head in s.locals.get(fn, ()) and len(recv) == 1:
            sc = s.fn_scope.get(fn, {})
            union = sc.get("scripts", {}).get(head)
            if union:
                return [p for p in union if p in self.scripts]
            lname = sc.get("list", {}).get(head)
            if lname:
                paths = self.script_lists.get(rel, {}).get(lname) or sc.get("scripts", {}).get(lname)
                if paths:
                    return [p for p in paths if p in self.scripts]
        one = self.resolve(rel, recv, depth, fn)
        if one:
            return [one]
        if one is None:
            return False
        return None

    def resolve(self, rel: str, recv: list[str], depth: int = 0, fn: str = ""):
        """Script a receiver chain names: '' = unknown (untyped), None = known non-script (engine/global)."""
        if not recv or recv[0] == "?":
            return ""
        s = self.scripts[rel]
        head = recv[0]
        cur = None
        if head.startswith("@"):
            cur = head[1:]
        elif head.startswith("&"):
            path, f = head[1:].split("::")
            own = self.find(path, f) if path in self.scripts else ""
            cur = self.scripts[own].func_ret.get(f, "") if own else ""
            if not cur:
                return ""
        elif head.startswith("#"):
            own = self.find(rel, head[1:])
            cur = self.scripts[own].func_ret.get(head[1:], "") if own else ""
            if not cur:
                return ""
        elif head == "self":
            cur = rel
        elif fn and head in s.locals.get(fn, ()):
            sc = s.fn_scope.get(fn, {})
            if head in sc.get("alias", {}):
                cur = sc["alias"][head]
            elif head in sc.get("dbg", {}):
                cur = f"{self.config.debug_dir}/{sc['dbg'][head]}.gd"
            elif head in sc.get("type", {}):
                t = sc["type"][head]
                cur = sc.get("alias", {}).get(t) or s.aliases.get(t) or self.klass.get(t) or self._typed(rel, t, depth) or ""
            elif head in sc.get("ret", {}):
                path, f = sc["ret"][head].split("::")
                own = self.find(path, f) if path in self.scripts else ""
                cur = self.scripts[own].func_ret.get(f, "") if own else ""
            elif head in sc.get("helper", {}):
                own = self.find(rel, sc["helper"][head])
                cur = self.scripts[own].func_ret.get(sc["helper"][head], "") if own else ""
            elif head in sc.get("chain", {}) and depth < 3:
                cur = self.resolve(rel, sc["chain"][head].split("."), depth + 1, fn) or ""
            if not cur:
                return ""
        elif any(head in self.scripts[r].aliases for r in self.chain(rel)):
            cur = next(self.scripts[r].aliases[head] for r in self.chain(rel) if head in self.scripts[r].aliases)
        elif head in self.klass:
            cur = self.klass[head]
        elif head in self.autoload:
            cur = self.autoload[head]
        elif any(head in self.scripts[r].dbg_aliases for r in self.chain(rel)):
            cur = self.config.debug_dir + "/" + next(self.scripts[r].dbg_aliases[head] for r in self.chain(rel) if head in self.scripts[r].dbg_aliases) + ".gd"
        else:
            cur = self._typed(rel, head, depth)
            if not cur:
                if not hasattr(s, "locals_"):
                    s.locals_ = set(re.findall(r"\b(?:var|const|for)[ \t]+([A-Za-z_]\w*)", "\n".join(s.lines)))
                local = head in s.locals_
                return None if head[:1].isupper() and head not in self.defs and not local else ""
        for name in recv[1:]:
            if cur not in self.scripts:
                return ""
            nxt = ""
            for r in self.chain(cur):
                sc = self.scripts[r]
                if name in sc.aliases:
                    nxt = sc.aliases[name]
                    break
                t = self._typed(r, name, depth)
                if t:
                    nxt = t
                    break
            if not nxt:
                return ""
            cur = nxt
        return cur if cur in self.scripts else ""

    def _typed(self, rel: str, var: str, depth: int = 0) -> str:
        for r in self.chain(rel):
            sc = self.scripts[r]
            t = sc.var_type.get(var)
            if t:
                return sc.aliases.get(t) or self.klass.get(t) or ""
            c = sc.var_chain.get(var)
            if c and depth < 3:
                got = self.resolve(r, c.split("."), depth + 1)
                if got:
                    return got
        return ""

    def _overrides(self):
        for rel in self.scripts:
            ch = self.chain(rel)
            for up in ch[1:]:
                for name in self.scripts[rel].funcs:
                    if name in self.scripts[up].funcs:
                        yield (up, name, rel)

    # ---- reachability ------------------------------------------------------------------------------------
    def roots(self, files: set[str]) -> list[tuple[tuple[str, str], str]]:
        out = []
        for rel in files:
            if rel not in self.scripts:
                continue
            out.append(((rel, "<file>"), "file"))
            out.extend(((rel, f"<class:{c[0]}>"), "file") for c in self.scripts[rel].inner)
            for name in self.scripts[rel].funcs:
                if name in VIRTUAL:
                    out.append(((rel, name), "hook"))
        for rel, text in self.other.items():
            if rel.endswith(".tscn"):
                for m in METHOD_RE.finditer(text):
                    for t in self.defs.get(m.group(1), []):
                        if t in files:
                            out.append(((t, m.group(1)), "scene"))
            elif not rel.endswith((".uid", ".godot")):
                for m in FLOW_RE.finditer(text):
                    path, meth = (m.group(1), m.group(2)) if m.group(1) else (m.group(4), m.group(3))
                    t = f"{self.config.script_root}/{path}.gd"
                    if t in self.scripts and t in files:
                        f = self.find(t, meth)
                        if f:
                            out.append(((f, meth), "flow"))
                if rel.startswith(self.config.flow_dirs):
                    for m in FLOW_OBJ_RE.finditer(text):
                        defs = self.defs.get(m.group(1), [])
                        tm = re.search(r"\"target\"\s*:\s*\"([A-Za-z_]\w*)((?:\.[A-Za-z_]\w*)*)\"", m.group(0))
                        if tm and tm.group(1) in self.autoload and self.autoload[tm.group(1)] in self.scripts:
                            # `"target": "App.prog"`: the autoload's typed var chain names the script
                            t = self.resolve(self.autoload[tm.group(1)], ["self"] + [x for x in tm.group(2).split(".") if x])
                            f = self.find(t, m.group(1)) if t else ""
                            if f and f in files:
                                out.append(((f, m.group(1)), "flow"))
                                continue
                        if "script:" not in m.group(0) and len(defs) == 1 and defs[0] in files:
                            out.append(((defs[0], m.group(1)), "flow"))
        return out

    def reach(self, files: set[str], kinds: tuple[str, ...]) -> dict[tuple[str, str], tuple]:
        over = defaultdict(list)
        for up, name, child in self._overrides():
            over[(up, name)].append(child)
        seen: dict[tuple[str, str], tuple] = {}
        todo = []
        for node, why in self.roots(files):
            if node not in seen:
                seen[node] = (why, "", 0)
                todo.append(node)
        while todo:
            node = todo.pop()
            nxt = [(t, n, k, ln) for t, n, k, ln in self.edges.get(node, ()) if k in kinds]
            nxt += [(c, node[1], "override", 0) for c in over.get(node, ())]
            for t, n, k, ln in nxt:
                if t not in files:
                    continue
                key = (t, n)
                if key not in seen:
                    seen[key] = (k, f"{node[0]}:{ln}" if ln else node[0], ln)
                    todo.append(key)
        return seen

    def analyse(self) -> dict:
        strong = self.reach(self.file_reach, STRONG)
        full = self.reach(self.file_reach, STRONG + WEAK)
        ship_files = self.file_ship
        ship = self.reach(ship_files, STRONG + WEAK)
        rows = defaultdict(list)
        refs_in = defaultdict(list)
        for src, outs in self.edges.items():
            for t, n, k, ln in outs:
                if (t, n) != src:
                    refs_in[(t, n)].append((src, k, ln))
        tokens = defaultdict(int)
        for rel, s in self.scripts.items():
            for raw in s.lines:
                for w in IDENT.findall(code_of(raw)):
                    tokens[w] += 1
        other_words = defaultdict(list)
        for rel, text in self.other.items():
            if rel.endswith(".uid") or rel == self.config.hold_rel or rel.startswith(self.config.text_skip_prefixes):
                continue
            for w in set(IDENT.findall(text)):
                other_words[w].append(rel)
        seen_miss = set()
        for rel, name, nargs, cands in self.arity_miss:
            if (rel, name, nargs) in seen_miss:
                continue
            seen_miss.add((rel, name, nargs))
            ln = next((i + 1 for i, raw in enumerate(self.scripts[rel].lines) if re.search(r"\." + name + r"[ \t]*\(", code_of(raw))), 0)
            src_fn = self.scripts[rel].owner_of(ln - 1) if ln else "<file>"
            if (rel, src_fn) not in full and src_fn != "<file>":
                continue
            sig = ", ".join(f"{c}({self.scripts[c].arity[name][0]}..{self.scripts[c].arity[name][1]})" for c in cands[:3])
            rows["arity_mismatch"].append(dict(rel=rel, line=ln, name=name, bytes=self.scripts[rel].size, scope=self.scope(rel), conf="medium",
                                               why=f"untyped call .{name}() with {nargs} arg(s) matches no def's arity ({sig}); likely a broken call or a target the sweep cannot see"))
        orphan = sorted(r for r in self.scripts if r not in self.file_reach)
        for rel in orphan:
            s = self.scripts[rel]
            stem = rel.rsplit("/", 1)[-1][:-3]
            mention = [r for r, s2 in self.scripts.items() if r != rel and (any(stem == x for raw in s2.lines for x in strings_of(raw))
                       or any(w == stem for _l, w in s2.ml_words) or ("res://" + rel) in "\n".join(s2.raw))]
            mention += [r for r, t in self.other.items() if rel in t and not r.endswith(".uid")]
            conf = "medium" if mention else "high"
            why = "never loaded: no preload/load/res:// path, uid, class_name, extends or Dbg/dir loader reaches it from project.godot, scenes or tool roots"
            if mention:
                why += "; name appears in " + ", ".join(mention[:3])
            rows["orphan_file"].append(dict(rel=rel, line=1, name=rel.rsplit("/", 1)[-1], bytes=s.size, conf=conf,
                                             scope=self.scope(rel), why=why, funcs=sorted(s.funcs)))
        for rel, s in self.scripts.items():
            if rel not in self.file_reach:
                continue
            for name, (ln, _a, _b) in s.funcs.items():
                if name in VIRTUAL:
                    continue
                key = (rel, name)
                base = dict(rel=rel, line=ln, name=name, bytes=s.size, scope=self.scope(rel))
                if key in strong:
                    if key not in ship and rel in ship_files:
                        k, via, _ = strong[key]
                        rows["debug_only"].append(dict(base, conf="info", why=f"shipped script, reached only from debug/tool code (first via {via}, {k})"))
                    continue
                if key in full:
                    callers = [f"{a[0][0]}:{a[2]}" for a in refs_in[key] if a[0] in full and a[1] in WEAK]
                    rows["ambiguous"].append(dict(base, conf="low", why=f"reached only through untyped receivers or ambiguous strings: {', '.join(callers[:4]) or full[key][1]}"))
                    continue
                inn = refs_in[key]
                weak_s = self.weak_strings.get(name, [])
                elsewhere = other_words.get(name, [])
                extra = ""
                if weak_s:
                    extra += f"; plain string \"{name}\" at {', '.join(weak_s[:3])}"
                if elsewhere:
                    extra += f"; word in {', '.join(elsewhere[:3])}"
                conf = "medium" if (weak_s or elsewhere) else "high"
                selfrec = [e for e in self.edges.get(key, ()) if (e[0], e[1]) == key]
                if not inn:
                    own_tokens = tokens[name] - len(self.defs[name]) - len(selfrec)
                    if selfrec and own_tokens <= 0:
                        rows["unused"].append(dict(base, conf=conf, why="only calls itself (self-recursion); nothing else references it" + extra))
                    elif own_tokens <= 0:
                        rows["unused"].append(dict(base, conf=conf, why="no reference anywhere" + extra))
                    else:
                        other = [r for r in self.defs[name] if r != rel]
                        rows["shadowed"].append(dict(base, conf=conf, why=f"name used {own_tokens}x but every use resolves to another def ({', '.join(other[:3]) or 'a var/local'})" + extra))
                else:
                    srcs = sorted({f"{a[0][0]}:{a[2]}({a[0][1]})" for a in inn})
                    weak_in = any(a[1] in WEAK for a in inn)
                    rows["dead_chain"].append(dict(base, conf="medium" if weak_in else conf,
                                                   why="only called from unreachable code: " + ", ".join(srcs[:4]) + extra,
                                                   callers=[[a[0][0], a[0][1]] for a in inn]))
        self._cycles(rows["dead_chain"])
        for (rel, v), line in ((k, ln) for rel, s in self.scripts.items() for k, ln in (((rel, v), ln) for v, ln in s.vars.items())):
            if rel not in self.file_reach or v in self.scripts[rel].exported:
                continue
            uses = self.var_uses.get((rel, v), [])
            s = self.scripts[rel]
            base = dict(rel=rel, line=line, name=v, bytes=s.size, scope=self.scope(rel))
            strs = self.weak_strings.get(v, []) + other_words.get(v, [])
            if not uses:
                rows["unused_var"].append(dict(base, conf="medium" if strs else "high", why="declared, never read or written" + (f"; word also in {', '.join(strs[:3])}" if strs else "")))
            elif all(u[2] == "w" for u in uses):
                firsts = ", ".join(f"{u[0]}:{u[1]}" for u in uses[:3])
                note = f"; name also a string/word at {', '.join(strs[:2])} (reflective access possible)" if strs else ""
                rows["write_only_var"].append(dict(base, conf="low" if strs else "medium", why=f"assigned ({firsts}) but never read; the assignment and its initializer stay live (side effects){note}"))
            else:
                writers = {(u[0], u[4]) for u in uses if u[2] == "w"}
                if writers and any(u[5] for u in uses) and all((u[0], u[4]) in writers for u in uses):
                    init = ", ".join(sorted(f"{a}:{b}" for a, b in writers))
                    live = [w for w in writers if w in full]
                    rows["init_only_var"].append(dict(base, conf="low" if strs else "medium",
                        why=f"built and configured only inside its initializer ({init}){' which IS called (live)' if live else ''}; no other code reads it; the node/value is created but has no consumer, so this is not a zero-caller function"))
        for k in rows:
            rows[k].sort(key=lambda r: (r["rel"], r["line"]))
        self.full, self.strong = full, strong
        return rows

    def _cycles(self, chain_rows: list[dict]) -> None:
        dead = {(r["rel"], r["name"]) for r in chain_rows}
        adj = {n: {(t, m) for t, m, _k, _l in self.edges.get(n, ()) if (t, m) in dead and (t, m) != n} for n in dead}
        for r in chain_rows:
            start = (r["rel"], r["name"])
            seen, todo = set(), list(adj[start])
            while todo:
                n = todo.pop()
                if n == start:
                    r["why"] = "cycle among unreachable funcs; " + r["why"]
                    break
                if n in seen:
                    continue
                seen.add(n)
                todo.extend(adj.get(n, ()))

    def scope(self, rel: str) -> str:
        if rel.startswith(self.config.debug_dir + "/"):
            return "debug"
        if rel in self.file_ship:
            return "ship"
        if rel in self.file_game:
            return "game"
        return "tool"

def load_hold(root: Path, hold_rel: str = DEFAULT_CONFIG.hold_rel) -> dict[tuple[str, str], str]:
    """The hold file's entries as {(path, name): why}, validated at
    the load: the file is user-maintained, so unreadable JSON, a
    top level that is not an object with a "hold" list, an entry
    missing "path"/"name"/"why", or one of those fields not a
    string raises DataFileError naming the problem instead of
    crashing the sweep further down."""
    p = root / hold_rel
    if not p.is_file():
        return {}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
        raise DataFileError(f"hold file {hold_rel} cannot be read as JSON: {e}") from None
    if not isinstance(data, dict) or not isinstance(data.get("hold"), list):
        raise DataFileError(f"hold file {hold_rel} must be a JSON object with a \"hold\" list")
    out: dict[tuple[str, str], str] = {}
    for n, h in enumerate(data["hold"], 1):
        if not isinstance(h, dict) or any(k not in h for k in ("path", "name", "why")):
            raise DataFileError(f"hold file {hold_rel} entry {n} must name \"path\", \"name\" and \"why\"")
        for k in ("path", "name", "why"):
            if not isinstance(h[k], str):
                raise DataFileError(f"hold file {hold_rel} entry {n} \"{k}\" is not a string")
        out[(h["path"], h["name"])] = h["why"]
    return out

def verified(g: Graph, rows: dict, hold: dict) -> tuple[list[dict], list[dict]]:
    """(removable, refused). A row is removable only when it is high confidence, has no plain-string or
    non-GDScript mention, no override/inherited twin, no hook-like name, no dynamic name pattern match,
    is not held, and (dead_chain) every caller is itself removable. Files: high-confidence orphans only."""
    pats = [(how, text) for _r, _f, how, text, _l in g.patterns]
    weak_in = {t for outs in g.edges.values() for t, _n, k, _l in outs if k in WEAK}
    ok, refused = [], []
    cand = {}
    for kind in ("unused", "shadowed", "dead_chain", "orphan_file", "unused_var"):
        for r in rows.get(kind, []):
            reason = ""
            name, rel = r["name"], r["rel"]
            if (rel, name) in hold or (rel, "*") in hold:
                reason = "held: " + hold.get((rel, name), hold.get((rel, "*"), ""))
            elif r["conf"] != "high":
                reason = f"confidence {r['conf']}"
            elif rel.startswith("addons/") or (rel in g.scripts and any(ln.strip().startswith("@tool") for ln in g.scripts[rel].lines[:5])):
                reason = "editor/@tool or addon script"
            elif kind != "orphan_file" and rel in g.scripts and any(name in c[3] for c in g.scripts[rel].inner):
                reason = "also declared inside an inner class of this file (ambiguous owner)"
            elif kind == "orphan_file" and rel in weak_in:
                reason = "untyped/dynamic calls elsewhere may target its funcs"
            elif kind != "orphan_file" and (name.startswith(("_on_", "_js_")) or name in VIRTUAL):
                reason = "hook-like name"
            elif kind != "orphan_file" and any((n.startswith(t) if h == "prefix" else n.endswith(t)) for h, t in pats for n in [name]):
                reason = "matches a dynamic name pattern"
            elif kind not in ("orphan_file", "unused_var") and any(name in g.scripts[x].funcs for x in g.chain(rel)[1:] + [o for o in g.scripts if rel in g.chain(o)[1:]]):
                reason = "inherited/overridden twin"
            elif kind != "orphan_file" and rel in g.scripts and _annotated(g.scripts[rel], r["line"]):
                reason = "annotated declaration"
            if reason:
                refused.append(dict(r, kind=kind, refuse=reason))
            else:
                cand[(rel, name)] = dict(r, kind=kind)
    changed = True
    while changed:
        changed = False
        for key, r in list(cand.items()):
            if r["kind"] == "dead_chain" and any(tuple(c) not in cand for c in r.get("callers", [])):
                refused.append(dict(r, refuse="a caller is not itself verified-removable"))
                del cand[key]
                changed = True
    ok = list(cand.values())
    return ok, refused

def _annotated(s: Script, line: int) -> bool:
    i = line - 2
    while i >= 0 and s.lines[i].strip().startswith("##"):
        i -= 1
    return i >= 0 and s.lines[i].strip().startswith("@") and not s.lines[i].strip().startswith("@warning_ignore")

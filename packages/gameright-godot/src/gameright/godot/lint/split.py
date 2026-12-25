from __future__ import annotations
import collections
import re
from pathlib import Path
from .common import Refused, iter_gd, live_gd
from .requal_scan import kinds


HOSTCALLS = (
    "get_tree get_node get_node_or_null get_viewport get_window add_child remove_child queue_free "
    "get_children get_child get_child_count get_parent get set has_method call call_deferred "
    "is_inside_tree create_tween set_process set_process_input set_physics_process add_to_group remove_from_group "
    "is_in_group tr tr_n emit_signal connect disconnect is_connected get_meta set_meta has_meta notification "
    "to_global to_local look_at get_instance_id is_queued_for_deletion find_child get_index "
    "is_processing is_physics_processing set_process_unhandled_input is_visible_in_tree"
).split()


HOSTVALS = frozenset(HOSTCALLS) - {"get", "set", "call"}  # bare (no `(`) = a bound Callable: tw.finished.connect(queue_free)


HOSTPROPS = frozenset(
    (
        "position global_position rotation global_rotation scale transform global_transform basis "
        "visible name owner modulate process_mode"
    ).split()
)  # bare Node/Node3D/CanvasItem members


STRCALL = re.compile(r"(?:call_deferred|callv|call|has_method)\(\s*[\"'](\w+)[\"']")


START = re.compile(
    r"^(?P<func>(?:static\s+)?func\s+(?P<fn>\w+))|^const\s+(?P<cn>\w+)|^(?:@[\w()\", ]+\s+)?(?:static\s+)?var\s+(?P<vn>\w+)"
    r"|^(?:extends|class_name|signal|enum|class|@)\b"
)


def parse_items(text: str):
    """-> items: dicts kind(pre/func/const/var/other) name lines."""
    lines = text.split("\n")
    starts = [i for i, l in enumerate(lines) if START.match(l)]
    for k, i in enumerate(starts):  # pull directly-attached comment lines up to this item
        j = i
        floor = starts[k - 1] + 1 if k else 0
        while j - 1 >= floor and lines[j - 1].startswith("#"):
            j -= 1
        starts[k] = j
    items = []
    if starts and starts[0] > 0:
        items.append({"kind": "pre", "name": None, "lines": lines[: starts[0]]})
    for k, i in enumerate(starts):
        end = starts[k + 1] if k + 1 < len(starts) else len(lines)
        block = lines[i:end]
        head = next(l for l in block if not l.startswith("#"))
        m = START.match(head)
        kind, name = ("other", None)
        if m.group("fn"):
            kind, name = "func", m.group("fn")
        elif m.group("cn"):
            kind, name = "const", m.group("cn")
        elif m.group("vn"):
            kind, name = "var", m.group("vn")
        items.append(
            {"kind": kind, "name": name, "lines": block, "static": head.startswith("static") if kind == "func" else None}
        )
    return items


def _body(it) -> str:
    return "\n".join(it["lines"])


def _refs(it, names) -> set[str]:
    t = _body(it)
    cls = kinds(t)
    out = set()
    for n, k in names.items():
        for m in re.finditer(r"(?<![\w.])" + re.escape(n) + (r"(?=\()" if k == "func" else r"\b"), t):
            ls = t.rfind("\n", 0, m.start()) + 1
            if cls[m.start()] == "c" and not re.match(r"\s*(static\s+)?(func|var|const)\s+$", t[ls : m.start()]):
                out.add(n)
                break
    return out - {it["name"]}


def _host_body(it, facade, owner, inst, pre, stem, alias, htype="Node"):
    """Rewrite an instance func into a static host-first func -> (text, helper stems used)."""
    t = _body(it)
    cls = kinds(t)
    deps = set()
    loc = set(re.findall(r"\b(?:var|const|for)\s+(\w+)", t)) | set(re.findall(r"[(,]\s*(\w+)\s*[:,)=]", t[: t.index(":\n")]))
    head = re.search(r"^[ \t]*(?:static\s+)?func\s+" + re.escape(it["name"]) + r"\(", t, re.M)
    if "host" in loc:
        raise Refused(f"{it['name']} has a local or param named host (the injected node param); rename it first")
    out, last = [], 0
    for m in re.finditer(r"(?<![\w.$%&@\"'])[A-Za-z_]\w*", t):
        if cls[m.start()] != "c" or m.start() < head.end():
            continue
        n, e = m.group(), m.end()
        call = t[e : e + 1] == "("
        ls = t.rfind("\n", 0, m.start()) + 1
        if re.match(r"\s*(static\s+)?(func|var|const)\s+$", t[ls : m.start()]) or re.search(r"\bfor\s+$", t[ls : m.start()]):
            continue
        rep_ = None
        if n == "self":
            rep_ = "host"
        elif n in inst:
            if not call:
                raise Refused(f"{it['name']} uses func {n} without '('; wrap it by hand")
            q = "" if owner[n] == stem else alias[owner[n]] + "."
            if q:
                deps.add(owner[n])
            rep_ = q + n + "(host" + ("" if t[e + 1 : e + 2] == ")" else ", ")
            e += 1
        elif n in facade and n not in owner and not (facade[n] == "const" and n in pre):
            if n in loc:
                raise Refused(f"{it['name']} has a local named like facade {n}; rename it first")
            if facade[n] == "func" and not call:
                raise Refused(f"{it['name']} uses func {n} without '('; wrap it by hand")
            rep_ = "host." + n
        elif ((n in HOSTCALLS and call) or (not call and (n in HOSTVALS or n in HOSTPROPS))) and n not in loc and n not in facade:
            rep_ = "host." + n
        if rep_:
            out.append(t[last : m.start()] + rep_)
            last = e
    out.append(t[last:])
    t = "".join(out)
    code = kinds(t)
    used_host = any(code[m.start()] == "c" for m in re.finditer(r"\bhost\b", t))
    host_name = "host" if used_host or "_host" in loc else "_host"
    t = t[: head.start()] + re.sub(
        r"^([ \t]*)(?:static\s+)?func\s+(\w+)\(\)?",
        lambda k: k.group(1) + "static func " + k.group(2) + ("(%s: %s)" if k.group(0).endswith(")") else "(%s: %s, ") % (host_name, htype),
        t[head.start() :],
        count=1,
        flags=re.M,
    )
    return t, deps


def _sig_of(it):
    b = _body(it)
    i0 = b.index("(", b.index("func"))
    d = 0
    i1 = len(b) - 1
    for k in range(i0, len(b)):
        d += (b[k] == "(") - (b[k] == ")")
        if d == 0:
            i1 = k
            break
    e = b.index(":\n", i1) if ":\n" in b[i1:] else len(b)
    sig = b[: e + 1]
    inner, depth, cur, params = b[i0 + 1 : i1], 0, "", []
    for ch in inner:
        depth += ch in "([{"
        depth -= ch in ")]}"
        if ch == "," and depth == 0:
            params.append(cur)
            cur = ""
        else:
            cur += ch
    if cur.strip():
        params.append(cur)
    names = [re.match(r"\s*(\w+)", p).group(1) for p in params]
    ret = re.search(r"->\s*(\w+)", b[i1:e])
    return sig, names, (ret.group(1) if ret else None)


def _outside(path: Path, root: Path) -> collections.Counter:
    rel = path.resolve().relative_to(root.resolve()).as_posix()
    alias = re.compile(r'(?:const|var)\s+(\w+)\s*(?::[^=]*)?:?=\s*(?:preload|load)\("res://' + re.escape(rel) + r'"\)')
    cnt: collections.Counter = collections.Counter()
    for f in live_gd(root):
        if f.resolve() == path.resolve():
            continue
        t = f.read_text(encoding="utf-8-sig", errors="replace")
        for a in {m.group(1) for m in alias.finditer(t)}:
            for m in re.finditer(r"\b" + re.escape(a) + r"\.(\w+)", t):
                cnt[m.group(1)] += 1
    return cnt


def _outside_strs(root: Path) -> collections.Counter:
    cnt: collections.Counter = collections.Counter()
    for f in [*live_gd(root), *iter_gd(root, sub="tests")]:
        cnt.update(STRCALL.findall(f.read_text(encoding="utf-8-sig", errors="replace")))
    return cnt


def _camel(s: str) -> str:
    return "".join(w.capitalize() for w in s.split("_") if w)


def _helper_dir(path: Path, in_folder: bool = False) -> tuple[Path, str]:
    """(folder for new helpers, cluster stem). Facade beside its folder -> `<dir>/<stem>/`; a helper
    already inside a cluster folder (`<dir>/<stem>/x.gd` with `<dir>/<stem>.gd` present, or --in-folder
    for facade-less families) -> the same folder."""
    par = path.resolve().parent
    if path.stem != par.name and ((par.parent / (par.name + ".gd")).is_file() or in_folder):
        return par, par.name
    return par / path.stem, path.stem


def _split_list_lines(items, path: Path, root: Path) -> list[str]:
    names = {it["name"]: it["kind"] for it in items if it["name"]}
    ext = _outside(path, root)
    lines = []
    for it in items:
        if not it["name"]:
            continue
        sz = len(_body(it).encode()) + len(it["lines"])
        r = sorted(_refs(it, names))
        extra = f" ext={ext[it['name']]}" if ext[it["name"]] else ""
        lines.append(f"{it['kind']:5} {it['name']:<28}{sz:>6}B uses={r}{extra}")
    return lines


def _line_missing(before: str, out_texts: list[str], alias: dict) -> tuple[int, list[str]]:
    """The demo's line-multiset check: no source line may vanish in a split."""
    strip = re.compile(
        r"\b(" + "|".join(alias.values()) + r")\.|\b_?host(: \w+)?(\.|, ?)?|\bself\b,? ?|^static ", re.M
    )
    ign = ("extends", "##", "const ")

    def lines(t):
        return collections.Counter(
            l.strip() for l in strip.sub("", t).split("\n") if l.strip() and not l.strip().startswith(ign)
        )

    new = "\n".join(out_texts)
    miss = lines(before) - lines(new)
    return sum(miss.values()), list(miss)[:3]


def _split_normalize(t: str) -> str:
    """The demo split writer's normalization: blank runs capped, one trailing newline."""
    return re.sub(r"\n{3,}", "\n\n", t).rstrip("\n") + "\n"

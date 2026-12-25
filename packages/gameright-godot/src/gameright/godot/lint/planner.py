from __future__ import annotations
import re
from pathlib import Path
from .common import Refused, live_gd
from .split import _body, _camel, _helper_dir, _host_body, _outside, _outside_strs, _refs, _sig_of
from .requal_scan import helper_basenames, kinds


def _split_build(items, plan, path: Path, root: Path, in_folder: bool = False):
    """The demo's split planner: {path: new text} for the facade + helpers, and the alias map.

    Raises Refused (nothing written) on the demo's error conditions:
    unknown or twice-listed names, moved code using a facade-only name,
    a facade func used as a bare callable, a local shadowing a facade
    name, helper cycles.
    """
    names = {it["name"]: it["kind"] for it in items if it["name"]}
    owner = {}
    for stem, lst in plan.items():
        for n in lst:
            if n not in names:
                raise Refused(f"{n} (helper {stem}) is not a top-level func/const/var")
            if n in owner:
                raise Refused(f"{n} listed twice")
            owner[n] = stem
    byname = {it["name"]: it for it in items if it["name"]}
    ext_m = re.search(
        r"^extends\s+(\w+)", "\n".join(l for it in items if it["kind"] in ("pre", "other") for l in it["lines"]), re.M
    )
    htype = ext_m.group(1) if ext_m else "Node"
    inst = {n for n in owner if byname[n]["kind"] == "func" and not byname[n]["static"]}
    base = path.stem
    alias = {}
    for stem in plan:
        a = _camel(stem[len(base) + 1 :] if stem.startswith(base + "_") else stem)
        alias[stem] = a if a not in names else a + "S"
    preloads = {it["name"]: it for it in items if it["kind"] == "const" and "preload(" in _body(it)}
    pre_unmoved = {n: it for n, it in preloads.items() if n not in owner}
    dep = {s: set() for s in plan}
    copy = {s: [] for s in plan}
    htxt = {}
    for n in sorted(inst):
        htxt[n], ds = _host_body(byname[n], names, owner, inst, pre_unmoved, owner[n], alias, htype)
        dep[owner[n]] |= {d for d in ds if d != owner[n]}
    for n, stem in owner.items():
        for r in sorted(_refs(byname[n], {k: v for k, v in names.items() if k != n})):
            if owner.get(r) == stem or (n in inst and r not in owner and r not in pre_unmoved):
                continue
            if r in owner:
                dep[stem].add(owner[r])
            elif r in pre_unmoved:
                if r not in copy[stem]:
                    copy[stem].append(r)
            else:
                raise Refused(f"moved {n} ({stem}) uses facade-only {names[r]} {r}; add {r} to the plan")
    for s in plan:  # cycle check
        seen, stack = set(), [s]
        while stack:
            for d in dep[stack.pop()]:
                if d == s:
                    raise Refused(f"helper cycle through {s}")
                if d not in seen:
                    seen.add(d)
                    stack.append(d)
    ext = _outside(path, root)
    strs = _outside_strs(root)
    hdir, hstem = _helper_dir(path, in_folder)
    taken = {f.stem for f in live_gd(root)} - {s for s in plan if (hdir / (s + ".gd")).exists()}
    fname = helper_basenames(hstem, list(plan), taken)
    hres = {s: f"res://{(hdir / (fname[s] + '.gd')).relative_to(root.resolve()).as_posix()}" for s in plan}
    out = {}
    for stem, lst in plan.items():
        parts = [f"extends Object\n\n## Split from {path.name}: {', '.join(lst[:3])}{'...' if len(lst) > 3 else ''}.\n"]
        for r in copy[stem]:
            parts.append(_body(preloads[r]).rstrip("\n"))
        for d in sorted(dep[stem]):
            parts.append(f'const {alias[d]} := preload("{hres[d]}")')
        pre = "\n".join(parts[1:])
        decls = [_body(byname[n]) for n in lst if byname[n]["kind"] != "func"]
        funcs = [htxt.get(n) or _body(byname[n]) for n in lst if byname[n]["kind"] == "func"]
        txt = parts[0] + "\n" + (pre + "\n\n" if pre else "") + ("\n".join(decls) + "\n\n" if decls else "") + "\n".join(funcs)
        out[hdir / (fname[stem] + ".gd")] = txt
    fac, added = [], False
    bound = set()
    for it in items:
        if it["name"] in owner:
            continue
        text = _body(it)
        cls = kinds(text)
        for n in inst & owner.keys():
            if any(cls[m.start()] == "c" for m in re.finditer(r"(?<![\w.])" + re.escape(n) + r"\b(?!\s*\()", text)):
                bound.add(n)
    keep = {
        n
        for n in owner
        if byname[n]["kind"] == "func" and (not n.startswith("_") or ext[n] or n in bound or (n in inst and strs[n]))
    }
    hostcall = re.compile(
        r"(?<![\w.$\"'])(" + "|".join(sorted(re.escape(n) for n in inst if n in owner and n not in keep) or ["(?!x)x"]) + r")\((\)?)"
    )
    new_pre = "\n".join(f'const {alias[s]} := preload("{hres[s]}")' for s in plan)
    last_pre = max([i for i, it in enumerate(items) if it["name"] in preloads and it["name"] not in owner], default=-1)
    if last_pre < 0:
        last_pre = max([i for i, it in enumerate(items) if it["kind"] in ("pre", "other")], default=-1)
    for i, it in enumerate(items):
        n = it["name"]
        if n in owner:
            if it["kind"] == "func" and n in keep:
                sig, args, ret = _sig_of(it)
                if n in inst:
                    args = ["self"] + args
                call = f"{alias[owner[n]]}.{n}({', '.join(args)})"
                if re.search(r"(?<![\w.])await\b", _body(it)):  # coroutine: keep the delegate awaiting it
                    call = "await " + call
                fac.append(sig + "\n\t" + ("" if ret == "void" else "return ") + call + "\n")
            elif it["kind"] == "const" and (
                ext[n] or any(re.search(r"(?<![\w.])" + n + r"\b", _body(o)) for o in items if o["name"] not in owner)
            ):
                fac.append(f"const {n} := {alias[owner[n]]}.{n}")
        else:  # a moved instance func with no delegate is called as Mod.f(self, ...) from the facade
            fac.append(
                hostcall.sub(
                    lambda k: f"{alias[owner[k.group(1)]]}.{k.group(1)}(self" + (")" if k.group(2) else ", "), _body(it)
                )
            )
        if i == last_pre:
            fac.append(new_pre)
            added = True
    if not added:
        fac.insert(0, new_pre)
    out[path] = "\n".join(fac)
    return out, alias

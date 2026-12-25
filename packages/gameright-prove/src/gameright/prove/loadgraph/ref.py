from __future__ import annotations
import re
from gameright.core.found import (
    Found,
    _missing_root,
    _rel,
    boot_budgets,
    boot_max,
    conflicts_with,
    fetch_ban,
    read_routes,
    routes_jobs,
)
from .statusproblems import _TRIGGER_STOP, _TRIGGER_TOKEN_RE


# A line that forbids a read is not an instruction to read: the
# demo's boot-instruct scan skipped negated lines, and so does
# the containment check below.
_NEGATE_LINE_RE = re.compile(
    r"(?i)^\s*(?:-\s*)?(?:\*\*)?(?:do not|don't|never|must not)\b"
)


# The doc paths a boot doc can cite: the routed folders, in the
# same shape _ROUTE_REF_RE existence-checks in the routes text.
_CITE_RE = re.compile(r"(?<![\w.-])(?:[\w.-]+/)?(?:design|docs|protocol)/[\w./-]+\.md")


def _stem_token(token: str) -> str:
    """A trigger token's stem: light plural folding, so 'strikes'
    and 'strike' are the same trigger (the demo's stemming)."""
    word = token.lower()
    if word.endswith("ies") and len(word) > 4:
        return word[:-3] + "y"
    if word.endswith("sses"):
        return word[:-2]
    if word.endswith("es") and len(word) > 4:
        return word[:-2]
    if word.endswith("s") and not word.endswith("ss") and len(word) > 3:
        return word[:-1]
    return word


def _phrase_tokens(phrase: str) -> set[str]:
    """The content tokens of a trigger phrase: stemmed, stop
    words and short tokens dropped."""
    tokens: set[str] = set()
    for raw in _TRIGGER_TOKEN_RE.findall(phrase or ""):
        token = _stem_token(raw)
        if token in _TRIGGER_STOP or len(token) < 3:
            continue
        tokens.add(token)
    return tokens


def _routed_paths(data: dict) -> set[str]:
    """Every doc path the routes name anywhere in their sections."""
    found: set[str] = set()

    def walk(node: object) -> None:
        if isinstance(node, str):
            if node.endswith(".md"):
                found.add(node)
        elif isinstance(node, dict):
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(data)
    return found


def _named_docs(section: object) -> dict[str, str]:
    """A name -> doc section (indexes, recipes, worker_jobs,
    skills): values are doc paths, or maps carrying a file."""
    out: dict[str, str] = {}
    if isinstance(section, dict):
        for name, value in section.items():
            if isinstance(value, str) and value.endswith(".md"):
                out[str(name)] = value
            elif isinstance(value, dict) and isinstance(value.get("file"), str):
                out[str(name)] = value["file"]
    return out


def _resolve_route_ref(data: dict, ref: str) -> tuple[str, set[str]] | None:
    """(doc, trigger tokens) for a name a bucket can cite, or None.

    A ref names a door, a job, a gate, a boot path, an entry of
    the named-doc sections (indexes / recipes / worker_jobs /
    skills), or a routed doc by its path — the demo's ref
    resolution, over GameRight's sections. Trigger tokens come
    from the phrases the routes carry: a door's read_when, a
    gate's when, a job's owning door's read_when, and for a doc
    named by path, the doors and gates that route it.
    """
    doors = data.get("doors") if isinstance(data.get("doors"), dict) else {}
    if ref in doors and isinstance(doors[ref], dict):
        spec = doors[ref]
        return str(spec.get("file") or ""), _phrase_tokens(str(spec.get("read_when") or ""))
    job_doc = ""
    job_tokens: set[str] = set()
    for spec in doors.values():
        if not isinstance(spec, dict):
            continue
        jobs, _problem = routes_jobs(spec)
        if ref in jobs:
            job_doc = str(jobs[ref])
            job_tokens |= _phrase_tokens(str(spec.get("read_when") or ""))
    if job_doc:
        return job_doc, job_tokens
    gates = data.get("gates") if isinstance(data.get("gates"), dict) else {}
    if ref in gates and isinstance(gates[ref], dict):
        spec = gates[ref]
        return str(spec.get("file") or ""), _phrase_tokens(
            str(spec.get("when") or "").replace("_", " ")
        )
    boot = data.get("boot") if isinstance(data.get("boot"), dict) else {}
    boot_paths = boot.get("paths") if isinstance(boot.get("paths"), dict) else {}
    if ref in boot_paths:
        return str(boot_paths[ref]), set()
    for key in ("indexes", "recipes", "worker_jobs", "skills"):
        named = _named_docs(data.get(key))
        if ref in named:
            return named[ref], set()
    if ref.endswith(".md") and ref in _routed_paths(data):
        tokens: set[str] = set()
        for spec in doors.values():
            if not isinstance(spec, dict):
                continue
            jobs, _problem = routes_jobs(spec)
            if spec.get("file") == ref or ref in {str(target) for target in jobs.values()}:
                tokens |= _phrase_tokens(str(spec.get("read_when") or ""))
        for spec in gates.values():
            if isinstance(spec, dict) and spec.get("file") == ref:
                tokens |= _phrase_tokens(str(spec.get("when") or "").replace("_", " "))
        return ref, tokens
    return None


def _conflict_bucket_fails(data: dict, entries: dict[str, list[str]]) -> list[str]:
    fails: list[str] = []
    resolved: dict[str, tuple[str, set[str]] | None] = {}

    def resolve(ref: str) -> tuple[str, set[str]] | None:
        if ref not in resolved:
            resolved[ref] = _resolve_route_ref(data, ref)
        return resolved[ref]

    for src, targets in sorted(entries.items()):
        src_ref = resolve(src)
        if src_ref is None:
            fails.append(
                f"conflicts_with: {src} is not a door, job, gate or "
                "routed doc in design/routes.yaml"
            )
            continue
        for dest in targets:
            dest_ref = resolve(dest)
            if dest_ref is None:
                fails.append(
                    f"conflicts_with: {src} -> {dest}: {dest} is not a "
                    "door, job, gate or routed doc in design/routes.yaml"
                )
                continue
            shared = sorted(src_ref[1] & dest_ref[1])
            if shared:
                fails.append(
                    f"conflicts_with: {src} and {dest} are declared "
                    "conflicting but share read_when tokens: "
                    + ", ".join(shared)
                )
    return fails


def _boot_citations(text: str, agents: str) -> list[str]:
    """The docs a boot doc instructs its reader to open: folder
    paths and the agents file, on lines that do not forbid the
    read."""
    found: list[str] = []
    for line in text.splitlines():
        if _NEGATE_LINE_RE.search(line):
            continue
        found.extend(_CITE_RE.findall(line))
        if agents and agents in line:
            found.append(agents)
    return found

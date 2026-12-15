"""Dependency policy: the tree's declared groups and forbidden
dependencies, judged against the reference graph's file edges.

The policy half of the demo's gdhealth that the migration sweep
(issue #547) found unbuilt: the demo carried it as per-repo config
(gdhealth.toml's groups and forbidden_dependencies, plus a
per-finding allowlist whose entries carry written reasons). This
checker is that layer, generalized into the kit — the demo's
complexity thresholds and cycle reports are gdhealth's other half
and are not carried; what is judged here is only what the policy
declares:

- **groups**: named sets of scripts, claimed by glob patterns over
  tree-relative paths (``*`` spans folders; a ``!`` pattern carves
  files back out). Groups are tried in alphabetical order, first
  match wins — the demo's rule, so a file's group never depends on
  declaration order. A script no group claims is *ungrouped*: the
  area is not organized yet, reported as a count, never a failure.
- **forbidden**: group pairs that must not depend on each other.
  Every file edge (the reference graph's file edges: preloads,
  loads, extends, class and autoload references) from a script in
  the first group to a script in the second is a violation,
  reported with the policy line that forbids it.
- **allow**: the per-finding exceptions — one file edge, named by
  its two endpoints, with its written reason. An allowed violation
  passes with its reason on the record. An entry without a reason
  is refused at the load (the house's reasoned-allowlist
  discipline), and an entry that matches no standing violation is
  stale and fails the run: the policy is a declaration, and a
  declaration naming a finding that no longer stands is drift in
  the policy itself.

The declaration lives at ``design/deps.yaml`` in the tree's
routes-subset grammar (nested maps, scalar lists), parsed here —
the kit is stdlib-only and imports nothing from the toolset, so
it carries its own reader for this one shape and refuses, in
plain words, any line outside it. A tree with no declaration is
a plain-words INFO: there is no policy to judge against. The kit
is read-only — nothing here writes into the target tree.
"""
from __future__ import annotations

import fnmatch
from dataclasses import dataclass, field
from pathlib import Path

from . import graph as _graph
from .graph import GraphConfig
from .model import DataFileError


@dataclass(frozen=True)
class DepsConfig:
    """Layout conventions for the depgraph checker; the policy
    path is the tree's own declaration, the graph config is the
    reference graph's."""

    graph: GraphConfig = field(default_factory=GraphConfig)
    policy_rel: str = "design/deps.yaml"


DEFAULT_CONFIG = DepsConfig()

_TOP_KEYS = ("groups", "forbidden", "allow")


@dataclass(frozen=True)
class Policy:
    """One tree's validated dependency policy.

    groups: group name -> its patterns, in declaration order
    (matching tries the names alphabetically). forbidden: the
    (from_group, to_group) pairs, in declaration order, with
    rule_lines[(from, to)] the 1-based line of design/deps.yaml
    the pair is declared on. allow: (from_file, to_file) -> why.
    """

    groups: dict[str, tuple[str, ...]]
    forbidden: tuple[tuple[str, str], ...]
    rule_lines: dict[tuple[str, str], int]
    allow: dict[tuple[str, str], str]
    allow_lines: dict[tuple[str, str], int]

    def group_of(self, rel: str) -> str | None:
        """The group claiming a tree-relative path, or None.

        Alphabetical group order, first match wins; within a
        group a file is claimed when a positive pattern matches
        and no ``!`` pattern does."""
        for name in sorted(self.groups):
            pats = self.groups[name]
            if any(p.startswith("!") and fnmatch.fnmatchcase(rel, p[1:]) for p in pats):
                continue
            if any(not p.startswith("!") and fnmatch.fnmatchcase(rel, p) for p in pats):
                return name
        return None


# ---------------------------------------------------------------------------
# the declaration reader — the routes-subset shape, this one file's grammar
# ---------------------------------------------------------------------------


def _scalar(raw: str) -> str:
    raw = raw.strip()
    if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in "\"'":
        return raw[1:-1]
    return raw


def _scan_problem(text: str, policy_rel: str) -> str:
    """The first line of policy text the subset reader cannot
    use, or ''. Mirrors the shared subset scan's discipline
    (every content line is a list item or carries a 'key:' shape,
    flow lists close on their line) under this file's own noun:
    parse is forgiving, so without the scan a present-but-
    unreadable file would read as a partial policy."""
    content = 0
    keys = 0
    for number, raw in enumerate(text.splitlines(), 1):
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        content += 1
        stripped = raw.strip()
        if stripped == "-" or stripped.startswith("- "):
            continue
        keys += 1
        _key, sep, value = stripped.partition(":")
        if not sep:
            return (
                f"policy file {policy_rel} line {number} is not a "
                f"deps entry: {stripped[:80]!r} has no 'key:' shape"
            )
        value = value.strip()
        if value.startswith("[") and not value.endswith("]"):
            return (
                f"policy file {policy_rel} line {number} opens a "
                f"'[' list it never closes: {stripped[:80]!r}"
            )
        if value.startswith("{") and value != "{}" and not value.endswith("}"):
            return (
                f"policy file {policy_rel} line {number} opens a "
                f"'{{' map it never closes: {stripped[:80]!r}"
            )
    if not content:
        return f"policy file {policy_rel} holds no deps entries (it is empty, or comments only)"
    if not keys:
        return f"policy file {policy_rel} holds no 'key:' entries (it is a list, not a deps mapping)"
    return ""


def _parse(text: str) -> dict:
    """Parse the routes-subset shape: nested string maps and
    scalar lists (flow ``[a, b]`` or block ``- a``). Inline maps
    are kept as their literal text — the policy grammar never
    needs their insides, and validation refuses them where a
    map or a list belongs."""
    root_node: dict = {}
    stack: list[list] = [[-1, root_node, None, None]]
    for raw in text.splitlines():
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        if stripped == "-" or stripped.startswith("- "):
            item = _scalar(stripped[1:])
            for entry in reversed(stack):
                if entry[0] >= indent or entry[2] is None:
                    continue
                node, parent, key = entry[1], entry[2], entry[3]
                if isinstance(node, dict) and not node:
                    node = parent[key] = []
                    entry[1] = node
                if isinstance(node, list):
                    node.append(item)
                break
            continue
        key, sep, value = stripped.partition(":")
        if not sep:
            continue
        key = _scalar(key)
        value = value.strip()
        while stack and stack[-1][0] >= indent:
            stack.pop()
        parent = stack[-1][1]
        if not isinstance(parent, dict):
            continue
        if value in ("", "|", ">"):
            child: dict = {}
            parent[key] = child
            stack.append([indent, child, parent, key])
        elif value == "{}":
            parent[key] = {}
        elif value.startswith("[") and value.endswith("]"):
            inner = value[1:-1].strip()
            parent[key] = [_scalar(part) for part in inner.split(",")] if inner else []
        else:
            parent[key] = _scalar(value)
    return root_node


def _rule_lines(text: str, policy: "Policy") -> dict[tuple[str, str], int]:
    """Each forbidden pair's declaration line: the line its
    to-group stands on (a block list item, or the from-group's
    own line for a flow list), falling back to the from-group's
    key line, then the `forbidden:` line. Best-effort by shape —
    the pairs themselves come from the validated parse."""
    lines = text.splitlines()
    out: dict[tuple[str, str], int] = {}
    section = None
    section_line = 0
    from_key_line: dict[str, int] = {}
    in_from: str | None = None
    base_indent: int | None = None
    for number, raw in enumerate(lines, 1):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        if indent == 0:
            key = _scalar(stripped.partition(":")[0])
            section = key if key in _TOP_KEYS else None
            if key == "forbidden":
                section_line = number
            in_from = None
            base_indent = None
            continue
        if section != "forbidden":
            continue
        if stripped == "-" or stripped.startswith("- "):
            if in_from is not None:
                out.setdefault((in_from, _scalar(stripped[1:])), number)
            continue
        key, _sep, value = stripped.partition(":")
        key = _scalar(key)
        # The shallowest key indent inside the section is the
        # from-group level; deeper keys are not this section's
        # shape (the grammar has none) and are not rule lines.
        if base_indent is None or indent <= base_indent:
            in_from = key
            base_indent = indent
            from_key_line.setdefault(key, number)
            for to in _flow_items(value):
                out.setdefault((key, to), number)
    for pair in policy.forbidden:
        if pair not in out:
            out[pair] = from_key_line.get(pair[0], section_line or 1)
    return out


def _flow_items(value: str) -> list[str]:
    value = value.strip()
    if value.startswith("[") and value.endswith("]"):
        inner = value[1:-1].strip()
        return [_scalar(part) for part in inner.split(",")] if inner else []
    return []


def _allow_lines(text: str, policy: "Policy") -> dict[tuple[str, str], int]:
    """Each allow entry's declaration line: the line its to-file
    key stands on inside the allow section (falling back to the
    from-file's key line, then the `allow:` line)."""
    out: dict[tuple[str, str], int] = {}
    section = None
    section_line = 0
    from_key_line: dict[str, int] = {}
    in_from: str | None = None
    base_indent: int | None = None
    for number, raw in enumerate(text.splitlines(), 1):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        if indent == 0:
            key = _scalar(stripped.partition(":")[0])
            section = key if key in _TOP_KEYS else None
            if key == "allow":
                section_line = number
            in_from = None
            base_indent = None
            continue
        if section != "allow":
            continue
        key = _scalar(stripped.partition(":")[0])
        if base_indent is None or indent <= base_indent:
            in_from = key
            base_indent = indent
            from_key_line.setdefault(key, number)
        elif in_from is not None:
            out.setdefault((in_from, key), number)
    for pair in policy.allow:
        if pair not in out:
            out[pair] = from_key_line.get(pair[0], section_line or 1)
    return out


def load_policy(root: Path, policy_rel: str = DEFAULT_CONFIG.policy_rel) -> Policy | None:
    """The tree's dependency policy, validated at the load.

    None when the tree declares no policy file. A file that
    cannot be used as written raises DataFileError naming the
    problem in plain words — the declaration is user-maintained,
    so its defects (an unknown section, a group with no patterns,
    a forbidden pair naming an undeclared group, an allow entry
    without its reason) refuse here instead of judging a tree
    against a partial read."""
    p = root / policy_rel
    if not p.is_file():
        return None
    try:
        text = p.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as e:
        raise DataFileError(f"policy file {policy_rel} cannot be read as UTF-8 text: {e}") from None
    problem = _scan_problem(text, policy_rel)
    if problem:
        raise DataFileError(problem)
    data = _parse(text)
    for key in data:
        if key not in _TOP_KEYS:
            raise DataFileError(
                f"policy file {policy_rel} declares {key!r} at the top level — "
                "the sections are groups, forbidden and allow"
            )
    groups_spec = data.get("groups")
    if not isinstance(groups_spec, dict) or not groups_spec:
        raise DataFileError(
            f"policy file {policy_rel} declares no groups — write a 'groups:' "
            "mapping of group names to their path patterns"
        )
    groups: dict[str, tuple[str, ...]] = {}
    for name, pats in groups_spec.items():
        if not isinstance(name, str) or not name.strip() or any(c.isspace() for c in name):
            raise DataFileError(f"policy file {policy_rel} names a group {name!r} — write each group name as one plain word")
        if not isinstance(pats, list) or not pats or not all(isinstance(x, str) and x.strip() for x in pats):
            raise DataFileError(
                f"policy file {policy_rel} group {name!r} declares {pats!r} — "
                "write a non-empty list of path patterns (e.g. [\"scripts/combat/**\"])"
            )
        groups[name] = tuple(x.strip() for x in pats)
    forbidden: list[tuple[str, str]] = []
    forbidden_spec = data.get("forbidden", {})
    if not isinstance(forbidden_spec, dict):
        raise DataFileError(
            f"policy file {policy_rel} declares 'forbidden' as {forbidden_spec!r} — "
            "write a mapping of each group to the list of groups it must not depend on"
        )
    for from_group, tos in forbidden_spec.items():
        if from_group not in groups:
            raise DataFileError(
                f"policy file {policy_rel} forbids dependencies from {from_group!r}, "
                "which is not a declared group (the groups are %s)" % ", ".join(sorted(groups))
            )
        if not isinstance(tos, list) or not tos or not all(isinstance(x, str) and x.strip() for x in tos):
            raise DataFileError(
                f"policy file {policy_rel} group {from_group!r} forbids {tos!r} — "
                "write a non-empty list of group names"
            )
        for to_group in tos:
            to_group = to_group.strip()
            if to_group not in groups:
                raise DataFileError(
                    f"policy file {policy_rel} forbids {from_group!r} -> {to_group!r}, "
                    "but %r is not a declared group (the groups are %s)"
                    % (to_group, ", ".join(sorted(groups)))
                )
            if to_group == from_group:
                raise DataFileError(
                    f"policy file {policy_rel} forbids {from_group!r} -> {to_group!r} — "
                    "a group always may depend on itself; intra-group edges are not judged"
                )
            pair = (from_group, to_group)
            if pair not in forbidden:
                forbidden.append(pair)
    allow: dict[tuple[str, str], str] = {}
    allow_spec = data.get("allow", {})
    if not isinstance(allow_spec, dict):
        raise DataFileError(
            f"policy file {policy_rel} declares 'allow' as {allow_spec!r} — "
            "write a mapping of each from-file to its allowed to-files, each with its reason"
        )
    for from_file, tos in allow_spec.items():
        if not isinstance(from_file, str) or not from_file.strip():
            raise DataFileError(f"policy file {policy_rel} allows from {from_file!r} — write the from-file's tree-relative path")
        if not isinstance(tos, dict) or not tos:
            raise DataFileError(
                f"policy file {policy_rel} allow entry for {from_file!r} is {tos!r} — "
                "write a mapping of each allowed to-file to its reason"
            )
        for to_file, why in tos.items():
            if not isinstance(to_file, str) or not to_file.strip():
                raise DataFileError(f"policy file {policy_rel} allow entry from {from_file!r} names {to_file!r} — write the to-file's tree-relative path")
            if not isinstance(why, str) or not why.strip():
                raise DataFileError(
                    f"policy file {policy_rel} allow entry {from_file!r} -> {to_file!r} "
                    "carries no reason — an allow entry without a reason is refused: "
                    "write why this one edge stands, as the entry's value"
                )
            allow[(from_file.strip(), to_file.strip())] = why.strip()
    policy = Policy(groups=groups, forbidden=tuple(forbidden), rule_lines={}, allow=allow, allow_lines={})
    object.__setattr__(policy, "rule_lines", _rule_lines(text, policy))
    object.__setattr__(policy, "allow_lines", _allow_lines(text, policy))
    return policy


# ---------------------------------------------------------------------------
# the judgement
# ---------------------------------------------------------------------------


def judge(root: Path, config: DepsConfig = DEFAULT_CONFIG, policy: Policy | None = None) -> dict:
    """The policy judgement over a tree, as data.

    Returns {"policy": Policy, "graph": Graph, "violations":
    [...], "allowed": [...], "stale": [...], "counts": {...}}.
    A violation row names its edge, its groups, the policy line
    that forbids it and the rule in words; an allowed row carries
    its reason; a stale row is an allow entry no standing
    violation matched. Raises DataFileError over an unusable
    policy file, and over a tree declaring none — run() is the
    surface that turns the absent policy into its INFO."""
    if policy is None:
        policy = load_policy(root, config.policy_rel)
        if policy is None:
            raise DataFileError(
                f"policy file {config.policy_rel} does not stand: no policy to judge against"
            )
    g = _graph.Graph(root, config=config.graph)
    group_of = {rel: policy.group_of(rel) for rel in g.scripts}
    forbidden = set(policy.forbidden)
    violations: list[dict] = []
    allowed: list[dict] = []
    matched_allow: set[tuple[str, str]] = set()
    edges = intra = ungrouped_edges = 0
    for src in sorted(g.scripts):
        for tgt in sorted(g.file_edges.get(src, ())):
            if tgt not in g.scripts or tgt == src:
                continue
            edges += 1
            gs, gt = group_of[src], group_of[tgt]
            if gs is None or gt is None:
                ungrouped_edges += 1
                continue
            if gs == gt:
                intra += 1
                continue
            if (gs, gt) not in forbidden:
                continue
            row = {
                "from": src,
                "to": tgt,
                "from_group": gs,
                "to_group": gt,
                "rule": f"{gs} -> {gt}",
                "policy": f"{config.policy_rel}:{policy.rule_lines.get((gs, gt), 0)}",
            }
            why = policy.allow.get((src, tgt))
            if why is not None:
                matched_allow.add((src, tgt))
                allowed.append(dict(row, why=why))
            else:
                violations.append(row)
    stale = [
        {
            "from": src,
            "to": tgt,
            "why": why,
            "policy": f"{config.policy_rel}:{policy.allow_lines.get((src, tgt), 0)}",
        }
        for (src, tgt), why in sorted(policy.allow.items())
        if (src, tgt) not in matched_allow
    ]
    grouped = sum(1 for v in group_of.values() if v is not None)
    counts = {
        "groups": len(policy.groups),
        "grouped": grouped,
        "ungrouped": len(group_of) - grouped,
        "edges": edges,
        "intra": intra,
        "ungrouped_edges": ungrouped_edges,
        "rules": len(policy.forbidden),
        "violations": len(violations),
        "allowed": len(allowed),
        "stale_allow": len(stale),
    }
    return {
        "policy": policy,
        "graph": g,
        "violations": violations,
        "allowed": allowed,
        "stale": stale,
        "counts": counts,
    }


def run(root: Path, *, limit: int = 24, config: DepsConfig = DEFAULT_CONFIG):
    """The depgraph checker as a Report (see godot_qa.model).

    PASS when every cross-group edge the policy forbids is either
    absent or allowed with its reason standing on the record;
    FAIL on a standing violation or a stale allow entry; INFO
    when the tree declares no policy. A policy file that cannot
    be used FAILs the report naming the file, instead of raising.
    """
    from .model import Report

    try:
        policy = load_policy(root, config.policy_rel)
    except DataFileError as e:
        return Report(checker="depgraph", status="FAIL", counts={}, rows=[],
                      lines=[str(e)], fields={})
    if policy is None:
        return Report(
            checker="depgraph",
            status="INFO",
            counts={},
            rows=[],
            lines=[
                f"depgraph: no dependency policy declared ({config.policy_rel} does not stand).",
                "Declare the tree's groups, its forbidden cross-group dependencies and its "
                "reasoned allowlist there to have the dependency graph judged against them.",
            ],
            fields={"policy": "absent"},
        )
    try:
        res = judge(root, config, policy)
    except DataFileError as e:
        return Report(checker="depgraph", status="FAIL", counts={}, rows=[],
                      lines=[str(e)], fields={})
    counts = res["counts"]
    rows = (
        [dict(r, kind="forbidden") for r in res["violations"]]
        + [dict(r, kind="allowed") for r in res["allowed"]]
        + [dict(r, kind="stale_allow") for r in res["stale"]]
    )
    lines = [
        "# depgraph: %d group(s), %d script(s) grouped, %d ungrouped; %d edge(s) judged "
        "against %d forbidden rule(s)" % (
            counts["groups"], counts["grouped"], counts["ungrouped"],
            counts["edges"], counts["rules"],
        )
    ]
    shown = [
        "FORBIDDEN\t%s\t%s -> %s\tpolicy %s forbids %s" % (
            r["rule"], r["from"], r["to"], r["policy"], r["rule"],
        )
        for r in res["violations"]
    ]
    shown += [
        "ALLOWED\t%s\t%s -> %s\t%s" % (r["rule"], r["from"], r["to"], r["why"])
        for r in res["allowed"]
    ]
    shown += [
        "STALE\t%s -> %s\tallow entry at %s matches no standing violation: %s" % (
            r["from"], r["to"], r["policy"], r["why"],
        )
        for r in res["stale"]
    ]
    lines += shown[:limit]
    if len(shown) > limit:
        lines.append("... %d more rows (raise limit to see them; the Report rows carry all)" % (len(shown) - limit))
    if not shown:
        lines.append("no forbidden edges, no standing exceptions")
    status = "FAIL" if (res["violations"] or res["stale"]) else "PASS"
    fields = {k: v for k, v in counts.items() if v}
    fields["policy"] = config.policy_rel
    return Report(checker="depgraph", status=status, counts=counts, rows=rows,
                  lines=lines, fields=fields,
                  data={"violations": res["violations"], "allowed": res["allowed"],
                        "stale": res["stale"]})

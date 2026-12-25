from __future__ import annotations
from pathlib import Path
from .statements import MAX_NAMED, _Statement, _compile, _glob_files, _normalize, _pattern_statements


def _check_value(root: Path, cls: dict, problems: list[str]) -> tuple[int, list[str]]:
    """(statements read, agreement lines). All statements of the fact
    must be one value; the owner's statement leads a disagreement."""
    name = cls["name"]
    casefold = cls.get("normalize") == "casefold"
    statements: list[_Statement] = []
    owner_values: list[str] = []
    for source in cls["source"]:
        if "count" in source:
            found = _glob_files(root, str(source["count"]))
            statements.append(
                _Statement(str(len(found)), f"count of {source['count']}", None))
            if source.get("owner"):
                owner_values.append(str(len(found)))
            continue
        regex = _compile(source, problems, name)
        if regex is None:
            continue
        got = _pattern_statements(root, source, regex, casefold, problems, name)
        statements.extend(got)
        if source.get("owner"):
            owner_values.extend(s.value for s in got)
    distinct: dict[str, list[_Statement]] = {}
    for statement in statements:
        distinct.setdefault(statement.value, []).append(statement)
    if len(distinct) <= 1:
        if statements:
            return len(statements), [
                f"class {name!r} (value): {len(statements)} statement(s) "
                f"agree — {statements[0].value!r}"]
        return 0, []
    problems.append(
        f"class {name!r}: {len(distinct)} different statements of one "
        "fact stand in the tree")
    ordered = sorted(distinct, key=lambda v: (v not in owner_values, v))
    for value in ordered:
        homes = ", ".join(s.where() for s in distinct[value][:MAX_NAMED])
        if len(distinct[value]) > MAX_NAMED:
            homes += f", and {len(distinct[value]) - MAX_NAMED} more"
        owned = " (the owner's statement)" if value in owner_values else ""
        problems.append(
            f"class {name!r}: the fact is stated as {value!r}{owned} "
            f"at {homes}")
    return len(statements), []


def _source_set(
    root: Path,
    source: dict,
    casefold: bool,
    problems: list[str],
    class_name: str,
) -> tuple[str, set[str]]:
    """(the source's home label, the set it states)."""
    if "glob" in source:
        files = _glob_files(root, str(source["glob"]))
        if str(source.get("take", "path")) == "stem":
            members = {Path(f).stem for f in files}
        else:
            members = set(files)
        members = {_normalize(m, casefold) for m in members}
        if not members:
            problems.append(
                f"class {class_name!r}: glob {source['glob']!r} matches "
                "nothing; a home that states an empty set would "
                "silently unguard the fact")
        return f"glob {source['glob']}", members
    regex = _compile(source, problems, class_name)
    if regex is None:
        return str(source.get("file", "?")), set()
    statements = _pattern_statements(
        root, source, regex, casefold, problems, class_name)
    return str(source["file"]), {s.value for s in statements}


def _check_set(root: Path, cls: dict, problems: list[str]) -> tuple[int, list[str]]:
    """(members read, agreement lines). Every home's set must be the
    same set; a member held by only some homes is named with both."""
    name = cls["name"]
    casefold = cls.get("normalize") == "casefold"
    homes: list[tuple[str, set[str]]] = []
    for source in cls["source"]:
        label, members = _source_set(root, source, casefold, problems, name)
        homes.append((label, members))
    total = sum(len(members) for _label, members in homes)
    if all(members == homes[0][1] for _label, members in homes):
        if homes and homes[0][1]:
            return total, [
                f"class {name!r} (set): {len(homes[0][1])} member(s) "
                f"agree across {len(homes)} home(s)"]
        return total, []
    union: set[str] = set().union(*(m for _l, m in homes)) if homes else set()
    common: set[str] = set.intersection(*(m for _l, m in homes)) if homes else set()
    drifted = sorted(union - common)
    for member in drifted[:MAX_NAMED]:
        held = [label for label, members in homes if member in members]
        unheld = [label for label, members in homes if member not in members]
        problems.append(
            f"class {name!r}: {member!r} is stated at {', '.join(held)} "
            f"but not at {', '.join(unheld)}; the homes of one fact "
            "must name the same members")
    if len(drifted) > MAX_NAMED:
        problems.append(
            f"class {name!r}: and {len(drifted) - MAX_NAMED} more "
            "member(s) held by only some homes")
    return total, []


def _check_copy(root: Path, cls: dict, problems: list[str]) -> tuple[int, list[str]]:
    """Two files that are one fact must stay byte-identical."""
    name = cls["name"]
    first_rel, second_rel = cls["files"]
    first, second = root / first_rel, root / second_rel
    for rel, path in ((first_rel, first), (second_rel, second)):
        if not path.is_file():
            problems.append(
                f"class {name!r}: {rel} is missing; a copy fact needs "
                "both of its files")
            return 0, []
    a, b = first.read_bytes(), second.read_bytes()
    if a == b:
        return 2, [
            f"class {name!r} (copy): {first_rel} and {second_rel} are "
            f"byte-identical ({len(a)} bytes)"]
    offset = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y),
                  min(len(a), len(b)))
    problems.append(
        f"class {name!r}: {second_rel} has drifted from {first_rel} "
        f"(first difference at byte {offset}; {len(a)} bytes against "
        f"{len(b)}); the two files are one fact — change one and copy "
        "it over the other")
    return 2, []

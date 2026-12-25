from __future__ import annotations
from .values import _check_copy, _check_set, _check_value
from .links import _check_links


_CHECKS = {"value": _check_value, "set": _check_set, "copy": _check_copy,
           "links": _check_links}


def _declaration_problems(raw: object) -> tuple[list[dict], list[str]]:
    """Validate the parsed declarations: (usable classes, problems).
    A class that cannot be judged is refused here, in plain words,
    rather than silently passing."""
    if not isinstance(raw, dict) or not isinstance(raw.get("class"), list):
        return [], ["the declarations name no [[class]] tables; "
                    "nothing is declared in a shape the guard can judge"]
    classes: list[dict] = []
    problems: list[str] = []
    for i, cls in enumerate(raw["class"]):
        label = f"class #{i + 1}"
        if not isinstance(cls, dict):
            problems.append(f"{label}: not a table; the class is not judged")
            continue
        name = cls.get("name")
        if not isinstance(name, str) or not name.strip():
            problems.append(f"{label}: no name; the class is not judged")
            continue
        label = f"class {name!r}"
        kind = cls.get("kind")
        if kind not in _CHECKS:
            problems.append(
                f"{label}: kind {kind!r} is not one of "
                f"{', '.join(sorted(_CHECKS))}; the class is not judged")
            continue
        if kind in ("value", "set"):
            sources = cls.get("source")
            if not isinstance(sources, list) or len(sources) < 2:
                problems.append(
                    f"{label}: a restated fact needs at least two "
                    "[[class.source]] homes; the class is not judged")
                continue
            bad = False
            for source in sources:
                if not isinstance(source, dict):
                    problems.append(f"{label}: a source is not a table")
                    bad = True
                    continue
                if kind == "value":
                    forms = [k for k in ("pattern", "count") if k in source]
                    if len(forms) != 1 or (forms == ["pattern"] and "file" not in source):
                        problems.append(
                            f"{label}: each value source names exactly "
                            "one of pattern (with file) or count")
                        bad = True
                else:
                    forms = [k for k in ("pattern", "glob") if k in source]
                    if len(forms) != 1 or (forms == ["pattern"] and "file" not in source):
                        problems.append(
                            f"{label}: each set source names exactly "
                            "one of pattern (with file) or glob")
                        bad = True
            if bad:
                continue
        if kind == "copy":
            files = cls.get("files")
            if not isinstance(files, list) or len(files) != 2:
                problems.append(
                    f"{label}: a copy class names exactly two files; "
                    "the class is not judged")
                continue
        if kind == "links":
            files = cls.get("files")
            if not isinstance(files, list) or not files:
                problems.append(
                    f"{label}: a links class names the files or globs "
                    "whose links it judges; the class is not judged")
                continue
        classes.append(cls)
    return classes, problems

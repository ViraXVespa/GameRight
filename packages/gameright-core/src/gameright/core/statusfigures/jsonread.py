from __future__ import annotations
import json


def _number(text: str) -> int | float:
    """A stated number's value: commas are thousand
    separators, a decimal point makes it a float, and an
    integral float reads back as an int — the figure the
    record carries, in its own terms."""
    value = float(text.replace(",", ""))
    return int(value) if value == int(value) else value


def _is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(
        value, bool
    )


def _walk_json(value: object, path: str, out: list[dict]) -> None:
    """Every figure in one parsed JSON value, named by
    key path: a list's length, a numeric leaf's value,
    and — over a list of record objects — each field's
    total over the entries carrying it, named
    ``<path>[].<field>``. A list of scalars yields its
    count alone."""
    if isinstance(value, dict):
        for key, item in value.items():
            child = f"{path}.{key}" if path else str(key)
            _walk_json(item, child, out)
        return
    if isinstance(value, list):
        out.append(
            {"name": path, "value": len(value), "where": "key path"}
        )
        records = [item for item in value if isinstance(item, dict)]
        if records:
            for index, item in enumerate(value):
                if isinstance(item, dict):
                    _walk_json(item, f"{path}[{index}]", out)
            totals: dict[str, list] = {}
            for item in records:
                for key, field in item.items():
                    if isinstance(field, list):
                        kind, add = "list", len(field)
                    elif _is_number(field):
                        kind, add = "number", field
                    else:
                        continue
                    standing = totals.setdefault(key, [kind, 0])
                    if standing[0] == kind:
                        standing[1] += add
                    else:
                        # A field that is a list in one
                        # entry and a number in another has
                        # no single total: the per-entry
                        # figures stand, and no blended
                        # figure is invented over them.
                        standing[0] = "mixed"
            for key in sorted(totals):
                kind, total = totals[key]
                if kind == "mixed":
                    continue
                out.append(
                    {
                        "name": f"{path}[].{key}",
                        "value": total,
                        "where": "key path",
                    }
                )
        elif any(isinstance(item, list) for item in value):
            for index, item in enumerate(value):
                if isinstance(item, list):
                    _walk_json(item, f"{path}[{index}]", out)
        return
    if _is_number(value):
        out.append(
            {"name": path, "value": value, "where": "key path"}
        )


def extract_json(text: str) -> list[dict]:
    """The figures in one JSON source's text. Raises
    ``ValueError`` on text that does not parse — the
    caller names the source unread."""
    data = json.loads(text)
    figures: list[dict] = []
    if isinstance(data, list):
        _walk_json(data, "entries", figures)
    elif isinstance(data, dict):
        _walk_json(data, "", figures)
    elif _is_number(data):
        figures.append(
            {"name": "value", "value": data, "where": "key path"}
        )
    return figures

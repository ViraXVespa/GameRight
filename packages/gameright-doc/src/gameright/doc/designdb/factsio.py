"""The fact stratum's file forms (GR #2750): parse a standing fact
file into its records, and serialize records back to the file's form.

A fact file's records, at the database's grain: a top-level mapping
gives one record per key; a top-level list gives one record per item,
keyed by its ordinal. The crossing (``crossing``) splits a file into
``(fact_key, record, ordinal)`` triples under that rule, and the
render (``render``) reassembles them — so the grain is stated once,
here, and both directions travel it.

The render's identity standard is data identity: the rendered file
parses to the same records as the standing file, compared after the
JSON normalization the database itself applies (the json type holds no
dates or tuples; a value crosses in its JSON form and the comparison
is made in that form on both sides). A file whose shape this module
cannot carry — a scalar top level, a TOML shape outside the writer's
subset — is refused in plain words, and the crossing names it as its
exception instead of forcing it.

The comment head of a YAML or TOML fact file is not data: it is the
piece's prose about its own records. The crossing lifts it into
statement rows (``leading_comment``) before the records are taken,
and the render writes the generated-file notice in its place.
"""
from __future__ import annotations

import datetime
import json
import tomllib

import yaml

#: The generated-file notice the render writes at a crossed file's
#: head, in the file's comment form. The rows author the file; the
#: notice says so where a hand would reach for it.
GENERATED_NOTICE = (
    "Generated from the design database (the design schema's facts) "
    "by `gameright doc design-render` — the rows author this file; "
    "do not hand-edit it."
)


class FactsIoError(Exception):
    """A refusal in plain words: the file's shape is not carried."""


def json_normalize(value):
    """A parsed value in the JSON form the database holds it in:
    dates and times as their ISO strings, mappings and lists
    recursed, scalars as they stand."""
    if isinstance(value, dict):
        return {str(k): json_normalize(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_normalize(v) for v in value]
    if isinstance(value, (datetime.date, datetime.datetime)):
        return value.isoformat()
    return value


def parse_fact_file(path: str, text: str):
    """Parse a fact file's text into its data, by its extension.

    A file the general reader cannot parse — the standing case is a
    routes fragment whose unquoted scalars the house's own subset
    readers accept and a general YAML reader refuses — is refused
    in plain words here, so the crossing names it as its exception
    instead of dying on it or force-fitting it."""
    try:
        if path.endswith(".json"):
            return json.loads(text)
        if path.endswith(".toml"):
            return tomllib.loads(text)
        if path.endswith((".yaml", ".yml")):
            return yaml.safe_load(text)
    except Exception as exc:
        raise FactsIoError(
            f"{path}: the general reader cannot parse it ({exc.__class__.__name__}) "
            "— its records stand for a reader of its own form."
        ) from exc
    raise FactsIoError(f"{path}: not a fact file form this module carries.")


def split_records(path: str, data) -> list[tuple[str, object, int]]:
    """A file's data as ``(fact_key, record, ordinal)`` triples, in
    the module's stated grain. A mapping's keys stand in file order;
    a list's items stand by their ordinal."""
    data = json_normalize(data)
    if isinstance(data, dict):
        return [(key, value, i) for i, (key, value) in enumerate(data.items())]
    if isinstance(data, list):
        return [(f"[{i}]", value, i) for i, value in enumerate(data)]
    raise FactsIoError(
        f"{path}: its top level is a {type(data).__name__}, not a mapping "
        "or a list — the fact grain does not carry it."
    )


def join_records(triples: list[tuple[str, object, int]]):
    """The inverse of ``split_records``: triples back to the file's
    data, list-keyed triples reassembled by ordinal."""
    ordered = sorted(triples, key=lambda t: t[2])
    if ordered and all(key.startswith("[") and key.endswith("]") for key, _, _ in ordered):
        return [record for _, record, _ in ordered]
    return {key: record for key, record, _ in ordered}


def liftable_head(path: str, text: str) -> str:
    """The comment head that is the file's own prose: its leading
    comment with the render's generated notice removed. A rendered
    file's head is the notice alone — the render's mark, not the
    piece's prose — and it never lifts and never titles: the
    crossing over a rendered tree (the standing form after the
    render lands) reads the piece's own head or nothing."""
    head = leading_comment(path, text)
    lines = head.splitlines()
    if lines and lines[0].strip() == GENERATED_NOTICE:
        lines = lines[1:]
        while lines and not lines[0].strip():
            lines = lines[1:]
    return "\n".join(lines).strip()


def leading_comment(path: str, text: str) -> str:
    """The comment head of a YAML or TOML file: the run of comment
    and blank lines before its first data line, as one body of text
    (comment marks stripped). A JSON file carries no comments and
    gives the empty string."""
    if path.endswith(".json"):
        return ""
    lines: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            lines.append(stripped[1:].lstrip())
        elif not stripped:
            lines.append("")
        else:
            break
    return "\n".join(lines).strip()


def dump_fact_file(path: str, data, *, notice: bool = True) -> str:
    """Serialize data to a fact file's form. With ``notice``, a
    YAML/TOML render carries the generated-file notice at its head;
    JSON carries no comments, so its render is the bare document and
    the notice stands in the snapshot instead."""
    data = json_normalize(data)
    if path.endswith(".json"):
        return json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    if path.endswith(".toml"):
        head = f"# {GENERATED_NOTICE}\n" if notice else ""
        return head + _dump_toml(data)
    if path.endswith((".yaml", ".yml")):
        head = f"# {GENERATED_NOTICE}\n" if notice else ""
        return head + yaml.dump(
            data,
            Dumper=_RenderDumper,
            sort_keys=False,
            default_flow_style=False,
            allow_unicode=True,
            # The corpus's own readers are line readers (the house's
            # subset grammars): a folded scalar is a second entry
            # line to them. The render never folds.
            width=1_000_000,
        )
    raise FactsIoError(f"{path}: not a fact file form this module carries.")


class _RenderDumper(yaml.SafeDumper):
    """The render's YAML form, matched to the corpus's standing
    shape: a list of scalars stands in flow form (``[a, b]``), as
    the hand-written files carry it and their readers expect;
    anything deeper stands in block form, its sequences indented
    under their key — the block style the corpus's line readers
    (the roadmap's above all) are written against."""

    def increase_indent(self, flow=False, indentless=False):
        return super().increase_indent(flow, False)


def _render_sequence(dumper, data):
    flow = all(not isinstance(v, (dict, list)) for v in data)
    return dumper.represent_sequence(
        "tag:yaml.org,2002:seq", data, flow_style=flow
    )


_RenderDumper.add_representer(list, _render_sequence)


def _toml_scalar(value) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return repr(value)
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    raise FactsIoError(
        f"A TOML value of type {type(value).__name__} stands outside "
        "the writer's subset (strings, numbers, booleans, and lists or "
        "tables of them)."
    )


def _toml_inline(value) -> str:
    """An inline TOML value: a scalar, or a list of inline values
    (the corpus's needle lists nest lists of fragments one deep)."""
    if isinstance(value, list):
        return "[" + ", ".join(_toml_inline(v) for v in value) + "]"
    return _toml_scalar(value)


def _dump_toml(data) -> str:
    """The writer's TOML subset: a top-level mapping whose values are
    scalars, lists of scalars, lists of flat tables, or flat tables —
    the shapes the corpus's fact files stand in. Anything deeper is
    refused in plain words, and the crossing names the file as its
    exception."""
    if not isinstance(data, dict):
        raise FactsIoError("A TOML fact file's top level is not a mapping.")
    out: list[str] = []
    tables: list[tuple[str, object]] = []
    for key, value in data.items():
        if isinstance(value, (dict,)) or (
            isinstance(value, list) and value and isinstance(value[0], dict)
        ):
            tables.append((key, value))
        elif isinstance(value, list):
            out.append(f"{key} = {_toml_inline(value)}")
        else:
            out.append(f"{key} = {_toml_scalar(value)}")
    for key, value in tables:
        if isinstance(value, dict):
            out.append("")
            out.append(f"[{key}]")
            for sub_key, sub_value in value.items():
                if isinstance(sub_value, list):
                    out.append(f"{sub_key} = {_toml_inline(sub_value)}")
                elif isinstance(sub_value, dict):
                    raise FactsIoError(
                        f"TOML table {key}.{sub_key} nests a table inside "
                        "a table — outside the writer's subset."
                    )
                else:
                    out.append(f"{sub_key} = {_toml_scalar(sub_value)}")
        else:  # a list of flat tables: an array of tables
            for item in value:
                out.append("")
                out.append(f"[[{key}]]")
                for sub_key, sub_value in item.items():
                    if isinstance(sub_value, list):
                        out.append(f"{sub_key} = {_toml_inline(sub_value)}")
                    elif isinstance(sub_value, dict):
                        raise FactsIoError(
                            f"TOML entry {key}.{sub_key} nests a table — "
                            "outside the writer's subset."
                        )
                    else:
                        out.append(f"{sub_key} = {_toml_scalar(sub_value)}")
    return "\n".join(out) + "\n"

from __future__ import annotations
import itertools
from .. import changelogpool, scenarioprofile
from .marker_re import RENDER_ENUMERATION_CAP, SettingError, VALUED_SETTINGS, _STEP_LINE
from .flow_binding_values import SettingBlock, setting_blocks


def check_store_texts(
    skills: list,
    variants: dict,
    max_bytes: int | None = None,
    max_lines: int | None = None,
) -> None:
    """The store-wide law of the setting form, or
    SettingError: every bundled text's setting blocks
    stand in the declared shape. Called from the store's
    load, beside the refused-route guard. When the
    caller passes the store's size budgets, a governed
    text is also judged on its renders (see the module
    head): every render its governing settings' values
    can produce stands inside the budgets."""
    for skill in skills:
        blocks = setting_blocks(skill.text, skill.name)
        if max_bytes is not None and blocks:
            _judge_renders(
                skill.text, skill.name, blocks,
                max_bytes, max_lines)
    for (name, route), skill in sorted(variants.items()):
        stem = f"{name}.{route}"
        blocks = setting_blocks(skill.text, stem)
        if max_bytes is not None and blocks:
            _judge_renders(
                skill.text, stem, blocks,
                max_bytes, max_lines)


def _judge_renders(
    text: str,
    stem: str,
    blocks: list[SettingBlock],
    max_bytes: int,
    max_lines: int | None,
) -> None:
    """Hold every render of one governed text to the
    size budgets, or SettingError naming the render
    that stands outside them."""
    names: list[str] = []
    domains: list[tuple] = []
    for block in blocks:
        if block.name in names:
            continue
        names.append(block.name)
        if block.name in VALUED_SETTINGS:
            domains.append(VALUED_SETTINGS[block.name].values)
        else:
            domains.append((False, True))
    count = 1
    for domain in domains:
        count *= len(domain)
    if count > RENDER_ENUMERATION_CAP:
        raise SettingError(
            f"{stem}: its governing settings "
            f"({', '.join(names)}) multiply to {count} "
            f"renders, past the {RENDER_ENUMERATION_CAP} "
            "the store's load will enumerate to judge a "
            "governed text's budgets — a governed text "
            "carries few settings, each with few values."
        )
    for combo in itertools.product(*domains):
        values = dict(zip(names, combo))
        rendered, _applied = render_text(text, values)
        shaping = "; ".join(
            f"{name} {value!r}" for name, value in values.items()
        )
        size = len(rendered.encode("utf-8"))
        if size > max_bytes:
            raise SettingError(
                f"{stem}: rendered under {shaping}, the "
                f"text is {size} bytes — over the "
                f"{max_bytes}-byte skill budget. A "
                "governed text is judged on its renders: "
                "the served form is what a reader loads "
                "whole, so every form the render can "
                "serve stands inside the budget; cut the "
                "passage that overflows."
            )
        if max_lines is not None:
            line_count = len(rendered.splitlines())
            if line_count > max_lines:
                raise SettingError(
                    f"{stem}: rendered under {shaping}, "
                    f"the text is {line_count} lines — "
                    f"over the {max_lines}-line skill "
                    "budget. A governed text is judged on "
                    "its renders: the served form is what "
                    "prints entire, so every form the "
                    "render can serve stands inside the "
                    "budget; cut the passage that "
                    "overflows."
                )


def _renumber_steps(lines: list[str]) -> list[str]:
    """A numbered procedure's steps, renumbered in
    order from 1 — the store's own reading of a
    procedure (its numbered paragraphs are its steps),
    applied after a removal so the served text reads as
    one clean procedure."""
    out: list[str] = []
    number = 0
    for line in lines:
        if _STEP_LINE.match(line):
            number += 1
            line = _STEP_LINE.sub(f"{number}. ", line, count=1)
        out.append(line)
    return out


def render_text(
    text: str, values: dict
) -> tuple[str, list]:
    """(rendered text, applied) for one text under a
    tree's recorded setting values: each governed
    passage resolved by its setting's value (a value
    the mapping does not carry takes the setting's
    stated default), and ``applied`` naming each
    (setting, value) the render resolved, in text
    order. A text with no blocks renders as itself,
    byte for byte."""
    blocks = setting_blocks(text, "the text")
    if not blocks:
        return text, []
    resolved: dict = {}
    applied: list = []
    for block in blocks:
        if block.name in resolved:
            continue
        if block.name in VALUED_SETTINGS:
            value = values.get(
                block.name, VALUED_SETTINGS[block.name].default
            )
        else:
            value = values.get(
                block.name,
                scenarioprofile.SETTINGS[block.name].default,
            )
        resolved[block.name] = value
        applied.append((block.name, value))
    lines = text.split("\n")
    removed = False
    # Resolve from the last block backwards, so the
    # standing blocks' line indexes stay true.
    for block in reversed(blocks):
        if block.value is not None:
            keep = resolved[block.name] == block.value
        else:
            keep = bool(resolved[block.name])
        if keep:
            del lines[block.end]
            del lines[block.start]
        else:
            removed = True
            start, end = block.start, block.end + 1
            if end < len(lines) and not lines[end].strip():
                end += 1  # one adjacent blank line closes up
            elif start > 0 and not lines[start - 1].strip():
                start -= 1
            del lines[start:end]
    if removed:
        lines = _renumber_steps(lines)
    return "\n".join(lines), applied

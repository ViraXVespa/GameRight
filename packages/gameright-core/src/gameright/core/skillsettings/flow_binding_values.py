from __future__ import annotations
from dataclasses import dataclass
from .. import changelogpool, scenarioprofile
from .marker_re import FLOW_BINDINGS, SettingError, VALUED_SETTINGS, _MARKER_RE


def flow_binding_values(steps: list) -> dict:
    """The prove binding setting's value in one parsed
    flow declaration: ``prove_umbrella`` where the
    prove step binds the interim prove-umbrella, else
    ``prove_cases`` — the cases binding the step
    names, the binding a step naming no impl stands
    under, and the binding of a declaration carrying
    no prove step. ``steps`` are the flow machinery's
    parsed step entries (the dicts
    ``flowcheck.parse_declaration`` returns)."""
    by_name = {step["name"]: step for step in steps}
    values = {}
    for setting, step_name in FLOW_BINDINGS.items():
        step = by_name.get(step_name)
        impl = step["impl"] if step is not None else None
        values[setting] = (
            "prove_umbrella"
            if impl == "prove-umbrella"
            else "prove_cases"
        )
    return values


@dataclass(frozen=True)
class SettingBlock:
    """One governed passage in a text: the setting it
    names, the value it stands for (a valued setting's
    passage; ``None`` for a boolean setting's), and the
    marker lines' indexes."""

    name: str
    value: str | None
    start: int  # the start marker's line index
    end: int  # the end marker's line index


def _declared(name: str) -> bool:
    return (
        name in scenarioprofile.SETTINGS
        or name in VALUED_SETTINGS
    )


def setting_blocks(text: str, stem: str) -> list[SettingBlock]:
    """The setting blocks a text declares, in order —
    or SettingError naming why the declaration does not
    stand. ``stem`` names the text in the refusal, the
    store's own convention."""
    lines = text.splitlines()
    blocks: list[SettingBlock] = []
    open_name: str | None = None
    open_value: str | None = None
    open_index = -1
    for index, line in enumerate(lines):
        match = _MARKER_RE.match(line.strip())
        if match is None:
            continue
        name, value, kind = (
            match.group(1), match.group(2), match.group(3))
        if not _declared(name):
            known = ", ".join(sorted(
                list(scenarioprofile.SETTINGS)
                + list(VALUED_SETTINGS)))
            raise SettingError(
                f"{stem}: the setting marker names {name!r}, "
                f"which is not a declared setting — the "
                f"settings are: {known}. A governed passage "
                "names a setting the product declares "
                "(scenarioprofile.SETTINGS, or "
                "skillsettings.VALUED_SETTINGS); declare "
                "the setting there first."
            )
        if name in VALUED_SETTINGS:
            declared = VALUED_SETTINGS[name]
            if value is None:
                raise SettingError(
                    f"{stem}: the setting marker for {name!r} "
                    "names no value — a valued setting's "
                    "passage names the value it stands for "
                    f"({', '.join(declared.values)}), in the "
                    "form gameright-setting:"
                    f"{name}:<value>:start."
                )
            if value not in declared.values:
                raise SettingError(
                    f"{stem}: the setting marker names "
                    f"{name}={value!r}, which is not one of "
                    f"its declared values "
                    f"({', '.join(declared.values)})."
                )
        elif value is not None:
            raise SettingError(
                f"{stem}: the setting marker for {name!r} "
                f"carries a value ({value!r}) — {name!r} is "
                "a boolean setting; its markers name no "
                "value, in the form gameright-setting:"
                f"{name}:start."
            )
        if kind == "start":
            if open_name is not None:
                raise SettingError(
                    f"{stem}: the setting block for {name!r} "
                    f"opens inside the block for "
                    f"{open_name!r} — setting blocks do not "
                    "nest; close the standing block before "
                    "opening another."
                )
            if value is None and any(
                block.name == name for block in blocks
            ):
                raise SettingError(
                    f"{stem}: the setting {name!r} governs "
                    "two passages in this text — one "
                    "boolean setting governs one passage "
                    "per text; state the passage in one "
                    "block."
                )
            open_name, open_value, open_index = name, value, index
        else:
            if open_name is None:
                raise SettingError(
                    f"{stem}: the setting block for {name!r} "
                    "closes with no block open — markers "
                    "pair, a start before its end."
                )
            if open_name != name or open_value != value:
                raise SettingError(
                    f"{stem}: the setting block for "
                    f"{open_name!r} is closed by {name!r}'s "
                    "end marker — markers pair by name, and "
                    "by value for a valued setting."
                )
            if index == open_index + 1:
                raise SettingError(
                    f"{stem}: the setting block for {name!r} "
                    "carries no passage — the markers "
                    "delimit the passage the setting "
                    "governs, in its standing form; an "
                    "empty block governs nothing."
                )
            blocks.append(SettingBlock(name, value, open_index, index))
            open_name, open_value = None, None
    if open_name is not None:
        raise SettingError(
            f"{stem}: the setting block for {open_name!r} "
            "opens and never closes — markers pair, a "
            "start before its end."
        )
    _check_groups(blocks, stem)
    return blocks


def _check_groups(blocks: list[SettingBlock], stem: str) -> None:
    """The valued group law, or SettingError: a group
    is a maximal run of one valued setting's blocks
    standing adjacent (one block's end marker directly
    before the next block's start marker), and a group
    carries at most one passage per value — two
    passages for one value at one point would leave
    the render to choose between them."""
    group_name: str | None = None
    group_values: set[str] = set()
    group_end = -2
    for block in blocks:
        if (
            block.value is not None
            and block.name == group_name
            and block.start == group_end + 1
        ):
            if block.value in group_values:
                raise SettingError(
                    f"{stem}: the setting {block.name!r} "
                    f"governs two passages for "
                    f"{block.value!r} in one group — a "
                    "group carries one passage per value; "
                    "state the value's passage in one "
                    "block."
                )
            group_values.add(block.value)
            group_end = block.end
        else:
            group_name = block.name if block.value is not None else None
            group_values = (
                {block.value} if block.value is not None else set()
            )
            group_end = block.end

"""Settings-governed skill texts: the render (issues #1439,
#1441).

A setting is a tree's recorded behaviour declaration.
Two families stand:

- **Boolean settings** (issue #1439): a true/false value
  recorded in the tree's scenario block in
  ``SETUP_NOTES.md``; ``gameright.core.scenarioprofile``
  declares them.
- **Valued settings** (issue #1441): one word out of a
  declared set, recorded in the declaration home the
  setting's own machinery keeps — never a second record
  of the fact. ``changelog_mode`` is the first: its
  values are the changelog derivation modes, read from
  the tree's ``changelog/mode`` through the changelog
  machinery's own reader. The flow step toggles
  (issue #1442) stand in the same family: ``flow_gather``
  and ``flow_understand``, one per flow step whose
  standing shapes a later step's language, read from
  the tree's flow declaration through the flow
  machinery's own parser. The prove step's binding
  (issue #1443) stands in the same family again:
  ``flow_prove_binding``, the declaration's prove
  step's impl, read through the same parser — the
  prove language is served in the form the binding
  shapes, each form stating its own procedure with
  no branch on the other standing in it. The
  scenario setting (issue #1444) stands in the
  family again:
  ``scenario``, whose values are the scenario
  profiles, read from the tree's scenario block
  through ``scenarioprofile``'s own reader — the
  adoption text past the scenario decision is
  served in the recorded scenario's form. And the
  status settings (issue #1445): ``status_mode``
  and ``status_route``, read from the tree's status
  config at ``design/status.yaml`` through the
  packet machinery's own parser — the report text
  a tree is served carries its declared mode's
  packet-file form and its declared checkpoint's
  route, never a fork between them.

The Author's rule for what a setting may do to a text:
changing a setting re-renders the texts it governs **in
place** — an agent reading a governed text reads exactly
one unconditional form, already shaped by its tree's
recorded values. The text carries no conditional branch
for the reader to evaluate (her words: "a context
nightmare"), no pointer to an alternate file, and no
trace of the form it did not take.

A governed passage stands in the stored text delimited
by markers in the scenario block's own marker form. A
boolean setting's passage stands in its on form:

    <!-- gameright-setting:understand_web_search:start -->
    <the passage, as it reads when the setting is on>
    <!-- gameright-setting:understand_web_search:end -->

A valued setting's passages name their value, and stand
in **groups** — one passage per value at each point
where the text differs by value, the group's blocks
adjacent, marker to marker:

    <!-- gameright-setting:changelog_mode:pooled:start -->
    <the passage, as it reads in a pooled tree>
    <!-- gameright-setting:changelog_mode:pooled:end -->
    <!-- gameright-setting:changelog_mode:sequential:start -->
    <the passage, as it reads in a sequential tree>
    <!-- gameright-setting:changelog_mode:sequential:end -->

A group may carry a passage for only some values: at
that point the other values' texts simply stand
without one. A valued setting may govern several
groups in one text, one per point of difference.

This module is the render and its laws. The render
resolves a text against a tree's recorded values:

- **boolean, on** — the markers are stripped; the
  passage stands verbatim;
- **boolean, off** — the passage and its markers are
  removed whole (with one adjacent blank line, so the
  paragraphs close up);
- **valued** — at each group, the recorded value's
  passage stands with its markers stripped, and every
  other value's passage is removed whole;

and in a numbered procedure the following steps
renumber after any removal, so the text reads as one
clean procedure that never carried the other forms.

The laws, judged at the store's load: markers pair by
name (and by value, for a valued setting), name a
declared setting, and do not nest; a boolean setting
governs one passage in one text; a valued group
carries at most one passage per value; an empty
passage refuses. A text carrying no markers renders
as itself, byte for byte — the render is the identity
for every ungoverned text in the store.

The store's size budgets judge a governed text on its
renders, not on its stored form: the budgets' own
stated purpose is the served text's cost (a skill is
loaded whole; the print is the contract's stdout), and
a governed stored text is never served whole — every
serve is a render. ``check_store_texts`` enumerates
the renders the governing settings' values can produce
and holds each to the budgets an ungoverned text is
held to.

Every surface that serves a governed text serves this
render — the ``doc skills`` print, the pack assembly,
the flow runners' assignment text, and the starter's
placements — under the serving tree's recorded values,
so no two surfaces can serve two forms of one text for
one tree. The serve's result fields carry the render
record (the setting, the value served, and its source:
the tree's record, or the stated default) the way a
pack load's fields carry its configuration: the
configuration a serve ran under is data on the result,
never prose in the text.
"""
from __future__ import annotations

import itertools
import re
from dataclasses import dataclass
from pathlib import Path

from . import changelogpool, scenarioprofile

_MARKER_RE = re.compile(
    r"^<!-- gameright-setting:([a-z0-9_]+)"
    r"(?::([a-z0-9_]+))?:(start|end) -->$"
)
_STEP_LINE = re.compile(r"^\d+\. ")

#: The most renders the store's load will enumerate for
#: one governed text when judging its budgets: the
#: governing settings' value cross-product. A text whose
#: settings multiply past it refuses at the load, in
#: plain words, rather than being judged on a sample.
RENDER_ENUMERATION_CAP = 64


class SettingError(ValueError):
    """A governed text's setting declaration does not
    carry the declared shape."""


@dataclass(frozen=True)
class ValuedSetting:
    """One declared valued setting: its recorded key,
    the words it may stand at, its value at the default
    (the behaviour a tree recording nothing stands
    under), and the behaviour it governs, stated in the
    words its surfaces carry."""

    name: str
    values: tuple[str, ...]
    default: str
    behaviour: str


#: The valued settings the product declares, by recorded
#: key. A governed text may name only a setting standing
#: here (the store's laws hold it); a valued setting
#: joins by an entry, deliberately. Each setting's value
#: is read from its own declaration home by
#: ``_valued_read`` — the fact lives in one place, and
#: the render reads it there.
VALUED_SETTINGS: dict[str, ValuedSetting] = {
    "changelog_mode": ValuedSetting(
        name="changelog_mode",
        values=changelogpool.MODES,
        default=changelogpool.DEFAULT_MODE,
        behaviour=(
            "the repo's changelog derivation mode, "
            "declared in changelog/mode — the entry's "
            "naming form, its derivation, and its "
            "landing behaviour are the declared mode's"
        ),
    ),
    "flow_gather": ValuedSetting(
        name="flow_gather",
        values=("on", "off"),
        default="on",
        behaviour=(
            "the flow declaration's gather toggle, "
            "declared in design/flow.yaml — the "
            "understand step's language is served in "
            "the form the toggle shapes: with gather "
            "off its input is the task alone and its "
            "text carries the seed-closing step; "
            "with gather on, the packet text"
        ),
    ),
    "flow_understand": ValuedSetting(
        name="flow_understand",
        values=("on", "off"),
        default="on",
        behaviour=(
            "the flow declaration's understand "
            "toggle, declared in design/flow.yaml — "
            "the implement step's language is served "
            "in the form the toggle shapes: with "
            "understand off the task and the packet "
            "are the whole brief; with it on, the "
            "approach text"
        ),
    ),
    "flow_prove_binding": ValuedSetting(
        name="flow_prove_binding",
        values=("prove_cases", "prove_umbrella"),
        default="prove_cases",
        behaviour=(
            "the flow declaration's prove binding, "
            "declared in design/flow.yaml as the prove "
            "step's impl — the prove step's language "
            "is served in the form the binding shapes: "
            "under prove-cases the selection text, "
            "with no umbrella branch standing in it; "
            "under the interim prove-umbrella the "
            "composed verdict stated as the text's "
            "own form"
        ),
    ),
    "scenario": ValuedSetting(
        name="scenario",
        values=tuple(scenarioprofile.PROFILES),
        default="solo",
        behaviour=(
            "the usage scenario the tree's setup "
            "serves, recorded in SETUP_NOTES.md's "
            "scenario block — the adoption text past "
            "the scenario decision is served in the "
            "recorded scenario's form: a shared "
            "tree's text names its coordination "
            "checks outright, a solo tree's carries "
            "none. A tree recording no scenario "
            "stands at the solo form — the core-only "
            "behaviour every reader already gives a "
            "profileless tree"
        ),
    ),
    "status_mode": ValuedSetting(
        name="status_mode",
        values=("rolling", "archive"),
        default="rolling",
        behaviour=(
            "the status watch's output mode, declared "
            "in design/status.yaml — the packet file "
            "a run writes stands where the declared "
            "mode puts it: rolling, the watching "
            "tree's status-packet.json; archive, the "
            "stamped file under status-packets/. A "
            "tree declaring no mode stands at "
            "rolling, the packet machinery's own "
            "fallthrough"
        ),
    ),
    "status_route": ValuedSetting(
        name="status_route",
        values=("packet", "wired"),
        default="packet",
        behaviour=(
            "the route a status report takes in the "
            "tree, read from the checkpoint its "
            "design/status.yaml declares: a tree "
            "declaring a checkpoint for the watch "
            "wires the report — `gameright status "
            "report` runs the packet itself and "
            "renders the fixed template — and a tree "
            "declaring none takes the packet route, "
            "the report written from the one packet "
            "run. The declaration the report command "
            "itself reads is the fact; no second "
            "record of it stands"
        ),
    ),
}

#: The flow toggle settings and the flow step each one
#: reads, by setting name (issue #1442). A flow toggle's
#: value is its step's standing in the declaration:
#: enabled is ``on``; disabled — or absent, a step the
#: declared pipeline does not carry — is ``off``. The
#: derivation stands in one place: ``flow_toggle_values``
#: reads a parsed declaration's steps, and the tree read
#: in ``_valued_read`` parses the tree's declaration
#: through the flow machinery's own parser to feed it.
FLOW_TOGGLES: dict[str, str] = {
    "flow_gather": "gather",
    "flow_understand": "understand",
}


def flow_toggle_values(steps: list) -> dict:
    """The flow toggle settings' values in one parsed
    flow declaration: each toggle at ``on`` when its
    step stands enabled in the declaration, ``off``
    when the step stands disabled or absent. ``steps``
    are the flow machinery's parsed step entries (the
    dicts ``flowcheck.parse_declaration`` returns)."""
    by_name = {step["name"]: step for step in steps}
    values = {}
    for setting, step_name in FLOW_TOGGLES.items():
        step = by_name.get(step_name)
        values[setting] = (
            "on" if step is not None and step["enabled"] else "off"
        )
    return values


#: The prove binding setting and the flow step whose
#: impl it reads (issue #1443). A binding's value is
#: the step's declared implementation, in the setting's
#: word form: the interim umbrella binding stands as
#: ``prove_umbrella``; everything else — the cases
#: binding named, a step naming no impl, a step the
#: declared pipeline does not carry — stands as
#: ``prove_cases``, the shipped pipeline's binding and
#: the setting's default. The derivation stands in one
#: place beside the toggles': ``flow_binding_values``
#: reads a parsed declaration's steps, and the tree
#: read in ``_valued_read`` parses the tree's
#: declaration through the flow machinery's own parser
#: to feed it.
FLOW_BINDINGS: dict[str, str] = {
    "flow_prove_binding": "prove",
}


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


def _valued_read(root: Path, name: str) -> tuple[str, bool, str | None]:
    """(value, recorded, problem) for one valued setting
    in one tree: the setting's value read from its own
    declaration home, whether the tree records it there,
    and the problem a declaration that cannot be read
    states — a problem refuses a governed serve rather
    than serving the default as though it were read."""
    if name == "changelog_mode":
        value, problem = changelogpool.read_mode(
            root / "changelog")
        recorded = (root / "changelog" / changelogpool.MODE_NAME).is_file()
        return value, recorded, problem
    if name in FLOW_TOGGLES:
        return _flow_toggle_read(root, name)
    if name in FLOW_BINDINGS:
        return _flow_binding_read(root, name)
    if name == "scenario":
        return _scenario_read(root)
    if name in ("status_mode", "status_route"):
        return _status_config_read(root, name)
    raise SettingError(
        f"the valued setting {name!r} has no declared "
        "reader — declare its declaration home beside "
        "its entry in VALUED_SETTINGS."
    )


def _flow_toggle_read(root: Path, name: str) -> tuple[str, bool, str | None]:
    """(value, recorded, problem) for one flow toggle
    setting in one tree: the toggle read from the
    tree's flow declaration — the declaration home the
    flow machinery keeps, at ``design/flow.yaml`` —
    through the flow machinery's own parser, so the
    render reads the toggle where the declaration
    already states it and nowhere else. A tree with no
    declaration stands at the default (the shipped
    pipeline, every step enabled); a declaration that
    cannot be read, or that the parser judges
    defective, is a problem — a governed serve refuses
    rather than serving the default as though it were
    read, as an unreadable mode file does."""
    from . import flowcheck

    declared = root / flowcheck.FLOW_REL
    if not declared.is_file():
        return VALUED_SETTINGS[name].default, False, None
    try:
        text = declared.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return VALUED_SETTINGS[name].default, True, (
            f"the tree's flow declaration at "
            f"{flowcheck.FLOW_REL} could not be read as "
            f"UTF-8 text, so the {name} toggle cannot be "
            "read from it"
        )
    steps, problems, _seeds = flowcheck.parse_declaration(text)
    if problems:
        return VALUED_SETTINGS[name].default, True, (
            f"the tree's flow declaration at "
            f"{flowcheck.FLOW_REL} is defective, so the "
            f"{name} toggle cannot be read from it — "
            + "; ".join(problems)
        )
    return flow_toggle_values(steps or [])[name], True, None


def _flow_binding_read(root: Path, name: str) -> tuple[str, bool, str | None]:
    """(value, recorded, problem) for the prove binding
    setting in one tree: the binding read from the
    tree's flow declaration — the prove step's impl,
    in the declaration home the flow machinery keeps,
    at ``design/flow.yaml`` — through the flow
    machinery's own parser, so the render reads the
    binding where the declaration already states it
    and nowhere else. A tree with no declaration
    stands at the default (the shipped pipeline's
    prove-cases binding); a declaration that cannot
    be read, or that the parser judges defective, is
    a problem — a governed serve refuses rather than
    serving the default as though it were read, as
    an unreadable mode file does."""
    from . import flowcheck

    declared = root / flowcheck.FLOW_REL
    if not declared.is_file():
        return VALUED_SETTINGS[name].default, False, None
    try:
        text = declared.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return VALUED_SETTINGS[name].default, True, (
            f"the tree's flow declaration at "
            f"{flowcheck.FLOW_REL} could not be read as "
            f"UTF-8 text, so the {name} binding cannot "
            "be read from it"
        )
    steps, problems, _seeds = flowcheck.parse_declaration(text)
    if problems:
        return VALUED_SETTINGS[name].default, True, (
            f"the tree's flow declaration at "
            f"{flowcheck.FLOW_REL} is defective, so the "
            f"{name} binding cannot be read from it — "
            + "; ".join(problems)
        )
    return flow_binding_values(steps or [])[name], True, None


def _scenario_read(root: Path) -> tuple[str, bool, str | None]:
    """(value, recorded, problem) for the scenario
    setting in one tree: the profile read from the
    tree's scenario block in ``SETUP_NOTES.md`` —
    the declaration home the scenario machinery
    keeps — through ``scenarioprofile``'s own
    reader, so the render reads the scenario where
    the starter already records it and nowhere
    else. A tree with no block records no scenario
    and stands at the default: no profile, the
    core-only behaviour the solo form states. A
    block naming no profile is the problem that
    reader already states — a governed serve
    refuses rather than serving a guessed form."""
    name, problem = scenarioprofile.recorded_scenario(root)
    if problem is not None:
        return VALUED_SETTINGS["scenario"].default, True, problem
    if name is None:
        return VALUED_SETTINGS["scenario"].default, False, None
    return name, True, None


def _status_config_read(
    root: Path, name: str
) -> tuple[str, bool, str | None]:
    """(value, recorded, problem) for one status
    setting in one tree: the fact read from the
    tree's status config at ``design/status.yaml``
    — the declaration home the status machinery
    keeps — through the packet machinery's own
    parser (``statuspacket.load_config``), so the
    render reads the watch's declarations where
    the watch already states them and nowhere
    else. ``status_mode`` is the config's output
    mode, at the packet machinery's own
    fallthrough (rolling) when the config declares
    none; ``status_route`` is wired when the
    config declares a checkpoint for the watch,
    the packet route when it declares none. A
    tree with no config stands at the defaults,
    unrecorded; a config the parser judges
    defective is a problem — a governed serve
    refuses rather than serving the default as
    though it were read."""
    from . import statuspacket

    declared = root / statuspacket.CONFIG_REL
    if not declared.is_file():
        return VALUED_SETTINGS[name].default, False, None
    config, problems = statuspacket.load_config(root)
    if problems:
        return VALUED_SETTINGS[name].default, True, (
            f"the tree's status config at "
            f"{statuspacket.CONFIG_REL} is defective, "
            f"so the {name} setting cannot be read "
            "from it — " + "; ".join(problems)
        )
    if name == "status_mode":
        return (
            config.mode or VALUED_SETTINGS[name].default,
            True, None)
    return ("wired" if config.checkpoint else "packet"), True, None


def setting_values(root: Path) -> tuple[dict, str | None]:
    """(values, problem) for a tree: the recorded setting
    values a render under that tree runs with — the
    boolean settings from the tree's scenario block, and
    each valued setting from its own declaration home."""
    values, problem = scenarioprofile.recorded_settings(root)
    values = dict(values)
    for name in VALUED_SETTINGS:
        value, _recorded, valued_problem = _valued_read(root, name)
        values[name] = value
        if problem is None:
            problem = valued_problem
    return values, problem


def render_record(root: Path, applied: list) -> str:
    """The render record in words, for a serve's result
    fields: each applied setting with its value and its
    source — the tree's record, or the stated default."""
    reads, _problem = scenarioprofile.setting_reads(root)
    words = []
    for name, value in applied:
        if name in VALUED_SETTINGS:
            _value, recorded, _p = _valued_read(root, name)
            source = "recorded" if recorded else "default"
            words.append(f"{name} {value} ({source})")
        else:
            recorded = reads.get(name, (value, False))[1]
            source = "recorded" if recorded else "default"
            words.append(
                f"{name} {'on' if value else 'off'} ({source})")
    return "; ".join(words)

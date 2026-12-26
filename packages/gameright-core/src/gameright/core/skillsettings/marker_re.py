from __future__ import annotations
import re
from dataclasses import dataclass
from .. import changelogpool, scenarioprofile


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

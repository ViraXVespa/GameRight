from __future__ import annotations
from pathlib import Path
from .. import changelogpool, scenarioprofile
from .marker_re import FLOW_BINDINGS, FLOW_TOGGLES, SettingError, VALUED_SETTINGS, flow_toggle_values
from .flow_binding_values import flow_binding_values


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
    from .. import flowcheck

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
    from .. import flowcheck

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
    from .. import statuspacket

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

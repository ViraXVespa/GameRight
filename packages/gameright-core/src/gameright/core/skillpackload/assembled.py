from __future__ import annotations
from dataclasses import dataclass
from gameright.core import skillsettings
from gameright.core.memberstore import Artefact, load_member_store
from gameright.core.skillpacks import (
    MemberConfig,
    Pack,
    check_packs,
    check_typed_members,
    config_words,
    split_steps,
)
from gameright.core.skills import (
    MAX_SKILL_BYTES,
    MAX_SKILL_LINES,
    OPERATOR_PREFACE,
    Skill,
    SkillError,
    load_store,
    operator_text,
    posture_heading,
    resolve_form,
)


@dataclass(frozen=True)
class Assembled:
    """One member's load under a pack: the record and the text."""

    pack: Pack
    base: Skill
    form: Skill
    config: MemberConfig | None
    text: str
    applied_settings: tuple = ()

    @property
    def configured(self) -> bool:
        return bool(self.config and self.config.modifies)


def assemble(
    pack: Pack,
    member: str,
    skills: list[Skill],
    variants: dict[tuple[str, str], Skill],
    values: dict[str, bool | str] | None = None,
) -> Assembled:
    """A member's assembled text under the pack's configuration.

    The store and the pack are validated first (``load_store``,
    ``check_packs``); this applies the configuration whole.
    Under a tree's recorded setting ``values`` (issue #1439),
    the settings render resolves the form's text first — the
    pack's configuration then applies to the rendered text,
    its step numbers addressing the text the load serves.
    """
    base = next(skill for skill in skills if skill.name == member)
    config = pack.configs.get(member)
    if config is not None and config.whole_disabled:
        raise SkillError(
            f"{pack.name}: member {member!r} is disabled whole by "
            "the pack's configuration — it does not load under "
            "this pack"
        )
    form = resolve_form(
        member, config.route if config else None, skills, variants
    )
    text = form.text
    applied: list = []
    if values is not None:
        text, applied = skillsettings.render_text(form.text, values)
    if values is None and config is not None and config.modifies:
        # A valued setting's passages are whole steps: a
        # configuration's step numbers can only address the
        # rendered text, so configuring a valued-governed
        # member without the values to render by has no
        # coherent reading — refuse it in plain words rather
        # than let the step edits land among the passages.
        valued = sorted({
            block.name
            for block in skillsettings.setting_blocks(text, member)
            if block.name in skillsettings.VALUED_SETTINGS
        })
        if valued:
            raise SkillError(
                f"{pack.name}: member {member!r} is governed by "
                f"the valued setting(s) {', '.join(valued)} — a "
                "pack's configuration addresses the rendered "
                "text's steps, and no settings values were given "
                "to render by; assemble under the tree's recorded "
                "values (the pack load's own form) instead"
            )
    if config is None or not config.modifies:
        return Assembled(pack, base, form, config, text, tuple(applied))
    head, preamble, steps = split_steps(text)
    replaced = dict(config.replaced)
    out_steps: list[list[str]] = []
    for number, block in enumerate(steps, start=1):
        block = list(block)
        trailing = []
        while block and not block[-1].strip():
            trailing.insert(0, block.pop())
        if number in config.disabled:
            out_steps.append(
                [
                    f"{number}. This step is disabled by the "
                    f"{pack.name} pack's configuration."
                ]
                + trailing
            )
        elif number in replaced:
            text_lines = replaced[number].splitlines()
            out_steps.append(
                [f"{number}. {text_lines[0]}"] + text_lines[1:] + trailing
            )
        else:
            out_steps.append(block + trailing)
    words = "; ".join(config_words(config))
    config_line = f"Configuration: pack {pack.name} v{pack.version} — {words}"
    lines = head + [config_line] + preamble
    for block in out_steps:
        lines += block
    text = "\n".join(lines) + ("\n" if text.endswith("\n") else "")
    size = len(text.encode("utf-8"))
    if size > MAX_SKILL_BYTES or len(lines) > MAX_SKILL_LINES:
        raise SkillError(
            f"{pack.name}: member {member!r}: the assembled text is "
            f"{size} bytes and {len(lines)} lines — over the skill "
            f"budgets ({MAX_SKILL_BYTES} bytes, {MAX_SKILL_LINES} "
            "lines) a skill is loaded whole under; the configuration "
            "does not stand until the assembled text fits"
        )
    if "gameright-setting:" in text:
        # The step edits must leave the member's setting
        # passages standing in their grammar — an assembled
        # text whose markers no longer pair is a corrupted
        # governed text, and it refuses rather than serves.
        try:
            skillsettings.setting_blocks(text, member)
        except skillsettings.SettingError as exc:
            raise SkillError(
                f"{pack.name}: member {member!r}: the configuration "
                f"breaks the member's setting passages — {exc}"
            ) from exc
    from gameright.core.skillguard import check_text_refused_routes

    check_text_refused_routes(text, f"{member} (pack {pack.name})")
    return Assembled(pack, base, form, config, text, tuple(applied))


def _load_record_line(assembled: Assembled, settings_words: str = "") -> str:
    """One member's load record as a printed line."""
    form = assembled.form
    shape = f"the {form.form_route} variant form" if form.form_route else "base form"
    words = config_words(assembled.config)
    state = "configuration: " + "; ".join(words) if words else "unmodified"
    line = (
        f"{assembled.base.name} (v{assembled.base.version}) — "
        f"form: {shape} — {state}"
    )
    if settings_words:
        line += f" — settings: {settings_words}"
    return line


def _typed_record_lines(
    pack: Pack, artefact: Artefact
) -> tuple[str, str]:
    """One typed member's load record as two printed lines:
    the stated form, then the line its type states."""
    config = pack.configs.get(artefact.name)
    words = config_words(config)
    state = "configuration: " + "; ".join(words) if words else "unmodified"
    head = (
        f"{artefact.name} (v{artefact.version}) — "
        f"{artefact.type} member — {state}"
    )
    if artefact.type == "hook":
        detail = f"  fires on: {artefact.event} — {artefact.summary}"
    elif artefact.type == "agent":
        detail = f"  brief: {artefact.summary}"
    else:  # mcp
        detail = f"  transport: {artefact.transport} — {artefact.summary}"
    return head, detail

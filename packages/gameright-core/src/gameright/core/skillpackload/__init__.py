"""Skill packs: the load half — assembly under a pack's
configuration, and the ``--pack`` half of ``gameright doc
skills`` (issue #713; the declaration half is
``gameright.core.skillpacks``).

Assembly states itself. An unmodified member's
assembled text is its resolved form's text, byte-identical.
A modified member's differs in exactly two ways: one
inserted header line (``Configuration: pack <name>
v<version> — <the modifications, in words>``) and the
named steps' changes — so a diff of assembled against base
reads as the configuration's own record, and the sweep can
read the assembled text whole as a surface. The assembled
text must still fit the skill budgets (a skill is loaded
whole; the configuration does not break that contract) or
the load refuses. A member governed by a valued setting
configures only under the tree's recorded values — its
passages are whole steps, so the configuration's step
numbers address the rendered text — and an assembly
whose step edits leave a governed member's setting
passages unpaired refuses rather than serves a corrupted
text. The assembled text passes the store's refused-route
guard before it is served — a replacement text may name
the refused method only on a line that refuses it.

The handler's fields carry the load record per member —
pack and pack version, the skill's name and base version,
the form served, the modifications applied or
"unmodified" — so the configuration state a benchmark row
states is a product fact produced by the load, not a
fixture's claim. The surface writes nothing, so every
refusal lands before any write by construction.

Under ``--operator human`` (issue #950) a named print
renders the assembled text through the same operator
rendering the plain print applies (skills.py's preface and
substitutions) — the assembly and its load record are
untouched; only the voice of the serving changes.

Under a tree's recorded settings (issue #1439), a
governed member's form is rendered by
``gameright.core.skillsettings`` before the pack's
configuration applies — the configuration's step numbers
address the rendered text, the text the load serves —
and the load record names the render beside the
configuration, in the list line and the named print's
fields.

Typed members (issue #1003) ride the same surface: the
pack's list states every typed member — its type, its
artefact's version, its configuration state — and a named
print serves the member's declared artefact whole, the
library form (a typed member's usable form is its
placement, rendered by ``gameright.core.memberplace``,
not a print). A member disabled whole by the pack's
configuration does not load: it stands in the list
stated as disabled, and a named print of it refuses,
naming the configuration.
"""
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
    load_packs,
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


def pack_skills(ctx, pack_name: str) -> tuple[str, dict]:
    """The ``--pack`` half of ``gameright doc skills``.

    With no skill name, list the pack's members with their
    stated forms; with one, print its assembled text whole.
    The result fields carry the load record either way.
    """
    route = str(getattr(ctx.args, "route", "") or "")
    if route:
        ctx.out.line(
            "--pack and --route do not stand together: the pack's "
            "configuration is the route authority for its members, "
            "and two authorities over one load would apply a "
            "configuration in part. Ask with --pack alone, or with "
            "--route alone."
        )
        return "FAIL", {"error": "pack-with-route", "pack": pack_name}
    try:
        skills, variants = load_store()
    except SkillError as exc:
        ctx.out.line(f"The bundled skills are unreadable: {exc}")
        return "FAIL", {"error": "skills-unreadable"}
    try:
        packs = load_packs()
        check_packs(packs, skills, variants)
        artefacts = load_member_store()
        check_typed_members(packs, artefacts)
    except SkillError as exc:
        ctx.out.line(f"The bundled skill packs are unreadable: {exc}")
        return "FAIL", {"error": "packs-unreadable"}
    artefact_of = {(a.type, a.name): a for a in artefacts}
    pack = next((p for p in packs if p.name == pack_name), None)
    if pack is None:
        names = ", ".join(p.name for p in packs) or "none"
        ctx.out.line(
            f"No bundled pack is named {pack_name!r}. "
            f"The bundled packs are: {names}."
        )
        return "FAIL", {"error": "unknown-pack", "pack": pack_name}
    human = str(getattr(ctx.args, "operator", "") or "") == "human"
    name = str(getattr(ctx.args, "name", "") or "")
    # The settings render (issue #1439): where any member's
    # form is a governed text, the load runs under the
    # tree's recorded values — read once, before any
    # member assembles, and a record the reader cannot
    # read past refuses the load in plain words.
    values: dict[str, bool | str] | None = None
    root = None
    governed = any(
        "gameright-setting:" in skill.text for skill in skills
    ) or any(
        "gameright-setting:" in skill.text for skill in variants.values()
    )
    if governed and pack.members:
        from gameright.core.found import _root

        root = _root(ctx)
        values, problem = skillsettings.setting_values(root)
        if problem is not None:
            ctx.out.line(problem)
            return "FAIL", {"error": "settings-unreadable", "pack": pack.name}

    def settings_words(assembled: Assembled) -> str:
        if not assembled.applied_settings or root is None:
            return ""
        return skillsettings.render_record(
            root, list(assembled.applied_settings)
        )

    if not name:
        ctx.out.line(f"Pack {pack.name} (v{pack.version}) — {pack.summary}")
        ctx.out.line("Members, in load order, and how each loads:")
        loaded = []
        configured = 0
        for member in pack.members:
            config = pack.configs.get(member)
            if config is not None and config.whole_disabled:
                base = next(s for s in skills if s.name == member)
                ctx.out.line(
                    f"{base.name} (v{base.version}) — skill member — "
                    "configuration: member disabled"
                )
                ctx.out.line(f"  applies when: {base.applies_when}")
                configured += 1
                continue
            try:
                assembled = assemble(pack, member, skills, variants, values)
            except SkillError as exc:
                ctx.out.line(f"The pack does not load: {exc}")
                return "FAIL", {"error": "pack-unloadable", "pack": pack.name}
            loaded.append(assembled)
            if assembled.configured:
                configured += 1
            ctx.out.line(_load_record_line(assembled, settings_words(assembled)))
            ctx.out.line(f"  applies when: {assembled.base.applies_when}")
        for member_type, member_name in pack.typed_members:
            artefact = artefact_of[(member_type, member_name)]
            head, detail = _typed_record_lines(pack, artefact)
            ctx.out.line(head)
            ctx.out.line(detail)
            config = pack.configs.get(member_name)
            if config is not None and config.modifies:
                configured += 1
        fields: dict = {
            "pack": pack.name,
            "pack_version": pack.version,
            "members": len(pack.members),
            "typed_members": len(pack.typed_members),
            "configured": configured,
        }
        if human:
            fields["operator"] = "human"
        return "PASS", fields
    member_kind = pack.member_type(name)
    if member_kind is None:
        ctx.out.line(
            f"{name!r} is not a member of the {pack.name} pack. Its "
            f"members are: {', '.join(pack.all_member_names())}. Ask "
            "for one of those under this pack, or without --pack "
            "for the skill as it stands alone."
        )
        return "FAIL", {"error": "not-a-member", "pack": pack.name, "skill": name}
    if member_kind != "skill":
        artefact = artefact_of[(member_kind, name)]
        config = pack.configs.get(name)
        if config is not None and config.whole_disabled:
            ctx.out.line(
                f"{name!r} is a member of the {pack.name} pack, "
                "disabled whole by the pack's configuration — it "
                "does not load under this pack. Ask for the pack's "
                "member list, or for this member in a pack that "
                "does not disable it."
            )
            return "FAIL", {
                "error": "member-disabled",
                "pack": pack.name,
                "member": name,
                "member_type": member_kind,
            }
        ctx.out.extend(artefact.text.splitlines())
        return "PASS", {
            "member": name,
            "member_type": member_kind,
            "version": artefact.version,
            "pack": pack.name,
            "pack_version": pack.version,
            "configured": False,
        }
    try:
        assembled = assemble(pack, name, skills, variants, values)
    except SkillError as exc:
        ctx.out.line(f"The pack does not load: {exc}")
        return "FAIL", {"error": "pack-unloadable", "pack": pack.name}
    from gameright.core.found import _root

    ctx.out.extend(posture_heading(assembled.base.name, _root(ctx)))
    if human:
        # The operator rendering of the assembled text (issue
        # #950): the same generated preface and substitutions
        # the plain print applies, so the two print paths
        # cannot diverge in voice. The assembly itself — the
        # pack's configuration record — is untouched.
        ctx.out.line(OPERATOR_PREFACE)
        ctx.out.line("")
        ctx.out.extend(operator_text(assembled.text).splitlines())
    else:
        ctx.out.extend(assembled.text.splitlines())
    fields: dict = {
        "skill": assembled.base.name,
        "version": assembled.form.version,
        "base_version": assembled.base.version,
        "pack": pack.name,
        "pack_version": pack.version,
        "form": "variant" if assembled.form.form_route else "base",
        "configured": assembled.configured,
    }
    if assembled.applied_settings:
        fields["settings"] = settings_words(assembled)
    if human:
        fields["operator"] = "human"
    if assembled.form.form_route:
        fields["route"] = assembled.form.form_route
    if assembled.config:
        if assembled.config.disabled:
            fields["disabled"] = list(assembled.config.disabled)
        if assembled.config.replaced:
            fields["replaced"] = [step for step, _ in assembled.config.replaced]
    return "PASS", fields

from __future__ import annotations
import sys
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
from .assembled import Assembled, _load_record_line, _typed_record_lines, assemble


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
        packs = sys.modules[__package__].load_packs()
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

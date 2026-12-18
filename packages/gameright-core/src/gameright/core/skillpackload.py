"""Skill packs: the load half — assembly under a pack's
configuration, and the ``--pack`` half of ``gameright doc
skills`` (issue #713; the declaration half is
``gameright.core.skillpacks``).

Assembly denominates itself. An unmodified member's
assembled text is its resolved form's text, byte-identical.
A modified member's differs in exactly two ways: one
inserted header line (``Configuration: pack <name>
v<version> — <the modifications, in words>``) and the
named steps' changes — so a diff of assembled against base
reads as the configuration's own record, and the sweep can
read the assembled text whole as a surface. The assembled
text must still fit the skill budgets (a skill is loaded
whole; the configuration does not break that contract) or
the load refuses, and it passes the store's refused-route
guard before it is served — a replacement text may name
the refused method only on a line that refuses it.

The handler's fields carry the load record per member —
pack and pack version, the skill's name and base version,
the form served, the modifications applied or
"unmodified" — so the configuration state a benchmark row
denominates is a product fact produced by the load, not a
fixture's claim. The surface writes nothing, so every
refusal lands before any write by construction.

Under ``--operator human`` (issue #950) a named print
renders the assembled text through the same operator
rendering the plain print applies (skills.py's preface and
substitutions) — the assembly and its load record are
untouched; only the voice of the serving changes.
"""
from __future__ import annotations

from dataclasses import dataclass

from gameright.core.skillpacks import (
    MemberConfig,
    Pack,
    check_packs,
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

    @property
    def configured(self) -> bool:
        return bool(self.config and self.config.modifies)


def assemble(
    pack: Pack,
    member: str,
    skills: list[Skill],
    variants: dict[tuple[str, str], Skill],
) -> Assembled:
    """A member's assembled text under the pack's configuration.

    The store and the pack are validated first (``load_store``,
    ``check_packs``); this applies the configuration whole.
    """
    base = next(skill for skill in skills if skill.name == member)
    config = pack.configs.get(member)
    form = resolve_form(
        member, config.route if config else None, skills, variants
    )
    if config is None or not config.modifies:
        return Assembled(pack, base, form, config, form.text)
    head, preamble, steps = split_steps(form.text)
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
    denom = f"Configuration: pack {pack.name} v{pack.version} — {words}"
    lines = head + [denom] + preamble
    for block in out_steps:
        lines += block
    text = "\n".join(lines) + ("\n" if form.text.endswith("\n") else "")
    size = len(text.encode("utf-8"))
    if size > MAX_SKILL_BYTES or len(lines) > MAX_SKILL_LINES:
        raise SkillError(
            f"{pack.name}: member {member!r}: the assembled text is "
            f"{size} bytes and {len(lines)} lines — over the skill "
            f"budgets ({MAX_SKILL_BYTES} bytes, {MAX_SKILL_LINES} "
            "lines) a skill is loaded whole under; the configuration "
            "does not stand until the assembled text fits"
        )
    from gameright.core.skillguard import check_text_refused_routes

    check_text_refused_routes(text, f"{member} (pack {pack.name})")
    return Assembled(pack, base, form, config, text)


def _load_record_line(assembled: Assembled) -> str:
    """One member's load record as a printed line."""
    form = assembled.form
    shape = f"the {form.form_route} variant form" if form.form_route else "base form"
    words = config_words(assembled.config)
    state = "configuration: " + "; ".join(words) if words else "unmodified"
    return (
        f"{assembled.base.name} (v{assembled.base.version}) — "
        f"form: {shape} — {state}"
    )


def pack_skills(ctx, pack_name: str) -> tuple[str, dict]:
    """The ``--pack`` half of ``gameright doc skills``.

    With no skill name, list the pack's members with their
    denominations; with one, print its assembled text whole.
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
    except SkillError as exc:
        ctx.out.line(f"The bundled skill packs are unreadable: {exc}")
        return "FAIL", {"error": "packs-unreadable"}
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
    if not name:
        ctx.out.line(f"Pack {pack.name} (v{pack.version}) — {pack.summary}")
        ctx.out.line("Members, in load order, and how each loads:")
        loaded = []
        for member in pack.members:
            try:
                assembled = assemble(pack, member, skills, variants)
            except SkillError as exc:
                ctx.out.line(f"The pack does not load: {exc}")
                return "FAIL", {"error": "pack-unloadable", "pack": pack.name}
            loaded.append(assembled)
            ctx.out.line(_load_record_line(assembled))
            ctx.out.line(f"  applies when: {assembled.base.applies_when}")
        fields: dict = {
            "pack": pack.name,
            "pack_version": pack.version,
            "members": len(loaded),
            "configured": sum(1 for a in loaded if a.configured),
        }
        if human:
            fields["operator"] = "human"
        return "PASS", fields
    if name not in pack.members:
        ctx.out.line(
            f"{name!r} is not a member of the {pack.name} pack. Its "
            f"members are: {', '.join(pack.members)}. Ask for one of "
            "those under this pack, or without --pack for the skill "
            "as it stands alone."
        )
        return "FAIL", {"error": "not-a-member", "pack": pack.name, "skill": name}
    try:
        assembled = assemble(pack, name, skills, variants)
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

"""Skill packs: a pack's declaration and its configuration
grammar (issue #713).

A pack is a named bundle of skills a job loads together —
its membership is a design act, recorded on the pack's
file. #663's programme states a pack's configuration
as a measured variable, but until this build the product
had no machinery that applies a configuration: no overlay,
no variant selection, no parameter binding. This module is
the declaration half — the pack parser and its validation
against the store; ``gameright.core.skillpackload`` is the
load half (assembly under a configuration, and the
``--pack`` half of ``gameright doc skills``).

A pack file lives in the package's data beside the skills
(``data/skill-packs/<pack>.md``, declared as package data),
in the skills' plain-header discipline — no YAML enters
core:

    # <Title>
    Pack: <name — must equal the filename stem>
    Version: <integer>
    Summary: <one line>
    Members: <skill names, comma-separated, load order>

then member blocks. A block opens with ``Member: <name>``
and carries directive lines in the header's style:

    Member: verify-and-merge
    Route: local
    Disable: 5
    Replace: 3
    <the replacement text, up to the next directive line>

The modification forms v1 supports: **route selection**
(the member loads in that route's form — its variant file
where one stands, else the base form, by the store's
standing resolution); **step disable** (the step stands in
the assembled text as its number plus a line stating it is
disabled by the pack's configuration; its own text does
not carry); **step replace** (the step's text is the
configuration's, verbatim). Steps are a skill's numbered
paragraphs; the preamble before step 1 is never addressable.

The forms v1 refuses, each in plain words with nothing
applied — a configuration applies whole or not at all:
threshold / parameter binding (a skill declares no named
parameters, so a threshold has nothing to bind to; an
unknown directive line refuses, naming the supported
forms); a step both disabled and replaced; a step the
member does not have; an empty replacement; a member that
is not bundled; a second Route line or a second block for
one member; a block for a skill the pack does not list.

Typed members (issue #1003): a member carries a type —
skill, hook, agent or mcp — and a type stands in the
grammar only with its stated form written (docs/
skills.md, *Typed members*). The header's ``Members:``
line names the skill members; three further lines name
the typed members — ``Hooks:``, ``Agents:``, ``Mcp:`` —
each comma-separated, in load order. A name stands on
exactly one membership line: a member has one type. The
artefact stores are ``gameright.core.memberstore``; the
cross-file check for typed members is
``check_typed_members`` below. The configuration forms
split by anatomy: membership, placement and whole-member
Disable (``Disable: all``, which stands alone in its
block) are type-general; the step-shaped forms — Route,
Disable by step, Replace — are a skill's anatomy and
refuse, in plain words, when a block addresses one to a
hook, agent or mcp member.
"""
from __future__ import annotations
from .header_keys import (
    MEMBER_TYPES,  # noqa: F401
    MemberConfig,  # noqa: F401
    Pack,  # noqa: F401
)
from .pack_entries import (
    check_packs,  # noqa: F401
    check_typed_members,  # noqa: F401
    config_words,  # noqa: F401
    load_packs,  # noqa: F401
    split_steps,  # noqa: F401
)
from .parse_pack import parse_pack  # noqa: F401

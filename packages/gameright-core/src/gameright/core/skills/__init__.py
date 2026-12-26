"""Bundled agent skills: the procedures GameRight ships with itself.

A skill is a short Markdown procedure an agent loads whole and
follows start to finish — the handling that belongs with a
mechanism the checks only measure (issue #543). The first is
``oversized-files``: ``prove file-cap`` names a file over its
floor; the skill says what to do about it.

The files live in this package's data (``data/skills/*.md``,
declared as package data beside ``data/deps.toml``), so every
install carries them — core is the one distribution every
install includes. This module is the reader and the
``gameright doc skills`` handler: with no argument it lists
the bundled skills; with a name it prints that skill whole.
The list is derived from the packaged files at run time —
there is no hand-kept index to drift.

A skill file opens with a title and a header of plain
``Key: value`` lines (no YAML enters core, the routes-subset
discipline):

    # <Title>
    Skill: <name — must equal the filename stem>
    Version: <integer — bumped whenever the text changes>
    Applies when: <one line — the trigger, in plain words>
    Summary: <one line>
    Routes: <optional — the routes this skill serves>

then the procedure. The budgets below are the mechanism's
own rules, pinned by the tests: a skill is loaded whole, so
its size is its floor cost — at most ``MAX_SKILL_BYTES``
bytes and at most ``MAX_SKILL_LINES`` lines, the line cap
being the contract's stdout budget, so ``doc skills <name>``
always prints the skill entire, never truncated to a detail
file. A future skill joins by adding one file in the header
shape; a malformed or oversized file fails the suite, not a
reviewer's memory. A settings-governed text (issues #1439,
#1441) is the one exception in form, not in discipline: its
stored text carries every form its settings can shape and
is never itself served, so the budgets judge its struck
form at parse (every passage removed — the spine every
render shares) and every render at the store's load, held
by ``skillsettings.check_store_texts``.

The route dimension (issue #557, slice S4) rides the same
shape. A route is one of the three capability classes —
``local``, ``cloud``, ``web`` — and the store speaks routes,
never agent brands. The optional ``Routes:`` line declares
the routes a skill serves; absent, it serves all three. A
procedure that genuinely differs on one route ships a whole
variant file beside the base, ``<name>.<route>.md``, under
the same budgets: its ``Skill:`` line names the base skill
and its ``Routes:`` line names only its own route, while the
base's ``Routes:`` line names every route the skill serves,
variants included. Asking for a skill for a route resolves
deterministically — that route's variant where one stands,
else the base form — and says which form it served; asking
with no route named returns the base form, exactly as a
route-blind caller has always been served.

One law of the store is not about shape but about a route
no skill may take (issue #672): check state has exactly
one canonical read, and the connector's legacy
combined-status method is a refused route beside it. The
law and its enforcement live with the guard in
``gameright.core.skillguard``; ``load_store`` applies it
beside the variant laws below. Since issue #729 the
verify-and-merge payload stands mechanized in
``gameright status pr-verify`` and the skill is its
reduced prose door: the guard's carrier half judges the
new shape — the skill must name the command and the
read, and the refusal with its symptom must stand on
the command's own surface.

Skills also load in conjunction, as packs (issue #713): a
pack file in ``data/skill-packs/`` names its members and
may carry a configuration that modifies a member at load —
a route selection, steps disabled, steps replaced. The
declaration and grammar live in
``gameright.core.skillpacks``; the assembly and the
``--pack`` half of this command live in
``gameright.core.skillpackload``.

The print also carries an operator voice (issue #950):
``--operator human`` renders the same skill for a person
working by hand. The skill files are never edited or
forked for it — the package data stays the one text of
record. The human rendering is generated at print time and
changes only the framing (the list's head line, and a
preface line on a named print stating the reader runs the
steps themselves) and the phrases that address an agent as
such, through OPERATOR_SUBSTITUTIONS — an explicit table,
applied only under human. A future agent-addressed phrase
joins the table deliberately or prints as written; there
is no general prose rewriting. ``--operator agent`` (the
default) prints exactly what the command has always
printed.

A text may also be governed by a tree's settings (issue
#1439): a passage delimited by ``gameright-setting``
markers, resolved at every serve by
``gameright.core.skillsettings`` against the serving
tree's recorded values — the passage standing in its on
form, or removed whole with the steps renumbered — so
the text an agent reads is the one unconditional form
its tree's settings shape, never a branch the reader
evaluates. The print's fields carry the render record
when a render applied.
"""
from __future__ import annotations
from .check_variants import (
    check_variants,  # noqa: F401
    load_store,  # noqa: F401
    resolve_form,  # noqa: F401
    skills,  # noqa: F401
)
from .governed_skills import (
    GOVERNED_PACKS,  # noqa: F401
    GOVERNED_SKILLS,  # noqa: F401
    posture_heading,  # noqa: F401
)
from .max_skill_bytes import (
    MAX_SKILL_BYTES,  # noqa: F401
    MAX_SKILL_LINES,  # noqa: F401
    OPERATORS,  # noqa: F401
    OPERATOR_PREFACE,  # noqa: F401
    OPERATOR_SUBSTITUTIONS,  # noqa: F401
    ROUTES,  # noqa: F401
    Skill,  # noqa: F401
    SkillError,  # noqa: F401
    operator_text,  # noqa: F401
)
from .parse_skill import (
    load_skills,  # noqa: F401
    load_variants,  # noqa: F401
    parse_skill,  # noqa: F401
)

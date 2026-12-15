"""Skill registration: the accounting half of the
store's laws (issue #778).

The store's load half has always been enforced —
``load_store`` is the only load path, and a malformed
header, an unbundled pack member, or an orphaned variant
fails by construction. The accounting half stood
uncovered: nothing asserted that every skill in the
store is *accounted for* — in a pack, in the coverage
corpus, or named in the docs as a deliberate standalone —
and the version pins standing in the suites resolved
wherever they happened to exist, their coverage a
matter of accretion. A skill could ship fully loadable
and entirely unregistered, failing nothing; a version
bump on an unpinned skill was a discovery, not a read.

This module is the check. It enumerates the store (the
load machinery's own read — nothing here re-parses a
skill file) and denominates every skill into exactly
one accounting class, derived from the tree's own
declarations:

- **pack member** — a bundled pack's Members line names
  it (the packs are named on the skill's census line);
- **corpus-measured** — the skills coverage corpus's
  latest row naming it stands at ``measured``;
- **doc-named standalone** — neither of the above, and
  the skills doc names it: a deliberate standalone,
  accounted for in prose.

A skill in none of the three fails the check, named,
with the corpus state it stands at. A route variant is
a form of its base skill and registers with it (the
variant laws are ``check_variants``' province, already
enforced at load).

The pin half resolves every standing version pin —
gathered from its sites by
``gameright.core.skillpins`` and the flowstore table —
against the store's declared versions: a pin naming a
skill the store does not carry, or a version the skill
does not stand at, fails the check naming the pin and
its site. The census prints the coverage either way —
which skills stand pinned, at what, by which sites, and
which stand unpinned — so a bump's blast radius is a
read.

The check itself is pure: it takes the store, the
packs, the corpus text, the doc text, and the gathered
pins, and returns the census lines and the failures.
Its inputs live in this repo's tree (the corpus under
``benchmarks/``, the doc under ``docs/``, the pins in
the suites), so the standing run is a suite in core's
tests, run by the tests job beside the store's other
laws, which gathers the live inputs, prints the
census, and fails on any failure line. An empty store
fails too: a registration verdict over no skills is no
verdict.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from gameright.core.skillpacks import Pack
from gameright.core.skillpins import Pin
from gameright.core.skills import Skill

__all__ = [
    "CORPUS_MEASURED",
    "DOC_STANDALONE",
    "PACK_MEMBER",
    "Pin",
    "Registration",
    "RegistrationReport",
    "check_registration",
    "corpus_states",
]

PACK_MEMBER = "pack member"
CORPUS_MEASURED = "corpus-measured"
DOC_STANDALONE = "doc-named standalone"


@dataclass(frozen=True)
class Registration:
    """One skill's accounting: its class and its evidence."""

    name: str
    version: int
    kind: str | None  # None: accounted for nowhere
    detail: str
    pins: tuple[Pin, ...] = ()


@dataclass
class RegistrationReport:
    lines: list[str] = field(default_factory=list)
    failures: list[str] = field(default_factory=list)
    registrations: list[Registration] = field(default_factory=list)


def corpus_states(text: str) -> dict[str, str]:
    """The coverage corpus's latest state per skill it names.

    Rows are keyed by operation and appended over time —
    amendments ride later rows — so the latest row naming
    a skill is its standing state. Rows naming no skill
    (``skill: null``: an operation with no skill yet) name
    nothing here.
    """
    states: dict[str, str] = {}
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        row = json.loads(line)
        skill = row.get("skill")
        if skill:
            states[str(skill)] = str(row.get("state", ""))
    return states


def _doc_names(text: str, names: list[str]) -> set[str]:
    """The names a doc denominates, matched on name boundaries.

    A skill's name is a hyphenated token; it stands in the
    doc only where it is not part of a longer token, so a
    shorter name is not read off a longer one's text.
    """
    found = set()
    for name in names:
        pattern = r"(?<![A-Za-z0-9-])" + re.escape(name) + r"(?![A-Za-z0-9-])"
        if re.search(pattern, text):
            found.add(name)
    return found


def check_registration(
    skills: list[Skill],
    variants: dict[tuple[str, str], Skill],
    packs: list[Pack],
    corpus_text: str,
    doc_text: str,
    pins: list[Pin],
) -> RegistrationReport:
    """The registration verdict over one store, denominated.

    Returns the census lines (always rendered, pass or
    fail) and the failure lines (empty when the store
    stands registered).
    """
    report = RegistrationReport()
    if not skills:
        report.failures.append(
            "the store enumerates no skills — a registration "
            "verdict over an empty store is no verdict"
        )
        report.lines.append("skills enumerated: 0")
        return report
    states = corpus_states(corpus_text)
    in_doc = _doc_names(doc_text, [skill.name for skill in skills])
    pack_of: dict[str, list[str]] = {}
    for pack in packs:
        for member in pack.members:
            pack_of.setdefault(member, []).append(pack.name)
    pins_of: dict[str, list[Pin]] = {}
    for pin in pins:
        pins_of.setdefault(pin.skill, []).append(pin)
    by_name = {skill.name: skill for skill in skills}
    for pin in pins:
        standing = by_name.get(pin.skill)
        if standing is None:
            report.failures.append(
                f"{pin.site}: pins {pin.skill} at v{pin.version}, but "
                f"no bundled skill is named {pin.skill} — the pin "
                "dangles; retire it with the skill it pinned, or "
                "restore the skill"
            )
        elif standing.version != pin.version:
            report.failures.append(
                f"{pin.site}: pins {pin.skill} at v{pin.version}, but "
                f"the store's {pin.skill} stands at v{standing.version} "
                "— the pin is stale, or the version bump missed its pin"
            )
    for skill in skills:
        skill_pins = tuple(pins_of.get(skill.name, ()))
        if skill.name in pack_of:
            kind = PACK_MEMBER
            detail = "packs: " + ", ".join(sorted(pack_of[skill.name]))
        elif states.get(skill.name) == "measured":
            kind, detail = CORPUS_MEASURED, "corpus state: measured"
        elif skill.name in in_doc:
            kind, detail = DOC_STANDALONE, "named in docs/skills.md"
        else:
            kind, detail = None, ""
            state = states.get(skill.name)
            corpus_words = (
                f"the coverage corpus's latest row for it stands at "
                f"{state!r}"
                if state
                else "the coverage corpus names no row for it"
            )
            report.failures.append(
                f"{skill.name}: registered nowhere — no pack lists "
                f"it, {corpus_words}, and docs/skills.md does not "
                "name it; account for it in a pack, measure it into "
                "the corpus, or name it in docs/skills.md as a "
                "deliberate standalone"
            )
        report.registrations.append(
            Registration(skill.name, skill.version, kind, detail, skill_pins)
        )
    report.lines.extend(_census_lines(report.registrations, variants, pins))
    return report


def _census_lines(
    registrations: list[Registration],
    variants: dict[tuple[str, str], Skill],
    pins: list[Pin],
) -> list[str]:
    lines = [f"skills enumerated: {len(registrations)}"]
    for kind in (PACK_MEMBER, CORPUS_MEASURED, DOC_STANDALONE):
        members = [r for r in registrations if r.kind == kind]
        lines.append(f"{kind}: {len(members)}")
        for r in members:
            lines.append(f"  {r.name} (v{r.version}) — {r.detail}")
    unaccounted = [r for r in registrations if r.kind is None]
    if unaccounted:
        lines.append(f"unaccounted: {len(unaccounted)}")
        for r in unaccounted:
            lines.append(f"  {r.name} (v{r.version}) — registered nowhere")
    for (name, route), form in sorted(variants.items()):
        lines.append(
            f"route variant: {name}.{route} (v{form.version}) — a form "
            f"of {name}, registered with its base"
        )
    pinned = [r for r in registrations if r.pins]
    unpinned = [r.name for r in registrations if not r.pins]
    lines.append(
        f"pins: {len(pins)} standing, resolved over {len(pinned)} of "
        f"{len(registrations)} skills"
    )
    for r in pinned:
        sites = ", ".join(f"v{p.version} at {p.site}" for p in r.pins)
        lines.append(f"  pinned: {r.name} — {sites}")
    lines.append("  unpinned: " + (", ".join(unpinned) if unpinned else "none"))
    return lines

from __future__ import annotations
from importlib import resources
from gameright.core.skillregistry import DOC_STANDALONE, PACK_MEMBER, _doc_names
from .member_types import Artefact, TYPED_MEMBER_TYPES, _STORES, parse_artefact


def _store_entries(member_type: str) -> list:
    dirname = _STORES[member_type][0]
    data = resources.files("gameright.core").joinpath("data", dirname)
    if not data.is_dir():
        return []
    return sorted(
        (entry for entry in data.iterdir() if entry.name.endswith(".md")),
        key=lambda entry: entry.name,
    )


def load_member_store() -> list[Artefact]:
    """Every bundled typed artefact, by type then name,
    from the package data."""
    artefacts: list[Artefact] = []
    for member_type in TYPED_MEMBER_TYPES:
        for entry in _store_entries(member_type):
            artefacts.append(
                parse_artefact(
                    entry.read_text(encoding="utf-8"),
                    entry.name[:-3],
                    member_type,
                )
            )
    return artefacts


def check_member_accounting(
    artefacts: list[Artefact],
    packs: list,
    doc_text: str,
) -> tuple[list[str], list[str]]:
    """The typed artefacts' registration verdict: census
    lines (always rendered) and failure lines (empty when
    every bundled artefact stands accounted).

    ``packs`` is the bundled packs (their typed membership
    lines are read through the Pack record's own fields).
    """
    lines: list[str] = []
    failures: list[str] = []
    if not artefacts:
        lines.append("typed artefacts enumerated: 0")
        return lines, failures
    pack_of: dict[tuple[str, str], list[str]] = {}
    for pack in packs:
        for member_type, name in pack.typed_members:
            pack_of.setdefault((member_type, name), []).append(pack.name)
    in_doc = _doc_names(doc_text, [a.name for a in artefacts])
    lines.append(f"typed artefacts enumerated: {len(artefacts)}")
    accounted: list[Artefact] = []
    standalones: list[Artefact] = []
    for artefact in artefacts:
        key = (artefact.type, artefact.name)
        if key in pack_of:
            accounted.append(artefact)
            lines.append(
                f"  {artefact.name} ({artefact.type}, "
                f"v{artefact.version}) — {PACK_MEMBER}: packs: "
                + ", ".join(sorted(pack_of[key]))
            )
        elif artefact.name in in_doc:
            standalones.append(artefact)
            lines.append(
                f"  {artefact.name} ({artefact.type}, "
                f"v{artefact.version}) — {DOC_STANDALONE}: named "
                "in docs/skills.md"
            )
        else:
            failures.append(
                f"{artefact.name}: a bundled {artefact.type} "
                "artefact registered nowhere — no pack lists it "
                "as a member and docs/skills.md does not name "
                "it; account for it in a pack, or name it in "
                "docs/skills.md as a deliberate standalone"
            )
            lines.append(
                f"  {artefact.name} ({artefact.type}, "
                f"v{artefact.version}) — registered nowhere"
            )
    lines.append(f"{PACK_MEMBER}: {len(accounted)}")
    lines.append(f"{DOC_STANDALONE}: {len(standalones)}")
    return lines, failures

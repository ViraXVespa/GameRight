from __future__ import annotations
from .vocabulary import PROVE_RULES_FILE


def _rules_tiers(spec: object) -> tuple[tuple | None, str]:
    """docs-size's declared tiers, validated, or a plain-words
    problem. Each tier is (name, limit, patterns) in declaration
    order — the order is the semantics: a doc is judged under
    the first tier whose patterns match it, so a specific tier
    is declared before a broad one it carves out of. A tier is
    a budget for a kind of doc (the demo's door / sibling /
    hard-stop budgets, issue #279): it carries its own byte
    limit and the path patterns that claim its docs."""
    if not isinstance(spec, dict) or not spec:
        return None, (
            f"{PROVE_RULES_FILE}: docs-size declares tiers as "
            f"{spec!r} — write a mapping of tier names to their "
            "settings (limit / when), or no tiers key at all for "
            "the flat limit"
        )
    tiers = []
    for name, tier_spec in spec.items():
        if not isinstance(name, str) or not name.strip():
            return None, (
                f"{PROVE_RULES_FILE}: docs-size declares a tier "
                f"named {name!r} — write each tier's name as a "
                "plain word (e.g. door, guide, reference)"
            )
        name = name.strip()
        if name == "default":
            return None, (
                f"{PROVE_RULES_FILE}: docs-size declares a tier "
                "named 'default' — that name is taken: the "
                "default tier is the one the ruleset's limit "
                "sets, judging every doc no declared tier claims. "
                "Name the tier for the kind of doc it budgets"
            )
        if not isinstance(tier_spec, dict):
            return None, (
                f"{PROVE_RULES_FILE}: docs-size tier {name!r} is "
                f"{tier_spec!r}, not a mapping of settings — "
                "write it as a mapping (limit / when)"
            )
        for key in tier_spec:
            if key not in ("limit", "when"):
                return None, (
                    f"{PROVE_RULES_FILE}: docs-size tier {name!r} "
                    f"declares {key!r}, which is not a tier "
                    "setting (the settings are limit, when)"
                )
        if "limit" not in tier_spec:
            return None, (
                f"{PROVE_RULES_FILE}: docs-size tier {name!r} "
                "sets no limit — a tier is a budget: write its "
                "byte limit"
            )
        raw = str(tier_spec["limit"]).strip()
        if not raw.isdigit():
            return None, (
                f"{PROVE_RULES_FILE}: docs-size tier {name!r} "
                f"sets limit to {tier_spec['limit']!r} — write "
                "a whole number of bytes"
            )
        when = tier_spec.get("when")
        if (
            not isinstance(when, list)
            or not when
            or not all(isinstance(item, str) and item.strip() for item in when)
        ):
            return None, (
                f"{PROVE_RULES_FILE}: docs-size tier {name!r} "
                f"sets when to {when!r} — write a non-empty list "
                "of path patterns naming the docs the tier "
                'claims (e.g. when: ["docs/*.md"]); a tier that '
                "names no paths claims no docs"
            )
        tiers.append((name, int(raw), tuple(when)))
    return tuple(tiers), ""

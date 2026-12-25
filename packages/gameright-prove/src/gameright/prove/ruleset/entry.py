from __future__ import annotations
from .vocabulary import DEFAULT_PROVE_RULES, FAILURE_CLASSES, PROVE_RULES_FILE, _RULE_ENTRY_KEYS
from .rules import _ALLOW_CHECKS, _BASELINE_BASE_CHECKS, _rules_components
from .rulestiers import _rules_tiers


def _rules_entry(name: str, spec: object) -> tuple[dict | None, str]:
    """One check's merged ruleset entry, or a plain-words problem.

    Starts from the check's default entry and applies the declared
    overrides; anything the format cannot carry is refused here, in
    words, rather than ignored in silence downstream."""
    entry = {
        "enabled": True,
        "when": None,
        "classes": tuple(DEFAULT_PROVE_RULES[name].get("classes", ())),
        "limit": DEFAULT_PROVE_RULES[name].get("limit"),
        "tiers": tuple(DEFAULT_PROVE_RULES[name].get("tiers", ())),
        "allow": (),
        "always": False,
        "components": tuple(DEFAULT_PROVE_RULES[name].get("components", ())),
        "baseline_base": None,
        "change_base": None,
        "gate": "on",
    }
    if not isinstance(spec, dict):
        return None, (
            f"{PROVE_RULES_FILE}: the entry for check {name!r} is "
            f"{spec!r}, not a mapping of settings — write it as a "
            "mapping (enabled / when / classes / limit / tiers / "
            "allow / always / components / baseline-base / "
            "change-base / gate), or as "
            "an empty entry to keep the defaults"
        )
    for key in spec:
        if key not in _RULE_ENTRY_KEYS:
            return None, (
                f"{PROVE_RULES_FILE}: check {name!r} declares "
                f"{key!r}, which is not a prove-rules setting (the "
                "settings are enabled, when, classes, limit, tiers, "
                "allow, always, components, baseline-base, change-base, "
                "gate)"
            )
    if "enabled" in spec:
        raw = str(spec["enabled"]).strip().lower()
        if raw not in ("true", "false"):
            return None, (
                f"{PROVE_RULES_FILE}: check {name!r} sets enabled "
                f"to {spec['enabled']!r} — write true or false"
            )
        entry["enabled"] = raw == "true"
    if "always" in spec:
        raw = str(spec["always"]).strip().lower()
        if raw not in ("true", "false"):
            return None, (
                f"{PROVE_RULES_FILE}: check {name!r} sets always "
                f"to {spec['always']!r} — write true or false"
            )
        entry["always"] = raw == "true"
    if "when" in spec:
        when = spec["when"]
        if not isinstance(when, list) or not all(
            isinstance(item, str) and item.strip() for item in when
        ):
            return None, (
                f"{PROVE_RULES_FILE}: check {name!r} sets when to "
                f"{when!r} — write a list of path patterns "
                '(e.g. when: ["*.gd", "scripts/*"])'
            )
        entry["when"] = tuple(when)
    if "classes" in spec:
        classes = spec["classes"]
        if not isinstance(classes, list) or not all(
            isinstance(item, str) for item in classes
        ):
            return None, (
                f"{PROVE_RULES_FILE}: check {name!r} sets classes "
                f"to {classes!r} — write a list of failure classes "
                f"(any of: {', '.join(FAILURE_CLASSES)}), or [] for none"
            )
        lowered = tuple(item.strip().lower() for item in classes)
        for item in lowered:
            if item not in FAILURE_CLASSES:
                return None, (
                    f"{PROVE_RULES_FILE}: check {name!r} names "
                    f"failure class {item!r}, which is not one of "
                    f"the classes ({', '.join(FAILURE_CLASSES)})"
                )
        entry["classes"] = lowered
    if "limit" in spec:
        if "limit" not in DEFAULT_PROVE_RULES[name]:
            return None, (
                f"{PROVE_RULES_FILE}: check {name!r} sets a limit, "
                "but docs-size is the only check with a limit the "
                "ruleset tunes (the caps' limits live in "
                "design/routes.yaml's file_types)"
            )
        raw = str(spec["limit"]).strip()
        if not raw.isdigit():
            return None, (
                f"{PROVE_RULES_FILE}: check {name!r} sets limit "
                f"to {spec['limit']!r} — write a whole number of bytes"
            )
        entry["limit"] = int(raw)
    if "allow" in spec:
        if name not in _ALLOW_CHECKS:
            return None, (
                f"{PROVE_RULES_FILE}: check {name!r} declares an "
                "allow list, but diff-drift is the only check with "
                "surviving namings to confess — its allow list "
                "carries the file|symbol pairs it does not report"
            )
        allow = spec["allow"]
        if not isinstance(allow, list) or not all(
            isinstance(item, str) and "|" in item for item in allow
        ):
            return None, (
                f"{PROVE_RULES_FILE}: check {name!r} sets allow "
                f"to {allow!r} — write a list of file|symbol "
                'pairs (e.g. allow: ["tests/test_x.py|old_name"]), '
                "each naming the file whose naming of the symbol "
                "is deliberate"
            )
        entry["allow"] = tuple(item.strip() for item in allow)
    if "tiers" in spec:
        if "tiers" not in DEFAULT_PROVE_RULES[name]:
            return None, (
                f"{PROVE_RULES_FILE}: check {name!r} declares "
                "tiers, but docs-size is the only check with "
                "tiered budgets — its tiers live beside its limit "
                "here; the caps' second tier lives in "
                "design/routes.yaml's file_types, as `band`"
            )
        tiers, tiers_problem = _rules_tiers(spec["tiers"])
        if tiers_problem:
            return None, tiers_problem
        entry["tiers"] = tiers
    if "components" in spec:
        if "components" not in DEFAULT_PROVE_RULES[name]:
            return None, (
                f"{PROVE_RULES_FILE}: check {name!r} declares "
                "components, but docs-size is the only check "
                "whose components live here, beside its tiers; "
                "file-cap's components live in "
                "design/routes.yaml's file_components, beside "
                "its file types"
            )
        components, components_problem = _rules_components(spec["components"])
        if components_problem:
            return None, components_problem
        entry["components"] = components
    if "baseline-base" in spec:
        if name not in _BASELINE_BASE_CHECKS:
            return None, (
                f"{PROVE_RULES_FILE}: check {name!r} declares a "
                "baseline-base, but only docs-size, file-cap and "
                "script-cap take --baseline-base — their standing "
                "size baselines are the ones judged against the "
                "ref; move the declaration to one of those checks"
            )
        raw = spec["baseline-base"]
        if not isinstance(raw, str) or not raw.strip() or len(raw.strip().split()) != 1:
            return None, (
                f"{PROVE_RULES_FILE}: check {name!r} sets "
                f"baseline-base to {raw!r} — write one git ref "
                '(e.g. baseline-base: "origin/main"), the ref the '
                "standing baseline is judged against"
            )
        entry["baseline_base"] = raw.strip()
    if "change-base" in spec:
        if name not in _BASELINE_BASE_CHECKS:
            return None, (
                f"{PROVE_RULES_FILE}: check {name!r} declares a "
                "change-base, but only docs-size, file-cap and "
                "script-cap take --change-base — their size "
                "baselines are the ones a change is judged "
                "against at the ref; move the declaration to "
                "one of those checks"
            )
        raw = spec["change-base"]
        if not isinstance(raw, str) or not raw.strip() or len(raw.strip().split()) != 1:
            return None, (
                f"{PROVE_RULES_FILE}: check {name!r} sets "
                f"change-base to {raw!r} — write one git ref "
                '(e.g. change-base: "origin/main"), the ref '
                "whose baselines the change is judged against"
            )
        entry["change_base"] = raw.strip()
    if "gate" in spec:
        if name not in _BASELINE_BASE_CHECKS:
            return None, (
                f"{PROVE_RULES_FILE}: check {name!r} declares a "
                "gate, but only docs-size, file-cap and "
                "script-cap carry a gate the configuration can "
                "stand down — their size verdicts are the ones "
                "a tree can declare measured-not-blocking; move "
                "the declaration to one of those checks"
            )
        raw = str(spec["gate"]).strip().lower()
        if raw not in ("on", "off"):
            return None, (
                f"{PROVE_RULES_FILE}: check {name!r} sets gate "
                f"to {spec['gate']!r} — write on or off (off: "
                "the check still measures and reports in full, "
                "and its failure no longer fails a run)"
            )
        entry["gate"] = raw
    return entry, ""

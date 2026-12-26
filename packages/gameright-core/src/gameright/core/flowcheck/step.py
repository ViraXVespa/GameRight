from __future__ import annotations
from .doc_1 import IMPL_CONTRACTS, OWNERS, REGISTERED_IMPLS, SHIPPED_STEPS, STEP_KEYS, STEP_KINDS, _VARIANT_RE
from .duplicate_step_names import _artefact_list


def _step(name: str, spec: object, problems: list[str]) -> dict | None:
    """One step's entry, validated, or None (problems named)."""
    if not isinstance(spec, dict):
        problems.append(
            f"step {name!r} is {spec!r}, not a mapping of "
            "settings — write it as a mapping naming at least "
            "its kind (kind, and its kind's settings: impl / "
            "language / run, needs, produces)"
        )
        return None
    for key in spec:
        if key not in STEP_KEYS:
            problems.append(
                f"step {name!r} declares {key!r}, which is not "
                f"a flow setting (the settings are "
                f"{', '.join(STEP_KEYS)})"
            )
    kind = spec.get("kind")
    if kind is None:
        problems.append(
            f"step {name!r} names no kind — write kind: "
            f"{' | '.join(STEP_KINDS)} (harness runs a "
            "registered implementation, agent runs a session "
            "driven by its language, command runs a declared "
            "command line)"
        )
        return None
    if kind not in STEP_KINDS:
        problems.append(
            f"step {name!r} sets kind to {kind!r}, which is "
            f"not a step kind (the kinds are "
            f"{', '.join(STEP_KINDS)})"
        )
        return None
    step: dict = {
        "name": name, "kind": kind, "impl": None, "language": None,
        "variant": None, "owner": None, "run": None, "needs": (),
        "produces": (), "enabled": True, "why": None,
    }
    owner = spec.get("owner")
    if owner is not None and owner not in OWNERS:
        problems.append(
            f"step {name!r} sets owner to {owner!r}, which is "
            f"not an owner (the owners are {', '.join(OWNERS)}: "
            "harness for the harness's own steps, project for "
            "the project's steps routed into the pipeline)"
        )
    step["owner"] = (
        owner if owner in OWNERS
        else "harness" if name in SHIPPED_STEPS
        else "project"
    )
    impl = spec.get("impl")
    if kind == "harness":
        if impl is None:
            problems.append(
                f"step {name!r} is a harness step but names no "
                "impl — a harness step runs a registered "
                f"implementation (one of: "
                f"{', '.join(REGISTERED_IMPLS)})"
            )
        elif impl not in REGISTERED_IMPLS:
            problems.append(
                f"step {name!r} names impl {impl!r}, which is "
                f"not a registered implementation (the "
                f"registered implementations are "
                f"{', '.join(REGISTERED_IMPLS)}); a harness "
                "step is addable only once its implementation "
                "is registered"
            )
        step["impl"] = impl
    elif impl is not None:
        problems.append(
            f"step {name!r} is a {kind} step but declares "
            f"impl {impl!r} — impl names a harness "
            "implementation; a step of this kind carries no impl"
        )
    language = spec.get("language")
    if kind == "agent" and language is None:
        problems.append(
            f"step {name!r} is an agent step but names no "
            "language — an agent step is driven by its "
            "language: write language: flow/<step> (its file "
            "in the language store)"
        )
    if kind == "command" and language is not None:
        problems.append(
            f"step {name!r} is a command step but declares "
            f"language {language!r} — a command step's "
            "behaviour is its run: line; language belongs to "
            "agent and harness steps"
        )
    if language is not None:
        if not isinstance(language, str) or not language.strip():
            problems.append(
                f"step {name!r} sets language to {language!r} "
                "— write the reference as one name, e.g. "
                "language: flow/understand"
            )
            language = None
        step["language"] = (
            language.strip() if isinstance(language, str) else None
        )
    variant = spec.get("variant")
    if variant is not None:
        if language is None:
            problems.append(
                f"step {name!r} declares variant {variant!r} "
                "but no language — a variant selects among a "
                "language's files; name the language first"
            )
        elif not isinstance(variant, str) or not _VARIANT_RE.match(variant.strip()):
            problems.append(
                f"step {name!r} sets variant to {variant!r} — "
                "write a plain variant name (lowercase letters, "
                "digits, dashes), e.g. variant: terse; the "
                "shipped variant is named shipped"
            )
        step["variant"] = (
            variant.strip() if isinstance(variant, str) else None
        )
    run = spec.get("run")
    if kind == "command":
        if not isinstance(run, str) or not run.strip():
            problems.append(
                f"step {name!r} is a command step but names "
                "no run: line — write the command line it "
                "runs, e.g. run: gameright status landing-check"
            )
        step["run"] = run.strip() if isinstance(run, str) else None
    elif run is not None:
        problems.append(
            f"step {name!r} is a {kind} step but declares "
            f"run: {run!r} — run: belongs to command steps"
        )
    if "enabled" in spec:
        raw_enabled = str(spec["enabled"]).strip().lower()
        if raw_enabled not in ("true", "false"):
            problems.append(
                f"step {name!r} sets enabled to "
                f"{spec['enabled']!r} — write true or false"
            )
        step["enabled"] = raw_enabled == "true"
    if "why" in spec:
        if not isinstance(spec["why"], str):
            problems.append(
                f"step {name!r} sets why to {spec['why']!r} — "
                "write the reason as plain text"
            )
        step["why"] = spec["why"] if isinstance(spec["why"], str) else None
    needs = _artefact_list(name, "needs", spec, problems)
    produces = _artefact_list(name, "produces", spec, problems)
    defaults = IMPL_CONTRACTS.get(step["impl"] or "", {})
    step["needs"] = needs if "needs" in spec else tuple(defaults.get("needs", ()))
    step["produces"] = (
        produces if "produces" in spec else tuple(defaults.get("produces", ()))
    )
    return step

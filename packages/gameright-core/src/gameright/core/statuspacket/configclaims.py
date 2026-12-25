from __future__ import annotations
from .configkeys import CLAIMS_FORMS, CLAIMS_MODES, CONFIG_REL, Config, MODES, READ_SOURCES, REPO_RE


def _claims_mode_value(
    raw: object, where: str, problems: list[str]
) -> str:
    """One claims-mode value: ``read`` or ``off``, or a
    plain-words problem naming both."""
    if raw is None:
        return ""
    if not isinstance(raw, str) or raw.strip() not in CLAIMS_MODES:
        problems.append(
            f"{where} is {raw!r}; the claims modes are "
            f"{' and '.join(CLAIMS_MODES)} — read reads and "
            "gates the board, off skips it and names it off "
            "in the packet"
        )
        return ""
    return raw.strip()


def _claims_mode_setting(
    raw: object, config: Config, problems: list[str]
) -> None:
    """The top-level ``claims_mode:`` setting: a scalar naming
    the mode for every repo, or a map — ``default:`` plus one
    entry per repo it overrides — for a mixed pool (the
    per-repo shape the ``read:`` setting already establishes
    in this config)."""
    if raw is None:
        return
    if isinstance(raw, str):
        config.claims_mode = _claims_mode_value(
            raw, f"{CONFIG_REL} claims_mode", problems
        )
        return
    if not isinstance(raw, dict):
        problems.append(
            f"{CONFIG_REL} claims_mode must be a claims mode "
            f"({' or '.join(CLAIMS_MODES)}), or a mapping with "
            "a default: entry and one entry per repo it "
            f"overrides, not {raw!r}"
        )
        return
    for key, value in raw.items():
        mode = _claims_mode_value(
            value, f"{CONFIG_REL} claims_mode for {key!r}", problems
        )
        if not mode:
            continue
        if key == "default":
            config.claims_mode = mode
        elif REPO_RE.fullmatch(str(key)):
            config.claims_modes[str(key)] = mode
        else:
            problems.append(
                f"{CONFIG_REL} claims_mode names {key!r}; a "
                "claims_mode map's keys are `default` or a "
                "repo (owner/name)"
            )


def _claims_form_value(
    raw: object, where: str, problems: list[str]
) -> str:
    """One claims-form value: ``comment`` or ``assignment``,
    or a plain-words problem naming both."""
    if raw is None:
        return ""
    if not isinstance(raw, str) or raw.strip() not in CLAIMS_FORMS:
        problems.append(
            f"{where} is {raw!r}; the claims forms are "
            f"{' and '.join(CLAIMS_FORMS)} — comment carries "
            "claims in the §3 grammar in the issue's "
            "comments, assignment carries the holding state "
            "in the issue's assignment field with the holder "
            "named in the journal's claim derivation "
            "(issue #1460, GR #1729)"
        )
        return ""
    return raw.strip()


def _claims_form_setting(
    raw: object, config: Config, problems: list[str]
) -> None:
    """The top-level ``claims_form:`` setting, in the
    claims_mode setting's shape: a scalar naming the form
    for every repo, or a map — ``default:`` plus one entry
    per repo it overrides."""
    if raw is None:
        return
    if isinstance(raw, str):
        config.claims_form = _claims_form_value(
            raw, f"{CONFIG_REL} claims_form", problems
        )
        return
    if not isinstance(raw, dict):
        problems.append(
            f"{CONFIG_REL} claims_form must be a claims form "
            f"({' or '.join(CLAIMS_FORMS)}), or a mapping with "
            "a default: entry and one entry per repo it "
            f"overrides, not {raw!r}"
        )
        return
    for key, value in raw.items():
        form = _claims_form_value(
            value, f"{CONFIG_REL} claims_form for {key!r}", problems
        )
        if not form:
            continue
        if key == "default":
            config.claims_form = form
        elif REPO_RE.fullmatch(str(key)):
            config.claims_forms[str(key)] = form
        else:
            problems.append(
                f"{CONFIG_REL} claims_form names {key!r}; a "
                "claims_form map's keys are `default` or a "
                "repo (owner/name)"
            )


def _claims_journal_setting(
    raw: object, where: str, problems: list[str]
) -> dict:
    """The ``claims_journal:`` setting (issue #1460): the
    signal journal leg the assignment form's claim acts
    append their claim events through and the ledger reads
    them from — a mapping with ``url:`` (the deployment's
    publish door, its base URL) and ``actor:`` (the name
    the door's token authenticates). The token itself
    never stands in the config: it rides the run's
    environment (``GAMERIGHT_CLAIMS_JOURNAL_TOKEN``), as a
    credential belongs there and not in a file the tree
    carries. An empty mapping declares no journal."""
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        problems.append(
            f"{where} must be a mapping with url: and "
            f"actor: entries naming the journal's publish "
            f"door, not {raw!r}"
        )
        return {}
    journal: dict = {}
    for key in raw:
        if key not in ("url", "actor"):
            problems.append(
                f"{where} names unknown key {key!r} — a "
                "claims journal declares only url and actor"
            )
    url = raw.get("url")
    if not isinstance(url, str) or not url.strip().startswith(
        ("http://", "https://")
    ):
        problems.append(
            f"{where} url is {url!r}; the journal's publish "
            "door is named by its base URL (http:// or "
            "https://)"
        )
    else:
        journal["url"] = url.strip().rstrip("/")
    actor = raw.get("actor")
    if not isinstance(actor, str) or not actor.strip():
        problems.append(
            f"{where} actor is {actor!r}; the actor is the "
            "name the publish door's token authenticates"
        )
    else:
        journal["actor"] = actor.strip()
    return journal if len(journal) == 2 else {}

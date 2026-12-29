from __future__ import annotations
from pathlib import Path
from ..found import (
    Found,
    _content_line,
    _folded_block,
    _gh,
    _gh_json,
    _gh_on_path,
    _git,
    _root,
    _yaml_scalar,
    parse_routes,
)
from ..doclayout import tree_path
from .configkeys import CONFIG_REL, Config, Profile, REPO_RE, _CONFIG_KEYS, _PROFILE_KEYS
from .configparse import _db_setting, _mode, _read_setting, _read_source, _repo_list
from .configclaims import _claims_form_setting, _claims_form_value, _claims_domain_setting, _claims_mode_setting, _claims_mode_value
from .configreport import _report_settings


def load_config(root: Path) -> tuple[Config, list[str]]:
    """(config, problems) for the tree's design/status.yaml.

    An absent file is an empty config, not a problem — profiles are
    a layer over the simple case. A present file whose shape the
    subset cannot carry, or whose values are not what the keys
    mean, comes back as problems in plain words: the config is the
    one input the watch stands on, so a broken one is reported,
    never silently defaulted past."""
    config = Config()
    path = tree_path(root, CONFIG_REL)
    if not path.exists():
        return config, []
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return config, [f"{CONFIG_REL} cannot be read as UTF-8 text"]
    data = parse_routes(text)
    problems: list[str] = []
    if not isinstance(data, dict):
        return config, [f"{CONFIG_REL} must be a mapping of settings, not a list"]
    for key in data:
        if key not in _CONFIG_KEYS:
            problems.append(
                f"{CONFIG_REL} names unknown key {key!r} — a status "
                f"config declares only {', '.join(_CONFIG_KEYS)}"
            )
    config.mode = _mode(data.get("mode"), f"{CONFIG_REL} mode", problems)
    _read_setting(data.get("read"), config, problems)
    config.db_deployment = _db_setting(
        data.get("db"), f"{CONFIG_REL} db", problems
    )
    _claims_mode_setting(data.get("claims_mode"), config, problems)
    _claims_form_setting(data.get("claims_form"), config, problems)
    config.claims_domain = _claims_domain_setting(
        data.get("claims_domain"),
        f"{CONFIG_REL} claims_domain",
        problems,
    )
    config.repos = _repo_list(data.get("repos"), f"{CONFIG_REL} repos", problems)
    (
        config.deadlines,
        config.checkpoint,
        config.bullets,
        config.mechanisms,
        config.gates,
        config.dispatch,
        config.signal_mode,
        config.claims,
        config.decisions,
        config.landing,
        config.receipts,
        config.seat_spans,
        config.stand_downs,
    ) = _report_settings(data, CONFIG_REL, problems)
    raw_profiles = data.get("requesters")
    if raw_profiles is not None:
        if not isinstance(raw_profiles, dict):
            problems.append(
                f"{CONFIG_REL} requesters must be a mapping of "
                "requester name to its profile (mode, repos)"
            )
        else:
            for name, raw_profile in raw_profiles.items():
                profile = Profile()
                if not isinstance(raw_profile, dict):
                    problems.append(
                        f"{CONFIG_REL} requester {name!r} must be a "
                        "mapping with mode, repos and/or read"
                    )
                else:
                    for key in raw_profile:
                        if key not in _PROFILE_KEYS:
                            problems.append(
                                f"{CONFIG_REL} requester {name!r} names "
                                f"unknown key {key!r} — a profile declares "
                                f"only {', '.join(_PROFILE_KEYS)}"
                            )
                    profile.mode = _mode(
                        raw_profile.get("mode"),
                        f"{CONFIG_REL} requester {name!r} mode",
                        problems,
                    )
                    raw_read = raw_profile.get("read")
                    if isinstance(raw_read, dict):
                        problems.append(
                            f"{CONFIG_REL} requester {name!r} read is "
                            "a mapping; a profile names one read "
                            "source for its whole pool — per-repo "
                            "read sources live in the top-level "
                            "read: map"
                        )
                    else:
                        profile.read = _read_source(
                            raw_read,
                            f"{CONFIG_REL} requester {name!r} read",
                            problems,
                        )
                    profile.db_deployment = _db_setting(
                        raw_profile.get("db"),
                        f"{CONFIG_REL} requester {name!r} db",
                        problems,
                    )
                    raw_claims_mode = raw_profile.get("claims_mode")
                    if isinstance(raw_claims_mode, dict):
                        problems.append(
                            f"{CONFIG_REL} requester {name!r} "
                            "claims_mode is a mapping; a profile "
                            "names one claims mode for its whole "
                            "pool — per-repo claims modes live "
                            "in the top-level claims_mode: map"
                        )
                    else:
                        profile.claims_mode = _claims_mode_value(
                            raw_claims_mode,
                            f"{CONFIG_REL} requester {name!r} "
                            "claims_mode",
                            problems,
                        )
                    raw_claims_form = raw_profile.get("claims_form")
                    if isinstance(raw_claims_form, dict):
                        problems.append(
                            f"{CONFIG_REL} requester {name!r} "
                            "claims_form is a mapping; a profile "
                            "names one claims form for its whole "
                            "pool — per-repo claims forms live "
                            "in the top-level claims_form: map"
                        )
                    else:
                        profile.claims_form = _claims_form_value(
                            raw_claims_form,
                            f"{CONFIG_REL} requester {name!r} "
                            "claims_form",
                            problems,
                        )
                    profile.claims_domain = _claims_domain_setting(
                        raw_profile.get("claims_domain"),
                        f"{CONFIG_REL} requester {name!r} "
                        "claims_domain",
                        problems,
                    )
                    profile.repos = _repo_list(
                        raw_profile.get("repos"),
                        f"{CONFIG_REL} requester {name!r} repos",
                        problems,
                    )
                    (
                        profile.deadlines,
                        profile.checkpoint,
                        profile.bullets,
                        profile.mechanisms,
                        profile.gates,
                        profile.dispatch,
                        profile.signal_mode,
                        profile.claims,
                        profile.decisions,
                        profile.landing,
                        profile.receipts,
                        profile.seat_spans,
                        profile.stand_downs,
                    ) = _report_settings(
                        raw_profile,
                        f"{CONFIG_REL} requester {name!r}",
                        problems,
                    )
                config.requesters[str(name)] = profile
    raw_checkouts = data.get("checkouts")
    if raw_checkouts is not None:
        if not isinstance(raw_checkouts, dict):
            problems.append(
                f"{CONFIG_REL} checkouts must be a mapping of "
                "owner/name to the local checkout's path"
            )
        else:
            for repo, raw_path in raw_checkouts.items():
                if not REPO_RE.fullmatch(str(repo)):
                    problems.append(
                        f"{CONFIG_REL} checkouts names {repo!r}; "
                        "a repo is owner/name"
                    )
                    continue
                if not isinstance(raw_path, str) or not raw_path.strip():
                    problems.append(
                        f"{CONFIG_REL} checkouts for {repo} must be a "
                        f"path, not {raw_path!r}"
                    )
                    continue
                config.checkouts[str(repo)] = raw_path.strip()
    return config, problems

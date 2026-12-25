from __future__ import annotations
from .configkeys import CLAIMS_FORMS, CLAIMS_MODES, CONFIG_REL, Config, MODES, READ_SOURCES, REPO_RE


def is_path_entry(entry: str) -> bool:
    """A pool entry naming a local tree instead of a repo
    (issue #944): it opens with a path marker (``/``, ``~``,
    ``./``, ``../``) or carries more path segments than a
    slug's one slash. A path entry has no GitHub board
    behind it — its board-derived sections read
    unmeasured-by-posture, and its gauges read from the
    tree at the path."""
    return (
        entry.startswith(("/", "~", "./", "../"))
        or entry.count("/") != 1
    )


def _repo_list(raw: object, where: str, problems: list[str]) -> list[str]:
    """A pool of repos from the parsed config: a list of owner/name
    strings, or path entries naming local trees (issue #944).
    Any other shape is a problem in plain words."""
    if raw is None:
        return []
    if not isinstance(raw, list):
        problems.append(
            f"{where} must be a list of repos, one `- owner/name` line "
            f"each (or a flow list, [owner/name, ...]), not {raw!r}"
        )
        return []
    repos: list[str] = []
    for entry in raw:
        if not isinstance(entry, str) or not entry.strip() or any(
            ch.isspace() for ch in entry.strip()
        ) or (
            not REPO_RE.fullmatch(entry.strip())
            and not is_path_entry(entry.strip())
        ):
            problems.append(
                f"{where} names {entry!r}; a repo is owner/name "
                "(e.g. ViraXVespa/GameRight), or a path to a local "
                "tree (e.g. ../DepthDriver) for a tree with no "
                "GitHub home"
            )
            continue
        if entry.strip() not in repos:
            repos.append(entry.strip())
    return repos


def _mode(raw: object, where: str, problems: list[str]) -> str:
    if raw is None:
        return ""
    if not isinstance(raw, str) or raw.strip() not in MODES:
        problems.append(
            f"{where} is {raw!r}; the output modes are "
            f"{' and '.join(MODES)}"
        )
        return ""
    return raw.strip()


def _read_source(raw: object, where: str, problems: list[str]) -> str:
    """One read-source value: ``checkout``, ``github``, or
    ``db``, or a plain-words problem naming them."""
    if raw is None:
        return ""
    if not isinstance(raw, str) or raw.strip() not in READ_SOURCES:
        problems.append(
            f"{where} is {raw!r}; the roadmap read sources are "
            f"{', '.join(READ_SOURCES)} — checkout reads the "
            "local copy named in checkouts:, github reads the "
            "repo's default branch on GitHub, db reads the "
            "signal domain's prepared views on PostgreSQL"
        )
        return ""
    return raw.strip()


def _read_setting(
    raw: object, config: Config, problems: list[str]
) -> None:
    """The top-level ``read:`` setting: a scalar naming the source
    for every repo, or a map — ``default:`` plus one entry per
    repo it overrides — for a mixed pool (the per-repo shape
    ``checkouts:`` already establishes in this config)."""
    if raw is None:
        return
    if isinstance(raw, str):
        config.read = _read_source(raw, f"{CONFIG_REL} read", problems)
        return
    if not isinstance(raw, dict):
        problems.append(
            f"{CONFIG_REL} read must be a read source "
            f"({' or '.join(READ_SOURCES)}), or a mapping with a "
            "default: entry and one entry per repo it overrides, "
            f"not {raw!r}"
        )
        return
    for key, value in raw.items():
        source = _read_source(
            value, f"{CONFIG_REL} read for {key!r}", problems
        )
        if not source:
            continue
        if key == "default":
            config.read = source
        elif REPO_RE.fullmatch(str(key)):
            config.read_repos[str(key)] = source
        else:
            problems.append(
                f"{CONFIG_REL} read names {key!r}; a read map's "
                "keys are `default` or a repo (owner/name)"
            )


def _db_setting(raw: object, where: str, problems: list[str]) -> str:
    """The ``db:`` setting (issue #1845): a mapping whose
    one key, ``deployment``, names the signal deployment
    directory. The packet reads the domain database that
    deployment declares. The connection string never
    stands in the config."""
    if raw is None:
        return ""
    if not isinstance(raw, dict):
        problems.append(
            f"{where} must be a mapping carrying deployment: "
            f"(the signal deployment directory), not {raw!r}"
        )
        return ""
    for key in raw:
        if key != "deployment":
            problems.append(
                f"{where} names unknown key {key!r} — a db "
                "read declares only deployment. The database "
                "connection string does not stand in this file"
            )
    deployment = raw.get("deployment")
    if not isinstance(deployment, str) or not deployment.strip():
        problems.append(
            f"{where} deployment is {deployment!r}; it is the "
            "path of the signal deployment directory"
        )
        return ""
    return deployment.strip()











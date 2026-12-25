from __future__ import annotations
from pathlib import Path
from gameright.core.found import Found, _clip, _fail, _git, _missing_root, _pass
from .config import MESSAGE_SCAN_CONFIG, Refusal, _read_commits, default_classes, load_config_classes, redact, scan_message


def message_scan(root: Path, range_arg: str | None, config_arg: str | None) -> Found:
    """Judge the commit messages of a git range against the armed
    classes: the built-ins plus the tree's own, when it declares
    them. The verdict is named per commit; a hit names its class
    only, and a carrying subject is quoted redacted."""
    if not root.is_dir():
        return _missing_root(root, "commit messages")
    # The range is a git log revwalk spec, used verbatim when one
    # is named. With none named, the head commit alone is judged —
    # the pre-PR gate shape: the armed reader reads the head
    # commit's message, so the gate scans exactly that message.
    given = (range_arg or "").strip()
    rng = given or "HEAD"
    spec = [given] if given else ["-1", "HEAD"]

    config_path: Path | None = None
    if config_arg:
        config_path = Path(config_arg)
        if not config_path.is_absolute():
            config_path = root / config_path
        if not config_path.is_file():
            return _fail(
                [
                    f"Config not found: {config_path} is not a file. "
                    "Nothing was judged — an armed list that cannot be "
                    "read must not silently judge as the built-ins alone."
                ],
                error="config-missing",
                range=rng,
            )
    else:
        standing = root / MESSAGE_SCAN_CONFIG
        if standing.is_file():
            config_path = standing

    classes: list[Refusal] = []
    config_classes: tuple[Refusal, ...] = ()
    include_defaults = True
    if config_path is not None:
        config_classes, include_defaults, problems = load_config_classes(config_path)
        if problems:
            return _fail(
                [f"The armed-class config at {config_path} does not stand:"]
                + [f"  {problem}" for problem in problems]
                + ["Nothing was judged: a partial armed list silently at work is worse than no verdict."],
                error="config-invalid",
                range=rng,
            )
    if include_defaults:
        classes.extend(default_classes())
    classes.extend(config_classes)
    registry = tuple(classes)

    if config_path is not None:
        source = (
            f"{len(registry)} class(es): {len(registry) - len(config_classes)} built-in, "
            f"{len(config_classes)} from {_rel_config(root, config_path)}"
        )
    else:
        source = (
            f"{len(registry)} built-in class(es); no {MESSAGE_SCAN_CONFIG} stands, "
            "so no adopter classes judge"
        )

    commits, problem = _read_commits(root, spec, rng)
    if problem is not None:
        return _fail([problem], error="range-unreadable", range=rng)
    if not commits:
        return Found(
            lines=[
                f"message-scan: range {rng} named no commits in {root}; nothing was judged.",
                "An empty range is not a pass — name the range the change actually travels in.",
            ],
            status="INFO",
            fields={"checked": 0, "refused": 0, "hits": 0, "range": rng, "classes": len(registry)},
        )

    lines = [f"message-scan: {len(commits)} commit(s) in {rng} judged against {source}."]
    refused = 0
    hits = 0
    for sha, subject, message in commits:
        names = scan_message(message, registry)
        shown = _clip(redact(subject, registry)) if subject else "(no subject)"
        if names:
            refused += 1
            hits += len(names)
            lines.append(f"{sha[:12]} FAIL — {shown}")
            for name in names:
                lines.append(f"  refused: {name}")
        else:
            lines.append(f"{sha[:12]} PASS — {shown}")
    fields = {
        "checked": len(commits),
        "refused": refused,
        "hits": hits,
        "range": rng,
        "classes": len(registry),
    }
    if refused:
        lines.append(
            f"{refused} of {len(commits)} commit(s) carry refused classes; "
            "the messages must be rewritten before the history lands or publishes."
        )
        return _fail(lines, **fields)
    lines.append(f"All {len(commits)} commit(s) are clean of the {len(registry)} armed class(es).")
    return _pass(lines, **fields)


def _rel_config(root: Path, config_path: Path) -> str:
    try:
        return config_path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return str(config_path)

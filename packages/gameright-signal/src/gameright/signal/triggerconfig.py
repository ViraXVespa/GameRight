from __future__ import annotations

"""A wiring condition's config, judged in one place
(GR #2045).

The wiring consumer's act stands as data: a
``triggers`` row whose config names a ``watch`` and a
``deliver`` (the settled form stands in
``domainconsume/wiring.py`` and in GR #1768's design
piece). Until this build the config was judged
nowhere: the arming had no act that could refuse one,
and the consumer read one unjudged — a watch naming
no standing panel raised out of its pass and failed
the whole cycle, and a watch naming a field its view
does not carry stood silent forever, its condition
unarmed in fact and stated nowhere. This module is
the one judge both sides read: the write side's
arming act refuses a malformed config in plain words
and writes nothing, and the consumer refuses one
standing in the table the same way, per row, so a
malformed config is never a dead pass and never a
silent unarming.

The judge is pure: it reads the config and, where the
caller hands it, the watched panel's field set (the
standing view's own columns, read from the layer by
the caller — the layer is the ground for what its
views carry). It writes nothing and connects nowhere.
"""
import hashlib
import json


#: A watch's panel: the standing view it reads, and
#: the base table whose sys_period versions the
#: standing. The panels are the consumer's settled
#: three; a watch naming any other names no panel.
PANELS = {
    "issues": ("standing_issues", "issues"),
    "pull_requests": ("standing_pull_requests", "pull_requests"),
    "workers": ("standing_workers", "workers"),
}


def _key_defect(watch) -> str | None:
    """The watch's natural key, judged: a row stands
    named either by its ``name`` (the workers panel's
    form) or by ``repo`` and ``number`` (the board
    panels' form) — exactly one of the two, whole."""
    name = watch.get("name")
    repo = watch.get("repo")
    number = watch.get("number")
    if name is not None and (repo is not None or number is not None):
        return ("the watch names its row twice — by name and by "
                "repo/number; a watch names its row once, in one form")
    if name is not None:
        if not str(name).strip():
            return "the watch names an empty name for its row"
        return None
    if repo is None and number is None:
        return ("the watch names no row: it carries neither a name "
                "nor a repo and number")
    owner, _, repo_name = str(repo or "").partition("/")
    if not owner.strip() or not repo_name.strip():
        return (f"the watch's repo {repo!r} is not an owner/name "
                f"pair — the board panels key their rows by one")
    if isinstance(number, bool) or not isinstance(number, int) \
            or number <= 0:
        return (f"the watch's number {number!r} is not a standing "
                f"issue or pull request number — a positive whole "
                f"number is the form")
    return None


def judge_watch(watch, fields=None) -> str | None:
    """Judge one watch: the plain-words defect it
    carries, or None where it stands well-formed.
    ``fields``, where the caller hands it, is the
    watched view's column set, and the watch's field
    is judged against it; without it the field is
    judged for presence alone (the consumer judges
    against the standing row's own keys, the arming
    act against the view's definition)."""
    if not isinstance(watch, dict) or not watch:
        return "the watch is not a stated condition — a mapping naming a panel, a row, a field, and the standing it must hold is the form"
    panel = watch.get("panel")
    if panel not in PANELS:
        return (f"the watch names no standing panel: {panel!r} — "
                f"the panels are " + ", ".join(sorted(PANELS)))
    defect = _key_defect(watch)
    if defect is not None:
        return defect
    field = watch.get("field")
    if not str(field or "").strip():
        return "the watch names no field — the standing it reads stands unnamed"
    if fields is not None and str(field) not in fields:
        return (f"the watch names the field {field!r}, which the "
                f"{PANELS[str(panel)][0]} view does not carry — its "
                f"fields are " + ", ".join(sorted(fields)))
    if "equals" not in watch:
        return ("the watch names no expected standing — its "
                "`equals` stands absent, so no standing could "
                "ever stand met")
    return None


def judge_config(config, fields=None) -> str | None:
    """Judge one trigger row's whole config as a
    wiring condition: a ``watch`` judged by
    :func:`judge_watch`, and a ``deliver`` naming the
    desk the firing announces to. A config carrying no
    watch is not this judge's to refuse — the triggers
    table serves other machinery too, and its rows
    stand skipped, never an error; the arming act,
    whose whole act is stating a condition, requires
    the watch by its own form before it calls here."""
    if not isinstance(config, dict):
        return "the config is not a mapping — a wiring condition's config is one"
    watch = config.get("watch")
    if watch is None:
        return ("the config names no watch — a wiring condition "
                "stands as a watch and a delivery, and this one "
                "carries no watch to arm")
    defect = judge_watch(watch, fields)
    if defect is not None:
        return defect
    deliver = config.get("deliver")
    if not isinstance(deliver, dict) or not deliver:
        return ("the config names no delivery — a firing announces "
                "itself in the outbox, and this condition carries "
                "no deliver to announce with")
    if not str(deliver.get("desk") or "").strip():
        return ("the condition names an empty desk — an empty "
                "recipient is a defect in the condition, not a "
                "delivery; no row is written")
    return None


def standing_fingerprint(config) -> str:
    """One config standing's fingerprint: the digest
    of its watch and deliver, the consumer's own
    stamps (``fired``, ``refused``) left out — the
    key a refusal stands under, so a refusal stands
    once per config standing and a changed config is
    judged afresh."""
    if not isinstance(config, dict):
        config = {}
    core = {"watch": config.get("watch"),
            "deliver": config.get("deliver")}
    return hashlib.sha256(
        json.dumps(core, sort_keys=True, default=str).encode()
    ).hexdigest()

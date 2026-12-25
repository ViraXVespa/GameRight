from __future__ import annotations
import re


_DESK_TABLE = (
    (re.compile(r"orchestrator|main", re.IGNORECASE),
     "Orchestrator", 45, 72, 46, "circle"),
    (re.compile(r"depthdriver|\bhq\b", re.IGNORECASE),
     "DepthDriver", 18, 82, 46, "square"),
    (re.compile(r"gameright", re.IGNORECASE),
     "GameRight", 152, 52, 40, "square"),
    (re.compile(r"whatdwellsbelow|wdb", re.IGNORECASE),
     "WhatDwellsBelow", 252, 45, 62, "square"),
    (re.compile(r"market", re.IGNORECASE),
     "Marketing", 332, 52, 52, "square"),
    (re.compile(r"critic", re.IGNORECASE),
     "The Critic", 210, 62, 48, "square"),
    (re.compile(r"street", re.IGNORECASE),
     "Man on the Street", 220, 10, 62, "square"),
    (re.compile(r"grok", re.IGNORECASE),
     "Grok", 184, 72, 36, "square"),
)


_SPARE_HUES = (96, 282, 24, 198, 348, 130)


_SHADE_STEPS = (58, 42, 68, 32, 50, 74)


_PHASES = ("gather", "understand", "implement", "prove")


_REPO_DESKS = {
    "DepthDriver": "DepthDriver",
    "GameRight": "GameRight",
    "WhatDwellsBelow": "WhatDwellsBelow",
}


#: The desk names the record carried before the naming rule
#: (GR #1367): the desks' names are their repos' names, and
#: "HQ"/"hub" retire. The journal is append-only — historical
#: events keep the stamps their sources wrote — so the fold
#: reads a retired stamp as the standing name, and one desk
#: never stands as two. "Orchestrator" is the same seam from
#: the other side: the root's desk is Main Chat, and an
#: emission keyed by the root's role name folds to it.
_DESK_ALIASES = {
    "DepthDriver HQ": "DepthDriver",
    "WDB hub": "WhatDwellsBelow",
    "WhatDwellsBelow hub": "WhatDwellsBelow",
    "Orchestrator": "Main Chat",
}


#: The house's desks (GR #1436): the desks with chats in
#: the house, as the reader's census stands them. The
#: population is declared, never derived — a desk stands
#: in the record because it exists, not because the
#: window's activity happened to name it. A name the
#: population does not carry stands as a desk only on a
#: desk worker's standing (GR #1323's automatic presence,
#: applied in the fold's finish): machinery and specimen
#: names, carried by no lifecycle, key no desk at all —
#: their workers fold under their own name and stand in
#: no desk's list. A new desk joins the house by joining
#: this declaration.
HOUSE_DESKS = (
    "Main Chat", "DepthDriver", "GameRight", "WhatDwellsBelow",
    "Marketing", "Cutter", "The Critic", "Man on the Street",
    "Isekai",
)


def desk_name(name):
    """A desk name as the fold keeps it: a retired stamp
    read as its standing name, any other name as written."""
    if not name:
        return name
    return _DESK_ALIASES.get(name, name)


def desk_style(name: str) -> dict:
    """The page's deskStyle: the naming table's colour and
    shape for a desk, or a spare hue by the name's hash for a
    desk the table does not know."""
    for i, (pattern, label, h, s, l, shape) in enumerate(_DESK_TABLE):
        if pattern.search(name):
            return {"label": label, "h": h, "s": s, "l": l,
                    "shape": shape, "ord": i}
    hashed = 0
    for ch in name:
        hashed = (hashed * 31 + ord(ch)) & 0xFFFFFFFF
    return {"label": name, "h": _SPARE_HUES[hashed % len(_SPARE_HUES)],
            "s": 45, "l": 48, "shape": "square", "ord": len(_DESK_TABLE)}


def _short_repo(repo) -> str:
    s = str(repo or "")
    return s.rsplit("/", 1)[-1] if "/" in s else s


def _repo_desk(repo):
    return _REPO_DESKS.get(_short_repo(repo))


def _js_parse_int(text) -> int | None:
    """JS parseInt over a string: the leading integer, or
    None where no digits lead (NaN)."""
    match = re.match(r"\s*[+-]?\d+", str(text))
    if not match:
        return None
    try:
        return int(match.group(0))
    except ValueError:
        return None


def item_ref(e: dict) -> dict | None:
    """The page's itemRef: an event's item, read from the
    envelope's refs in the shapes the journal's adapters
    serve — a queue job by its job_id (keyed by its feeder
    entry where a movement carries one, #1179), a worker
    emission's issue_ref, a GitHub PR or issue by number."""
    r = e.get("refs") or {}
    if r.get("job_id"):
        issue = r.get("issue")
        has_ref = isinstance(issue, str) and issue.find("#") > 0
        iss = issue.split("#")[0] if has_ref else ""
        inum = _js_parse_int(issue.split("#")[1]) if has_ref else None
        return {"kind": "job",
                "key": "job:" + str(r.get("feeder_entry") or r["job_id"]),
                "repo": iss, "number": inum if inum else None,
                "url": "", "title": r.get("job_title") or ""}
    issue_ref = r.get("issue_ref")
    if isinstance(issue_ref, str) and issue_ref.find("#") > 0:
        repo = issue_ref.split("#")[0]
        number = _js_parse_int(issue_ref.split("#")[1])
        if repo and number:
            return {"kind": "issue", "key": f"{repo}#{number}",
                    "repo": repo, "number": number,
                    "url": ("https://github.com/ViraXVespa/" + repo +
                            "/issues/" + str(number)), "title": ""}
    pr = r.get("pr")
    if isinstance(pr, (int, float)) and not isinstance(pr, bool):
        repo = _short_repo(e.get("repo"))
        return {"kind": "pr", "key": f"{repo}#{pr}", "repo": repo,
                "number": pr, "url": r.get("url") or "", "title": ""}
    issue_num = r.get("issue")
    if isinstance(issue_num, (int, float)) and not isinstance(issue_num, bool):
        repo = _short_repo(e.get("repo"))
        return {"kind": "issue", "key": f"{repo}#{issue_num}",
                "repo": repo, "number": issue_num,
                "url": r.get("url") or "", "title": ""}
    return None


_TITLE_HEAD = re.compile(r"^(Issue|PR) #\d+ ")


_TITLE_OPENED = re.compile(r"^[^ ]+#\d+ (PR |Issue )?opened: (.+)$")


def item_title(e: dict) -> str:
    """The page's itemTitle: the item's name from the movement
    that opened it — a headed summary's tail, or the webhook
    adapter's opening form's tail."""
    s = str(e.get("summary") or "")
    if _TITLE_HEAD.match(s) and " — " in s:
        return s[s.index(" — ") + 3:]
    opened = _TITLE_OPENED.match(s)
    if opened:
        return opened.group(2)
    return ""


def desk_for(e: dict, ref: dict | None):
    """The page's deskFor: the event's own sub_contact first,
    then the repo its refs or its repo field names. A stamp
    in a retired name reads as the standing name (GR #1367),
    so history and fresh emissions keep one desk."""
    if e.get("sub_contact"):
        return desk_name(e["sub_contact"])
    if ref and ref.get("repo"):
        return _repo_desk(ref["repo"])
    if e.get("repo"):
        return _repo_desk(e["repo"])
    iss = (e.get("refs") or {}).get("issue")
    if isinstance(iss, str) and iss.find("#") > 0:
        return _repo_desk(iss.split("#")[0])
    return None

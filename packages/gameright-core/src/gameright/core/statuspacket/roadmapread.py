from __future__ import annotations

from . import ghseam
from datetime import date, datetime, timezone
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
from .configkeys import _parse_ts


# ---------------------------------------------------------------------------
# one repo's GitHub read — issues and PRs through gh.
# ---------------------------------------------------------------------------


def _entries(records: object) -> list[dict]:
    """gh's JSON list → the dict records with an integer number."""
    if not isinstance(records, list):
        return []
    return [
        rec for rec in records
        if isinstance(rec, dict) and isinstance(rec.get("number"), int)
    ]


def _brief(rec: dict) -> dict:
    return {"number": rec["number"], "title": str(rec.get("title") or "")}


# The list read's opening window and its growth ceiling
# (issue #876): a `gh` list call answers the NEWEST `--limit`
# records, so a read that comes back exactly full may be a
# truncation rather than the whole set. The read quadruples
# its window while reads come back full; a short read is the
# proof the set is whole. A window still full at the ceiling
# is a problem, never a partial board.
_LIST_WINDOW = 1000


_LIST_WINDOW_CEILING = 1_000_000


def _gh_list(
    repo: str, verb: str, noun: str, fields: str
) -> tuple[list | None, str]:
    """(records, problem): one repo's whole `gh <verb> list`
    read, its window grown until the read proves itself
    complete (issue #876).

    The packet's issue read once stood on a single 1000-record
    window: on any repo past 1000 issues the older tail was
    silently absent, and every roadmap citation into the tail
    degraded as though the issue did not exist. This read
    starts at the standing window and quadruples it while a
    read comes back exactly full, so the records it returns
    are the repo's whole set — or the read is a problem: a
    failed call in the caller's plain failure words, and a
    window still full at the growth ceiling in words naming
    the window as the reason."""
    limit = _LIST_WINDOW
    while True:
        records = _gh_json(
            verb, "list", "--repo", repo, "--state", "all",
            "--limit", str(limit), "--json", fields,
        )
        if not isinstance(records, list):
            return None, (
                f"could not read {noun} from {repo} through `gh` "
                "(no network, or `gh` is not signed in)"
            )
        if len(records) < limit:
            return records, ""
        if limit >= _LIST_WINDOW_CEILING:
            return None, (
                f"could not read {noun} from {repo} through "
                f"`gh`: the list read still fills a {limit}-record "
                "window at the growth ceiling, so the read cannot "
                "prove it covers the repo whole"
            )
        limit *= 4


def _read_repo(
    repo: str, since: datetime | None, records_out: dict | None = None
) -> tuple[dict, str, dict[int, str]]:
    """(section, problem, issue_states) for one repo's issues
    and PRs.

    The window is (since, now]: created/closed/merged strictly
    after the watermark. A baseline read (since is None) reports
    the snapshot with empty delta lists — deltas count from the
    baseline run on. Any failed read is a problem and no section:
    never a fabricated zero. ``issue_states`` is the read's
    {number: state} map over every issue it returned — the board
    the roadmap derivation stands on; the list reads grow their
    windows until a short read proves the set whole (see
    :func:`_gh_list`), so the board is the repo's full issue
    set, and a cited issue absent from it is a partial read,
    and the summary degrades accordingly.

    The issue read also carries each issue's ``body`` and the
    PR read each PR's ``files`` — the door axis's witnesses
    (issue #1228): a caller that passes ``records_out`` gets
    the read's full records in it (``issues`` / ``prs``), so
    the axis derives from this same read, never a second one
    that could disagree with it."""
    if not ghseam._gh_on_path():
        return {}, (
            "the GitHub CLI (`gh`) is not on PATH; the packet reads "
            "issues and PRs through it. Install gh from "
            "https://cli.github.com and run `gh auth login` once"
        ), {}
    issues, problem = _gh_list(
        repo, "issue", "issues",
        "number,title,state,createdAt,closedAt,body",
    )
    if issues is None:
        return {}, problem, {}
    prs, problem = _gh_list(
        repo, "pr", "PRs",
        "number,title,state,createdAt,mergedAt,files",
    )
    if prs is None:
        return {}, problem, {}
    if records_out is not None:
        records_out["issues"] = issues
        records_out["prs"] = prs
    issue_records = _entries(issues)
    pr_records = _entries(prs)
    section, issue_states = _section_from_records(
        repo, issue_records, pr_records, since
    )
    return section, "", issue_states


def _section_from_records(
    repo: str,
    issue_records: list[dict],
    pr_records: list[dict],
    since: datetime | None,
) -> tuple[dict, dict[int, str]]:
    """The window section both transports share.

    The window is (since, now]: created, closed, and merged
    strictly after the watermark. A baseline (since is None)
    reports the snapshot with empty delta lists."""

    def after(rec: dict, key: str) -> bool:
        if since is None:
            return False
        moment = _parse_ts(rec.get(key))
        return moment is not None and moment > since

    new_issues = sorted(
        (_brief(r) for r in issue_records if after(r, "createdAt")),
        key=lambda e: e["number"],
    )
    closed_issues = sorted(
        (
            _brief(r) for r in issue_records
            if str(r.get("state")) == "CLOSED" and after(r, "closedAt")
        ),
        key=lambda e: e["number"],
    )
    open_issues = sum(
        1 for r in issue_records if str(r.get("state")) == "OPEN"
    )
    merged_prs = sorted(
        (_brief(r) for r in pr_records if after(r, "mergedAt")),
        key=lambda e: e["number"],
    )
    open_prs = sorted(
        (_brief(r) for r in pr_records if str(r.get("state")) == "OPEN"),
        key=lambda e: e["number"],
    )
    section = {
        "repo": repo,
        "issues": {
            "new": new_issues,
            "closed": closed_issues,
            "new_count": len(new_issues),
            "closed_count": len(closed_issues),
            "remaining_open": open_issues,
        },
        "prs": {
            "merged": merged_prs,
            "open": open_prs,
            "merged_count": len(merged_prs),
            "open_count": len(open_prs),
        },
    }
    issue_states = {
        rec["number"]: str(rec.get("state")) for rec in issue_records
    }
    return section, issue_states


# ---------------------------------------------------------------------------
# the run stamp (issue #875): the probes that stand behind a
# whole-repo reuse, and the stored stamp a fresh read leaves.
# ---------------------------------------------------------------------------


def _citation_states_now(
    repo: str, numbers: list[int]
) -> dict[str, str | None] | None:
    """The cited issues' current states, re-read in one GraphQL
    call: {number-as-string: state, or None for an issue GitHub
    no longer has}. None — the whole answer — when the call
    fails or its shape is not the one the query names: a probe
    that cannot answer is *changed*, never *unchanged*. A cited
    issue that answers null reads as uncovered, exactly as the
    citation fingerprint records it."""
    owner, _, name = repo.partition("/")

    def esc(text: str) -> str:
        return text.replace("\\", "\\\\").replace('"', '\\"')

    fields = " ".join(
        f"c{k}: issue(number: {number}) {{ state }}"
        for k, number in enumerate(numbers)
    )
    query = (
        f'query {{ repository(owner: "{esc(owner)}", '
        f'name: "{esc(name)}") {{ {fields} }} }}'
    )
    resp = _gh_json("api", "graphql", "-f", f"query={query}")
    if not isinstance(resp, dict):
        return None
    data = resp.get("data")
    repository = data.get("repository") if isinstance(data, dict) else None
    if not isinstance(repository, dict):
        return None
    states: dict[str, str | None] = {}
    for k, number in enumerate(numbers):
        entry = repository.get(f"c{k}")
        if entry is None:
            states[str(number)] = None
        elif isinstance(entry, dict) and isinstance(
            entry.get("state"), str
        ):
            states[str(number)] = entry["state"]
        else:
            return None
    return states

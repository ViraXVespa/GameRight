"""The live sources (plan §3.1, §3.2): the real reads behind the
source interfaces in ``sources.py`` — GitHub through the ``gh``
CLI, the GPU queue through a deployment-configured command.

Split from sources.py at the file cap: the record shapes and the
fixtures are one joint (the scripted world's vocabulary), the
live reads another (every call reads the system of record as it
stands; nothing here caches a copy of the world).
"""

from __future__ import annotations

import json
import subprocess

from .ghaccess import run_gh
from .sources import (
    CommentRecord,
    IssueRecord,
    JobRecord,
    PRRecord,
)

# ----------------------------------------------------------------
# Live GitHub source: reads through the gh CLI (§3.1).
# ----------------------------------------------------------------


def _gh_json(args: list[str]) -> list | dict:
    # Through the one access boundary (ghaccess.run_gh,
    # GR #1586): a failure on the token itself raises
    # GitHubAccessRefused naming the component; any other
    # failure raises the CalledProcessError it always did.
    text = run_gh(["gh", "api", "--paginate", *args]).strip()
    if not text:
        return []
    # --paginate concatenates page bodies; each page is one JSON value.
    decoder = json.JSONDecoder()
    values: list = []
    idx = 0
    while idx < len(text):
        while idx < len(text) and text[idx] not in "[{":
            idx += 1
        if idx >= len(text):
            break
        value, end = decoder.raw_decode(text, idx)
        values.append(value)
        idx = end
    if len(values) == 1:
        return values[0]
    merged: list = []
    for value in values:
        merged.extend(value if isinstance(value, list) else [value])
    return merged


def _ts(value: str | None) -> float:
    if not value:
        return 0.0
    from datetime import datetime

    return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()


class GhGitHubSource:
    """Board reads through ``gh api``: issues, PRs, and their
    comments, for the repos the deployment declares. Used by the
    reconciler, the census, and live resolution — never as a
    maintained copy; every call reads the board as it stands."""

    def __init__(self, repos: list[str]):
        self.repos = repos
        self._cache: dict[str, tuple[list[IssueRecord], list[PRRecord]]] = {}

    def _load(self, repo: str) -> tuple[list[IssueRecord], list[PRRecord]]:
        if repo in self._cache:
            return self._cache[repo]
        raw_issues = _gh_json([f"repos/{repo}/issues?state=all&per_page=100"])
        comments_by_issue: dict[int, list[CommentRecord]] = {}
        for raw in _gh_json([f"repos/{repo}/issues/comments?per_page=100&sort=created&direction=asc"]):
            number = int(str(raw.get("issue_url", "")).rstrip("/").split("/")[-1] or 0)
            comments_by_issue.setdefault(number, []).append(
                CommentRecord(
                    id=str(raw["id"]), author=(raw.get("user") or {}).get("login", ""),
                    body=raw.get("body") or "",
                    created_at=_ts(raw.get("created_at")), updated_at=_ts(raw.get("updated_at")),
                )
            )
        issues: list[IssueRecord] = []
        pr_numbers: set[int] = set()
        for raw in raw_issues:
            if "pull_request" in raw:
                pr_numbers.add(int(raw["number"]))
                continue
            issues.append(
                IssueRecord(
                    repo=repo, number=int(raw["number"]), title=raw.get("title", ""),
                    state=raw.get("state", "open"), author=(raw.get("user") or {}).get("login", ""),
                    labels=tuple(lbl["name"] for lbl in raw.get("labels", [])),
                    body=raw.get("body") or "",
                    comments=tuple(comments_by_issue.get(int(raw["number"]), [])),
                    created_at=_ts(raw.get("created_at")), updated_at=_ts(raw.get("updated_at")),
                    closed_at=_ts(raw.get("closed_at")) if raw.get("closed_at") else None,
                    milestone=(raw.get("milestone") or {}).get("title", "") or "",
                    assignees=tuple(
                        (u or {}).get("login", "")
                        for u in raw.get("assignees", [])
                        if (u or {}).get("login")
                    ),
                )
            )
        prs: list[PRRecord] = []
        for raw in _gh_json([f"repos/{repo}/pulls?state=all&per_page=100"]):
            prs.append(
                PRRecord(
                    repo=repo, number=int(raw["number"]), title=raw.get("title", ""),
                    state=raw.get("state", "open"), merged=bool(raw.get("merged_at")),
                    merged_at=_ts(raw.get("merged_at")) if raw.get("merged_at") else None,
                    author=(raw.get("user") or {}).get("login", ""),
                    labels=tuple(lbl["name"] for lbl in raw.get("labels", [])),
                    body=raw.get("body") or "",
                    comments=tuple(comments_by_issue.get(int(raw["number"]), [])),
                    created_at=_ts(raw.get("created_at")), updated_at=_ts(raw.get("updated_at")),
                    head_sha=(raw.get("head") or {}).get("sha", ""),
                )
            )
        self._cache[repo] = (issues, prs)
        return self._cache[repo]

    def issues(self, repo: str) -> list[IssueRecord]:
        return list(self._load(repo)[0])

    def prs(self, repo: str) -> list[PRRecord]:
        return list(self._load(repo)[1])

    def issue(self, repo: str, number: int) -> IssueRecord | None:
        return next((i for i in self._load(repo)[0] if i.number == number), None)

    def pr(self, repo: str, number: int) -> PRRecord | None:
        return next((p for p in self._load(repo)[1] if p.number == number), None)


class GhBoardActs:
    """The board-state reconciler's live hand (boardstate.py):
    the native blocked-by read and the two board acts its apply
    form performs, all through the gh CLI. A failed blocked-by
    read raises; the reconciler's reader turns that into an
    unread reading for that one issue, never a guessed empty.

    The hand also carries the grouping axis's door read
    (issue #1230): each board's carried map, read once per
    board through the status packet's GitHub transport
    (``gameright.core.statusdoors.read_map_github`` — the
    packet mirror's own read, so the reconciler judges
    against the same map copy the packet derives from), and
    each issue's derivation judged by that module's
    ``issue_bucket`` over the issue's face — body and
    comments, the reconciler's standing read form, where
    the claims system's records stand. A board carrying no
    map, or whose map read failed, yields no door reading
    for any of its issues: the axis judges no door fact on
    an unread map. A failed map read's note stands on
    ``map_notes`` for the caller to surface."""

    def __init__(self) -> None:
        self._door_maps: dict[str, object | None] = {}
        self.map_notes: dict[str, str] = {}

    def door_map(self, repo: str):
        """The board's carried map, read once and cached:
        a statusdoors.DoorMap, or None when the board
        carries no map or its map could not be read (the
        note standing on ``map_notes`` in the failure
        case)."""
        if repo not in self._door_maps:
            from gameright.core import statusdoors

            door_map, _provenance, note = statusdoors.read_map_github(repo)
            self._door_maps[repo] = door_map
            if note:
                self.map_notes[repo] = note
        return self._door_maps[repo]

    def door_reading(self, repo: str, record) -> "DoorReading | None":
        """One issue's door read against its board's map
        (boardstate.DoorReading), or None when the board's
        map did not stand. The undecided mark is computed
        from the same derivation: a record naming a declared
        row that joins to no door and stands in no doorless
        declaration."""
        from .boardstate import DoorReading

        door_map = self.door_map(repo)
        if door_map is None:
            return None
        from gameright.core import statusdoors

        face = "\n".join(
            [record.body or "", *(c.body for c in record.comments)])
        parsed = statusdoors.parse_record(face)
        bucket, key, miss = statusdoors.issue_bucket(face, door_map)
        undecided = (
            parsed is not None and parsed[0] == "row"
            and bucket == "unaddressed" and miss is None
            and door_map.rows is not None
            and parsed[1] in door_map.row_slugs
        )
        return DoorReading(
            record=parsed,
            door=key if bucket == "door" else "",
            exception=key if bucket == "exception" else "",
            miss=miss,
            undecided=undecided,
        )

    def blocked_by(self, repo: str, number: int) -> tuple[tuple[int, str], ...]:
        rows = _gh_json([f"repos/{repo}/issues/{number}/dependencies/blocked_by?per_page=100"])
        return tuple(
            (int(row["number"]), str(row.get("state", "open")).lower())
            for row in rows if isinstance(row, dict)
        )

    def parent(self, repo: str, number: int) -> tuple[int, ...]:
        """The sub-issues parent read (the reconciler's
        grouping axis, #1181): a one-tuple carrying the
        parent's number, or an empty tuple when the read
        stands and no parent stands — the endpoint's 404 is
        that read's own form for a parentless issue. Any
        other failure raises; the reconciler's reader turns
        it into an unread reading for that one issue."""
        proc = subprocess.run(
            ["gh", "api", f"repos/{repo}/issues/{number}/parent"],
            capture_output=True, text=True,
        )
        if proc.returncode != 0:
            if "404" in proc.stderr or "No parent issue found" in proc.stderr:
                return ()
            raise RuntimeError(
                f"the parent read for {repo}#{number} failed: {proc.stderr.strip()}")
        row = json.loads(proc.stdout)
        return (int(row["number"]),)

    def remove_label(self, repo: str, number: int, label: str) -> None:
        subprocess.run(
            ["gh", "api", "-X", "DELETE", f"repos/{repo}/issues/{number}/labels/{label}"],
            capture_output=True, text=True, check=True,
        )

    def comment(self, repo: str, number: int, body: str) -> None:
        subprocess.run(
            ["gh", "api", "-X", "POST", f"repos/{repo}/issues/{number}/comments", "--input", "-"],
            input=json.dumps({"body": body}), capture_output=True, text=True, check=True,
        )


class CommandQueueSource:
    """The live queue source: runs the deployment's configured queue
    command and reads its JSON status. The argv is configuration —
    this module hard-codes no host, no path, no checkout (§3.2
    leaves the queue itself alone)."""

    def __init__(self, argv: list[str]):
        self.argv = argv

    def jobs(self) -> list[JobRecord]:
        proc = subprocess.run(self.argv, capture_output=True, text=True, check=True)
        payload = json.loads(proc.stdout)
        jobs = []
        for raw in payload.get("jobs", []):
            jobs.append(
                JobRecord(
                    id=str(raw["id"]), state=raw.get("state", ""),
                    kind=raw.get("kind", ""), issue_ref=raw.get("issue_ref", ""),
                    submitted_at=float(raw.get("submitted_at", 0.0)),
                    started_at=raw.get("started_at"), finished_at=raw.get("finished_at"),
                    restarts=int(raw.get("restarts", 0)),
                )
            )
        return jobs


_GATE_STATE_WORDS = {
    "WAITING": "held",
    "PARKED": "parked",
    "RELEASED": "released",
    "CLOSED": "closed",
    "REMOVED": "closed",
}


def parse_gates_registry(text: str) -> list[GateRecord]:
    """The house gates registry's form: ``## G-N · title`` sections
    whose ``State:`` line opens with the vocabulary word."""
    gates: list[GateRecord] = []
    current: GateRecord | None = None
    for line in text.splitlines():
        if line.startswith("## "):
            head = line[3:].strip()
            gate_id = head.split("·")[0].strip().split()[0] if head else ""
            if gate_id.startswith("G-"):
                current = GateRecord(gate_id=gate_id, title=head, state="held")
                gates.append(current)
            else:
                current = None
            continue
        if current is not None and "**State:**" in line:
            tail = line.split("**State:**", 1)[1].strip()
            word = tail.split()[0].strip("—- ").upper() if tail else ""
            current.state = _GATE_STATE_WORDS.get(word, current.state)
        if current is not None and "**Held work:**" in line:
            current.held_work = line.split("**Held work:**", 1)[1].strip()
    return gates



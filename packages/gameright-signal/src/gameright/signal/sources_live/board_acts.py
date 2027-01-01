from __future__ import annotations
import json
import subprocess

from ..ghaccess import run_gh
from .github import _gh_json

class GhBoardActs:
    """The board-state reconciler's live hand (boardstate/):
    the native blocked-by read and the two board acts its apply
    form performs, all through the gh CLI. A failed blocked-by
    read raises; the reconciler's reader turns that into an
    unread reading for that one issue, never a guessed empty.

    The hand also carries the grouping axis's door read
    (issue #1230): each board's carried map, read once per
    board through the status packet's own door read — the
    database form where a design database stands for the
    repo (``gameright.core.statusdoors.read_map_database``,
    GR #3064), the GitHub transport where none stands
    (``read_map_github``) — so the reconciler judges
    against the same map copy the packet derives from, and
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

            # The database form first (GR #3064): where a
            # design database stands for the repo, the map
            # composes from it; where none stands, the
            # packet's GitHub transport answers as before.
            door_map, _provenance, note = statusdoors.read_map_database(repo)
            if door_map is None:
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
        from ..boardstate import DoorReading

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
        try:
            stdout = run_gh(
                ["gh", "api", f"repos/{repo}/issues/{number}/parent"])
        except subprocess.CalledProcessError as exc:
            stderr = exc.stderr or ""
            if "404" in stderr or "No parent issue found" in stderr:
                return ()
            raise RuntimeError(
                f"the parent read for {repo}#{number} failed: "
                f"{stderr.strip()}") from exc
        row = json.loads(stdout)
        return (int(row["number"]),)

    # The two writes below stand as board acts, named
    # (rebuild Step 6c, GR #2989): ghaccess's record
    # scopes the access component to the deployment's
    # read access, and a component's scope widens by a
    # design act or not at all — if a future design act
    # widens it to writes, these close through it then.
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

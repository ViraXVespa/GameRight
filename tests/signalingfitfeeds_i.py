from signalingfitfeeds_a import *  # noqa: F401,F403


# The prepared document (GR #1732): a genuine read_state
# document, produced by the read layer itself
# (gameright.signal.domainread.read_state) over a scratch
# PostgreSQL house built for this suite — desks GameRight
# and DepthDriver, three workers standing (gr-alpha-seat
# holding GameRight#9001, gr-beta-seat holding
# GameRight#9002 and stopped on an approval flag,
# dd-alpha-seat holding DepthDriver#9001), one worker
# finished (gr-done-seat, standing nowhere — its
# finished Job on GameRight#9003 standing in the
# work_records member, GR #1786), six open
# issues, one open pull request. Frozen here as the
# layer's output stood; the layer's own suite proves the
# document's production, this suite proves the page binds
# it.
PREPARED_DOCUMENT = json.loads(r'''{
 "presentation": {
  "form": "build",
  "generation": 1,
  "keys": [
   "apply"
  ],
  "refreshed_at": "2026-12-22 12:17:28.000425+00:00"
 },
 "state": {
  "figures": {
   "facepalm": 1
  },
  "flag_stops": [
   {
    "act": "the push",
    "cleared_at": null,
    "id": 1,
    "open": true,
    "species": "approval",
    "stopped_at": "2026-12-22T12:17:27.778283+00:00",
    "tree": "seat/beta",
    "worker_id": 4,
    "worker_name": "gr-beta-seat"
   }
  ],
  "issues": [
   {
    "blocked_by": null,
    "can_claim": false,
    "claimed_at": "2026-12-22T12:17:27.717431+00:00",
    "claimed_by": 3,
    "claimed_by_name": "gr-alpha-seat",
    "id": 1,
    "is_claimed": true,
    "labels": [
     "task:signal"
    ],
    "milestone": "Signaling",
    "number": 9001,
    "repo_name": "GameRight",
    "repo_owner": "ViraXVespa",
    "repository_id": 1,
    "state": "open",
    "title": "The prepared page binds the state"
   },
   {
    "blocked_by": null,
    "can_claim": false,
    "claimed_at": "2026-12-22T12:17:27.718786+00:00",
    "claimed_by": 4,
    "claimed_by_name": "gr-beta-seat",
    "id": 2,
    "is_claimed": true,
    "labels": [
     "priority:high",
     "task:signal"
    ],
    "milestone": "Signaling",
    "number": 9002,
    "repo_name": "GameRight",
    "repo_owner": "ViraXVespa",
    "repository_id": 1,
    "state": "open",
    "title": "Consumption re-homes the consumers"
   },
   {
    "blocked_by": 1,
    "can_claim": false,
    "claimed_at": null,
    "claimed_by": null,
    "claimed_by_name": null,
    "id": 3,
    "is_claimed": false,
    "labels": [
     "task:signal"
    ],
    "milestone": "Signaling",
    "number": 9003,
    "repo_name": "GameRight",
    "repo_owner": "ViraXVespa",
    "repository_id": 1,
    "state": "open",
    "title": "The read layer carries no completed-work panel"
   },
   {
    "blocked_by": null,
    "can_claim": true,
    "claimed_at": null,
    "claimed_by": null,
    "claimed_by_name": null,
    "id": 4,
    "is_claimed": false,
    "labels": [],
    "milestone": "Signaling",
    "number": 9004,
    "repo_name": "GameRight",
    "repo_owner": "ViraXVespa",
    "repository_id": 1,
    "state": "open",
    "title": "The trial gate runs when the page is ready"
   },
   {
    "blocked_by": null,
    "can_claim": false,
    "claimed_at": "2026-12-22T12:17:27.71923+00:00",
    "claimed_by": 5,
    "claimed_by_name": "dd-alpha-seat",
    "id": 5,
    "is_claimed": true,
    "labels": [],
    "milestone": "Contest",
    "number": 9001,
    "repo_name": "DepthDriver",
    "repo_owner": "ViraXVespa",
    "repository_id": 2,
    "state": "open",
    "title": "The acceptance leg's tenth run"
   },
   {
    "blocked_by": null,
    "can_claim": true,
    "claimed_at": null,
    "claimed_by": null,
    "claimed_by_name": null,
    "id": 6,
    "is_claimed": false,
    "labels": [],
    "milestone": "",
    "number": 9002,
    "repo_name": "DepthDriver",
    "repo_owner": "ViraXVespa",
    "repository_id": 2,
    "state": "open",
    "title": "A second repo's open work"
   }
  ],
  "pull_requests": [
   {
    "checks": {},
    "head": "abc123",
    "id": 1,
    "number": 9001,
    "repo_name": "GameRight",
    "repo_owner": "ViraXVespa",
    "repository_id": 1,
    "state": "merged",
    "title": "The read layer",
    "worker_id": 6,
    "worker_name": "gr-done-seat"
   },
   {
    "checks": {},
    "head": "def456",
    "id": 2,
    "number": 9002,
    "repo_name": "GameRight",
    "repo_owner": "ViraXVespa",
    "repository_id": 1,
    "state": "open",
    "title": "The prepared page",
    "worker_id": null,
    "worker_name": null
   }
  ],
  "relations": [
   {
    "door": "signal.page",
    "id": 1,
    "name": "GameRight",
    "repo_name": "GameRight",
    "repo_owner": "ViraXVespa",
    "repository_id": 1,
    "root_name": "GameRight",
    "root_worker_id": 1,
    "seat_cap": 7
   },
   {
    "door": null,
    "id": 2,
    "name": "DepthDriver",
    "repo_name": "DepthDriver",
    "repo_owner": "ViraXVespa",
    "repository_id": 2,
    "root_name": "DepthDriver",
    "root_worker_id": 2,
    "seat_cap": 6
   }
  ],
  "resources": {
   "queue": [
    {
     "error": null,
     "finished_at": null,
     "id": 1,
     "issue_id": 5,
     "issue_number": 9001,
     "issue_repository_id": 2,
     "kind": "train",
     "queue": "gpu",
     "queued_at": "2026-12-22T11:17:27.779685+00:00",
     "started_at": "2026-12-22T11:27:27.779685+00:00",
     "state": "started",
     "worker_id": 5,
     "worker_name": "dd-alpha-seat"
    },
    {
     "error": null,
     "finished_at": null,
     "id": 2,
     "issue_id": null,
     "issue_number": null,
     "issue_repository_id": null,
     "kind": "train",
     "queue": "gpu",
     "queued_at": "2026-12-22T12:17:27.781794+00:00",
     "started_at": null,
     "state": "queued",
     "worker_id": null,
     "worker_name": null
    }
   ],
   "worktrees": []
  },
  "triggers": [
   {
    "config": {},
    "failed_fires": 1,
    "id": 1,
    "last_fire_at": "2026-12-22T12:17:27.783311+00:00",
    "last_success_at": null,
    "name": "size-sweep"
   }
  ],
  "work_records": [
   {
    "desk": "GameRight",
    "door": "signal.page",
    "finished_at": "2026-12-22T11:00:00+00:00",
    "id": 1,
    "issue_id": 3,
    "number": 9003,
    "outcome": "finished",
    "proof": "PR #9001",
    "pull_request_id": null,
    "repo_name": "GameRight",
    "repo_owner": "ViraXVespa",
    "started_at": "2026-12-22T10:00:00+00:00",
    "title": "The read layer carries no completed-work panel",
    "worker_id": 6,
    "worker_name": "gr-done-seat"
   }
  ],
  "workers": [
   {
    "current_item": null,
    "desk_id": 1,
    "desk_name": "GameRight",
    "id": 1,
    "kind": "desk",
    "level": 0,
    "name": "GameRight",
    "parent_id": null,
    "standing": "open"
   },
   {
    "current_item": null,
    "desk_id": 2,
    "desk_name": "DepthDriver",
    "id": 2,
    "kind": "desk",
    "level": 0,
    "name": "DepthDriver",
    "parent_id": null,
    "standing": "open"
   },
   {
    "current_item": "GameRight#9001",
    "desk_id": 1,
    "desk_name": "GameRight",
    "id": 3,
    "kind": "",
    "level": 1,
    "name": "gr-alpha-seat",
    "parent_id": 1,
    "standing": "open"
   },
   {
    "current_item": "GameRight#9002",
    "desk_id": 1,
    "desk_name": "GameRight",
    "id": 4,
    "kind": "",
    "level": 1,
    "name": "gr-beta-seat",
    "parent_id": 1,
    "standing": "open"
   },
   {
    "current_item": "DepthDriver#9001",
    "desk_id": 2,
    "desk_name": "DepthDriver",
    "id": 5,
    "kind": "",
    "level": 1,
    "name": "dd-alpha-seat",
    "parent_id": 2,
    "standing": "open"
   },
   {
    "current_item": null,
    "desk_id": 1,
    "desk_name": "GameRight",
    "id": 6,
    "kind": "",
    "level": 1,
    "name": "gr-done-seat",
    "parent_id": 1,
    "standing": "finished"
   }
  ]
 }
}''')


def _page_html() -> str:
    import sys
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from tools import showcase
    files, problems = showcase.build(ROOT)
    assert not problems, problems
    return files["signaling/index.html"]

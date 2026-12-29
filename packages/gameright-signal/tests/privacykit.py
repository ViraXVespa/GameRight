from __future__ import annotations
import json
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import privacy  # noqa: E402
from gameright.signal.envelope import make_event  # noqa: E402




NOW = time.time()


PRIVATE_REPO = "ViraXVespa/isekai-time"


SECRET_TITLE = "SPECIMEN SECRET TITLE"


SECRET_BRANCH = "specimen-secret-branch"


SECRET_LINE = "SPECIMEN WORKER LINE"


SECRET_LABEL = "SPECIMEN LABEL"


SECRETS = (SECRET_TITLE, SECRET_BRANCH, SECRET_LINE,
           SECRET_LABEL, "isekai-time", PRIVATE_REPO)


def event(source_key, type_, at, **fields):
    fields.setdefault("provenance", "observed")
    fields.setdefault("ingress", "github-webhook")
    return make_event(type_, occurred_at=at, observed_at=at,
                      source_key=source_key, source_record={},
                      **fields)


def private_issue_event():
    return event(
        f"github:{PRIVATE_REPO}:issue:5:issue.opened@2026-12-19T22:00:00Z",
        "issue.opened", NOW - 90, repo=PRIVATE_REPO,
        refs={"issue": 5,
              "url": f"https://github.com/{PRIVATE_REPO}/issues/5"},
        summary=f"{PRIVATE_REPO}#5 opened: {SECRET_TITLE}")


def private_pr_event():
    return event(
        f"github:{PRIVATE_REPO}:pr:7:pr.opened@2026-12-19T22:01:00Z",
        "pr.opened", NOW - 80, repo=PRIVATE_REPO,
        refs={"pr": 7,
              "url": f"https://github.com/{PRIVATE_REPO}/pull/7",
              "branch": SECRET_BRANCH},
        summary=f"{PRIVATE_REPO}#7 opened: {SECRET_TITLE}")


def private_worker_event():
    return event(
        "runtime:isekai:w1:started", "worker.started", NOW - 70,
        provenance="reported", ingress="runtime",
        worker="w1", sub_contact="Isekai",
        refs={"issue_ref": "isekai-time#5"},
        summary="worker started", line=SECRET_LINE,
        label=SECRET_LABEL)


def public_event():
    return event(
        "github:ViraXVespa/GameRight:issue:1471:issue.opened@2026-12-19T22:02:00Z",
        "issue.opened", NOW - 60, repo="ViraXVespa/GameRight",
        refs={"issue": 1471,
              "url": "https://github.com/ViraXVespa/GameRight/issues/1471"},
        summary="ViraXVespa/GameRight#1471 opened: A public title")


MARKS = privacy.PrivacyMarks([PRIVATE_REPO])


_SPECIMEN_RECORD = json.loads(r'''{
 "counts": {
  "desks": 9,
  "jobHolders": 0,
  "workers": 1,
  "workersFlagStopped": 0,
  "workersStale": 0
 },
 "desks": {
  "Cutter": {
   "last": null,
   "name": "Cutter",
   "style": {
    "h": 282,
    "l": 48,
    "label": "Cutter",
    "ord": 8,
    "s": 45,
    "shape": "square"
   },
   "workers": []
  },
  "DepthDriver": {
   "last": null,
   "name": "DepthDriver",
   "style": {
    "h": 18,
    "l": 46,
    "label": "DepthDriver",
    "ord": 1,
    "s": 82,
    "shape": "square"
   },
   "workers": []
  },
  "GameRight": {
   "last": 1798572199.8637817,
   "name": "GameRight",
   "style": {
    "h": 152,
    "l": 40,
    "label": "GameRight",
    "ord": 2,
    "s": 52,
    "shape": "square"
   },
   "workers": []
  },
  "Isekai": {
   "last": 1798572189.8637817,
   "name": "Isekai",
   "style": {
    "h": 348,
    "l": 48,
    "label": "Isekai",
    "ord": 8,
    "s": 45,
    "shape": "square"
   },
   "workers": [
    "Isekai|w1"
   ]
  },
  "Main Chat": {
   "last": null,
   "name": "Main Chat",
   "style": {
    "h": 45,
    "l": 46,
    "label": "Orchestrator",
    "ord": 0,
    "s": 72,
    "shape": "circle"
   },
   "workers": []
  },
  "Man on the Street": {
   "last": null,
   "name": "Man on the Street",
   "style": {
    "h": 220,
    "l": 62,
    "label": "Man on the Street",
    "ord": 6,
    "s": 10,
    "shape": "square"
   },
   "workers": []
  },
  "Marketing": {
   "last": null,
   "name": "Marketing",
   "style": {
    "h": 332,
    "l": 52,
    "label": "Marketing",
    "ord": 4,
    "s": 52,
    "shape": "square"
   },
   "workers": []
  },
  "The Critic": {
   "last": null,
   "name": "The Critic",
   "style": {
    "h": 210,
    "l": 48,
    "label": "The Critic",
    "ord": 5,
    "s": 62,
    "shape": "square"
   },
   "workers": []
  },
  "WhatDwellsBelow": {
   "last": null,
   "name": "WhatDwellsBelow",
   "style": {
    "h": 252,
    "l": 62,
    "label": "WhatDwellsBelow",
    "ord": 3,
    "s": 45,
    "shape": "square"
   },
   "workers": []
  }
 },
 "figures": {
  "day": [
   2,
   1,
   0,
   1,
   0
  ],
  "hour": [
   2,
   1,
   0,
   1,
   0
  ],
  "types": [
   [
    "issue opened"
   ],
   [
    "pr opened"
   ],
   [
    "pr merged"
   ],
   [
    "worker started"
   ],
   [
    "worker finished"
   ]
  ]
 },
 "gpu": {
  "held": false,
  "idle": null,
  "jobs": {},
  "queueRead": null,
  "rest": true,
  "staged": [],
  "tenant": null
 },
 "items": {
  "GameRight#1471": {
   "desk": "GameRight",
   "jobStartedAt": null,
   "key": "GameRight#1471",
   "kind": "issue",
   "latest": {
    "occurred_at": 1798572199.8637817,
    "type": "issue.opened"
   },
   "line": "A public title",
   "lineSource": "extracted",
   "number": 1471,
   "prState": "",
   "repo": "GameRight",
   "title": "A public title",
   "url": "https://github.com/ViraXVespa/GameRight/issues/1471",
   "workLatest": {
    "occurred_at": 1798572199.8637817,
    "type": "issue.opened"
   },
   "worker": null
  },
  "isekai-time#5": {
   "desk": "Isekai",
   "jobStartedAt": null,
   "key": "isekai-time#5",
   "kind": "issue",
   "latest": {
    "occurred_at": 1798572189.8637817,
    "type": "worker.started"
   },
   "line": "SPECIMEN WORKER LINE",
   "lineSource": "authored",
   "number": 5,
   "prState": "",
   "repo": "isekai-time",
   "title": "SPECIMEN SECRET TITLE",
   "url": "https://github.com/ViraXVespa/isekai-time/issues/5",
   "workLatest": {
    "occurred_at": 1798572189.8637817,
    "type": "worker.started"
   },
   "worker": "w1"
  },
  "isekai-time#7": {
   "desk": null,
   "jobStartedAt": null,
   "key": "isekai-time#7",
   "kind": "pr",
   "latest": {
    "occurred_at": 1798572179.8637817,
    "type": "pr.opened"
   },
   "line": "SPECIMEN SECRET TITLE",
   "lineSource": "extracted",
   "number": 7,
   "prState": "in review",
   "repo": "isekai-time",
   "title": "SPECIMEN SECRET TITLE",
   "url": "https://github.com/ViraXVespa/isekai-time/pull/7",
   "workLatest": {
    "occurred_at": 1798572179.8637817,
    "type": "pr.opened"
   },
   "worker": null
  }
 },
 "journal": {
  "kinds": [
   {
    "count": 2,
    "type": "issue opened"
   },
   {
    "count": 1,
    "type": "pr opened"
   },
   {
    "count": 1,
    "type": "worker started"
   }
  ],
  "lastHour": 4,
  "latest": {
   "at": 1798572199.8637817,
   "type": "issue opened"
  },
  "total": 4,
  "window": 4
 },
 "series": {
  "pts": [
   {
    "desks": 9,
    "t": 1798571659863.7817,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571674863.7817,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571689863.7817,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571704863.7817,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571719863.7817,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571734863.7817,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571749863.7817,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571764863.7817,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571779863.7817,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571794863.7817,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571809863.7817,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571824863.7817,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571839863.7817,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571854863.7817,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571869863.7817,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571884863.7817,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571899863.7817,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571914863.7817,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571929863.7817,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571944863.7817,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571959863.7817,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571974863.7817,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571989863.7817,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798572004863.7817,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798572019863.7817,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798572034863.7817,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798572049863.7817,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798572064863.7817,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798572079863.7817,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798572094863.7817,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798572109863.7817,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798572124863.7817,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798572139863.7817,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798572154863.7817,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798572169863.7817,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798572184863.7817,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798572199863.7817,
    "users": 0,
    "workers": 1
   },
   {
    "desks": 9,
    "t": 1798572214863.7817,
    "users": 0,
    "workers": 1
   },
   {
    "desks": 9,
    "t": 1798572229863.7817,
    "users": 0,
    "workers": 1
   },
   {
    "desks": 9,
    "t": 1798572244863.7817,
    "users": 0,
    "workers": 1
   },
   {
    "desks": 9,
    "t": 1798572259863.7817,
    "users": 0,
    "workers": 1
   }
  ],
  "t0": 1798571659863.7817,
  "t1": 1798572259863.7817
 },
 "triggers": {
  "fired": [],
  "reported": 1798572189.8637817,
  "webhooks": {
   "GameRight": 1798572199.8637817,
   "isekai-time": 1798572179.8637817
  }
 },
 "windowEvents": 4,
 "workers": {
  "Isekai|w1": {
   "desk": "Isekai",
   "directPastStart": false,
   "face": {
    "activity": "",
    "label": "SPECIMEN LABEL",
    "lastMove": 1798572189.8637817,
    "line": "SPECIMEN WORKER LINE",
    "screen": "",
    "screenAt": 0.0,
    "screenStatus": ""
   },
   "flagStop": null,
   "items": [
    "isekai-time#5"
   ],
   "jobHolder": false,
   "key": "Isekai|w1",
   "last": 1798572189.8637817,
   "lifecycles": {
    "isekai-time#5": {
     "at": 1798572189863.7817,
     "door": "",
     "last": "worker started",
     "phase": "",
     "readonly": false,
     "segmentAt": 1798572189863.7817,
     "startedAt": 1798572189863.7817
    }
   },
   "name": "w1",
   "open": true,
   "openItem": "isekai-time#5",
   "readonly": false,
   "runtimeDead": false,
   "runtimeSeen": true,
   "scanRef": "isekai-time #5",
   "shade": 58,
   "sortStart": 1798572189863.7817,
   "stale": false,
   "staleSince": null,
   "statedDoor": "",
   "statedPhase": ""
  }
 }
}''')

_SPECIMEN_RECORD_SINGLE = json.loads(r'''{
 "counts": {
  "desks": 9,
  "jobHolders": 0,
  "workers": 0,
  "workersFlagStopped": 0,
  "workersStale": 0
 },
 "desks": {
  "Cutter": {
   "last": null,
   "name": "Cutter",
   "style": {
    "h": 282,
    "l": 48,
    "label": "Cutter",
    "ord": 8,
    "s": 45,
    "shape": "square"
   },
   "workers": []
  },
  "DepthDriver": {
   "last": null,
   "name": "DepthDriver",
   "style": {
    "h": 18,
    "l": 46,
    "label": "DepthDriver",
    "ord": 1,
    "s": 82,
    "shape": "square"
   },
   "workers": []
  },
  "GameRight": {
   "last": 1798572188.1582286,
   "name": "GameRight",
   "style": {
    "h": 152,
    "l": 40,
    "label": "GameRight",
    "ord": 2,
    "s": 52,
    "shape": "square"
   },
   "workers": []
  },
  "Isekai": {
   "last": null,
   "name": "Isekai",
   "style": {
    "h": 348,
    "l": 48,
    "label": "Isekai",
    "ord": 8,
    "s": 45,
    "shape": "square"
   },
   "workers": []
  },
  "Main Chat": {
   "last": null,
   "name": "Main Chat",
   "style": {
    "h": 45,
    "l": 46,
    "label": "Orchestrator",
    "ord": 0,
    "s": 72,
    "shape": "circle"
   },
   "workers": []
  },
  "Man on the Street": {
   "last": null,
   "name": "Man on the Street",
   "style": {
    "h": 220,
    "l": 62,
    "label": "Man on the Street",
    "ord": 6,
    "s": 10,
    "shape": "square"
   },
   "workers": []
  },
  "Marketing": {
   "last": null,
   "name": "Marketing",
   "style": {
    "h": 332,
    "l": 52,
    "label": "Marketing",
    "ord": 4,
    "s": 52,
    "shape": "square"
   },
   "workers": []
  },
  "The Critic": {
   "last": null,
   "name": "The Critic",
   "style": {
    "h": 210,
    "l": 48,
    "label": "The Critic",
    "ord": 5,
    "s": 62,
    "shape": "square"
   },
   "workers": []
  },
  "WhatDwellsBelow": {
   "last": null,
   "name": "WhatDwellsBelow",
   "style": {
    "h": 252,
    "l": 62,
    "label": "WhatDwellsBelow",
    "ord": 3,
    "s": 45,
    "shape": "square"
   },
   "workers": []
  }
 },
 "figures": {
  "day": [
   1,
   0,
   0,
   0,
   0
  ],
  "hour": [
   1,
   0,
   0,
   0,
   0
  ],
  "types": [
   [
    "issue opened"
   ],
   [
    "pr opened"
   ],
   [
    "pr merged"
   ],
   [
    "worker started"
   ],
   [
    "worker finished"
   ]
  ]
 },
 "gpu": {
  "held": false,
  "idle": null,
  "jobs": {},
  "queueRead": null,
  "rest": true,
  "staged": [],
  "tenant": null
 },
 "items": {
  "GameRight#1471": {
   "desk": "GameRight",
   "jobStartedAt": null,
   "key": "GameRight#1471",
   "kind": "issue",
   "latest": {
    "occurred_at": 1798572188.1582286,
    "type": "issue.opened"
   },
   "line": "A public title",
   "lineSource": "extracted",
   "number": 1471,
   "prState": "",
   "repo": "GameRight",
   "title": "A public title",
   "url": "https://github.com/ViraXVespa/GameRight/issues/1471",
   "workLatest": {
    "occurred_at": 1798572188.1582286,
    "type": "issue.opened"
   },
   "worker": null
  }
 },
 "journal": {
  "kinds": [
   {
    "count": 1,
    "type": "issue opened"
   }
  ],
  "lastHour": 1,
  "latest": {
   "at": 1798572188.1582286,
   "type": "issue opened"
  },
  "total": 1,
  "window": 1
 },
 "series": {
  "pts": [
   {
    "desks": 9,
    "t": 1798571648158.2285,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571663158.2285,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571678158.2285,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571693158.2285,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571708158.2285,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571723158.2285,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571738158.2285,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571753158.2285,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571768158.2285,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571783158.2285,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571798158.2285,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571813158.2285,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571828158.2285,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571843158.2285,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571858158.2285,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571873158.2285,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571888158.2285,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571903158.2285,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571918158.2285,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571933158.2285,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571948158.2285,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571963158.2285,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571978158.2285,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798571993158.2285,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798572008158.2285,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798572023158.2285,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798572038158.2285,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798572053158.2285,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798572068158.2285,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798572083158.2285,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798572098158.2285,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798572113158.2285,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798572128158.2285,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798572143158.2285,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798572158158.2285,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798572173158.2285,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798572188158.2285,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798572203158.2285,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798572218158.2285,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798572233158.2285,
    "users": 0,
    "workers": 0
   },
   {
    "desks": 9,
    "t": 1798572248158.2285,
    "users": 0,
    "workers": 0
   }
  ],
  "t0": 1798571648158.2285,
  "t1": 1798572248158.2285
 },
 "triggers": {
  "fired": [],
  "reported": null,
  "webhooks": {
   "GameRight": 1798572188.1582286
  }
 },
 "windowEvents": 1,
 "workers": {}
}''')


def specimen_record() -> dict:
    """The served record the record-censorship tests stand
    on: the standing record in the served shape over this
    kit's four specimen events (the private issue, the
    private pull request, the private worker, the public
    event), as data. The fold that once built it at test
    time is retired (GR #2699); the specimen is the record's
    shape, captured from the standing code in the act
    before the retirement, and it stands here as data in
    that shape. A fresh copy per call, so no test's record
    is another's."""
    return json.loads(json.dumps(_SPECIMEN_RECORD))


def specimen_record_single() -> dict:
    """The all-public specimen: the standing record in the
    served shape over the kit's public event alone, as
    data — specimen_record's companion, same provenance."""
    return json.loads(json.dumps(_SPECIMEN_RECORD_SINGLE))

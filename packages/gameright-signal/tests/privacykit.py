from __future__ import annotations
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

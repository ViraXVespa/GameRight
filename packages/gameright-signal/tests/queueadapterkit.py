import json
from datetime import datetime, timedelta, timezone
from gameright.signal.queue_adapter import (
    CHAIN_STALLED, JOB_FAILED, JOB_FINISHED, JOB_QUEUED, JOB_REPEATING,
    JOB_STARTED, TENANT_IDLE, TENANT_VERIFICATION_ONLY, DictQueueSource,
    LiveQueueSource, QueueAdapter, QueueConfig, QueueReadError,
    classify_job, live_ps, snapshot_from_state, JobRecord, watch_ps)


T0 = datetime(2026, 12, 17, 5, 0, tzinfo=timezone.utc)


# This house's deployment, declared as configuration: the host
# and queue directory the live source reads, the coordinator
# that owns DepthDriver's queue work, the staged registry's
# surface name, the run shape this deployment counts as
# verification, and the desk that owns the channel's staging
# (derived from the standing staffing record — the desk
# holding the GPU pool). The adapter ships none of these as
# defaults.
HOUSE = QueueConfig(
    host="vira-laptop",
    queue_dir=r"C:\Users\Vira\Muse\queue",
    ssh_config="/home/hatch/.ssh/config",
    queue_repo="DepthDriver",
    sub_contacts={"DepthDriver": "DepthDriver HQ"},
    staged_surface="feeder",
    verification_markers=(("dd", "smoke"),),
    staging_owner="DepthDriver",
)


class Clock:
    def __init__(self):
        self.now = T0

    def __call__(self):
        return self.now

    def step(self, minutes=1):
        self.now += timedelta(minutes=minutes)
        return self.now


def job(job_id="job-a", **overrides):
    data = {
        "id": job_id,
        "title": f"DD #2340 specimen run {job_id}",
        "submitted_by": "hq-worker",
        "created_at": "2026-12-17T04:59:00-06:00",
        "priority": 2,
        "timeout_minutes": 240,
        "checkout": {"mode": "as-is"},
        "kind": "script",
        "issue": "DepthDriver#2340",
    }
    data.update(overrides)
    return data


def result(job_id="job-a", **overrides):
    data = {
        "id": job_id,
        "title": f"DD #2340 specimen run {job_id}",
        "submitted_by": "hq-worker",
        "kind": "script",
        "status": "succeeded",
        "exit_code": 0,
        "reason": None,
        "started_at": "2026-12-17T05:00:10-06:00",
        "finished_at": "2026-12-17T05:09:00-06:00",
    }
    data.update(overrides)
    return data


def entry(entry_id="entry-1", **overrides):
    data = {
        "id": entry_id,
        "title": f"DD #2340 staged run {entry_id}",
        "staged_at": "2026-12-17T04:58:00-06:00",
        "priority": 2,
        "kind": "script",
        "status": "staged",
        "issue": "DepthDriver#2340",
        "submitted_by": "hq-worker",
        "script": entry_id + ".ps1",
    }
    data.update(overrides)
    return data


def types(events):
    return [e.type for e in events]


CHAIN_ROUTES = {
    "chain-route": {
        "declared_by": "dd-desk",
        "declared_at": "2026-12-17T04:00:00-06:00",
        "window_minutes": 10,
        "issue": "DepthDriver#2340",
    },
}


def chain_entry(entry_id="chain-1", **overrides):
    # Staged 04:30 CST = 10:30 UTC; the ChainStallTests clock
    # stands at 10:35 UTC, so the entry opens 5 minutes into
    # its 10-minute window and the tests step across it.
    data = entry(entry_id, route="chain-route",
                 class_effective="cpu", cpus=2,
                 staged_at="2026-12-17T04:30:00-06:00")
    data.update(overrides)
    return data


# The live specimen of GR #1706 (2026-12-21): a job title's em
# dash stands in its host file as UTF-8 E2 80 94 — the queue's
# writer wrote it truly. The pre-cure read script decoded the
# file in the host's ANSI page and emitted the console's OEM
# page, so the dash crossed the wire as the byte triple
# 83 3F 22 (the ANSI-mangled string's OEM encoding: â, a lost
# € standing as ?, the closing quote best-fit as "), and this
# side's strict UTF-8 decode died on byte 0x83 — every poll,
# for a day, the gpu.* derivation dark. The fixtures below
# carry those real byte values.
SPECIMEN_TITLE = ("DD #2176 acceptance re-earn — the 16-entry "
                  "known-answer set under the cured instrument "
                  "(DD #2620, DD #2627, DD #2640)")


EM_DASH_UTF8 = "—".encode("utf-8")


EM_DASH_LEGACY = b"\x83\x3f\x22"


def wire_bytes(blob, legacy=False):
    """The read's document as bytes on the wire: pinned form
    (a UTF-8 BOM and the true UTF-8 document), or the legacy
    form (the same document with the specimen title's em dash
    standing as the byte triple the pre-cure host emitted)."""
    text = json.dumps(blob, ensure_ascii=False)
    if legacy:
        return text.encode("utf-8").replace(
            EM_DASH_UTF8, EM_DASH_LEGACY)
    import codecs
    return codecs.BOM_UTF8 + text.encode("utf-8")


def specimen_blob(done_title=SPECIMEN_TITLE):
    return {
        "pending": [], "running": [], "staged": [],
        "pending_cpu": [], "running_cpu": [], "chain_routes": {},
        "done": [{"job": job("job-2176", title=done_title),
                  "result": result("job-2176", title=done_title)}],
        "sections": {name: True for name in
                     ("pending", "running", "done", "staged",
                      "pending_cpu", "running_cpu", "chain_routes")},
    }

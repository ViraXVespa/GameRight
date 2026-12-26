from gameright.signal.gpuaccount import compute_account, render_account


W0, W1 = 1_000_000.0, 1_003_600.0  # a one-hour window


def ev(kind, at, **refs):
    return {"type": kind, "occurred_at": at, "refs": refs}


def job(kind, at, jid="job-1", cls="productive", issue="DepthDriver#1",
        title="the work", entry=None, **extra):
    refs = {"job_id": jid, "job_class": cls, "job_title": title}
    if issue:
        refs["issue"] = issue
    if entry:
        refs["feeder_entry"] = entry
    refs.update(extra)
    return ev(f"gpu.job_{kind}", at, **refs)


def rendered(acct):
    return "\n".join(render_account(acct))


def account(events, queue_jobs=None, queue_results=None,
            standing_queued=None, w0=W0, w1=W1):
    return compute_account(events, w0, w1, w1 + 60.0, queue_jobs,
                           queue_results, standing_queued)

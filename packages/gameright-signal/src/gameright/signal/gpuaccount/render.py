from __future__ import annotations
from .lanes import _dur, _iso


def render_account(account: dict) -> list[str]:
    win = account["window"]
    lines = [f"GPU lane account — window {_iso(win['from'])} to "
             f"{_iso(win['to'])} (read {_iso(account['read_at'])})"]
    card = account["card"]
    lines.append(f"productive: {_dur(card['productive'])}")
    for issue, seconds in sorted(account["productive_by_issue"].items(),
                                 key=lambda kv: -kv[1]):
        lines.append(f"  {issue}: {_dur(seconds)}")
    lines.append(f"background (verification): {_dur(card['background'])}")
    lines.append(f"unclassified: {_dur(card['unclassified'])}")
    lines.append(f"idle: {_dur(card['idle'])}")
    held = sum(card[k] for k in
               ("productive", "background", "unclassified", "idle"))
    lines.append(f"partition: {_dur(held)} of {_dur(card['seconds'])}")
    for t in account["tenancies"]:
        lines.append(
            f"tenant {_iso(t['from'])}–{_iso(t['to'])}: "
            f"{t['title'][:60]} [{t['cls']}"
            f"{' ' + t['issue'] if t['issue'] else ''}] "
            f"{_dur(t['seconds'])}, "
            f"{'standing' if t['standing'] else 'ended'}")
        if t["shadowed_seconds"]:
            lines.append(f"  shadowed {_dur(t['shadowed_seconds'])}: "
                         "its own record claims time the card gives "
                         "to a later start")
        if t["repeats"]:
            lines.append(f"  repeating: {t['repeats']} recurrence(s) "
                         "after a terminal record")
    for c in account["completions"]:
        span = _dur(c["seconds"]) if c["seconds"] is not None \
            else "duration not in the journal"
        lines.append(
            f"completed {_iso(c['at'])}: {c['title'][:60]} — "
            f"{c['status']}"
            f"{'' if c['exit_code'] is None else f' (exit {c['exit_code']})'}"
            f"{': ' + c['reason'] if c['reason'] else ''}, {span}")
    for w in account["waiting"]:
        for span in w["spans"]:
            lines.append(
                f"waiting {_iso(span['from'])}–{_iso(span['to'])}: "
                f"{w['title'][:60]}"
                f"{' ' + w['issue'] if w['issue'] else ''} — "
                f"{span['cause']}, {_dur(span['to'] - span['from'])}")
    if account["waiting"]:
        lines.append(f"waiting total: {_dur(account['waiting_seconds'])}")
    for s in account["standing_waits"]:
        lines.append(
            f"still queued (not accrued): {s['title'][:60]}"
            f"{' ' + s['issue'] if s['issue'] else ''} — queued "
            f"{_iso(s['queued_at'])}"
            f"{', chain-stalled on its route' if s['stalled'] else ''}; "
            "the record cannot date its departure")
    if account["departed_waits"]:
        lines.append(
            f"departed unjournaled: {account['departed_waits']} "
            "productive work(s) queued and never started, no longer "
            "standing in the queue's record — their waiting is "
            "not accounted")
    for n in account["not_the_card"]:
        lines.append(f"not the card ({n['lane']} lane): "
                     f"{n['title'][:60]} {_dur(n['seconds'])} — "
                     "journaled through the shared done record; "
                     "the card never held it")
    rec = account["reconciled"]
    if any(rec.values()):
        lines.append(
            "reconciled against the queue's result records: "
            f"{rec['closed_from_result']} run(s) the journal never "
            f"closed, {rec['start_supplied']} run(s) it never "
            f"started, {rec['restamped']} run(s) restamped to the "
            "runner's own stamps")
    lines += [f"gap: {gap}" for gap in account["gaps"]]
    return lines

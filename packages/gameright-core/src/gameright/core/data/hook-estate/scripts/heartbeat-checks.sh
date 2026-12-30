#!/usr/bin/env bash
# Heartbeat checks: HEARTBEAT.md's six checks as script reads on the
# standing 30-minute cadence, waking the heartbeat agent only on a
# trip (conversion denominated on GameRight #951, 2026-12-17). The
# checklist is unchanged; the script does the reads, the woken agent
# does the judgment. State (fired signatures, tenant trail) lives in
# ~/hooks/state/heartbeat-checks/state.json; dry runs write nothing.
set -euo pipefail
source "$HATCH_HOOK_RUNTIME"

STATE_DIR="$HOME/hooks/state/heartbeat-checks"
mkdir -p "$STATE_DIR"

verdict="$(python3 - "$STATE_DIR/state.json" <<'PY'
import base64, hashlib, json, os, re, socket, subprocess, sys, time
import urllib.request
from datetime import datetime, timezone

STATE_PATH = sys.argv[1]
DRY = os.environ.get("HATCH_HOOK_DRY_RUN") == "1"
NOW = time.time()
REWAKE_AFTER = 4 * 3600

def run(cmd, timeout=60, inp=None):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True,
                           timeout=timeout, input=inp)
        return p.returncode, p.stdout, p.stderr
    except Exception as e:
        return -1, "", str(e)

def iso_age(ts):
    """Seconds between an ISO-8601 stamp and now, or None."""
    if not ts:
        return None
    try:
        dt = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return NOW - dt.timestamp()
    except Exception:
        return None

# ---------- state ----------
state = {"fired": {}, "tenant_obs": []}
try:
    with open(STATE_PATH) as f:
        state.update(json.load(f))
except Exception:
    pass

trips = []          # {check, sig, title, evidence}
checks = {}         # per-check status summary for the log/payload

def trip(check, sig, title, evidence):
    trips.append({"check": check, "sig": sig, "title": title,
                  "evidence": evidence})

def gap(check, substrate, err):
    trip(check, "gap:" + check,
         "check %s reports itself as the gap: %s unreadable" % (check, substrate),
         {"substrate": substrate, "error": str(err)[:300]})

# ---------- shared read: the queue's own records (checks 1-2) ----------
PS = r"""
$ProgressPreference = 'SilentlyContinue'
$ErrorActionPreference = 'SilentlyContinue'
$q = 'C:\Users\Vira\Muse\queue'
function Files($folder) {
  $out = @()
  foreach ($f in (Get-ChildItem "$q\$folder" -File)) {
    $out += @{ name = $f.Name; mtime = $f.LastWriteTime.ToUniversalTime().ToString('o'); len = $f.Length }
  }
  return $out
}
$res = @{ pending = @(Files 'pending'); pending_cpu = @(Files 'pending-cpu');
          running = @(Files 'running'); running_cpu = @(Files 'running-cpu');
          done = @(Files 'done'); job = $null; out_tail = $null; out_lines = $null }
$jobFile = Get-ChildItem "$q\running" -Filter '*.json' | Select-Object -First 1
if ($jobFile) {
  $res.job = [string](Get-Content $jobFile.FullName -Raw)
  $stem = $jobFile.BaseName
  $outFile = Get-Item "$q\running\$stem.out.tmp" -ErrorAction SilentlyContinue
  if (-not $outFile) { $outFile = Get-Item "$q\running\$stem.out" -ErrorAction SilentlyContinue }
  if ($outFile) {
    $res.out_tail = [string]((Get-Content $outFile.FullName -Tail 12) -join "`n")
    if ($outFile.Length -lt 20000000) { $res.out_lines = (Get-Content $outFile.FullName | Measure-Object -Line).Lines }
  }
}
$recs = @{}
foreach ($f in (Get-ChildItem "$q\pending" -Filter '*.json')) { $recs[$f.Name] = [string](Get-Content $f.FullName -Raw) }
foreach ($f in (Get-ChildItem "$q\pending-cpu" -Filter '*.json')) { $recs[$f.Name] = [string](Get-Content $f.FullName -Raw) }
$res.pending_records = $recs
$res | ConvertTo-Json -Depth 4 -Compress
"""
# Multi-line PowerShell over ssh must ride -EncodedCommand (UTF-16LE
# base64): powershell reading a script from stdin executes it a line
# at a time and silently drops multi-line constructs (found in build,
# 2026-12-17 — the queue read returned nothing, rc 0).
PS_ENC = base64.b64encode(PS.encode("utf-16-le")).decode()
rc, qout, qerr = run(["ssh", "-F", "/home/hatch/.ssh/config", "vira-laptop",
                      "powershell", "-NoProfile", "-EncodedCommand", PS_ENC],
                     timeout=90)
queue = None
if rc == 0 and qout.strip():
    try:
        queue = json.loads(qout)
    except Exception as e:
        qerr = "queue JSON parse: %s" % e
rc2, lqout, lqerr = run([os.path.expanduser("~/workspace/laptop-queue.py"),
                         "status"], timeout=120)
queue_route_ok = (queue is not None) and rc2 == 0

def job_stem(fname):
    return re.sub(r"\.(job\.json|result\.json|log|json|cmd\.ps1|out\.tmp|err\.tmp|out|err)$", "", fname)

job_rec = None
if queue and queue.get("job"):
    try:
        job_rec = json.loads(queue["job"])
    except Exception:
        job_rec = None

running_files = (queue or {}).get("running") or []
running_stem = None
running_unreadable = False
out_mtime_age = None
if running_files:
    # A stem names a LIVE tenant only when its job record (.json) or
    # its launcher (.cmd.ps1) stands in the running list. Orphan
    # output scraps (.out.tmp/.err.tmp left by dead jobs) name no
    # tenant: this read once took the alphabetically first stem of
    # any kind and named a dead v1 orphan as the lane's tenant
    # (2026-12-18). Files standing with no live stem among them is
    # a state this check cannot read — check 2 reports itself as
    # the gap for it below.
    live_stems = {job_stem(f["name"]) for f in running_files
                  if f["name"].endswith((".json", ".cmd.ps1"))}
    if live_stems:
        running_stem = sorted(live_stems)[0]
    else:
        running_unreadable = True
    if running_unreadable:
        # A job in the act of landing races the enumeration above:
        # its record and launcher can land after the listing but
        # before the verdict (the 2026-12-18 07:35 cycle tripped
        # the gap false over a live #2340 job standing beside the
        # orphan scraps). One fresh, targeted re-read of the
        # running names before the gap is allowed to stand; only a
        # second orphan-only read names the gap.
        PS2 = (r"Get-ChildItem 'C:\Users\Vira\Muse\queue\running' -File"
               r" | Select-Object -ExpandProperty Name"
               r" | ConvertTo-Json -Compress")
        PS2_ENC = base64.b64encode(PS2.encode("utf-16-le")).decode()
        rc3, nout, _nerr = run(["ssh", "-F", "/home/hatch/.ssh/config",
                                "vira-laptop", "powershell", "-NoProfile",
                                "-EncodedCommand", PS2_ENC], timeout=60)
        if rc3 == 0 and nout.strip():
            try:
                names = json.loads(nout)
                if isinstance(names, str):
                    names = [names]
                live2 = {job_stem(n) for n in names
                         if n.endswith((".json", ".cmd.ps1"))}
                if live2:
                    running_stem = sorted(live2)[0]
                    running_unreadable = False
            except Exception:
                pass
    for f in running_files:
        if running_stem and not f["name"].startswith(running_stem):
            continue
        if f["name"].endswith((".out.tmp", ".out", ".log")):
            a = iso_age(f["mtime"])
            if a is not None:
                out_mtime_age = a if out_mtime_age is None else min(out_mtime_age, a)

# ---------- shared read: the studio payload (checks 2-4) ----------
def port_open():
    s = socket.socket()
    s.settimeout(2)
    try:
        s.connect(("127.0.0.1", 28199))
        s.close()
        return True
    except Exception:
        return False

payload = None
payload_err = None
fwd = None
try:
    if not port_open():
        fwd = subprocess.Popen(
            ["ssh", "-F", "/home/hatch/.ssh/config", "-N",
             "-L", "28199:127.0.0.1:8189", "vira-laptop"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(20):
            if port_open():
                break
            time.sleep(1)
    with urllib.request.urlopen("http://127.0.0.1:28199/api/studio/smoke",
                                timeout=25) as r:
        payload = json.loads(r.read().decode("utf-8"))
except Exception as e:
    payload_err = str(e)
finally:
    if fwd is not None:
        try:
            fwd.terminate()
        except Exception:
            pass

# ---------- shared read: gh (checks 2, 3, 5) ----------
def gh_json(args, timeout=60):
    rc, out, err = run(["gh"] + args, timeout=timeout)
    if rc != 0:
        raise RuntimeError("gh %s: %s" % (" ".join(args[:3]), err.strip()[:200]))
    return json.loads(out)

gh_err = None
needs_gpu = None
try:
    needs_gpu = gh_json(["issue", "list", "-R", "ViraXVespa/DepthDriver",
                         "--label", "needs:gpu", "--state", "open",
                         "--json", "number,title", "--limit", "50"])
except Exception as e:
    gh_err = str(e)

# ---------- check 1: queue draining ----------
if not queue_route_ok:
    gap("1-queue", "~/workspace/laptop-queue.py status + the queue dir read",
        qerr or lqerr)
    checks["1-queue"] = "gap"
else:
    c1 = []
    # Pending age is measured by the script's own observation, not by
    # any stamp the queue carries: the records' created_at values are
    # submitter-clocked — the standing set includes records stamped
    # +00:00 on a UTC-5 wall clock, five hours off their true age
    # (found in build, 2026-12-17, against the feeder's correctly
    # offset -06:00 stamps). A job's age in queue is now minus its
    # first sighting by this script; first sightings prime without
    # tripping (the priming caveat stands on the conversion's record).
    # The record's own created_at rides in the evidence, labelled as
    # the record's claim, for the woken agent's judgment.
    records = queue.get("pending_records") or {}
    seen_p = state.get("seen_pending") or {}
    present_p = set()
    for name, raw in records.items():
        stem = job_stem(name)
        present_p.add(stem)
        if stem not in seen_p:
            seen_p[stem] = NOW
        try:
            rec = json.loads(raw)
        except Exception:
            rec = {}
        observed = NOW - seen_p[stem]
        if observed > 3600:
            trip("1-queue", "c1-pending:" + stem,
                 "queue: pending job older than an hour unexamined",
                 {"job": stem, "title": rec.get("title"),
                  "submitted_by": rec.get("submitted_by"),
                  "record_created_at": rec.get("created_at"),
                  "observed_age_min": int(observed // 60)})
            c1.append("pending-age")
    state["seen_pending"] = {s: t for s, t in seen_p.items() if s in present_p}
    if job_rec and running_stem:
        # Overrun is also observation-measured (the record's created_at
        # is submitter-clocked, as above): a job still running one full
        # timeout past its first sighting trips. The record's own
        # created_at and timeout ride in the evidence.
        seen_r = state.get("seen_running") or {}
        if running_stem not in seen_r:
            seen_r[running_stem] = NOW
        state["seen_running"] = {running_stem: seen_r[running_stem]}
        tmo = job_rec.get("timeout_minutes")
        observed_run = NOW - seen_r[running_stem]
        if tmo and observed_run > tmo * 60:
            trip("1-queue", "c1-overrun:" + running_stem,
                 "queue: running job past its own timeout (restart-loop candidate)",
                 {"job": running_stem, "title": job_rec.get("title"),
                  "record_created_at": job_rec.get("created_at"),
                  "observed_running_min": int(observed_run // 60),
                  "timeout_min": tmo})
            c1.append("overrun")
    else:
        state["seen_running"] = {}
    churn = {}
    for f in queue.get("done") or []:
        if not f["name"].endswith(".job.json"):
            continue
        a = iso_age(f["mtime"])
        if a is None or a > 3600:
            continue
        slug = re.sub(r"^\d{8}-\d{6}-", "", job_stem(f["name"]))
        slug = re.sub(r"-[a-z0-9]{4}$", "", slug)
        churn[slug] = churn.get(slug, 0) + 1
    for slug, n in churn.items():
        if n >= 3:
            trip("1-queue", "c1-churn:" + slug,
                 "queue: same job completed %d times within an hour (restart-loop churn)" % n,
                 {"job_slug": slug, "completions_in_hour": n})
            c1.append("churn")
    checks["1-queue"] = ",".join(c1) if c1 else "ok"

# ---------- check 2: GPU tenancy is productive work ----------
waiting = []
if queue:
    for f in queue.get("pending") or []:
        if f["name"].endswith(".json"):
            waiting.append("queue:" + job_stem(f["name"]))
if needs_gpu:
    waiting += ["DepthDriver#%d" % i["number"] for i in needs_gpu]
waiting_hash = hashlib.sha1("|".join(sorted(waiting)).encode()).hexdigest()[:8]

tenant_class, tenant_id, tenant_since_age = "none", None, None
if not queue_route_ok:
    gap("2-tenancy", "the queue's job records", qerr or lqerr)
    checks["2-tenancy"] = "gap"
elif running_unreadable:
    gap("2-tenancy", "the queue's running dir (files stand, but no live job record or launcher among them)",
        "orphan output scraps only — no tenant can be named from them")
    checks["2-tenancy"] = "gap"
else:
    if running_stem:
        tenant_id = running_stem
        if job_rec and job_rec.get("issue"):
            tenant_class = "issue"
        elif re.search(r"smoke|watcher", running_stem, re.I):
            tenant_class = "smoke"
        elif re.search(r"proof|verify|baseline|audit|sweep", running_stem, re.I):
            tenant_class = "background"
        else:
            tenant_class = "other"
    elif payload and (payload.get("watcher") or {}).get("activity"):
        act = payload["watcher"]["activity"]
        tenant_class, tenant_id = "smoke", "resident-watcher"
        tenant_since_age = iso_age(act.get("since"))
    obs = state.get("tenant_obs") or []
    obs.append({"t": NOW, "class": tenant_class})
    state["tenant_obs"] = [o for o in obs if NOW - o["t"] <= 5400]
    c2 = []
    if tenant_class == "none" and waiting:
        trip("2-tenancy", "c2-idle:" + waiting_hash,
             "GPU channel idle while productive work waits",
             {"waiting": waiting[:12]})
        c2.append("idle-with-waiting")
    if waiting and tenant_class in ("smoke", "background"):
        smoke_hour = False
        if tenant_id == "resident-watcher" and tenant_since_age and tenant_since_age > 3600:
            smoke_hour = True
        trail = [o for o in state["tenant_obs"] if NOW - o["t"] <= 3900]
        if (len(trail) >= 3 and trail[0]["t"] <= NOW - 3300
                and all(o["class"] in ("smoke", "background") for o in trail)):
            smoke_hour = True
        if smoke_hour:
            trip("2-tenancy", "c2-smoke:" + waiting_hash,
                 "GPU channel held by smoke/background work for an hour while productive work waits",
                 {"tenant": tenant_id, "tenant_class": tenant_class,
                  "waiting": waiting[:12]})
            c2.append("smoke-hour")
    if running_stem and out_mtime_age is not None and out_mtime_age > 7200:
        trip("2-tenancy", "c2-stall:%s:%s" % (running_stem, int(NOW - out_mtime_age)),
             "GPU tenant running with no new output for over two hours (stall candidate)",
             {"job": running_stem,
              "title": (job_rec or {}).get("title"),
              "issue": (job_rec or {}).get("issue"),
              "last_output_age_min": int(out_mtime_age // 60),
              "out_lines": queue.get("out_lines"),
              "out_tail": (queue.get("out_tail") or "")[-1500:]})
        c2.append("stall-candidate")
    checks["2-tenancy"] = ",".join(c2) if c2 else "ok tenant=%s" % tenant_class

# ---------- checks 3-4: the studio payload ----------
if payload is None:
    gap("3-watcher", "the studio payload via the prescribed forward (127.0.0.1:28199 -> /api/studio/smoke)", payload_err)
    gap("4-flags", "the studio payload (the ledger's flag notes)", payload_err)
    checks["3-watcher"] = checks["4-flags"] = "gap"
else:
    watcher_code = ((payload.get("watcher") or {}).get("code") or "")
    main_sha = None
    try:
        main_sha = gh_json(["api", "repos/ViraXVespa/DepthDriver/commits/main"])["sha"]
    except Exception:
        rc, out, _ = run(["git", "ls-remote",
                          "https://github.com/ViraXVespa/DepthDriver.git",
                          "refs/heads/main"], timeout=60)
        if rc == 0 and out.strip():
            main_sha = out.split()[0]
    if not watcher_code or not main_sha:
        gap("3-watcher", "watcher.code / DepthDriver origin/main",
            "watcher_code=%r main=%r" % (watcher_code, main_sha))
        checks["3-watcher"] = "gap"
    elif watcher_code != main_sha:
        trip("3-watcher", "c3-stale:" + watcher_code,
             "smoke watcher substrate stale: announced checkout differs from origin/main",
             {"watcher_code": watcher_code, "origin_main": main_sha,
              "watcher_started": (payload.get("watcher") or {}).get("started")})
        checks["3-watcher"] = "stale"
    else:
        checks["3-watcher"] = "ok"
    # check 4: flag notes across every section of the payload
    notes = {}
    def walk(o):
        if isinstance(o, dict):
            if o.get("flagged") is True and "at" in o and "by" in o and "id" in o:
                notes[o["id"]] = o
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(payload)
    unresolved = []
    for n in notes.values():
        res = n.get("resolution")
        if not res or not res.get("at"):
            age = iso_age(n.get("at"))
            unresolved.append({"id": n["id"], "by": n.get("by"),
                               "at": n.get("at"),
                               "age_h": round(age / 3600, 1) if age else None})
    hers = [u for u in unresolved if u["by"] == "Vira"
            and u["age_h"] is not None and u["age_h"] > 24]
    if hers:
        trip("4-flags", "c4-herflag:" + ",".join(sorted(u["id"] for u in hers)),
             "one of Vira's own smoke flags unresolved for more than 24 hours",
             {"her_flags": hers, "unresolved_total": len(unresolved),
              "vl_unresolved": len([u for u in unresolved if u["by"] == "VL review"])})
        checks["4-flags"] = "her-flag>24h"
    else:
        checks["4-flags"] = "ok unresolved=%d hers=0" % len(unresolved)

# ---------- check 5: zero-run PRs ----------
try:
    c5 = []
    for repo in ("DepthDriver", "WhatDwellsBelow", "GameRight"):
        prs = gh_json(["pr", "list", "-R", "ViraXVespa/" + repo,
                       "--state", "open", "--json",
                       "number,title,headRefOid,createdAt", "--limit", "50"])
        for pr in prs:
            cr = gh_json(["api", "repos/ViraXVespa/%s/commits/%s/check-runs"
                          % (repo, pr["headRefOid"])])
            if cr.get("total_count", -1) == 0:
                pr_age = iso_age(pr.get("createdAt"))
                if pr_age is not None and pr_age < 1200:
                    continue  # runs not yet created for a just-opened PR
                det = gh_json(["api", "repos/ViraXVespa/%s/pulls/%d"
                               % (repo, pr["number"])])
                trip("5-pr-ci", "c5-zerorun:%s#%d" % (repo, pr["number"]),
                     "open PR with zero CI runs",
                     {"repo": repo, "pr": pr["number"], "title": pr["title"],
                      "mergeable": det.get("mergeable"),
                      "mergeable_state": det.get("mergeable_state")})
                c5.append("%s#%d" % (repo, pr["number"]))
    checks["5-pr-ci"] = ",".join(c5) if c5 else "ok"
except Exception as e:
    gap("5-pr-ci", "gh (GitHub is the record of CI state)", e)
    checks["5-pr-ci"] = "gap"

# ---------- check 6: Theoviralogy (gate scripted; stage judgment agent-run) ----------
try:
    with open(os.path.expanduser("~/workspace/theoviralogy/session-state.json")) as f:
        theo = json.load(f)
    if theo.get("active") and not theo.get("recessed"):
        trip("6-theoviralogy", "c6-covening:%s" % theo.get("session"),
             "a Covening is in flight: stage and transition judgment (agent-run half of check 6)",
             {"session": theo.get("session"),
              "updated_by": theo.get("updated_by")})
        checks["6-theoviralogy"] = "in-flight"
    else:
        checks["6-theoviralogy"] = "ok active=%s recessed=%s" % (
            theo.get("active"), theo.get("recessed"))
except Exception as e:
    gap("6-theoviralogy", "~/workspace/theoviralogy/session-state.json", e)
    checks["6-theoviralogy"] = "gap"

# ---------- dedupe + verdict ----------
present = {t["sig"] for t in trips}
fired = {s: ts for s, ts in (state.get("fired") or {}).items() if s in present}
fresh, standing = [], []
for t in trips:
    last = (state.get("fired") or {}).get(t["sig"])
    if last is None or NOW - last > REWAKE_AFTER:
        fresh.append(t)
        fired[t["sig"]] = NOW
    else:
        standing.append(t["sig"])
state["fired"] = fired
if not DRY:
    try:
        with open(STATE_PATH, "w") as f:
            json.dump(state, f)
    except Exception:
        pass

print(json.dumps({"fresh": fresh, "standing": standing, "checks": checks,
                  "cycle_at": datetime.now(timezone.utc).isoformat()}))
PY
)"

summary="$(printf '%s' "$verdict" | jq -c '{fresh: (.fresh | length), standing: (.standing | length), checks}')"
log "heartbeat-checks" "$summary"

fresh_count="$(printf '%s' "$verdict" | jq '.fresh | length')"
if [[ "$fresh_count" != "0" ]]; then
  names="$(printf '%s' "$verdict" | jq -r '[.fresh[].check] | join(", ")')"
  wake "Heartbeat checks tripped: $names" "$verdict"
else
  silent "Heartbeat checks: no new trip (standing: $(printf '%s' "$verdict" | jq -r '.standing | join(", ") // "none"'))"
fi

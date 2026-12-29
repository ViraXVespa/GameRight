"""The advisory web form (issue #1360, carried from the
demo's tools/lib/perf/web_perf.py).

Declared flows replay in a headless browser against a served
export site; each run writes its report JSON (the baseline
schema: mode, env, build_id, site, chrome, viewport, flows)
and prints its section. The form is advisory: RESULT INFO and
a passing exit by default — it informs, it does not gate. Two
things do fail a run: a flow's own `assert` breach (always),
and --strict over a WORSE baseline diff or a STUCK shot pair.

The baseline discipline carries whole: an INVALID run (the
playtester health form, below) is never saved into a
baseline; --save-baseline merges the run's flows into the
standing file; --repeat N takes the median run; the
comparison reads the per-metric threshold table — a metric
worse past both its percentage and its absolute floor is
WORSE. The demo kept release and debug baselines apart by
file name; the generalized form reads the baseline's own
`mode` field and refuses a cross-mode diff on the record
itself.

Health: the demo's playtester checks named its game's own
fields. The generalized form carries the structural checks in
code (no play result, an end condition other than the
declared one, console errors, a frame stall past the declared
bound, a time_scale other than 1) and takes the field
thresholds as declaration data: a flow's `play_expect` names
fields that must read exactly, `play_limits` names
{min, max} bounds per field.
"""
from __future__ import annotations

import statistics
import subprocess
import sys
import time
from pathlib import Path

from . import declare, env, report, weblib

# metric -> (direction, max worse %, min absolute change)
THRESHOLDS = {
    "load_ms": ("up", 40, 1500), "init_ms": ("up", 50, 1000),
    "avg_frame_ms": ("up", 30, 5), "p95_frame_ms": ("up", 40, 10),
    "long_frames": ("up", 60, 5), "heap_mb": ("up", 60, 40),
    "wasm_mem_mb": ("up", 10, 16), "transfer_mb": ("up", 5, 0.5),
    "page_errors": ("up", 0, 1), "avg_fps": ("down", 30, 3),
}


def worse_lines(base_flows: dict, cur_flows: dict, max_worse_pct: float | None = None) -> list[str]:
    out = []
    for name, cur in sorted(cur_flows.items()):
        base = base_flows.get(name)
        if not base:
            continue
        for metric, (direction, pct, floor) in THRESHOLDS.items():
            if max_worse_pct is not None:
                pct = max_worse_pct
            b, c = base.get(metric), cur.get(metric)
            if b is None or c is None:
                continue
            delta = (c - b) if direction == "up" else (b - c)
            if delta <= 0:
                continue
            rel = (delta / b * 100) if b else float("inf")
            if delta > floor and rel > pct:
                out.append("WORSE %s.%s: %s -> %s (+%s, %.0f%% over; bar %s%% / %s)"
                           % (name, metric, b, c, delta, rel, pct, floor))
    return out


def health(rep: dict, spec: dict) -> list[str]:
    """INVALID grounds for one flow's report. Structural
    checks in code; the subject's own field thresholds from
    its declaration (play_expect / play_limits)."""
    bad = []
    if spec.get("playtest"):
        play = rep.get("play")
        if not play:
            return ["no play result"]
        expect = spec.get("play_expect", {"end_cond": "interrupted playtest"})
        for field_name, want in expect.items():
            if play.get(field_name) != want:
                bad.append("%s reads %r, expected %r" % (field_name, play.get(field_name), want))
        for field_name, bounds in spec.get("play_limits", {}).items():
            value = play.get(field_name)
            if not isinstance(value, (int, float)):
                bad.append("%s missing from the play result" % field_name)
                continue
            if "min" in bounds and value < bounds["min"]:
                bad.append("%s %s under its declared floor %s" % (field_name, value, bounds["min"]))
            if "max" in bounds and value > bounds["max"]:
                bad.append("%s %s over its declared bound %s" % (field_name, value, bounds["max"]))
        if play.get("time_scale") not in (None, 1.0):
            bad.append("time_scale %s is not 1.0" % play.get("time_scale"))
        stall_bound = float(spec.get("max_stall_ms", 1500))
        stalls = [p.get("max_ms", 0) for p in rep.get("phases", {}).values()]
        if stalls and max(stalls) > stall_bound:
            bad.append("a frame stall of %.0f ms stands over the %.0f ms bound"
                       % (max(stalls), stall_bound))
    if rep.get("errors"):
        bad.append("%d console/page error(s)" % len(rep["errors"]))
    return bad


def stuck_lines(rep: dict, spec: dict) -> list[str]:
    """expect_change shot pairs whose frames barely differ are
    a stuck game wearing a running bench's clothes."""
    out = []
    for pair in spec.get("expect_change", []):
        a = weblib.shot_mean(Path(rep["shots"][pair[0]])) if pair[0] in rep.get("shots", {}) else None
        b = weblib.shot_mean(Path(rep["shots"][pair[1]])) if pair[1] in rep.get("shots", {}) else None
        if a is not None and b is not None and abs(a - b) / max(a, 1) < 0.10:
            out.append("STUCK %s: shots %s/%s barely differ (mean %.1f vs %.1f)"
                       % (rep["name"], pair[0], pair[1], a, b))
    return out


def flow_asserts(rep: dict, spec: dict) -> list[str]:
    totals = weblib.flow_totals(rep)
    out = []
    for metric, bound in spec.get("assert", {}).items():
        value = totals.get(metric)
        if value is None or value > bound:
            out.append("ASSERT %s.%s: %s over its declared max %s" % (rep["name"], metric, value, bound))
    for phase_name, bounds in spec.get("assert_phase", {}).items():
        phase = rep.get("phases", {}).get(phase_name, {})
        for metric, bound in bounds.items():
            value = phase.get(metric)
            if value is None or value > bound:
                out.append("ASSERT %s phase %s.%s: %s over its declared max %s"
                           % (rep["name"], phase_name, metric, value, bound))
    return out


def median_report(reps: list[dict]) -> dict:
    if len(reps) == 1:
        return reps[0]
    keys = reps[0].keys()
    out: dict = {}
    for key in keys:
        vals = [r.get(key) for r in reps]
        if all(isinstance(v, (int, float)) for v in vals):
            out[key] = statistics.median(vals)
        elif key == "phases":
            names = vals[0].keys()
            out[key] = {}
            for pname in names:
                stats = {}
                for skey in vals[0][pname]:
                    sv = [v[pname].get(skey) for v in vals]
                    stats[skey] = statistics.median(sv) if all(
                        isinstance(x, (int, float)) for x in sv) else sv[0]
                out[key] = {**out[key], pname: stats}
        else:
            out[key] = vals[0]
    return out


def serve_site(site: Path, port: int) -> subprocess.Popen:
    return subprocess.Popen(
        [sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1",
         "--directory", str(site)],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def run(root: Path, decl: dict, flow_names: list[str], site_arg: str = "",
        save_baseline: str = "", diff_baseline: str = "", repeat: int = 1,
        strict: bool = False, max_worse_pct: float | None = None,
        release_ref: bool = False, viewport: tuple[int, int] = (1280, 720),
        mbps: float = 0.0) -> tuple[list[str], str, dict]:
    missing = weblib.playwright_missing()
    if missing:
        return [missing], "FAIL", {"found": 0}
    browser = weblib.find_browser()
    if browser is None:
        return ["bench web: no Edge/Chrome/Chromium stands on this machine"], "FAIL", {"found": 0}
    boot_steps, named = declare.flows(decl)
    names = flow_names or sorted(named)
    for name in names:
        if name not in named:
            return ["bench web: the declaration names no flow %r" % name], "FAIL", {"found": 0}
    site_dir = (root / site_arg).resolve() if site_arg else (root / "_out" / "web")
    if not (site_dir / "index.html").exists():
        return ["bench web: no export site at %s (index.html missing) — export the web "
                "build first (bench frame --leg web exports its subject's, or ship's "
                "export)" % site_dir], "FAIL", {"found": 0}
    shell = declare.shell(decl)
    boot_id = str(shell.get("boot_id", "wdb-boot"))
    music_global = str(shell.get("music_global", "wdbMusic"))
    port = 8973
    server = serve_site(site_dir, port)
    site_url = "http://127.0.0.1:%d/index.html" % port
    log_dir = report.begin_run(root, "web-perf")
    lines: list[str] = []
    fails: list[str] = []
    reports: dict[str, dict] = {}
    totals: dict[str, dict] = {}
    try:
        from playwright.sync_api import sync_playwright

        for name in names:
            spec = named[name]
            reps = []
            for _ in range(max(1, repeat)):
                with sync_playwright() as pw:
                    launched = pw.chromium.launch(
                        executable_path=str(browser), headless=True, args=weblib.UNCAP)
                    context = launched.new_context(viewport={"width": viewport[0], "height": viewport[1]})
                    if mbps or spec.get("mbps"):
                        rate = (mbps or float(spec["mbps"])) * 125000
                        cdp = context.new_cdp_session(context.new_page())
                        cdp.send("Network.emulateNetworkConditions",
                                 {"offline": False, "latency": 0,
                                  "downloadThroughput": rate, "uploadThroughput": rate})
                    page = context.new_page()
                    sizes: dict[str, int] = {}
                    page.on("response", lambda r: sizes.__setitem__(
                        r.url, len(r.body()) if r.ok else 0) if r.request.resource_type in
                        ("document", "script", "wasm") else None)
                    page.add_init_script("window.__wpBootId = %r; window.__wpMusicGlobal = %r;"
                                         % (boot_id, music_global))
                    page.add_init_script(weblib.INIT)
                    page.goto(site_url)
                    page.wait_for_timeout(300)
                    rep = weblib.run_flow(page, name, spec, site_url,
                                          log_dir / "shots", boot_steps)
                    rep["transfer_mb"] = round(sum(sizes.values()) / 1048576, 2) if sizes else None
                    reps.append(rep)
                    launched.close()
            rep = median_report(reps)
            reports[name] = rep
            totals[name] = weblib.flow_totals(rep)
            bad = health(rep, spec)
            if bad:
                lines.append("INVALID %s: %s" % (name, "; ".join(bad)))
                rep["invalid"] = bad
            for line in stuck_lines(rep, spec):
                lines.append(line)
                if strict:
                    fails.append(line)
            for line in flow_asserts(rep, spec):
                lines.append(line)
                fails.append(line)
            lines.append("flow %s: load=%s init=%s avg_frame=%s p95=%s fps=%s long=%s heap=%s errors=%s"
                         % (name, rep.get("load_ms"), rep.get("init_ms"),
                            totals[name]["avg_frame_ms"], totals[name]["p95_frame_ms"],
                            totals[name]["avg_fps"], totals[name]["long_frames"],
                            rep.get("heap_mb"), len(rep.get("errors", []))))
    finally:
        server.terminate()
    stamp = time.strftime("%Y%m%d-%H%M%S")
    mode = "release-ref" if release_ref else "debug"
    document = {"mode": mode, "env": env.env_line(str(decl.get("machine", "")),
                                                  browser=browser.name, headless=True),
                "build_id": stamp, "site": str(site_dir),
                "chrome": browser.name, "viewport": list(viewport), "flows": totals,
                "reports": reports}
    out_path = log_dir / ("report-%s.json" % stamp)
    weblib.dump_json(document, out_path)
    lines.append("report: %s" % out_path)
    if save_baseline:
        target = root / save_baseline
        if any(r.get("invalid") for r in reports.values()):
            lines.append("baseline NOT saved: an INVALID run never enters a baseline")
        else:
            merged = {"mode": mode, "flows": {}}
            if target.exists():
                import json as _json
                merged = _json.loads(target.read_text(encoding="utf-8"))
                if merged.get("mode") != mode:
                    lines.append("baseline NOT saved: %s is a %s baseline; this run is %s — "
                                 "release and debug baselines are never merged"
                                 % (target, merged.get("mode"), mode))
                    merged = None
            if merged is not None:
                merged["flows"].update(totals)
                merged["env"] = document["env"]
                weblib.dump_json(merged, target)
                lines.append("baseline saved: %s (%d flows)" % (target, len(merged["flows"])))
    if diff_baseline:
        import json as _json
        base_path = root / diff_baseline
        base = _json.loads(base_path.read_text(encoding="utf-8"))
        if base.get("mode") != mode:
            lines.append("WORSE refused: baseline %s is mode %s, this run is %s — release "
                         "and debug runs are never compared" % (base_path, base.get("mode"), mode))
            fails.append("cross-mode baseline diff refused")
        else:
            worse = worse_lines(base.get("flows", {}), totals, max_worse_pct)
            lines.extend(worse or ["no metric worse past its bar against %s" % base_path])
            if worse and strict:
                fails.extend(worse)
    for fail in fails:
        lines.append("FAIL " + fail)
    report.finish_run(log_dir, lines)
    return lines, ("FAIL" if fails else "INFO"), {"found": 0 if fails else 1,
                                                  "flows": len(reports), "report": str(out_path)}

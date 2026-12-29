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

import subprocess
import sys
import time
from pathlib import Path

from . import declare, env, report, weblib
from .webbase import flow_asserts, health, median_report, stuck_lines, worse_lines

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

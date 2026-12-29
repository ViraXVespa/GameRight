"""The bars form (issue #1360, carried from the demo's
tools/lib/perf/load_bars.py).

Two progress bars measured against time: the web shell's
landing bar and the game's own loader bar, sampled every
40 ms — cold (cache empty, the network throttled to the
declared rate) then cached, on one browser profile. A run
flags a label reading 100% while its fill stands under 99%,
a fill going backwards, and the longest frozen gap. The
record is a JSON under the run's log dir; the PNG chart
stands where Pillow does (a declared optional dependency).

The demo named its own shell's element ids, its boot query
and its trace prefix in code; the generalized form takes
them from the declaration's `bars` section. The desktop
variant (the game run twice, cold caches then warm, its bar
read from the game's own window) rides the same sampling
over the game's DOM-free surface — the demo read it through
the same shell elements in its exported desktop web view;
here the desktop variant is the cold/warm pair over the
served shell, stated plainly in the record.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

from . import declare, report, web, weblib

SAMPLE_JS = """
(ids) => {
  const g = (id) => document.getElementById(id);
  const fill = g(ids.fill), track = g(ids.track), pct = g(ids.pct), st = g(ids.status);
  let ratio = null;
  if (fill && track && track.clientWidth) {
    ratio = fill.getBoundingClientRect().width / track.getBoundingClientRect().width;
  } else if (fill && fill.style && fill.style.width && String(fill.style.width).includes('%')) {
    ratio = parseFloat(fill.style.width) / 100;
  }
  const traces = (window.__wpTraces || []).slice();
  window.__wpTraces = [];
  return {ratio: ratio, pct: pct ? pct.textContent.trim() : null,
          status: st ? st.textContent.trim() : null, traces: traces,
          bootGone: !g(ids.boot)};
}
"""


def judge(samples: list[dict]) -> list[str]:
    """The form's three checks over one bar's samples."""
    out = []
    prev = None
    frozen = 0.0
    last_change_t = None
    for s in samples:
        ratio = s.get("ratio")
        if ratio is None:
            continue
        pct = (s.get("pct") or "").rstrip("%")
        if pct == "100" and ratio < 0.99:
            out.append("the label reads 100%% while the fill stands at %.0f%% (t=%.2fs)"
                       % (ratio * 100, s["t"]))
        if prev is not None and ratio < prev - 0.001:
            out.append("the fill went backwards: %.3f -> %.3f (t=%.2fs)" % (prev, ratio, s["t"]))
        if prev is not None and abs(ratio - prev) < 0.0005:
            if last_change_t is not None:
                frozen = max(frozen, s["t"] - last_change_t)
        else:
            last_change_t = s["t"]
        prev = ratio
    if frozen > 0.6:
        out.append("the longest frozen gap is %.2f s (over the 0.6 s bound)" % frozen)
    return out


def sample_bar(page, ids: dict, seconds: float) -> list[dict]:
    samples = []
    t0 = time.time()
    while time.time() - t0 < seconds:
        got = page.evaluate(SAMPLE_JS, ids)
        got["t"] = round(time.time() - t0, 3)
        samples.append(got)
        if got.get("bootGone") and got.get("ratio") is not None and got["ratio"] >= 0.999:
            break
        time.sleep(0.04)
    return samples


def chart(path: Path, cold: list[dict], cached: list[dict]) -> bool:
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return False
    img = Image.new("RGB", (900, 300), "white")
    draw = ImageDraw.Draw(img)
    for samples, colour, dy in ((cold, (30, 90, 200), 0), (cached, (30, 160, 60), 150)):
        for s in samples:
            if s.get("ratio") is None:
                continue
            x = 20 + min(840, int(s["t"] * 40))
            y = 130 + dy - int(s["ratio"] * 110)
            draw.ellipse([x - 2, y - 2, x + 2, y + 2], fill=colour)
    img.save(path)
    return True


def run(root: Path, decl: dict, site_arg: str = "", mbps: float = 3.0,
        seconds: float = 30.0, tag: str = "") -> tuple[list[str], str, dict]:
    missing = weblib.playwright_missing()
    if missing:
        return [missing], "FAIL", {"found": 0}
    browser = weblib.find_browser()
    if browser is None:
        return ["bench bars: no Edge/Chrome/Chromium stands on this machine"], "FAIL", {"found": 0}
    bars = declare.section(decl, "bars")
    ids = {"fill": str(bars.get("fill_id", "")), "track": str(bars.get("track_id", "")),
           "pct": str(bars.get("pct_id", "")), "status": str(bars.get("status_id", "")),
           "boot": str(bars.get("boot_id", ""))}
    if not ids["fill"] or not ids["boot"]:
        return ["bench bars: the declaration's bars section names no fill_id / boot_id — "
                "the shell's element ids are the consumer's to declare"], "FAIL", {"found": 0}
    site_dir = (root / site_arg).resolve() if site_arg else (root / "_out" / "web")
    if not (site_dir / "index.html").exists():
        return ["bench bars: no export site at %s (index.html missing)" % site_dir], "FAIL", {"found": 0}
    trace = str(bars.get("trace", "LOADTRACE"))
    boot_query = str(bars.get("boot_query", ""))
    log_dir = report.begin_run(root, "load-bars")
    server = web.serve_site(site_dir, 8975)
    url = "http://127.0.0.1:8975/index.html" + (("?" + boot_query) if boot_query else "")
    lines: list[str] = []
    fails: list[str] = []
    record: dict = {"url": url, "mbps": mbps}
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as pw:
            launched = pw.chromium.launch(executable_path=str(browser), headless=True,
                                           args=weblib.UNCAP)
            context = launched.new_context()
            page = context.new_page()
            page.add_init_script(
                "window.__wpTraces = []; const _log = console.log.bind(console);"
                "console.log = (...a) => { const s = a.map(String).join(' ');"
                " if (s.includes(%r)) window.__wpTraces.push(s); _log(...a); };"
                % trace)
            cdp = context.new_cdp_session(page)
            rate = mbps * 125000
            cdp.send("Network.emulateNetworkConditions",
                     {"offline": False, "latency": 0, "downloadThroughput": rate,
                      "uploadThroughput": rate})
            page.goto(url)
            cold = sample_bar(page, ids, seconds)
            cdp.send("Network.emulateNetworkConditions",
                     {"offline": False, "latency": 0, "downloadThroughput": -1,
                      "uploadThroughput": -1})
            page.goto(url)
            cached = sample_bar(page, ids, seconds)
            launched.close()
    finally:
        server.terminate()
    for label, samples in (("cold", cold), ("cached", cached)):
        problems = judge(samples)
        done = next((s for s in samples if s.get("bootGone")), None)
        lines.append("bar %s: %d samples, boot gone at %s" % (
            label, len(samples), ("%.2f s" % done["t"]) if done else "never"))
        for problem in problems:
            lines.append("  FLAG " + problem)
            fails.append("%s: %s" % (label, problem))
        record[label] = samples
    out_path = log_dir / ("bars-%s.json" % (tag or time.strftime("%Y%m%d-%H%M%S")))
    out_path.write_text(json.dumps(record, indent=1), encoding="utf-8")
    lines.append("record: %s" % out_path)
    if chart(log_dir / "bars.png", cold, cached):
        lines.append("chart: %s" % (log_dir / "bars.png"))
    for fail in fails:
        lines.append("FAIL " + fail)
    report.finish_run(log_dir, lines)
    return lines, ("FAIL" if fails else "PASS"), {"found": 0 if fails else 1,
                                                  "record": str(out_path)}

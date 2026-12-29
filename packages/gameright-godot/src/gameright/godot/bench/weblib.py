"""The web form's browser machinery (issue #1360, carried
from the demo's tools/lib/perf/web_perf_lib.py).

The INIT script is injected before the page's own scripts: it
times each phase's frames (requestAnimationFrame), hooks the
WebAssembly compile entry points, samples JS heap and wasm
memory every 500 ms, captures console errors, and stamps when
LOAD completes — the boot overlay's element leaving the DOM,
its id a term of the declaration's shell section (the demo's
shell named it wdb-boot). The AUDIO probe taps the music
context through an AudioWorklet and counts starved-buffer gaps
on the audio thread itself; the context's page global is the
shell section's music_global.

UNCAP: headless Chrome paces rAF to 60 Hz, so this advisory
form launches with the frame-rate limit disabled — it measures
load and phase behaviour, not presentation. The frame form's
headed web leg refuses those same flags; each form's
discipline is its own.

The browser is the machine's own Edge or Chrome (Playwright
drives it; no browser is downloaded). Playwright is an
optional declared dependency of the toolset: its absence is a
plain-words note, never a failure of the tree.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

INIT = r"""
(() => {
  const W = window.__wp = {frames: {}, marks: {}, errors: [], wasm: [], heap: [],
    loadMs: null, phases: [], cur: null, stallDropped: 0};
  const now = () => performance.now();
  function loop(ts) {
    if (W.cur) {
      const p = W.phases[W.cur];
      if (p.last != null) {
        const dt = ts - p.last;
        if (dt > 1500) { W.stallDropped++; }
        else p.dts.push(dt);
      }
      p.last = ts;
    }
    requestAnimationFrame(loop);
  }
  requestAnimationFrame(loop);
  W.begin = (name) => {
    W.phases[name] = {dts: [], last: null, t0: now()};
    W.cur = name;
    W.marks[name + ':begin'] = now();
  };
  W.end = (name) => { W.marks[name + ':end'] = now(); if (W.cur === name) W.cur = null; };
  W.mark = (name) => { W.marks[name] = now(); };
  const cw = WebAssembly.compile, ci = WebAssembly.instantiate;
  WebAssembly.compile = function(...a) { const t = now(); return cw.apply(this, a).then(r => { W.wasm.push(['compile', now() - t]); return r; }); };
  WebAssembly.instantiate = function(...a) { const t = now(); return ci.apply(this, a).then(r => { W.wasm.push(['instantiate', now() - t]); return r; }); };
  setInterval(() => {
    const e = {t: now()};
    if (performance.memory) e.heap = performance.memory.usedJSHeapSize / 1048576;
    W.heap.push(e);
  }, 500);
  const oe = console.error;
  console.error = function(...a) { W.errors.push(a.map(String).join(' ').slice(0, 300)); return oe.apply(this, a); };
  window.addEventListener('error', (e) => W.errors.push('window: ' + String(e.message).slice(0, 300)));
  new MutationObserver(() => {
    const boot = document.getElementById(window.__wpBootId || 'wdb-boot');
    if (boot) W.seen = true;
    if (W.seen && !boot && W.loadMs == null) W.loadMs = now();
  }).observe(document.documentElement, {childList: true, subtree: true});
})();
"""

AUDIO = r"""
async () => {
  const g = window[window.__wpMusicGlobal || 'wdbMusic'];
  if (!g || !g.ctx) return {ok: false, why: 'no music context global'};
  const ctx = g.ctx;
  try {
    await ctx.audioWorklet.addModule(URL.createObjectURL(new Blob([`
      class T extends AudioWorkletProcessor {
        constructor() { super(); this.last = 0; this.gaps = 0; this.maxGap = 0; this.frames = 0;
          this.port.onmessage = (e) => { if (e.data === 'read') this.port.postMessage({gaps: this.gaps, maxGap: this.maxGap, frames: this.frames}); }; }
        process(inputs) {
          const inp = inputs[0];
          if (inp && inp[0]) {
            let silent = true;
            for (let i = 0; i < inp[0].length; i++) if (inp[0][i] !== 0) { silent = false; break; }
            if (this.last === 2 && silent) { this.gaps++; }
            this.last = silent ? (this.last === 1 ? 2 : this.last) : 1;
            if (!silent) this.last = 1;
            this.frames += inp[0].length;
          }
          return true;
        }
      }
      registerProcessor('wp-tap', T);
    `], {type: 'application/javascript'})));
    const node = new AudioWorkletNode(ctx, 'wp-tap');
    const src = ctx.createBufferSource();
    src.buffer = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate);
    src.loop = true;
    src.connect(node);
    src.start();
    return {ok: true, rate: ctx.sampleRate, state: ctx.state,
      read: () => new Promise((res) => { node.port.onmessage = (e) => res(e.data); node.port.postMessage('read'); })};
  } catch (e) { return {ok: false, why: String(e)}; }
}
"""

UNCAP = ["--disable-frame-rate-limit", "--disable-gpu-vsync", "--disable-software-rasterizer",
         "--enable-unsafe-swiftshader", "--mute-audio"]


def playwright_missing() -> str | None:
    try:
        import playwright  # noqa: F401
        return None
    except ImportError:
        return ("playwright stands missing — the web forms drive the machine's own "
                "browser through it; install the declared bench dependency "
                "(pip install playwright) and rerun")


def find_browser() -> Path | None:
    env_bin = os.environ.get("CHROME_BIN")
    if env_bin and Path(env_bin).exists():
        return Path(env_bin)
    names = []
    if sys.platform.startswith("win"):
        roots = [os.environ.get("ProgramFiles(x86)", ""), os.environ.get("ProgramFiles", ""),
                 os.environ.get("LOCALAPPDATA", "")]
        names = [str(Path(r) / "Microsoft/Edge/Application/msedge.exe") for r in roots if r]
        names += [str(Path(r) / "Google/Chrome/Application/chrome.exe") for r in roots if r]
    else:
        names = [shutil.which(n) or "" for n in
                 ("microsoft-edge", "microsoft-edge-stable", "google-chrome", "chromium", "chromium-browser")]
    for name in names:
        if name and Path(name).exists():
            return Path(name)
    return None


def phase_stats(dts: list[float]) -> dict:
    if not dts:
        return {"frames": 0}
    ds = sorted(dts)
    total = sum(ds)
    return {
        "frames": len(ds), "avg_ms": round(total / len(ds), 2),
        "avg_fps": round(1000.0 / (total / len(ds)), 1) if total else 0,
        "p50_ms": round(ds[len(ds) // 2], 2), "p95_ms": round(ds[int(len(ds) * 0.95)], 2),
        "max_ms": round(ds[-1], 2), "long_gt_50ms": sum(1 for d in ds if d > 50),
    }


def run_flow(page, name: str, spec: dict, site: str, shot_dir: Path,
             boot_steps: list[dict]) -> dict:
    """Replay one declared flow's steps against the page and
    read the sampler's report back. Step kinds: phase, wait,
    settle, key, hold, click, eval, waitplay, waitfor, shot,
    cpu, audio_reset — the demo's vocabulary, carried whole."""
    rep: dict = {"name": name}
    steps = list(spec.get("steps", []))
    if spec.get("boot"):
        steps = list(boot_steps) + steps
    query = spec.get("query", "")
    url = site + (("?" + query) if query else "")
    cpu_probe = None
    shots: dict[str, Path] = {}
    for step in steps:
        kind = step.get("do")
        if kind == "phase":
            page.evaluate("n => window.__wp.begin(n)", step["name"])
            rep.setdefault("phase_order", []).append(step["name"])
        elif kind == "wait":
            page.wait_for_timeout(int(step.get("sec", 1) * 1000))
        elif kind == "settle":
            page.evaluate("""async () => {
              const W = window.__wp; const t0 = performance.now();
              while (performance.now() - t0 < 20000) {
                const p = W.phases[W.cur]; if (!p) break;
                const d = p.dts.slice(-12);
                if (d.length >= 12 && d.every(x => x < 110)) break;
                await new Promise(r => setTimeout(r, 200));
              } }""")
        elif kind == "key":
            page.keyboard.press(step["key"])
        elif kind == "hold":
            page.keyboard.down(step["key"])
            page.wait_for_timeout(int(step.get("sec", 1) * 1000))
            page.keyboard.up(step["key"])
        elif kind == "click":
            page.mouse.click(float(step["x"]), float(step["y"]))
        elif kind == "eval":
            page.evaluate(step["js"])
        elif kind == "waitplay":
            page.wait_for_function("() => window.__wpPlayResult !== undefined",
                                   timeout=int(step.get("sec", 900)) * 1000)
        elif kind == "waitfor":
            page.wait_for_function(step["js"], timeout=int(step.get("sec", 60)) * 1000)
        elif kind == "shot":
            shot_dir.mkdir(parents=True, exist_ok=True)
            path = shot_dir / ("%s-%s.png" % (name, step["name"]))
            page.screenshot(path=str(path))
            shots[step["name"]] = path
        elif kind == "cpu":
            cpu_probe = subprocess.Popen(
                [sys.executable, "-c", "import time\nt=time.time()\nwhile time.time()-t < 20: pass"])
        elif kind == "audio_reset":
            page.evaluate(AUDIO)
    if cpu_probe is not None:
        cpu_probe.wait()
    data = page.evaluate("""() => { const W = window.__wp;
      const phases = {}; for (const k in W.phases) phases[k] = W.phases[k].dts;
      return {marks: W.marks, errors: W.errors, wasm: W.wasm, heap: W.heap,
        loadMs: W.loadMs, phases, stallDropped: W.stallDropped,
        play: window.__wpPlayResult || null}; }""")
    rep["marks"] = {k: round(v) for k, v in data["marks"].items()}
    rep["errors"] = data["errors"]
    rep["wasm_ms"] = {kind: round(sum(d for k2, d in data["wasm"] if k2 == kind))
                      for kind in ("compile", "instantiate")}
    rep["init_ms"] = round(data["marks"].get("LOAD:end", 0) - data["marks"].get("LOAD:begin", 0)) \
        if "LOAD:end" in data["marks"] else None
    rep["load_ms"] = round(data["loadMs"]) if data["loadMs"] else None
    heap = [e.get("heap") for e in data["heap"] if e.get("heap") is not None]
    rep["heap_mb"] = round(max(heap), 1) if heap else None
    rep["phases"] = {k: phase_stats(v) for k, v in data["phases"].items()}
    rep["stall_dropped"] = data["stallDropped"]
    rep["play"] = data["play"]
    rep["shots"] = {k: str(v) for k, v in shots.items()}
    return rep


def shot_mean(path: Path) -> float | None:
    try:
        from PIL import Image

        img = Image.open(path).convert("L")
        px = list(img.resize((32, 32)).getdata())
        return sum(px) / len(px)
    except Exception:
        return None


def flow_totals(rep: dict) -> dict:
    """One flow's baseline metrics, in the baseline schema's
    names (the comparison table's keys)."""
    frames = [p for p in rep.get("phases", {}).values() if p.get("frames")]
    total_frames = sum(p["frames"] for p in frames)
    if total_frames:
        avg = sum(p["avg_ms"] * p["frames"] for p in frames) / total_frames
        p95 = max(p["p95_ms"] for p in frames)
        long_frames = sum(p["long_gt_50ms"] for p in frames)
        fps = 1000.0 / avg if avg else 0
    else:
        avg = p95 = fps = 0
        long_frames = 0
    return {
        "load_ms": rep.get("load_ms"), "init_ms": rep.get("init_ms"),
        "avg_frame_ms": round(avg, 2), "p95_frame_ms": round(p95, 2),
        "avg_fps": round(fps, 1), "long_frames": long_frames,
        "heap_mb": rep.get("heap_mb"), "page_errors": len(rep.get("errors", [])),
        "transfer_mb": rep.get("transfer_mb"),
    }


def dump_json(obj, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=1, sort_keys=True), encoding="utf-8")

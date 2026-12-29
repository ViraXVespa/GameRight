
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

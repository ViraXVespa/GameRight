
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

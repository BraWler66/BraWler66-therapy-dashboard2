// The browser's half of Lumora: microphone, voices, and the sea, wind and birds.
window.Lumora = (() => {
  const Rate = 16000;
  let context, sea, last = '';
  const audio = () => {
    context ||= new AudioContext();
    if (context.state === 'suspended') context.resume().catch(() => {});
    return context;
  };
  const module = (code) => URL.createObjectURL(new Blob([code], { type: 'text/javascript' }));

  // ---------------------------------------------------------- microphone
  // The track is off unless Noor is listening, and nothing is kept once she has heard it.
  const mic = {
    state: 0, on: false, heard: [], stream: null,
    async ask() {
      if (mic.state === 1) return;
      mic.state = 0;
      try {
        mic.stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: false } });
        const c = audio();
        await c.audioWorklet.addModule(module(`registerProcessor('ear', class extends AudioWorkletProcessor {
          process(i) { if (i[0][0]) this.port.postMessage(i[0][0].slice()); return true; } })`));
        const ear = new AudioWorkletNode(c, 'ear', { numberOfOutputs: 0 }), step = c.sampleRate / Rate;
        let sum = 0, n = 0, at = 0;
        ear.port.onmessage = ({ data }) => {
          if (!mic.on) return;
          for (const v of data) {
            sum += v; n++;
            if (++at >= step) { mic.heard.push(sum / n); sum = n = 0; at -= step; }
          }
        };
        c.createMediaStreamSource(mic.stream).connect(ear);
        mic.stream.getTracks().forEach((t) => { t.enabled = false; });
        mic.state = 1;
      } catch (e) { console.info('No microphone:', e.message); mic.state = 2; }
    },
    open() { mic.heard = []; mic.on = true; audio(); mic.stream?.getTracks().forEach((t) => { t.enabled = true; }); },
    read(into) { if (mic.heard.length < into.length) return false; into.set(mic.heard.splice(0, into.length)); return true; },
    close() { mic.on = false; mic.heard = []; mic.stream?.getTracks().forEach((t) => { t.enabled = false; }); },
  };

  // ---------------------------------------------------------- voices
  const clips = {};
  let ids = 0;
  const decode = (bytes) => {
    const id = ++ids;
    clips[id] = null;
    audio().decodeAudioData(bytes).then((b) => { clips[id] = b; }, () => { clips[id] = false; });
    return id;
  };

  // ---------------------------------------------------------- the places
  // The same sums as Ambience.cs, on the browser's own sound thread
  const places = `registerProcessor('places', class extends AudioWorkletProcessor {
    constructor() {
      super();
      Object.assign(this, { level: [0,0,0,0,0], want: [0,0,0,0,0], breath: 0, dawn: 0, duck: 1, to: [0,0,1], time: 0, seed: 22222, notes: [], phase: new Float64Array(24),
        brown: 0, seaL: 0, h1: 0, h2: 0, w1: 0, w2: 0, b1: 0, b2: 0, b3: 0, pad: 0 });
      this.port.onmessage = ({ data }) => {
        if (data.length === 8) { this.want = data.slice(0, 5); this.to = data.slice(5); }
        else { if (this.notes.length >= 10) this.notes.shift(); this.notes.push({ pitch: data[0], age: data[1], level: data[2], bend: data[3], bird: data[4], side: this.side = !this.side }); }
      };
    }
    sine(i, hz) { const p = this.phase; p[i] += hz / sampleRate; if (p[i] >= 1) p[i] -= 1; return Math.sin(p[i] * 6.283185307); }
    process(_, [out]) {
      const dt = 1 / sampleRate, L = this.level, sin = Math.sin, max = Math.max, chordL = [73.42,110,146.83,220,185,277.18,369.99], lake = [55,82.41,123.47,164.81,246.94,329.63,493.88];
      for (let n = 0; n < out[0].length; n++) {
        const t = this.time += dt;
        for (let i = 0; i < 5; i++) L[i] += (this.want[i] - L[i]) * dt * 0.8;
        this.breath += (this.to[0] - this.breath) * dt * 4; this.dawn += (this.to[1] - this.dawn) * dt * 2; this.duck += (this.to[2] - this.duck) * dt * 4;
        let s = this.seed; s ^= s << 13; s ^= s >>> 17; s ^= s << 5; this.seed = s;
        const white = (s >>> 0) / 2147483648 - 1, breath = this.breath, dawn = this.dawn;
        this.brown = 0.985 * this.brown + 0.12 * white;
        const noise = this.brown + white * 0.18;
        let left = 0, right = 0;
        this.w1 += (noise - this.w1) * 0.035; this.w2 += (this.w1 - this.w2) * 0.012;
        const wind = (this.w1 - this.w2) * (0.6 + 0.4 * sin(t * 0.43));
        if (L[1] > 0.001) { left += wind * 0.05 * L[1]; right += wind * 0.05 * L[1]; }
        if (L[2] > 0.001) {
          this.seaL += (noise - this.seaL) * (0.034 + 0.066 * breath);
          this.h1 += (white - this.h1) * 0.35; this.h2 += (this.h1 - this.h2) * 0.12;
          const sea = this.seaL * (0.13 + 0.22 * breath) + (this.h1 - this.h2) * (0.010 + 0.040 * breath) + wind * 0.10, night = 0.010 * max(0, 1 - dawn * 2.2);
          left += (sea + this.sine(0, 4300) * (0.5 + 0.5 * this.sine(1, 17)) * max(0, 0.4 + 0.6 * this.sine(2, 0.28)) * night) * L[2];
          right += (sea + this.sine(3, 4720) * (0.5 + 0.5 * this.sine(4, 14)) * max(0, 0.4 + 0.6 * this.sine(5, 0.23)) * night) * L[2];
        }
        if (L[4] > 0.001) {
          this.b1 += (white - this.b1) * (0.10 + 0.05 * sin(t * 7.1 + 2 * sin(t * 3.3))); this.b2 += (this.b1 - this.b2) * 0.05; this.b3 += (noise - this.b3) * 0.02;
          const drops = (this.b1 - this.b2) * (0.7 + 0.3 * sin(t * 11.7 + 3 * sin(t * 5.1)));
          left += (drops * 0.15 + this.b3 * 0.05 + wind * 0.13) * L[4]; right += (drops * 0.13 + this.b3 * 0.05 + wind * 0.16) * L[4];
        }
        let pad = 0; const chord = L[2] + L[1] * 0.45 + L[4] * 0.35;
        for (let i = 0; i < 7; i++) {
          const swell = 0.7 + 0.3 * sin(t * (0.19 + i * 0.047) + i);
          if (chord > 0.001) pad += this.sine(6 + i, chordL[i]) * swell * chord * (i < 4 ? 0.013 : 0.012 * Math.min(1, max(0, dawn * 1.5 - 0.3)));
          if (L[3] > 0.001) pad += this.sine(13 + i, lake[i] * (1 + 0.0012 * sin(t * 0.31 + i * 2))) * swell * L[3] * 0.021 / (1 + i * 0.35);
        }
        this.pad += (pad - this.pad) * 0.25; left += this.pad; right += this.pad;
        for (const m of this.notes) {
          const age = m.age += dt;
          if (age < 0 || m.done) continue;
          let v;
          if (m.bird) {
            if (age > 0.12) { m.done = true; continue; }
            const k = age / 0.12; v = sin(6.2831853 * m.pitch * age * (1 + m.bend * k * 0.5)) * sin(Math.PI * k) * m.level;
          } else {
            if (age > 5) { m.done = true; continue; }
            const w = 6.2831853 * m.pitch * age;
            v = (sin(w) * Math.exp(-age * 1.3) + 0.35 * sin(w * 2.01) * Math.exp(-age * 2.6) + 0.12 * sin(w * 3.9) * Math.exp(-age * 5)) * Math.min(age * 60, 1) * m.level;
          }
          left += v * (m.side ? 1 : 0.55); right += v * (m.side ? 0.55 : 1);
        }
        out[0][n] = left * this.duck; if (out[1]) out[1][n] = right * this.duck;
      }
      this.notes = this.notes.filter((m) => !m.done);
      return true;
    }
  })`;
  const begin = async () => {
    sea = { port: { postMessage() {} } }; // until it is ready
    const c = audio();
    await c.audioWorklet.addModule(module(places));
    sea = new AudioWorkletNode(c, 'places', { numberOfInputs: 0, outputChannelCount: [2] });
    sea.connect(c.destination);
  };

  addEventListener('pointerdown', () => context && audio());
  return {
    entered: false, mic, clips, decode,
    // The website passes everything on to the backend, so one address serves both
    api: () => window.LUMORA_API || location.origin + '/backend',
    visitor() {
      try {
        const v = JSON.parse(localStorage.getItem('visitor') || 'null');
        return v && v.token === localStorage.getItem('auth_token') ? `${v.name}|${v.number}` : '';
      } catch { return ''; }
    },
    step(s) { if (s !== last) { last = s; document.body.dataset.step = s; } },
    subtitle(s) { const e = document.getElementById('words'); if (e) { if (s) e.textContent = s; e.classList.toggle('on', !!s); } },
    decoded: (id) => (clips[id] ? clips[id].length : clips[id] === false ? -1 : 0),
    copy(id, into) { into.set(clips[id].getChannelData(0).subarray(0, into.length)); delete clips[id]; },
    sound(levels) { if (!sea) begin().catch((e) => console.warn('No background sound:', e.message)); sea?.port.postMessage(Array.from(levels)); },
    note(n) { sea?.port.postMessage(n); },
  };
})();

import { signal } from '@/lib/scene';

/** The sea, the wind, the night and a quiet chord, all made here. Nothing is downloaded. */
export class Sound {
  private readonly ctx = new AudioContext();
  private readonly out = this.ctx.createGain();
  private readonly sea: { swell: GainNode; hiss: GainNode; tone: BiquadFilterNode };
  private readonly wind: GainNode;
  private readonly night: GainNode;
  private readonly morning: GainNode;
  private voice: AudioBufferSourceNode | null = null;
  private meter: ReturnType<typeof setInterval> | undefined;

  constructor() {
    const { ctx, out } = this;
    out.gain.value = 0;
    out.connect(ctx.destination);
    out.gain.linearRampToValueAtTime(0.9, ctx.currentTime + 5);

    const noise = this.noise();
    const swellTone = this.filter('lowpass', 420, 0.5);
    const swell = this.gain(0.1);
    noise.connect(swellTone).connect(swell).connect(out);
    const hissTone = this.filter('bandpass', 2600, 0.5);
    const hiss = this.gain(0.01);
    noise.connect(hissTone).connect(hiss).connect(out);
    this.sea = { swell, hiss, tone: swellTone };

    const windTone = this.filter('bandpass', 300, 1.4);
    this.wind = this.gain(0.03);
    this.wobble(windTone.frequency, 0.07, 120);
    noise.connect(windTone).connect(this.wind).connect(out);

    // Crickets: a high tone in short bursts
    this.night = this.gain(0);
    for (const [pitch, beat, pan] of [[4300, 17, -0.7], [4720, 14, 0.8]]) {
      const pulse = this.gain(0);
      this.wobble(pulse.gain, beat, 0.5);
      const phrase = this.gain(0.4);
      this.wobble(phrase.gain, beat / 60, 0.6);
      const side = ctx.createStereoPanner();
      side.pan.value = pan;
      this.tone(pitch).connect(pulse).connect(phrase).connect(side).connect(this.night);
    }
    this.night.connect(out);

    // D and A underneath; the F sharp arrives with the sun
    const pad = this.gain(0.055);
    const soft = this.filter('lowpass', 700, 0.3);
    pad.connect(soft).connect(out);
    this.morning = this.gain(0);
    this.morning.connect(pad);
    for (const [pitch, to] of [[73.42, pad], [110, pad], [146.83, pad], [220, pad], [185, this.morning], [277.18, this.morning], [369.99, this.morning]] as const) {
      const level = this.gain(0.3);
      this.wobble(level.gain, 0.03 + pitch / 9000, 0.16);
      for (const detune of [-5, 5]) this.tone(pitch, 'triangle', detune).connect(level);
      level.connect(to);
    }
  }

  private gain(value: number) { const g = this.ctx.createGain(); g.gain.value = value; return g; }
  private filter(type: BiquadFilterType, frequency: number, q: number) {
    const f = this.ctx.createBiquadFilter();
    f.type = type; f.frequency.value = frequency; f.Q.value = q;
    return f;
  }
  private tone(frequency: number, type: OscillatorType = 'sine', detune = 0) {
    const o = this.ctx.createOscillator();
    o.type = type; o.frequency.value = frequency; o.detune.value = detune;
    o.start();
    return o;
  }
  private wobble(param: AudioParam, speed: number, depth: number) { this.tone(speed).connect(this.gain(depth)).connect(param); }
  private noise() {
    const { ctx } = this;
    const buffer = ctx.createBuffer(2, ctx.sampleRate * 9, ctx.sampleRate);
    for (let c = 0; c < 2; c++) {
      const d = buffer.getChannelData(c);
      let low = 0;
      for (let i = 0; i < d.length; i++) {
        const white = Math.random() * 2 - 1;
        low = 0.985 * low + 0.12 * white;
        d[i] = low + white * 0.18;
      }
    }
    const source = ctx.createBufferSource();
    source.buffer = buffer;
    source.loop = true;
    source.start();
    return source;
  }

  /** Called on every frame, so the water you hear is the water you see. */
  follow(breath: number, rising: boolean, dawn: number) {
    const now = this.ctx.currentTime;
    const set = (p: AudioParam, v: number) => p.setTargetAtTime(v, now, 0.25);
    set(this.sea.swell.gain, 0.10 + 0.20 * breath);
    set(this.sea.tone.frequency, 260 + 520 * breath);
    set(this.sea.hiss.gain, rising ? 0.008 + 0.05 * breath * breath : 0.012 + 0.045 * breath);
    set(this.night.gain, 0.010 * Math.max(0, 1 - dawn * 2.2));
    set(this.morning.gain, Math.min(1, Math.max(0, dawn * 1.5 - 0.3)));
  }

  /** A lantern touches the water. */
  chime() {
    const now = this.ctx.currentTime;
    const pitch = [587.33, 659.25, 739.99, 880][Math.floor(Math.random() * 4)];
    for (const [ratio, level] of [[1, 0.05], [2.01, 0.018], [3.9, 0.006]]) {
      const o = this.ctx.createOscillator();
      const g = this.gain(0);
      o.frequency.value = pitch * ratio;
      g.gain.setValueAtTime(0, now);
      g.gain.linearRampToValueAtTime(level, now + 0.02);
      g.gain.exponentialRampToValueAtTime(0.0001, now + 3.2 / ratio);
      o.connect(g).connect(this.out);
      o.start(now);
      o.stop(now + 3.3);
    }
  }

  /** Plays a spoken reply. Its volume moves Noor. */
  async say(audio: ArrayBuffer) {
    this.quiet();
    const buffer = await this.ctx.decodeAudioData(audio);
    const source = this.ctx.createBufferSource();
    const meter = this.ctx.createAnalyser();
    meter.fftSize = 512;
    source.buffer = buffer;
    source.connect(meter).connect(this.ctx.destination);
    const samples = new Uint8Array(meter.fftSize);
    this.meter = setInterval(() => {
      meter.getByteTimeDomainData(samples);
      signal.level = Math.min(1, Math.sqrt(samples.reduce((s, v) => s + ((v - 128) / 128) ** 2, 0) / samples.length) * 4);
    }, 50);
    source.onended = () => { if (this.voice === source) this.quiet(); };
    this.voice = source;
    source.start();
  }
  quiet() {
    clearInterval(this.meter);
    const playing = this.voice;
    this.voice = null;
    playing?.stop();
    signal.level = 0;
  }

  close() {
    this.quiet();
    const { ctx, out } = this;
    out.gain.cancelScheduledValues(ctx.currentTime);
    out.gain.setTargetAtTime(0, ctx.currentTime, 0.3);
    setTimeout(() => ctx.close().catch(() => {}), 1200);
  }
}

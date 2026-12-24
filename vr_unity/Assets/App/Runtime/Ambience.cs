using UnityEngine;

namespace Lumora {
/// Sea, water, wind, birds and a quiet chord, all made here. Nothing is recorded.
[RequireComponent(typeof(AudioSource))]
public class Ambience : MonoBehaviour {
  public enum Mood { Silence, Room, Shore, Lake, Forest }
  public Mood Now = Mood.Silence;
  public float Volume = 1;
  readonly float[] level = new float[5];
  readonly float[] target = new float[5];
  float breath, dawn, duck = 1, duckTo = 1;
  volatile float breathTo, dawnTo;

  double rate;
  uint seed = 22222;
  float brown, seaL, hiss1, hiss2, wind1, wind2, brook1, brook2, brook3, padLow;
  readonly double[] phase = new double[24];
  static readonly float[] Chord = { 73.42f, 110f, 146.83f, 220f, 185f, 277.18f, 369.99f };
  static readonly float[] LakeChord = { 55f, 82.41f, 123.47f, 164.81f, 246.94f, 329.63f, 493.88f };
  double time;
  // Struck notes and birds
  struct Note { public float pitch, age, level, bend; public bool bird; }
  readonly Note[] notes = new Note[10];
  readonly object gate = new();
  float untilBird = 2, untilGlass = 5;
#if UNITY_WEBGL && !UNITY_EDITOR
  float untilSent;
  readonly float[] sent = new float[8];
#endif

  void Awake() {
    rate = AudioSettings.outputSampleRate;
    var s = GetComponent<AudioSource>();
    s.spatialBlend = 0;
    s.loop = true;
#if !UNITY_WEBGL || UNITY_EDITOR
    s.Play();
#endif
  }
  void Update() {
    for (int i = 0; i < 5; i++) target[i] = (int)Now == i ? Volume : 0;
    breathTo = World.Breath;
    dawnTo = World.Dawn;
#if UNITY_WEBGL && !UNITY_EDITOR
    // Browsers have no OnAudioFilterRead; the page makes the same sounds
    if ((untilSent -= Time.unscaledDeltaTime) < 0) {
      untilSent = 0.05f;
      target.CopyTo(sent, 0);
      sent[5] = breathTo; sent[6] = dawnTo; sent[7] = duckTo;
      Browser.LumoraSound(sent);
    }
#endif
    if (Now == Mood.Forest && (untilBird -= Time.deltaTime) < 0) {
      untilBird = Random.Range(1.8f, 6f);
      float pitch = Random.Range(2300f, 3700f);
      int n = Random.Range(2, 5);
      for (int i = 0; i < n; i++) Strike(new Note { pitch = pitch * Random.Range(0.92f, 1.1f), age = -i * Random.Range(0.13f, 0.2f), level = Random.Range(0.006f, 0.018f), bend = Random.Range(-0.25f, 0.35f), bird = true });
    }
    if (Now == Mood.Lake && (untilGlass -= Time.deltaTime) < 0) {
      untilGlass = Random.Range(4f, 9f);
      Strike(new Note { pitch = LakeChord[Random.Range(3, 7)] * 2, level = 0.022f });
    }
  }
  /// Makes room for a voice.
  public void Duck(bool on) => duckTo = on ? 0.42f : 1;
  public void Chime(int step) => Strike(new Note { pitch = new[] { 587.33f, 659.25f, 739.99f, 880f, 987.77f }[step % 5], level = 0.06f });
  void Strike(Note n) {
#if UNITY_WEBGL && !UNITY_EDITOR
    Browser.LumoraNote(n.pitch, n.age, n.level, n.bend, n.bird ? 1 : 0);
    return;
#else
    lock (gate) {
      int at = 0;
      for (int i = 0; i < notes.Length; i++) { if (notes[i].level <= 0) { at = i; break; } if (notes[i].age > notes[at].age) at = i; }
      notes[at] = n;
    }
#endif
  }

  float Sine(int i, float hz) {
    phase[i] += hz / rate;
    if (phase[i] >= 1) phase[i] -= 1;
    return Mathf.Sin((float)(phase[i] * 6.283185307));
  }
  void OnAudioFilterRead(float[] data, int channels) {
    if (rate <= 0) return;
    float dt = (float)(1 / rate);
    lock (gate)
      for (int n = 0; n < data.Length; n += channels) {
        time += dt;
        for (int i = 0; i < 5; i++) level[i] += (target[i] - level[i]) * dt * 0.8f;
        breath += (breathTo - breath) * dt * 4;
        dawn += (dawnTo - dawn) * dt * 2;
        duck += (duckTo - duck) * dt * 4;
        seed ^= seed << 13; seed ^= seed >> 17; seed ^= seed << 5;
        float white = seed / 2147483648f - 1;
        brown = 0.985f * brown + 0.12f * white;
        float noise = brown + white * 0.18f, slow = (float)time, left = 0, right = 0;

        wind1 += (noise - wind1) * 0.035f;
        wind2 += (wind1 - wind2) * 0.012f;
        float wind = (wind1 - wind2) * (0.6f + 0.4f * Mathf.Sin(slow * 0.43f));
        if (level[1] > 0.001f) { left += wind * 0.05f * level[1]; right += wind * 0.05f * level[1]; }

        if (level[2] > 0.001f) {
          seaL += (noise - seaL) * (0.034f + 0.066f * breath);
          hiss1 += (white - hiss1) * 0.35f;
          hiss2 += (hiss1 - hiss2) * 0.12f;
          float sea = seaL * (0.13f + 0.22f * breath) + (hiss1 - hiss2) * (0.010f + 0.040f * breath) + wind * 0.10f;
          float night = 0.010f * Mathf.Max(0, 1 - dawn * 2.2f);
          float cricket = Sine(0, 4300) * (0.5f + 0.5f * Sine(1, 17)) * Mathf.Max(0, 0.4f + 0.6f * Sine(2, 0.28f));
          float other = Sine(3, 4720) * (0.5f + 0.5f * Sine(4, 14)) * Mathf.Max(0, 0.4f + 0.6f * Sine(5, 0.23f));
          left += (sea + cricket * night) * level[2];
          right += (sea + other * night) * level[2];
        }
        if (level[4] > 0.001f) {
          brook1 += (white - brook1) * (0.10f + 0.05f * Mathf.Sin(slow * 7.1f + 2 * Mathf.Sin(slow * 3.3f)));
          brook2 += (brook1 - brook2) * 0.05f;
          brook3 += (noise - brook3) * 0.02f;
          float drops = (brook1 - brook2) * (0.7f + 0.3f * Mathf.Sin(slow * 11.7f + 3 * Mathf.Sin(slow * 5.1f)));
          left += (drops * 0.15f + brook3 * 0.05f + wind * 0.13f) * level[4];
          right += (drops * 0.13f + brook3 * 0.05f + wind * 0.16f) * level[4];
        }
        // A chord underneath; the bright notes arrive with the sun
        float pad = 0, chord = level[2] + level[1] * 0.45f + level[4] * 0.35f;
        for (int i = 0; i < 7; i++) {
          float swell = 0.7f + 0.3f * Mathf.Sin(slow * (0.19f + i * 0.047f) + i);
          if (chord > 0.001f) pad += Sine(6 + i, Chord[i]) * swell * chord * (i < 4 ? 0.013f : 0.012f * Mathf.Clamp01(dawn * 1.5f - 0.3f));
          if (level[3] > 0.001f) pad += Sine(13 + i, LakeChord[i] * (1 + 0.0012f * Mathf.Sin(slow * 0.31f + i * 2))) * swell * level[3] * 0.021f / (1 + i * 0.35f);
        }
        padLow += (pad - padLow) * 0.25f;
        left += padLow; right += padLow;

        for (int i = 0; i < notes.Length; i++) {
          if (notes[i].level <= 0) continue;
          float age = notes[i].age += dt;
          if (age < 0) continue;
          float v;
          if (notes[i].bird) {
            if (age > 0.12f) { notes[i].level = 0; continue; }
            float k = age / 0.12f;
            v = Mathf.Sin(6.2831853f * notes[i].pitch * age * (1 + notes[i].bend * k * 0.5f)) * Mathf.Sin(Mathf.PI * k) * notes[i].level;
          } else {
            if (age > 5) { notes[i].level = 0; continue; }
            float w = 6.2831853f * notes[i].pitch * age, on = Mathf.Min(age * 60, 1);
            v = (Mathf.Sin(w) * Mathf.Exp(-age * 1.3f) + 0.35f * Mathf.Sin(w * 2.01f) * Mathf.Exp(-age * 2.6f) + 0.12f * Mathf.Sin(w * 3.9f) * Mathf.Exp(-age * 5)) * on * notes[i].level;
          }
          bool side = i % 2 == 0;
          left += v * (side ? 1 : 0.55f);
          right += v * (side ? 0.55f : 1);
        }
        data[n] += left * duck;
        if (channels > 1) data[n + 1] += right * duck;
      }
  }
}
}

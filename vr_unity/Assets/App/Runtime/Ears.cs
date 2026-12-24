using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;
#if UNITY_ANDROID
using UnityEngine.Android;
#endif

namespace Lumora {
/// Listens until the visitor has finished a thought. No button to hold.
public class Ears : MonoBehaviour {
  const int Rate = 16000, Window = 512, Seconds = 60;
  public float Level { get; private set; }
  public bool Hearing { get; private set; } // speech has started
  public bool Finish; // set to stop waiting for silence
  public bool Allowed { get; private set; }

  public IEnumerator Ask() {
#if UNITY_ANDROID && !UNITY_EDITOR
    if (!Permission.HasUserAuthorizedPermission(Permission.Microphone)) {
      bool answered = false;
      var calls = new PermissionCallbacks();
      calls.PermissionGranted += _ => answered = true;
      calls.PermissionDenied += _ => answered = true;
      Permission.RequestUserPermission(Permission.Microphone, calls);
      for (float t = 0; !answered && t < 60; t += Time.unscaledDeltaTime) yield return null;
    }
    Allowed = Permission.HasUserAuthorizedPermission(Permission.Microphone) && Microphone.devices.Length > 0;
#elif UNITY_WEBGL && !UNITY_EDITOR
    Browser.LumoraMicAsk();
    for (float t = 0; Browser.LumoraMicState() == 0 && t < 60; t += Time.unscaledDeltaTime) yield return null;
    Allowed = Browser.LumoraMicState() == 1;
#else
    Allowed = Microphone.devices.Length > 0;
    yield break;
#endif
  }

#if UNITY_WEBGL && !UNITY_EDITOR
  int rate = Rate;
  bool Open() { Browser.LumoraMicOpen(); return true; }
  bool Next(float[] window) => Browser.LumoraMicRead(window, window.Length) == 1;
  void Close() => Browser.LumoraMicClose();
#else
  AudioClip clip;
  float[] raw;
  int read, rate;
  bool Open() {
    clip = Microphone.Start(null, true, Seconds, Rate);
    if (clip == null) return false;
    raw = new float[Window * clip.channels];
    read = 0;
    rate = clip.frequency;
    return true;
  }
  bool Next(float[] window) {
    if ((Microphone.GetPosition(null) - read + clip.samples) % clip.samples < Window) return false;
    clip.GetData(raw, read);
    for (int i = 0; i < Window; i++) window[i] = raw[i * clip.channels];
    read = (read + Window) % clip.samples;
    return true;
  }
  void Close() { Microphone.End(null); Destroy(clip); }
#endif

  /// Gives a WAV file, or null when nothing was said or keepGoing turned false.
  public IEnumerator Listen(Func<bool> keepGoing, Action<byte[]> done) {
    Hearing = Finish = false;
    if (!Open()) { done(null); yield break; }
    var window = new float[Window];
    var kept = new List<float>(); // from a second before the first word
    int voiced = 0;
    float floor = 0.004f, quiet = 0;
    while (keepGoing()) {
      yield return null;
      while (Next(window)) {
        float sum = 0;
        foreach (var v in window) sum += v * v;
        float loud = Mathf.Sqrt(sum / Window);
        Level = Mathf.Lerp(Level, Mathf.Clamp01(loud * 9), 0.4f);
        // The room's own noise, learned as it falls and slowly as it rises
        floor = loud < floor ? Mathf.Lerp(floor, loud, 0.2f) : Mathf.Lerp(floor, loud, Hearing ? 0.0008f : 0.01f);
        bool voice = loud > Mathf.Max(floor * 2.8f, 0.007f);
        voiced = voice ? voiced + 1 : Mathf.Max(0, voiced - 1);
        quiet = voice ? 0 : quiet + Window / (float)rate;
        kept.AddRange(window);
        if (!Hearing && voiced >= 5) Hearing = true;
        if (!Hearing && kept.Count > rate) kept.RemoveRange(0, kept.Count - rate);
      }
      if (Hearing && (quiet > 1.6f || kept.Count > rate * (Seconds - 5)) || Finish) break;
    }
    Close();
    Level = 0;
    bool heard = Hearing && keepGoing();
    Hearing = false;
    done(heard ? Wav(kept.ToArray(), 1, rate) : null);
  }

  public static byte[] Wav(float[] samples, int channels, int rate) {
    int frames = samples.Length / channels;
    var o = new byte[44 + frames * 2];
    void Put(int at, int value, int bytes) { for (int i = 0; i < bytes; i++) o[at + i] = (byte)(value >> (8 * i)); }
    System.Text.Encoding.ASCII.GetBytes("RIFF").CopyTo(o, 0);
    Put(4, 36 + frames * 2, 4);
    System.Text.Encoding.ASCII.GetBytes("WAVEfmt ").CopyTo(o, 8);
    Put(16, 16, 4); Put(20, 1, 2); Put(22, 1, 2); Put(24, rate, 4); Put(28, rate * 2, 4); Put(32, 2, 2); Put(34, 16, 2);
    System.Text.Encoding.ASCII.GetBytes("data").CopyTo(o, 36);
    Put(40, frames * 2, 4);
    float peak = 0.05f;
    foreach (var v in samples) peak = Mathf.Max(peak, Mathf.Abs(v));
    float gain = Mathf.Min(0.9f / peak, 8);
    for (int i = 0; i < frames; i++) Put(44 + i * 2, (short)(Mathf.Clamp(samples[i * channels] * gain, -1, 1) * 32767), 2);
    return o;
  }
}
}

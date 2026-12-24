using System.Collections;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace Lumora {
/// The doctor: speaks with her lips, looks at you, blinks, and nods while you talk.
public class Doctor : MonoBehaviour {
  public Animator body;
  public AudioSource voice;
  public SkinnedMeshRenderer[] faces;
  public string[] talks, nods, idles;
  public Transform Looking; // who she looks at
  public bool Listening, Thinking;
  public float Acting = -1; // for films: how open her mouth is, 0 to 1
  public bool Speaking => Acting < 0 ? voice.isPlaying : Acting > 0;
  public float Level { get; private set; }

  readonly Dictionary<string, List<(SkinnedMeshRenderer, int)>> shapes = new();
  readonly Dictionary<string, float> now = new(), want = new();
  readonly float[] samples = new float[512], bands = new float[256];
  float blink, untilBlink = 2, untilGesture = 1, untilGlance = 3, look = 1;
  Vector3 glance, gaze;
  Transform neck, head, leftEye, rightEye;
  // The gestures were recorded with small mouth movements; only her voice may move these
  readonly List<(Transform bone, Vector3 at, Quaternion turn, Vector3 size)> still = new();
  Vector3 neckAhead, headAhead, leftAhead, rightAhead;

  void Awake() {
    // Shape names differ between exporters, so each is found by its ending
    foreach (var name in new[] { "JawOpen", "MouthClose", "MouthFunnel", "MouthPucker", "MouthStretchLeft", "MouthStretchRight", "MouthSmileLeft", "MouthSmileRight",
      "MouthLowerDownLeft", "MouthLowerDownRight", "MouthUpperUpLeft", "MouthUpperUpRight", "EyeBlinkLeft", "EyeBlinkRight", "BrowInnerUp", "BrowDownLeft", "BrowDownRight",
      "EyeLookUpLeft", "EyeLookUpRight", "EyeSquintLeft", "EyeSquintRight", "CheekSquintLeft", "CheekSquintRight", "HeadLeft" }) {
      var found = new List<(SkinnedMeshRenderer, int)>();
      foreach (var f in faces)
        for (int i = 0; i < f.sharedMesh.blendShapeCount; i++)
          if (f.sharedMesh.GetBlendShapeName(i).Replace("_", "").EndsWith(name, System.StringComparison.OrdinalIgnoreCase)) found.Add((f, i));
      if (found.Count > 0) shapes[name] = found;
      now[name] = want[name] = 0;
    }
    // Which way each bone faces, taken before any animation has moved it
    Transform Bone(string name, out Vector3 ahead) {
      foreach (var t in body.GetComponentsInChildren<Transform>()) if (t.name == name) { ahead = Quaternion.Inverse(t.rotation) * transform.forward; return t; }
      ahead = Vector3.forward;
      return null;
    }
    foreach (var t in body.GetComponentsInChildren<Transform>())
      if (t.name.StartsWith("Bip01 ") && new[] { "Jaw", "Lip", "Mouth", "Tongue", "Caninus", "Masseter", "Cheek" }.Any(part => t.name.IndexOf(part, System.StringComparison.OrdinalIgnoreCase) >= 0))
        still.Add((t, t.localPosition, t.localRotation, t.localScale));
    neck = Bone("Bip01 Neck", out neckAhead);
    head = Bone("Bip01 Head", out headAhead);
    leftEye = Bone("Bip01 LEye", out leftAhead);
    rightEye = Bone("Bip01 REye", out rightAhead);
    gaze = Looking != null ? Looking.position : transform.position + transform.forward * 2;
  }
  public bool HasShape(string name) => shapes.ContainsKey(name);

  /// Says the clip. Without one, waits about as long as the words take to read.
  public IEnumerator Say(AudioClip clip, string words) {
    voice.Stop();
    untilGesture = 0.1f;
    if (clip == null) { yield return new WaitForSeconds(Mathf.Clamp((words ?? "").Length * 0.045f, 1.5f, 9)); yield break; }
    voice.clip = clip;
    voice.Play();
    yield return new WaitForSeconds(0.1f);
    while (voice.isPlaying) yield return null;
  }
  public void Hush() => voice.Stop();

  void Update() {
    float dt = Time.deltaTime;
    Mouth();
    // Blink: quick shut, slower open
    if ((untilBlink -= dt) < 0) { blink = 1; untilBlink = Random.Range(2.2f, 5.5f); }
    blink = Mathf.MoveTowards(blink, 0, dt * 5.5f);
    float shut = Mathf.Clamp01(1.25f * Mathf.Sin(Mathf.PI * Mathf.Clamp01(blink)));
    want["EyeBlinkLeft"] = want["EyeBlinkRight"] = shut;

    float warm = Listening ? 0.26f : 0.22f + 0.05f * Mathf.Sin(Time.time * 0.3f);
    want["MouthSmileLeft"] = want["MouthSmileRight"] = warm;
    want["CheekSquintLeft"] = want["CheekSquintRight"] = warm * 0.5f;
    want["BrowInnerUp"] = Listening ? 0.30f : Speaking ? 0.12f + Level * 0.35f : 0.20f;
    want["BrowDownLeft"] = want["BrowDownRight"] = Thinking ? 0.22f : 0;

    foreach (var pair in shapes) {
      float speed = pair.Key.StartsWith("EyeBlink") ? 60 : pair.Key.StartsWith("Jaw") || pair.Key.StartsWith("Mouth") ? 22 : 4;
      float v = now[pair.Key] = Mathf.Lerp(now[pair.Key], want[pair.Key], 1 - Mathf.Exp(-dt * speed));
      foreach (var (mesh, i) in pair.Value) mesh.SetBlendShapeWeight(i, v * 100);
    }

    if ((untilGesture -= dt) < 0) {
      if (Speaking && talks.Length > 0) { body.CrossFadeInFixedTime(talks[Random.Range(0, talks.Length)], 0.5f, 1); untilGesture = Random.Range(4f, 6.5f); }
      else if (Listening && nods.Length > 0) { body.CrossFadeInFixedTime(nods[Random.Range(0, nods.Length)], 0.5f, 1); untilGesture = Random.Range(5f, 9f); }
      else untilGesture = 0.4f;
    }
    // Eyes rest on you, with the small glances that keep a face alive
    if ((untilGlance -= dt) < 0) {
      bool away = Thinking || (!Listening && Random.value < 0.22f);
      glance = away ? transform.right * Random.Range(-0.5f, 0.5f) + Vector3.up * Random.Range(-0.35f, 0.15f) : Random.insideUnitSphere * 0.03f;
      untilGlance = away ? Random.Range(0.8f, 1.6f) : Random.Range(1.6f, 4.5f);
    }
    if (Looking != null) gaze = Vector3.Lerp(gaze, Looking.position + glance, 1 - Mathf.Exp(-dt * 7));
  }

  void Mouth() {
    float open = 0, wide = 0, round = 0;
    if (Acting >= 0) {
      open = Level = Acting;
      wide = Acting * (0.45f + 0.35f * Mathf.Sin(Time.time * 17));
      round = Acting * Mathf.Clamp01(Mathf.Sin(Time.time * 11));
    } else if (Speaking && Server.Waves.TryGetValue(voice.clip, out var wave)) {
      // Two simple filters in place of the spectrum
      float a = 0, b = 0, low = 0, mid = 0, high = 0, sum = 0;
      float ka = 1 - Mathf.Exp(-2 * Mathf.PI * 700 / voice.clip.frequency), kb = 1 - Mathf.Exp(-2 * Mathf.PI * 2400 / voice.clip.frequency);
      for (int i = 0, at = voice.timeSamples; i < 1024 && at + i < wave.Length; i++) {
        float v = wave[at + i];
        a += (v - a) * ka; b += (v - b) * kb;
        sum += v * v; low += a * a; mid += (b - a) * (b - a); high += (v - b) * (v - b);
      }
      float all = low + mid + high + 1e-6f;
      Level = Mathf.Lerp(Level, Mathf.Clamp01(Mathf.Sqrt(sum / 1024) * 5.5f), 0.6f);
      open = Level * (0.35f + 0.65f * Mathf.Clamp01(1.6f * (low + mid) / all));
      wide = Level * Mathf.Clamp01(high / all * 2.4f + mid / all * 0.8f);
      round = Level * Mathf.Clamp01((low / all - 0.62f) * 2.4f);
    } else if (Speaking) {
      voice.GetOutputData(samples, 0);
      float sum = 0;
      foreach (var s in samples) sum += s * s;
      Level = Mathf.Lerp(Level, Mathf.Clamp01(Mathf.Sqrt(sum / samples.Length) * 7), 0.6f);
      voice.GetSpectrumData(bands, 0, FFTWindow.Hanning);
      float hz = AudioSettings.outputSampleRate / 2f / bands.Length, low = 0, mid = 0, high = 0;
      for (int i = 1; i < bands.Length; i++) {
        float f = i * hz;
        if (f < 700) low += bands[i]; else if (f < 2400) mid += bands[i]; else if (f < 7500) high += bands[i];
      }
      float all = low + mid + high + 1e-5f;
      // Hiss sounds spread the lips, dark vowels round them, open vowels drop the jaw
      open = Level * (0.35f + 0.65f * Mathf.Clamp01(1.6f * (low + mid) / all));
      wide = Level * Mathf.Clamp01(high / all * 2.4f + mid / all * 0.8f);
      round = Level * Mathf.Clamp01((low / all - 0.62f) * 2.4f);
    } else Level = Mathf.MoveTowards(Level, 0, Time.deltaTime * 4);
    want["JawOpen"] = open * 0.52f;
    want["MouthFunnel"] = round * 0.55f;
    want["MouthPucker"] = round * 0.35f;
    want["MouthStretchLeft"] = want["MouthStretchRight"] = wide * 0.35f;
    want["MouthLowerDownLeft"] = want["MouthLowerDownRight"] = (open + wide) * 0.28f;
    want["MouthUpperUpLeft"] = want["MouthUpperUpRight"] = wide * 0.22f;
  }

  // After the animation: neck a little, head most of the way, eyes the rest
  void LateUpdate() {
    foreach (var (bone, at, turn, size) in still) { bone.localPosition = at; bone.localRotation = turn; bone.localScale = size; }
    look = Mathf.MoveTowards(look, Thinking ? 0.45f : 1, Time.deltaTime);
    Aim(neck, neckAhead, 0.25f, 14);
    Aim(head, headAhead, 0.70f, 24);
    Aim(leftEye, leftAhead, 1, 20);
    Aim(rightEye, rightAhead, 1, 20);
  }
  void Aim(Transform bone, Vector3 ahead, float share, float most) {
    if (bone == null || head == null) return;
    var from = bone.rotation * ahead;
    var to = gaze - (bone == neck ? head.position : bone.position);
    var turn = Quaternion.FromToRotation(from, to);
    float angle = Quaternion.Angle(Quaternion.identity, turn);
    if (angle < 0.01f) return;
    bone.rotation = Quaternion.Slerp(Quaternion.identity, turn, look * share * Mathf.Min(1, most / (angle * share))) * bone.rotation;
  }
}
}

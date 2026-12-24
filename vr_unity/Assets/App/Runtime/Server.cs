using System;
using System.Collections;
using System.Collections.Generic;
using System.Text;
using UnityEngine;
using UnityEngine.Networking;

namespace Lumora {
/// Talks to the therapy backend.
public class Server {
  [Serializable] public class Login { public string session_id, user_id, user_name, access_token; }
  [Serializable] public class Reply { public string response, transcription; public bool crisis, safe_mode, session_ended; }
  [Serializable] public class Heard { public string transcription; public bool session_ended; }
  [Serializable] public class Analysis { public string underlying_cause, conversation_summary, xai_summary; public bool fallback; }
  [Serializable] class Analysed { public Analysis analysis; }
  [Serializable] public class Offer { public bool simulation_available, crisis; public string simulation_type, available_simulation, simulation_code, reason, message; }
  [Serializable] public class Confirmed { public bool accepted; public float duration_minutes; }
  [Serializable] public class Question { public string question; public string[] choices; }
  [Serializable] class Questions { public Question[] items; }
  [Serializable] public class Result { public float final_score; public string outcome, recommendation; }
  /// What one model did in this session.
  [Serializable] public class Mind { public string step, title, model, role, engine, result; public int calls, failures; public float average_ms, confidence; }
  [Serializable] class Minded { public Mind[] models; }
  [Serializable] class Trouble { public string detail; }
  [Serializable] class Health { public Services services; }
  [Serializable] class Services { public bool whisper_api, elevenlabs_api, mistral; }

  public static string Address {
#if UNITY_WEBGL && !UNITY_EDITOR
    get => Browser.LumoraApi();
    set { }
#else
    // With the USB cable, "adb reverse tcp:8000 tcp:8000" makes this the computer
    get => PlayerPrefs.GetString("address", "http://127.0.0.1:8000");
    set { PlayerPrefs.SetString("address", value); PlayerPrefs.Save(); }
#endif
  }
  public Login Me;
  public string Error { get; private set; }
  public bool Reached { get; private set; }
  public bool CanHear { get; private set; }
  public bool CanSpeak { get; private set; }
  byte[] body;
  Dictionary<string, string> headers;
  readonly Dictionary<string, AudioClip> spoken = new();

  static string Quote(string s) {
    var b = new StringBuilder("\"");
    foreach (char c in s ?? "") b.Append(c == '"' || c == '\\' ? "\\" + c : c < ' ' ? " " : c.ToString());
    return b.Append('"').ToString();
  }
  string Json(params string[] pairs) {
    var b = new StringBuilder("{");
    if (Me != null) b.Append("\"session_id\":").Append(Quote(Me.session_id));
    for (int i = 0; i < pairs.Length; i += 2) b.Append(b.Length > 1 ? "," : "").Append(Quote(pairs[i])).Append(':').Append(pairs[i + 1]);
    return b.Append('}').ToString();
  }
  IEnumerator Send(UnityWebRequest r, int seconds) {
    Error = null;
    body = null;
    headers = null;
    using (r) {
      r.timeout = seconds;
      if (Me != null) r.SetRequestHeader("Authorization", "Bearer " + Me.access_token);
      yield return r.SendWebRequest();
      Reached = r.result != UnityWebRequest.Result.ConnectionError;
      if (r.result == UnityWebRequest.Result.Success) {
        body = r.downloadHandler.data ?? Array.Empty<byte>();
        headers = r.GetResponseHeaders();
        yield break;
      }
      string detail = null;
      try { detail = JsonUtility.FromJson<Trouble>(r.downloadHandler?.text)?.detail; } catch (ArgumentException) { }
      Error = !Reached ? "I lost the connection to the computer." : !string.IsNullOrEmpty(detail) ? detail : "Something went wrong. Please try again.";
      Debug.LogWarning($"{r.method} {r.url}: {r.responseCode} {r.error}");
    }
  }
  IEnumerator Post(string path, string json, int seconds = 60) {
    var r = new UnityWebRequest(Address + "/api/v1" + path, "POST") {
      uploadHandler = new UploadHandlerRaw(Encoding.UTF8.GetBytes(json)) { contentType = "application/json" }, downloadHandler = new DownloadHandlerBuffer(),
    };
    return Send(r, seconds);
  }
  IEnumerator Post<T>(string path, string json, Action<T> done, int seconds = 60) {
    yield return Post(path, json, seconds);
    if (Error == null) done(JsonUtility.FromJson<T>(Encoding.UTF8.GetString(body)));
  }

  public IEnumerator Check() {
    yield return Send(UnityWebRequest.Get(Address + "/health"), 8);
    if (Error != null) yield break;
    var s = JsonUtility.FromJson<Health>(Encoding.UTF8.GetString(body)).services;
    CanHear = s.whisper_api;
    CanSpeak = s.elevenlabs_api;
  }
  public IEnumerator SignIn(string name, string id) {
    Me = null;
    return Post<Login>("/user/login", Json("name", Quote(name), "user_id", Quote(id)), r => Me = r, 20);
  }
  public IEnumerator Say(string words, Action<Reply> done) => Post("/conversation/respond", Json("user_message", Quote(words)), done, 170);

  /// Speech in, words out. The server keeps them, so Say continues from here.
  public IEnumerator Hear(byte[] wav, Action<Heard> done) {
    var form = new List<IMultipartFormSection> { new MultipartFormDataSection("session_id", Me.session_id), new MultipartFormFileSection("audio", wav, "voice.wav", "audio/wav") };
    yield return Send(UnityWebRequest.Post(Address + "/api/v1/conversation/transcribe", form), 120);
    if (Error == null) done(JsonUtility.FromJson<Heard>(Encoding.UTF8.GetString(body)));
  }

  public IEnumerator Voice(string words, Action<AudioClip> done) {
    if (!CanSpeak || Me == null || string.IsNullOrEmpty(words)) { done(null); yield break; }
    if (spoken.TryGetValue(words, out var ready) && ready != null) { done(ready); yield break; }
    // Its own request, so it can run beside another call
    using var r = new UnityWebRequest(Address + "/api/v1/conversation/speak", "POST") {
      uploadHandler = new UploadHandlerRaw(Encoding.UTF8.GetBytes(Json("text", Quote(words)))) { contentType = "application/json" }, downloadHandler = new DownloadHandlerBuffer(), timeout = 90,
    };
    r.SetRequestHeader("Authorization", "Bearer " + Me.access_token);
    yield return r.SendWebRequest();
    AudioClip clip = null;
    if (r.result == UnityWebRequest.Result.Success) yield return Decode(r.downloadHandler.data, c => clip = c);
    if (clip != null) spoken[words] = clip;
    done(clip);
  }
  public void Forget() { Me = null; }

  /// The sound itself, kept in browsers, where a playing clip cannot be measured.
  public static readonly Dictionary<AudioClip, float[]> Waves = new();
#if UNITY_WEBGL && !UNITY_EDITOR
  static IEnumerator Decode(byte[] mp3, Action<AudioClip> done) {
    int id = Browser.LumoraDecode(mp3, mp3.Length), count;
    while ((count = Browser.LumoraDecoded(id)) == 0) yield return null;
    if (count < 0) { done(null); yield break; }
    int rate = Browser.LumoraDecodedRate(id);
    var wave = new float[count];
    Browser.LumoraDecodedCopy(id, wave, count);
    var clip = AudioClip.Create("Voice", count, 1, rate, false);
    clip.SetData(wave, 0);
    Waves[clip] = wave;
    done(clip);
  }
#else
  static int files;
  static IEnumerator Decode(byte[] mp3, Action<AudioClip> done) {
    // Unity only decodes MP3 from an address, so it goes through the app's own cache
    string path = System.IO.Path.Combine(Application.temporaryCachePath, $"voice{files++ % 8}.mp3");
    System.IO.File.WriteAllBytes(path, mp3);
    using (var r = UnityWebRequestMultimedia.GetAudioClip(new Uri(path).AbsoluteUri, AudioType.MPEG)) {
      yield return r.SendWebRequest();
      AudioClip clip = null;
      if (r.result == UnityWebRequest.Result.Success) clip = DownloadHandlerAudioClip.GetContent(r);
      if (clip != null) clip.LoadAudioData();
      done(clip);
    }
    System.IO.File.Delete(path);
  }
#endif

  public IEnumerator Analyse(Action<Analysis> done) {
    yield return Post("/analysis/tag-conversation", Json(), 120);
    if (Error == null) yield return Post<Analysed>("/analysis/analyze", Json(), r => done(r.analysis), 180);
  }
  public IEnumerator Select(Action<Offer> done) => Post("/simulation/select", Json(), done);
  public IEnumerator Confirm(bool yes, Action<Confirmed> done) => Post("/simulation/confirm", Json("decision", yes ? "\"OK\"" : "\"No\""), done);
  public IEnumerator Completed() => Post("/simulation/complete", Json());
  public IEnumerator Ask(Action<Question[]> done) {
    yield return Send(UnityWebRequest.Get(Address + "/api/v1/questionnaire"), 20);
    if (Error == null) done(JsonUtility.FromJson<Questions>("{\"items\":" + Encoding.UTF8.GetString(body) + "}").items);
  }
  public IEnumerator Submit(List<string> answers, Action<Result> done) => Post("/questionnaire/submit", Json("answers", "[" + string.Join(",", answers.ConvertAll(Quote)) + "]"), done);
  public IEnumerator Minds(Action<Mind[]> done) {
    yield return Send(UnityWebRequest.Get(Address + "/api/v1/analysis/models?session_id=" + UnityWebRequest.EscapeURL(Me.session_id)), 20);
    if (Error == null) done(JsonUtility.FromJson<Minded>(Encoding.UTF8.GetString(body)).models);
  }
  public IEnumerator Report() => Post("/report/generate", Json(), 90);
}
}

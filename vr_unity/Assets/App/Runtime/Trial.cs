using System.Linq;
using System;
using System.Collections;
using System.IO;
using UnityEngine;

namespace Lumora {
/// Lets the Windows version test itself: -pictures FOLDER, or -walk FOLDER to go
/// through a whole session on its own against a running backend. -film FOLDER saves
/// moving shots at 30 frames a second, for videos; add -tall for phones held upright.
public class Trial : MonoBehaviour {
  public Visit visit;
  string folder;
  int shot;

  IEnumerator Start() {
    var args = Environment.GetCommandLineArgs();
    string After(string flag) { int i = Array.IndexOf(args, flag); return i >= 0 && i + 1 < args.Length ? args[i + 1] : null; }
    if (After("-address") is { } address) Server.Address = address;
    string pictures = After("-pictures"), walk = After("-walk"), film = After("-film");
    folder = pictures ?? walk ?? film;
    if (folder == null) yield break;
    Directory.CreateDirectory(folder);
    yield return new WaitForSeconds(3);
    if (film != null) yield return Film(After("-lips"), Array.IndexOf(args, "-tall") >= 0);
    else if (pictures != null) yield return Pictures(); else yield return Walk(After("-topic"));
    Application.Quit();
  }

  IEnumerator Snap(string label, float turn = 0, float up = 0) {
    visit.Rig.Look(turn, up);
    yield return null;
    yield return new WaitForEndOfFrame();
    ScreenCapture.CaptureScreenshot(Path.Combine(folder, $"{shot++:00}-{label}.png"));
    yield return null;
    yield return null;
  }
  IEnumerator Speed(string label) {
    QualitySettings.vSyncCount = 0;
    yield return new WaitForSeconds(0.5f);
    float from = Time.realtimeSinceStartup;
    int frames = 0;
    while (Time.realtimeSinceStartup - from < 1.5f) { frames++; yield return null; }
    Debug.Log($"TRIAL {label}: {1500f / frames:0.00} ms a frame");
  }
  IEnumerator Pictures() {
    visit.Preview(null, 0);
    yield return new WaitForSeconds(2.5f);
    yield return Snap("room");
    yield return Snap("room-doctor", -4, 1);
    yield return Snap("room-left", -65);
    yield return Snap("room-right", 60);
    yield return Snap("room-down", 0, -45);
    yield return Speed("room");
    foreach (var (code, name, dawns) in new[] { ("VR_RELAXATION_001", "shore", new[] { 0.12f, 0.5f, 0.95f }), ("VR_MINDFULNESS_001", "lake", new[] { 0f }), ("VR_CBT_001", "forest", new[] { 0f }) }) {
      float from = Time.realtimeSinceStartup;
      visit.Preview(code, dawns[0]);
      yield return null;
      Debug.Log($"TRIAL {name}: {Time.realtimeSinceStartup - from:0.0} s to build");
      yield return new WaitForSeconds(3);
      foreach (var dawn in dawns) { World.Dawn = dawn; yield return Snap($"{name}-{dawn:0.0}", 0, 2); }
      if (name != "shore") { Shader.SetGlobalFloat("_Gather", 1); Shader.SetGlobalFloat("_Settle", 1); yield return Snap(name + "-end", 0, 12); }
      yield return Snap(name + "-left", -70, 5);
      yield return Snap(name + "-right", 70, 5);
      yield return Snap(name + "-up", 10, 45);
      yield return Snap(name + "-down", 0, -40);
      yield return Speed(name);
    }
  }

  // ---------------------------------------------------------------- films

  RenderTexture film;
  /// Saves so many frames, after act has placed the camera for each. k runs from 0 to 1.
  IEnumerator Roll(string name, int frames, Action<int, float> act) {
    string to = Path.Combine(folder, name);
    Directory.CreateDirectory(to);
    var page = new Texture2D(film.width, film.height, TextureFormat.RGB24, false);
    for (int i = 0; i < frames; i++) {
      act(i, i / (frames - 1f));
      yield return new WaitForEndOfFrame();
      RenderTexture.active = film;
      page.ReadPixels(new Rect(0, 0, film.width, film.height), 0, 0);
      RenderTexture.active = null;
      File.WriteAllBytes(Path.Combine(to, $"{i:0000}.jpg"), page.EncodeToJPG(94));
    }
    Destroy(page);
    Debug.Log($"TRIAL filmed {name}: {frames} frames");
  }
  static float Ease(float k) => Mathf.SmoothStep(0, 1, k);

  IEnumerator Film(string lips, bool tall) {
    Time.captureFramerate = 30;
    film = tall ? new RenderTexture(1080, 1920, 24) : new RenderTexture(1920, 1080, 24) { antiAliasing = 4 };
    visit.Rig.Camera.targetTexture = film;
    float lift = tall ? 8 : 0; // leaves the top of an upright picture free for words
    var seat = visit.Rig.transform;
    void Eye(float x, float y, float z, float turn, float up) { seat.position = new Vector3(x, y, z); visit.Rig.Look(turn, up); }

    // The doctor: she greets you, then listens
    var mouth = lips == null ? new float[0] : File.ReadAllLines(lips).Select(l => float.Parse(l, System.Globalization.CultureInfo.InvariantCulture)).ToArray();
    visit.Film(null, 0);
    visit.doctor.Hush(); // her welcome would move her lips under the film
    visit.doctor.Acting = 0;
    yield return new WaitForSeconds(2);
    yield return Roll("room", 360, (i, k) => {
      // One value a frame for the whole shot; she listens through any second of silence
      visit.doctor.Acting = i < mouth.Length ? mouth[i] : 0;
      visit.doctor.Listening = i > 60 && mouth.Skip(i).Take(30).All(m => m == 0);
      Eye(Mathf.Lerp(0.55f, 0, Ease(k)), 0.02f, Mathf.Lerp(-0.55f, 0.62f, Ease(k)), Mathf.Lerp(-9, 0, Ease(k)), 0);
    });
    visit.doctor.Acting = -1;
    if (Environment.GetCommandLineArgs().Contains("-room")) yield break;

    // Night on the shore, before anything has begun
    visit.Preview("VR_RELAXATION_001", 0);
    yield return new WaitForSeconds(3);
    yield return Roll("night", 200, (i, k) => { World.Dawn = 0.10f * k; Eye(0, 0.2f, -1.5f + 1.8f * k, 0, 5); });

    // One whole breath, with the sunrise of the whole exercise inside it
    visit.Film("VR_RELAXATION_001", 14);
    while (World.Dawn < 0.15f) yield return null;
    yield return Roll("shore", 420, (i, k) => Eye(0, 0, 0.5f * k, Mathf.Lerp(-3, 3, k), 4 + lift));
    yield return Roll("palms", 150, (i, k) => { World.Dawn = 0.9f; Eye(1.2f - 0.8f * k, 0.3f, -2, Mathf.Lerp(-42, -24, Ease(k)), 9); });

    visit.Film("VR_MINDFULNESS_001", 20);
    yield return new WaitForSeconds(3);
    yield return Roll("lake", 330, (i, k) => Eye(0, 0.1f, 0, Mathf.Lerp(-5, 3, k), Mathf.Lerp(5, 13, Ease(k)) + lift));

    visit.Film("VR_CBT_001", 120);
    while (!visit.Panel.Open) yield return null;
    yield return new WaitForSeconds(0.8f);
    Transform leaf = null;
    float turn = 0, up = -4;
    yield return Roll("forest", 360, (i, k) => {
      if (i == 45) (visit.Panel.Buttons.Find(b => b != null && b.Label.Contains("good enough")) ?? visit.Panel.Buttons[0]).Press();
      if (leaf == null && i > 45) leaf = GameObject.Find("Leaf")?.transform;
      if (leaf != null && i > 60) {
        var to = leaf.position + Vector3.up * 0.25f - visit.Rig.Head.position;
        float ease = 0.05f * Mathf.Clamp01((i - 60) / 40f);
        turn = Mathf.LerpAngle(turn, Mathf.Atan2(to.x, to.z) * Mathf.Rad2Deg * 0.8f, ease);
        up = Mathf.Lerp(up, Mathf.Atan2(to.y, new Vector2(to.x, to.z).magnitude) * Mathf.Rad2Deg * 0.75f, ease);
      }
      Eye(0, 0, 0, turn, up);
    });
  }

  /// Answers everything it is asked, and writes down what it saw.
  IEnumerator Walk(string topic) {
    PlayerPrefs.DeleteKey("name");
    PlayerPrefs.DeleteKey("id");
    string last = "", typed = "";
    float stuck = 0;
    bool ended = false;
    while (!ended && stuck < 240) {
      yield return new WaitForSeconds(0.4f);
      stuck += 0.4f;
      var board = visit.Panel;
      string now = visit.Step + "|" + board.Heading;
      if (now != last) {
        last = now;
        stuck = 0;
        Debug.Log($"TRIAL {Time.time:0} {visit.Step}: {board.Heading}");
        yield return new WaitForSeconds(0.7f);
        yield return Snap(visit.Step);
      }
      if (visit.Here != null && stuck % 20 < 0.4f) yield return Snap("exercise");
      if (!board.Open || board.Buttons.Count == 0) continue;
      Button Find(string label) => board.Buttons.Find(b => b != null && b.Label == label);
      var pick = Find("Try again") ?? Find("Go back") ?? Find("I am new here") ?? Find("Begin") ?? Find("Take me there") ?? Find("I will call now");
      if (Find("Q") != null) { pick = typed.Length < 3 ? Find("ALI"[typed.Length].ToString()) : Find("OK"); typed += "."; }
      else if (Find("See how the AI worked") != null && !curious) { curious = true; pick = Find("See how the AI worked"); }
      else if (Find("Finish") != null) { ended = true; pick = Find("Finish"); }
      else if (visit.Step == "models") { yield return new WaitForSeconds(6); yield return Snap("models"); pick = Find("Back"); }
      else if (Find("Choose words instead") != null) pick = Find("Choose words instead");
      else if (visit.Step == "talk") {
        pick = Find("I have said enough");
        if (pick == null || said < 4) pick = (topic?.Split('|').Select(Find).FirstOrDefault(b => b != null)) ?? board.Buttons[0];
        if (pick.Label != "I have said enough") said++;
      }
      pick ??= board.Buttons[0];
      yield return new WaitForSeconds(0.3f);
      if (pick != null) pick.Press();
      if (Find("Q") == null) yield return new WaitForSeconds(0.6f);
    }
    Debug.Log(ended ? "TRIAL finished" : "TRIAL STUCK at " + last);
    yield return new WaitForSeconds(2);
  }
  int said;
  bool curious;
}
}

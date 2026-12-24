using System;
using System.Collections;
using System.Collections.Generic;
using TMPro;
using UnityEngine;

namespace Lumora {
/// One whole session: the doctor listens, understands, recommends a place, you go
/// there, you come back, and she checks how you are.
public class Visit : MonoBehaviour {
  public GameObject room;
  public Doctor doctor;
  public Transform boardSpot;
  public Forest forest;
  public Light[] roomLights;
  static readonly Vector3 threadSpot = new(0.58f, 0.60f, 1.18f);
  public TMP_FontAsset font;

  public Rig Rig { get; private set; }
  public Ambience Sound { get; private set; }
  public Server Server { get; } = new();
  public bool Leaving { get; private set; }
  public int Picked { get; private set; } = -1;
  public string Step { get; private set; } = "start"; // for tests
  public Board Panel => panel;
  public Place Here { get; private set; }

  GameObject outlook;
  Board panel, caption, exit;
  Ears ears;
  Thread thread;
  Dictionary<string, Place> places;
  float started;
  AudioSource guide;
  string shownCaption;
  int spokenTurns;
  bool crisis;

  // For when there is no microphone, or no words
  static readonly string[][] Phrases = {
    new[] { "I feel anxious and I cannot relax", "Work or study is too much for me", "I feel lonely", "I feel sad most days", "I cannot sleep at night", "I am never good enough" },
    new[] { "It started a few days ago", "It has been like this for weeks", "It has been months or longer", "It comes and goes" },
    new[] { "My chest feels tight", "My thoughts keep racing", "I feel tired all the time", "I cannot focus on anything" },
    new[] { "I keep it to myself", "Someone close to me knows", "I worry what people think of me", "I want this to change" },
  };
  const int Enough = 4;

  void Awake() {
    Application.targetFrameRate = -1;
    Forest.Rocks = forest.rocks;
    World.Prepare();
    World.ClearLamps();
    World.Fade = 0;
    if (font != null) Board.Font = font;
    Rig = Rig.Create();
    ears = gameObject.AddComponent<Ears>();
    Sound = new GameObject("Ambience", typeof(AudioSource)).AddComponent<Ambience>();
    guide = new GameObject("Guide").AddComponent<AudioSource>();
    guide.spatialBlend = 0;
    doctor.Looking = Rig.Head;
    panel = Board.Create(transform, 0.86f);
    caption = Board.Create(transform, 0.80f);
    exit = Board.Create(transform, 0.40f);
    thread = Thread.Create(room.transform, 20, 200);
    var shore = new GameObject("Shore").AddComponent<Shore>();
    var lake = new GameObject("Lake").AddComponent<Lake>();
    foreach (var p in new Place[] { shore, lake, forest }) { p.transform.SetParent(transform, false); p.gameObject.SetActive(false); }
    places = new Dictionary<string, Place> { ["VR_RELAXATION_001"] = shore, ["VR_MINDFULNESS_001"] = lake, ["VR_CBT_001"] = forest };
    // Her house stands on the shore: the same sea is outside the window
    outlook = Shore.Outlook(room.transform);
  }
  void Update() {
    World.Push(started += Time.deltaTime);
    Rig.Veil.enabled = World.Fade < 0.999f;
    Rig.Veil.sharedMaterial.SetFloat("_Dark", 1 - World.Fade);
    if (room.activeSelf) {
      World.Breath = BreathGuide.At(started).full * 0.6f;
      World.Noor = room.transform.TransformPoint(threadSpot);
      thread.Level = Mathf.Max(doctor.Level, ears.Level);
      thread.Strength = Step == "models" ? 0 : 0.45f; // out of the way of the models
      thread.Width = 0.012f;
    }
  }
  void Start() => StartCoroutine(Run());
#if UNITY_WEBGL && !UNITY_EDITOR
  void LateUpdate() => Browser.LumoraStep(Step);
#endif

  IEnumerator Run() {
    EnterRoom();
#if UNITY_WEBGL && !UNITY_EDITOR
    yield return null;
    Step = "ready";
    while (Browser.LumoraEntered() == 0) yield return null; // browsers stay silent until the first press
#endif
    yield return Fade(1, 2.2f);
    while (true) yield return Session();
  }

  // ---------------------------------------------------------------- the session

  IEnumerator Session() {
    crisis = Leaving = false;
    spokenTurns = 0;
    Server.Forget();
    Mood(Thread.Form.Tangle);
    yield return Welcome();
    yield return Voice($"Hello, {First(Server.Me.user_name)}. Welcome to Lumora. I am Noor. I am an AI, not a human doctor, but I will listen to every word. Sit back. What has been on your mind?");
    yield return Talk();
    if (crisis) { yield return Crisis(); yield break; }
    if (Leaving) { yield return Goodbye(null); yield break; }

    // Understand
    Step = "analysing";
    Server.Analysis found = null;
    Server.Offer offer = null;
    doctor.Thinking = true;
    Mood(Thread.Form.Knot);
    panel.Show("Putting together everything you told me", "This can take up to a minute.", null);
    StartCoroutine(Voice("Thank you for trusting me with that. Give me a moment to put it all together."));
    yield return Must(() => Server.Analyse(r => found = r));
    yield return Must(() => Server.Select(r => offer = r));
    if (offer.crisis) { doctor.Thinking = false; crisis = true; yield return Crisis(); yield break; }
    if (!places.TryGetValue(offer.simulation_code ?? "", out var place)) place = places["VR_RELAXATION_001"];
    // Her words for the journey are fetched now, so there are no gaps later
    foreach (var line in place.Lines) StartCoroutine(Server.Voice(line, _ => { }));
    doctor.Thinking = false;
    Mood(Thread.Form.Ring);

    // Recommend
    Step = "offer";
    string cause = found.fallback || string.IsNullOrWhiteSpace(found.underlying_cause) ? "Thank you for telling me all of this." : $"Underneath it all, I think this is about {Lower(found.underlying_cause)}.";
    string advice = $"I would like to take you somewhere. {place.Title}. {place.Invitation}";
    StartCoroutine(Voice($"{cause} {advice}"));
    yield return Choose(cause, $"{advice}\n\nIt takes about two minutes, you stay seated, and you can come back at any moment.",
      new[] { "Take me there" }, "Not today, finish here", 1, "Noor recommends");
    bool go = Picked == 0;
    Hush();
    Server.Confirmed confirmed = null;
    yield return Must(() => Server.Confirm(go, r => confirmed = r));
    if (go) {
      yield return Journey(place, Mathf.Max(confirmed.duration_minutes, 1) * 60);
      yield return Must(() => Server.Completed());
      yield return CheckUp();
    } else yield return Goodbye(null);
  }

  IEnumerator Welcome() {
    Step = "welcome";
    while (true) {
      panel.Show("One moment", "Finding the way in.", null);
      yield return Server.Check();
      if (Server.Error == null) break;
#if UNITY_WEBGL && !UNITY_EDITOR
      yield return Choose("Noor is not here yet", "The computer she runs on is not answering. Please try again in a moment.", new[] { "Try again" }, null);
#else
      yield return Choose("I cannot reach the computer yet", $"Start the backend on the computer, then connect the cable or use the same Wi-Fi.\n\nLooking at {Server.Address}", new[] { "Try again", "Change the address" }, null);
      if (Picked == 1) yield return Type("The computer's address", Server.Address.Replace("http://", ""), 40, "1234567890.:", v => { if (v.Length > 3) Server.Address = "http://" + v; });
#endif
    }
    yield return ears.Ask();
    string name = PlayerPrefs.GetString("name", ""), id = PlayerPrefs.GetString("id", "");
#if UNITY_WEBGL && !UNITY_EDITOR
    // Whoever came in on the website is the same person here
    if (Browser.LumoraVisitor().Split('|') is { Length: 2 } who) (name, id) = (who[0], who[1]);
#endif
    while (true) {
      if (name != "" && id != "") {
        yield return Choose($"Welcome back, {First(name)}", "Your last sessions are kept under your number, " + id + ".", new[] { "Begin" }, "I am someone else", 1, "Lumora");
        if (Picked == 0) { panel.Show("One moment", "Noor is getting ready for you.", null); yield return Server.SignIn(name, id); if (Server.Error == null) break; yield return Choose(Server.Error, null, new[] { "Try again" }, null); }
        name = id = "";
        continue;
      }
      yield return Choose("A quiet place to be heard", "Talk with Noor. She will listen, find what is underneath, and take you somewhere that helps.\n\nNoor is an AI. She does not diagnose, and she does not replace a doctor.", new[] { "I am new here", "I have a number" }, null, 1, "Lumora");
      if (Picked == 1) yield return Type("What is your number?", "", 12, "1234567890", v => id = v);
      else id = "VR" + UnityEngine.Random.Range(100000, 999999);
      if (id == "") continue;
      yield return Type("What should I call you?", "", 24, "QWERTYUIOPASDFGHJKL ZXCVBNM", v => name = Tidy(v));
      if (name == "") { id = ""; continue; }
      panel.Show("One moment", "Noor is getting ready for you.", null);
      yield return Server.SignIn(name, id);
      if (Server.Error == null) break;
      yield return Choose(Server.Error, null, new[] { "Go back" }, null);
      name = id = "";
    }
    PlayerPrefs.SetString("name", name);
    PlayerPrefs.SetString("id", id);
    PlayerPrefs.Save();
  }

  IEnumerator Talk() {
    string said = "", answered = "What has been on your mind?";
    while (true) {
      Step = "talk";
      bool canHear = Server.CanHear && ears.Allowed;
      doctor.Listening = true;
      if (canHear) Mood(Thread.Form.Line);
      byte[] wav = null;
      string words = null;
      bool done = false, listening = true, phrases = !canHear;
      Action draw = null;
      draw = () => {
        var c = new List<Board.Choice>();
        if (phrases)
          foreach (var p in Phrases[Mathf.Min(spokenTurns, Phrases.Length - 1)]) c.Add(new Board.Choice(p, () => { words = p; listening = false; }));
        else c.Add(new Board.Choice("Choose words instead", () => { phrases = true; draw(); }));
        if (spokenTurns > 0) c.Add(new Board.Choice("I have said enough", () => { done = true; listening = false; }, spokenTurns >= Enough, true));
        else c.Add(new Board.Choice("Leave", () => { Leaving = true; listening = false; }));
        panel.Show(answered, said == "" ? canHear ? "I am listening. Just talk; I will wait until you finish." : "Choose what is closest." : $"You said: “{said}”", c, 2, canHear ? "Listening" : "Noor");
      };
      draw();
      if (canHear) yield return ears.Listen(() => listening, w => wav = w);
      while (listening && wav == null) {
        if (!canHear) { yield return null; continue; }
        yield return ears.Listen(() => listening, w => wav = w);
      }
      doctor.Listening = false;
      if (Leaving || done) yield break;

      doctor.Thinking = true;
      Mood(Thread.Form.Knot);
      panel.Show("Thinking about what you said", null, null);
      Step = "thinking";
      Server.Reply reply = null;
      if (words == null) {
        Server.Heard heard = null;
        yield return Server.Hear(wav, h => heard = h);
        if (heard != null && heard.session_ended) reply = new Server.Reply { session_ended = true };
        else if (heard != null && heard.transcription == "") { doctor.Thinking = false; answered = "I did not catch that. Say it once more?"; continue; }
        else if (heard != null) { words = heard.transcription; panel.Show("Thinking about what you said", $"“{Short(words)}”", null); }
      }
      if (words != null) yield return Server.Say(words, r => reply = r);
      doctor.Thinking = false;
      if (reply == null) { answered = Server.Error; said = ""; if (!Server.Reached) { yield return Choose(Server.Error, "Your conversation is safe.", new[] { "Try again" }, null); answered = "I am still here. Say that once more?"; } continue; }
      if (reply.session_ended) { if (spokenTurns == 0) Leaving = true; yield break; }
      spokenTurns++;
      said = Short(words);
      answered = reply.response;
      Mood(spokenTurns < 3 ? Thread.Form.Tangle : Thread.Form.Ring);
      if (reply.crisis) { crisis = true; yield break; }
      panel.Show(answered, $"You said: “{said}”", null, 1, "Noor");
      yield return Voice(answered, false);
    }
  }

  IEnumerator Journey(Place place, float seconds) {
    Step = "journey";
    panel.Hide();
    Leaving = false;
    yield return Fade(0, 1.6f);
    room.SetActive(false);
    foreach (var l in roomLights) l.enabled = false;
    Here = place;
    World.Breath = 0;
    place.Enter(this);
    Sound.Now = place.Mood;
    yield return Fade(1, 3.5f);
    // Beside you in a headset; on a screen, low in the right corner of the view
    exit.transform.position = Rig.InHeadset ? new Vector3(1.55f, 0.72f, 1.15f) : new Vector3(Mathf.Min(1.15f, 0.62f * Rig.Camera.aspect), 0.66f, 1.9f);
    Face(exit.transform);
    exit.Show("Come back at any time", null, new[] { new Board.Choice("Return to Noor", () => { Leaving = true; Picked = -1; }) });
    yield return place.Guide(seconds);
    exit.Hide();
    panel.Hide();
    Caption(null);
    if (!Leaving) yield return new WaitForSeconds(1.5f);
    guide.Stop();
    Subtitle("");
    yield return Fade(0, 2.2f);
    place.StopAllCoroutines();
    place.Exit();
    Here = null;
    Leaving = false;
    EnterRoom();
    yield return Fade(1, 2.2f);
  }

  IEnumerator CheckUp() {
    Step = "questions";
    Mood(Thread.Form.Ring);
    Server.Question[] questions = null;
    yield return Must(() => Server.Ask(q => questions = q));
    foreach (var q in questions) StartCoroutine(Server.Voice(q.question, _ => { }));
    yield return Voice("Welcome back. Take a second to arrive. I would like to check how you are now.");
    var answers = new List<string>();
    while (answers.Count < questions.Length) {
      var q = questions[answers.Count];
      Hush();
      StartCoroutine(Voice(q.question));
      yield return Choose(q.question, null, q.choices, answers.Count > 0 ? "Back" : null, 1, $"{answers.Count + 1} of {questions.Length}");
      if (Picked == q.choices.Length) answers.RemoveAt(answers.Count - 1); else answers.Add(q.choices[Picked]);
    }
    Hush();
    Server.Result result = null;
    panel.Show("One moment", "I am writing this down for you.", null);
    yield return Must(() => Server.Submit(answers, r => result = r));
    yield return Goodbye(result);
  }

  IEnumerator Goodbye(Server.Result result) {
    if (spokenTurns > 0) yield return Must(() => Server.Report());
    Step = "goodbye";
    string words = result == null ? spokenTurns > 0 ? "Thank you for sitting here with me. Come back whenever you need to." : "Come back whenever you are ready. The chair is yours."
      : result.outcome == "relieved_calm" ? "You came in with a knot, and you are leaving lighter. Keep that feeling with you."
      : result.outcome == "doctor_referral" ? "This helped less than you deserve. Please speak to a doctor or counsellor. You do not have to carry it alone."
      : "Hold on to a little of this calm. Come back whenever you need this place.";
    Mood(Thread.Form.Ring);
    StartCoroutine(Voice(words));
    string note = result != null ? $"Your calm score today is {Mathf.RoundToInt(result.final_score)} out of 100. Your report is saved." : spokenTurns > 0 ? "Your report is saved." : null;
    while (true) {
      yield return Choose(words, note, new[] { "Finish" }, spokenTurns > 0 ? "See how the AI worked" : null, 1, "Until next time", false, result?.final_score ?? -1);
      Hush();
      if (Picked == 0) yield break;
      yield return BehindIt();
      Step = "goodbye";
    }
  }

  /// The models stand around you with what each one did.
  IEnumerator BehindIt() {
    Step = "models";
    Server.Mind[] minds = null;
    yield return Must(() => Server.Minds(m => minds = m));
    panel.Hide();
    var around = Minds.Create(room.transform, minds);
    StartCoroutine(Voice("I am not one mind. I am several models working together, and this is what each of them did for you today.", false));
    Rig.Glance(0, -1, 15);
    bool back = false;
    panel.transform.position = new Vector3(0, 0.62f, 1.3f);
    Face(panel.transform);
    panel.Show("Several models, one conversation", "These are the real results and times from your session.", new[] { new Board.Choice("Back", () => back = true, true) }, 1, "Behind Noor");
    while (!back) yield return null;
    Hush();
    Destroy(around.gameObject);
    Rig.Glance(8, 0);
  }

  IEnumerator Crisis() {
    Step = "crisis";
    Mood(Thread.Form.Ring);
    StartCoroutine(Voice($"I am really glad you told me. You deserve real help from a person, right now. Please {(Rig.InHeadset ? "take off the headset and " : "")}call one of these numbers, or go to someone near you."));
    yield return Choose("Please talk to a person now",
      $"You deserve real help, and I am only an AI. {(Rig.InHeadset ? "Take off your headset and call" : "Call")} 1122 for emergency services, or the Rozan helpline on 0304 111 1741. Outside Pakistan, call your local emergency number.",
      new[] { "I will call now" }, null, 1, null, true);
    yield return Must(() => Server.Report());
    Hush();
  }

  // ---------------------------------------------------------------- pieces

  /// Shows choices and waits. Picked is the index; an extra last choice comes after the options.
  public IEnumerator Choose(string heading, string note, IReadOnlyList<string> options, string last, int columns = 1, string small = null, bool urgent = false, float score = -1) {
    int picked = -1;
    var c = new List<Board.Choice>();
    for (int i = 0; i < options.Count; i++) { int k = i; c.Add(new Board.Choice(options[i], () => picked = k, options.Count == 1, urgent)); }
    if (last != null) c.Add(new Board.Choice(last, () => picked = options.Count));
    PutPanel();
    panel.Show(heading, note, c, columns, small, urgent, score);
    while (picked < 0 && !(Here != null && Leaving)) yield return null;
    Picked = picked;
    if (Here != null) panel.Hide();
  }

  IEnumerator Type(string heading, string value, int most, string keys, Action<string> done) {
    bool finished = false;
    bool letters = keys.Contains("Q");
    void Draw() {
      var c = new List<Board.Choice>();
      foreach (char k in keys) { char key = k; c.Add(new Board.Choice(k == ' ' ? "_" : k.ToString(), () => { if (value.Length < most) value += key; Draw(); })); }
      c.Add(new Board.Choice("<", () => { if (value.Length > 0) value = value[..^1]; Draw(); }));
      c.Add(new Board.Choice("OK", () => finished = true, true));
      panel.Show(value == "" ? " " : letters ? Tidy(value) + (value.EndsWith(" ") ? " _" : "") : value, null, c, letters ? 10 : 5, heading);
    }
    PutPanel();
    Draw();
    // A real keyboard works as well
    void Typed(char k) {
      char up = char.ToUpperInvariant(k);
      if (keys.Contains(up) && value.Length < most) value += up;
      else return;
      Draw();
    }
    var board = UnityEngine.InputSystem.Keyboard.current;
    if (board != null) board.onTextInput += Typed;
    while (!finished) {
      yield return null;
      if (board == null) continue;
      // Browsers do not pass these two on as letters
      if (board.enterKey.wasPressedThisFrame || board.numpadEnterKey.wasPressedThisFrame) finished = value.Trim() != "";
      if (board.backspaceKey.wasPressedThisFrame && value.Length > 0) { value = value[..^1]; Draw(); }
    }
    if (board != null) board.onTextInput -= Typed;
    done(value.Trim());
  }

  /// Runs a step that has to succeed, offering to try again when it does not.
  IEnumerator Must(Func<IEnumerator> step) {
    while (true) {
      yield return step();
      if (Server.Error == null) yield break;
      yield return Choose(Server.Error, "Nothing you said is lost.", new[] { "Try again" }, null);
      panel.Show("One moment", null, null);
    }
  }

  /// Says something aloud, from the doctor in her room or as a guide elsewhere.
  public IEnumerator Voice(string words, bool subtitle = true) {
    int turn = Here == null ? ++speech : speech; // a guide's lines wait for each other instead
    // In her room she starts with the first sentence while the rest is still being made
    var parts = Here == null ? Sentences(words) : new List<string> { words };
    var clips = new AudioClip[parts.Count];
    int ready = 0;
    IEnumerator Fetch() {
      for (; ready < parts.Count && turn == speech; ready++) yield return Server.Voice(parts[ready], c => clips[ready] = c);
    }
    StartCoroutine(Fetch());
    for (int i = 0; i < parts.Count; i++) {
      while (ready <= i && turn == speech) yield return null;
      if (turn != speech) yield break;
      if (subtitle) Subtitle(parts[i]);
      yield return Speak(clips[i], parts[i]);
    }
    if (turn == speech) Subtitle("");
  }
  int speech;
  void Hush() { speech++; doctor.Hush(); Subtitle(""); }

  /// On a flat screen the web page writes her words along the bottom.
  static void Subtitle(string words) {
#if UNITY_WEBGL && !UNITY_EDITOR
    Browser.LumoraSubtitle(words);
#endif
  }

  static List<string> Sentences(string words) {
    var parts = new List<string>();
    foreach (var s in System.Text.RegularExpressions.Regex.Split(words.Trim(), @"(?<=[.!?])\s+")) {
      // Very short ones join the one before, so her voice keeps its flow
      if (parts.Count > 0 && (parts[^1].Length < 24 || s.Length < 14)) parts[^1] += " " + s; else parts.Add(s);
    }
    return parts;
  }

  IEnumerator Speak(AudioClip clip, string words) {
    Sound.Duck(true);
    if (Here == null) yield return doctor.Say(clip, words);
    else {
      while (guide.isPlaying) yield return null;
      if (clip != null) { guide.clip = clip; guide.volume = 0.95f; guide.Play(); while (guide.isPlaying && !Leaving) yield return null; }
      else if (silent) yield return new WaitForSeconds(0.5f);
      else { Caption(words); yield return new WaitForSeconds(Mathf.Clamp(words.Length * 0.055f, 2, 7)); Caption(null); }
    }
    Sound.Duck(false);
  }

  /// Words that float in front of you during an exercise.
  public void Caption(string words, string small = null) {
    string key = words + "|" + small;
    if (key == shownCaption) return;
    shownCaption = key;
    if (string.IsNullOrEmpty(words)) { caption.Hide(); return; }
    caption.transform.position = new Vector3(0, 0.78f, 2.1f);
    Face(caption.transform);
    caption.Large = true;
    bool count = small?.Length is 1 or 2;
    caption.Show(count ? $"{words}  {small}" : words, count || string.IsNullOrEmpty(small) ? null : small, null);
  }

  void PutPanel() {
    if (Here == null) panel.transform.SetPositionAndRotation(boardSpot.position, boardSpot.rotation);
    else { panel.transform.position = new Vector3(0, 1.02f, 1.55f); Face(panel.transform); }
  }
  void Face(Transform t) => t.rotation = Quaternion.LookRotation(t.position - new Vector3(0, Rig.EyeHeight, 0));
  void EnterRoom() {
    room.SetActive(true);
    foreach (var l in roomLights) l.enabled = true;
    World.ClearLamps();
    World.SunDir = Vector3.forward;
    World.Dawn = 0.58f;
    World.NoorGlow = 0;
    Sound.Now = Ambience.Mood.Room;
    PutPanel();
    caption.Hide();
  }
  void Mood(Thread.Form form) { thread.Shape = form; thread.Scale = form == Thread.Form.Line ? 0.13f : 0.15f; }

  IEnumerator Fade(float to, float seconds) {
    float from = World.Fade, volume = Sound.Volume;
    for (float t = 0; t < 1; t += Time.deltaTime / seconds) {
      World.Fade = Mathf.Lerp(from, to, Mathf.SmoothStep(0, 1, t));
      Sound.Volume = Mathf.Lerp(volume, Mathf.Max(to, 0.12f), t);
      yield return null;
    }
    World.Fade = to;
  }
  /// For films: runs an exercise without words, since the voice is added later.
  public void Film(string code, float seconds) {
    Preview(code, 0.12f);
    silent = true;
    if (Here != null) StartCoroutine(Here.Guide(seconds));
  }
  bool silent;

  /// For pictures: opens a place, or the room, without a session.
  public void Preview(string code, float dawn) {
    StopAllCoroutines();
    World.Fade = 1;
    panel.Hide();
    if (Here != null) { Here.StopAllCoroutines(); Here.Exit(); Here = null; }
    if (code == null) { EnterRoom(); return; }
    room.SetActive(false);
    foreach (var l in roomLights) l.enabled = false;
    Here = places[code];
    Here.Enter(this);
    World.Dawn = dawn;
  }

  static string First(string name) => (name ?? "").Split(' ')[0];
  static string Lower(string s) { s = s.Trim().TrimEnd('.'); return s.Length > 1 && char.IsLower(s[1]) ? char.ToLower(s[0]) + s[1..] : s; }
  static string Short(string s) => string.IsNullOrEmpty(s) ? "" : s.Length <= 110 ? s : s[..107].TrimEnd() + "...";
  static string Tidy(string s) => System.Globalization.CultureInfo.InvariantCulture.TextInfo.ToTitleCase(s.Trim().ToLowerInvariant());
}
}

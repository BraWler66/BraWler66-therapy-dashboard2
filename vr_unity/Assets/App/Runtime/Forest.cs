using System.Collections;
using System.Collections.Generic;
using TMPro;
using UnityEngine;

namespace Lumora {
/// CBT: put a hard thought on a leaf, and watch it go without arguing with it.
public class Forest : Place {
  [System.Serializable] public class Piece { public string name; public Mesh mesh; public Material material; public float unit = 1; }
  public Piece[] pieces;
  public Mesh[] rocks; // the scans again, centred and plain, for the other places
  public static Mesh[] Rocks;
  public Texture2D bark, barkNormal, leaves, mud, leavesNormal;

  public override string Title => "The forest stream";
  public override string Invitation => "Set your hardest thoughts on the water, and watch them leave.";
  public override Ambience.Mood Mood => Ambience.Mood.Forest;
  public override string[] Lines => new[] {
    "This is a very old forest. It has heard harder things than anything you could say.",
    "Minds make thoughts the way trees make leaves. Choose one that has been visiting you, and set it on the water.",
    "You do not have to argue with it. You had the thought. You are not the thought.",
    "There it goes. You did not push it. You only stopped holding it.",
    "Notice how it feels to watch it from here, instead of from inside it.",
    "Listen to the water for a moment. It keeps moving, whatever we put on it.",
    "The stream is clear again. The thoughts may come back one day, and you will know what to do with them.",
  };
  static readonly string[] Thoughts = {
    "I am not good enough", "Something bad will happen", "I always get it wrong", "I am alone in this", "I should be further by now",
    "Everyone is judging me", "It will never change", "I am too much for people", "I have to be perfect", "A thought I will not name",
  };
  static readonly int Settle = Shader.PropertyToID("_Settle");
  Material leafMaterial;
  Mesh leafMesh;
  Piece Get(string name) => System.Array.Find(pieces, p => p.name == name);

  protected override void Build() {
    Add(Shapes.Sky(), Make("Canopy"));
    var floor = Make("Floor");
    floor.SetTexture("_BaseMap", leaves);
    floor.SetTexture("_MudMap", mud);
    floor.SetTexture("_BumpMap", leavesNormal);
    Add(Shapes.Field("Floor", 150, 150, Shapes.Woods, 60, 45, 60, -2), floor);

    var water = new Shape();
    for (int i = 0; i <= 120; i++) {
      float x = -45 + i * 0.75f, z = Shapes.Bed(x);
      for (int k = 0; k <= 8; k++) water.Point(new Vector3(x, -0.30f, z - 1.0f + k * 0.25f), default, default, Vector3.up);
      if (i == 120) continue;
      for (int k = 0; k < 8; k++) { int a = i * 9 + k; water.Quad(a, a + 1, a + 9, a + 10); }
    }
    Add(water.Build("Stream", ownNormals: true), Make("Stream"));

    var random = new System.Random(12);
    float R(float a, float b) => a + (b - a) * (float)random.NextDouble();
    var barkMaterial = Make("Woodland");
    barkMaterial.SetTexture("_BaseMap", bark);
    barkMaterial.SetTexture("_BumpMap", barkNormal);
    barkMaterial.SetFloat("_Bump", 1.1f);
    barkMaterial.SetFloat("_Moss", 0.55f);
    var trunks = new[] { Shapes.Trunk(1, 26, 0.75f), Shapes.Trunk(2, 24, 0.5f), Shapes.Trunk(3, 22, 0.32f), Shapes.Trunk(4, 28, 1.05f) };
    var taken = new List<Vector3>();
    void Tree(float x, float z, int kind) {
      taken.Add(new Vector3(x, 0, z));
      Add(trunks[kind], barkMaterial, new Vector3(x, Shapes.Woods(x, z), z), R(0, 360));
    }
    foreach (var (x, z, kind) in new[] { (-3.1f, -5.4f, 0), (3.9f, -6.3f, 3), (-6.4f, -1.2f, 3), (5.6f, -0.7f, 0), (0.7f, -9.6f, 1), (-2.4f, 3.2f, 0), (3.0f, 4.2f, 1) }) Tree(x, z, kind);
    for (int i = 0; i < 400 && taken.Count < 78; i++) {
      float a = R(0, Mathf.PI * 2), r = 7 + 30 * Mathf.Sqrt(R(0, 1)), x = Mathf.Sin(a) * r, z = Mathf.Cos(a) * r - 2;
      if (Mathf.Abs(z - Shapes.Bed(x)) < 2.2f || taken.Exists(t => (t - new Vector3(x, 0, z)).magnitude < 2.7f)) continue;
      Tree(x, z, random.Next(4));
    }
    var boughs = new[] { Shapes.Bough(1, 1500, new Vector3(1.9f, 0.45f, 1.1f)), Shapes.Bough(2, 1500, new Vector3(1.6f, 0.6f, 1.3f)) };
    var foliage = Make("Woodland");
    foliage.SetColor("_BaseColor", new Color(0.115f, 0.20f, 0.045f));
    foliage.SetFloat("_Thin", 2.4f);
    foliage.SetFloat("_Bend", 0.4f);
    for (int i = 0; i < 46; i++) {
      float a = R(0, Mathf.PI * 2), r = R(2.6f, 17);
      Add(boughs[i % 2], foliage, new Vector3(Mathf.Sin(a) * r, R(3.4f, 9.5f), Mathf.Cos(a) * r - 1.5f), R(0, 360), R(0.9f, 1.7f));
    }

    void Scatter(string name, int count, float near, float far, float small, float large, float bank, float sink = 0) {
      var p = Get(name);
      if (p == null || p.mesh == null) { Debug.LogWarning("Missing forest piece " + name); return; }
      for (int i = 0, tries = 0; i < count && tries < count * 12; tries++) {
        float a = R(0, Mathf.PI * 2), r = Mathf.Lerp(near, far, Mathf.Sqrt(R(0, 1))), x = Mathf.Sin(a) * r, z = Mathf.Cos(a) * r - 1;
        float off = Mathf.Abs(z - Shapes.Bed(x));
        if (off < bank || new Vector2(x, z).magnitude < 1.1f) continue;
        float size = R(small, large);
        Add(p.mesh, p.material, new Vector3(x, Shapes.Woods(x, z) - sink * size, z), R(0, 360), size * p.unit, name);
        i++;
      }
    }
    Scatter("fern_02", 60, 2.0f, 6.5f, 1.1f, 2.1f, 0.95f, 0.03f);
    Scatter("fern_02", 70, 6, 17, 1.5f, 2.8f, 1.0f, 0.04f);
    Scatter("shrub_sorrel_01", 130, 1.2f, 7, 1.0f, 2.2f, 0.9f);
    Scatter("rock_07", 16, 1.7f, 12, 0.35f, 1.1f, 0.65f, 0.12f);
    Scatter("rock_09", 16, 1.7f, 12, 0.35f, 1.1f, 0.65f, 0.12f);
    Scatter("tree_stump_01", 3, 4, 9, 0.8f, 1.1f, 1.4f, 0.05f);
    // Stones along the water's edge
    foreach (float x in new[] { -4.1f, -2.6f, -1.5f, 1.3f, 2.4f, 3.7f, 5.2f }) {
      var p = Get(x > 0 ? "rock_07" : "rock_09");
      if (p?.mesh != null) Add(p.mesh, p.material, new Vector3(x, -0.42f, Shapes.Bed(x) + (random.Next(2) == 0 ? 0.85f : -0.85f)), R(0, 360), R(0.3f, 0.62f) * p.unit);
    }

    var shaft = Make("Shaft");
    for (int i = 0; i < 9; i++) {
      var o = Add(Shapes.Sheet(R(0.7f, 1.8f), 15, i * 0.37f), shaft, new Vector3(R(-7, 7), -0.5f, R(-11, -3.4f)));
      o.transform.up = Sunward;
      o.transform.Rotate(0, R(-25, 25), 0, Space.Self);
    }
    var motes = Make("Mote");
    motes.SetFloat("_Size", 0.011f);
    motes.SetFloat("_Speed", 0.35f);
    motes.SetFloat("_Strength", 0.8f);
    Add(Shapes.Motes(8, 240, new Vector3(12, 3.6f, 12), new Color(1, 0.86f, 0.45f), new Color(0.75f, 0.95f, 0.45f)), motes, new Vector3(0, 0, -2.5f));

    leafMesh = Shapes.Leaf(0.50f, 0.15f);
    leafMaterial = Make("Woodland");
    leafMaterial.SetColor("_BaseColor", new Color(0.72f, 0.30f, 0.055f));
    leafMaterial.SetFloat("_Thin", 0.7f);
  }

  static readonly Vector3 Sunward = new Vector3(0.34f, 0.78f, 0.52f).normalized;
  protected override void Arrive() {
    World.SunDir = Sunward;
    World.Breath = 0.5f;
    Shader.SetGlobalFloat(Settle, 0);
  }

  public override IEnumerator Guide(float seconds) {
    yield return Say(0);
    yield return Say(1);
    var left = new List<string>(Thoughts);
    float start = Time.time;
    int sent = 0;
    while (sent < 5 && Time.time - start < seconds && !visit.Leaving) {
      var some = left.GetRange(0, Mathf.Min(4, left.Count));
      yield return visit.Choose(sent == 0 ? "Which thought has been visiting you?" : "Is there another?", null, some, sent > 0 ? "The water is clear" : null, 2);
      if (visit.Leaving || visit.Picked < 0 || visit.Picked >= some.Count) break;
      string thought = some[visit.Picked];
      left.RemoveRange(0, some.Count);
      foreach (var other in some) if (other != thought) left.Add(other);
      StartCoroutine(Float(thought, ++sent));
      if (sent < 5) StartCoroutine(Say(1 + sent));
      float from = Settled;
      for (float k = 0; k < 9 && !visit.Leaving; k += Time.deltaTime) {
        Shader.SetGlobalFloat(Settle, Settled = Mathf.Lerp(from, sent / 5f, k / 9));
        yield return null;
      }
    }
    Shader.SetGlobalFloat(Settle, Settled = 1);
    if (!visit.Leaving) yield return Say(6);
    Settled = 0;
  }
  float Settled;

  IEnumerator Float(string thought, int number) {
    var leaf = new GameObject("Leaf");
    leaf.transform.SetParent(transform, false);
    var body = new GameObject("Body", typeof(MeshFilter), typeof(MeshRenderer));
    body.transform.SetParent(leaf.transform, false);
    body.transform.localScale = Vector3.one * 1.5f;
    body.GetComponent<MeshFilter>().sharedMesh = leafMesh;
    body.GetComponent<MeshRenderer>().sharedMaterial = leafMaterial;
    var text = Board.Text(leaf.transform, thought, 0.052f, new Color(1, 0.96f, 0.86f), 1.3f);
    text.alignment = TextAlignmentOptions.Center;
    text.transform.localPosition = new Vector3(0, 0.20f, 0);
    visit.Sound.Chime(number);
    int lamp = number % 8;
    Vector3 hand = new(0.15f, 0.95f, 0.75f);
    for (float t = 0; t < 26; t += Time.deltaTime) {
      // Down from your hand onto the water, then away with the current
      float x = Mathf.Max(0, t - 1.6f) * -0.34f;
      var water = World.Flip(new Vector3(x, -0.26f + 0.012f * Mathf.Sin(t * 2.1f), Shapes.Bed(x)));
      leaf.transform.localPosition = Vector3.Lerp(hand, water, Mathf.SmoothStep(0, 1, t / 1.8f)) + Vector3.up * (0.25f * Mathf.Sin(Mathf.PI * Mathf.Clamp01(t / 1.8f)));
      body.transform.localRotation = Quaternion.Euler(4 * Mathf.Sin(t * 1.3f), 15 + t * 7, 4 * Mathf.Cos(t * 1.7f));
      text.transform.rotation = Quaternion.LookRotation(text.transform.position - visit.Rig.Head.position);
      text.alpha = Mathf.Clamp01((15 - t) / 7);
      var p = World.Flip(leaf.transform.position);
      World.Lamps[lamp] = new Vector4(p.x, p.y + 0.12f, p.z, Mathf.Clamp01(t) * Mathf.Clamp01((24 - t) / 6) * 0.55f);
      yield return null;
    }
    World.Lamps[lamp] = new Vector4(0, -50, 0, 0);
    Destroy(leaf);
  }
}
}

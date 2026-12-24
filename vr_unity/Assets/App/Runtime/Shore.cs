using System.Collections;
using UnityEngine;

namespace Lumora {
/// Relaxation: the sea breathes with you while the sun comes up.
public class Shore : Place {
  public override string Title => "The shore before sunrise";
  public override string Invitation => "Breathe with the sea while the sun comes up.";
  public override Ambience.Mood Mood => Ambience.Mood.Shore;
  public override string[] Lines => new[] {
    "You made it to the shore. Let your shoulders drop. There is nothing you have to do here.",
    "The sea is going to breathe with you. As the ring opens, breathe in. As it closes, let it all out.",
    "That is it. Slower on the way out than on the way in.",
    "Now listen. A wave is coming in. Hear it reach the sand, and hear it slide back. Let your jaw and your hands go soft with it.",
    "If a thought comes, let it be another wave. It rises, and it goes.",
    "Look at the horizon. The light is coming on its own. You did not have to push it.",
    "One more breath, all the way out. Remember how this feels. You can come back to it.",
  };
  Thread noor;

  /// Sky, sand and sea only, to be seen through a window.
  public static GameObject Outlook(Transform parent) {
    var o = new GameObject("Outlook");
    o.transform.SetParent(parent, false);
    void Put(Mesh mesh, string shader) {
      var part = new GameObject(mesh.name, typeof(MeshFilter), typeof(MeshRenderer));
      part.transform.SetParent(o.transform, false);
      part.GetComponent<MeshFilter>().sharedMesh = mesh;
      part.GetComponent<MeshRenderer>().sharedMaterial = Make(shader);
    }
    Put(Shapes.Sky(), "Sky");
    // Starts beyond the terrace, and lower, so nothing comes through the floor
    Put(Shapes.Field("Sand", 60, 60, (x, z) => Mathf.Min(Shapes.Cove(x, z), -0.22f), 200, 3, 26, -8.2f), "Sand");
    Put(Shapes.Field("Sea", 90, 100, (_, _) => -0.5f, 900, 1, 900, -8), "Sea");
    Put(Shapes.Islands(), "Plant");
    return o;
  }

  protected override void Build() {
    Add(Shapes.Sky(), Make("Sky"));
    Add(Shapes.Field("Sand", 150, 170, Shapes.Cove, 320, 120, 60, -1), Make("Sand"));
    Add(Shapes.Field("Sea", 170, 190, (_, _) => -0.5f, 900, 14, 900, -5), Make("Sea"));
    var plant = Make("Plant");
    Add(Shapes.Islands(), plant);
    var palms = new[] { Shapes.Palm(3, 6.4f, 2.2f), Shapes.Palm(11, 7.6f, 1.5f), Shapes.Palm(23, 5.2f, 2.8f) };
    foreach (var (x, z, turn, kind) in new[] { (-6.2f, -1.6f, 20f, 0), (-8.8f, 1.8f, -30f, 1), (7.4f, -0.8f, 165f, 2), (9.8f, 3.2f, 200f, 1), (-12f, 5f, 60f, 2), (13f, 7f, 140f, 0), (-4f, 11f, 10f, 1), (5f, 12f, 190f, 0) })
      Add(palms[kind], plant, new Vector3(x, Shapes.Cove(x, z) - 0.05f, z), turn);
    var random = new System.Random(5);
    float R(float a, float b) => a + (b - a) * (float)random.NextDouble();
    var tufts = new[] { Shapes.Grass(1), Shapes.Grass(2), Shapes.Grass(3) };
    for (int i = 0; i < 150; i++) {
      float x = R(-22, 22), z = R(3.5f, 18) - 0.02f * x * x;
      if (Shapes.Cove(x, z) > 0.32f) Add(tufts[i % 3], plant, new Vector3(x, Shapes.Cove(x, z) - 0.02f, z), R(0, 360), R(0.7f, 1.4f));
    }
    var rocks = new[] { Rock(0), Rock(1) };
    foreach (var (x, z, size) in new[] { (-4.6f, -6.4f, 0.75f), (-5.6f, -7.1f, 0.5f), (6.3f, -8.2f, 1.1f), (7.8f, -7.2f, 0.6f), (3.1f, 1.4f, 0.22f), (-2.7f, -2.2f, 0.16f), (-9f, -12f, 1.6f) })
      Add(rocks[size > 0.6f ? 0 : 1], plant, new Vector3(x, Shapes.Cove(x, z) + size * 0.1f, z), size * 700, size);
    var lantern = Make("Lantern");
    foreach (var (x, z) in new[] { (-1.9f, -2.6f), (1.8f, -2.9f), (-3.2f, -0.9f) }) Add(Shapes.Lantern(), lantern, new Vector3(x, Shapes.Cove(x, z) + 0.17f, z), x * 40);
    noor = Thread.Create(transform, 34, 220);
    noor.Width = 0.010f;
    noor.Strength = 0.5f;
  }

  protected override void Arrive() {
    World.Dawn = 0.12f;
    World.Noor = new Vector3(0, 3.1f, 9);
    World.NoorGlow = 1;
    noor.Shape = Thread.Form.Tangle;
    noor.Scale = 1.5f;
    int i = 0;
    foreach (var (x, z) in new[] { (-1.9f, -2.6f), (1.8f, -2.9f), (-3.2f, -0.9f) }) World.Lamps[i++] = new Vector4(x, Shapes.Cove(x, z) + 0.18f, z, 0.9f);
  }

  public override IEnumerator Guide(float seconds) {
    yield return Say(0);
    noor.Shape = Thread.Form.Ring;
    yield return Say(1);
    float start = Time.time, next = 28;
    int line = 2;
    // Whole breaths only: never end in the middle of one
    float length = Mathf.Ceil(seconds / BreathGuide.Length) * BreathGuide.Length;
    for (float t = 0; t < length && !visit.Leaving; t = Time.time - start) {
      var (step, full, left) = BreathGuide.At(t);
      World.Breath = full;
      World.Dawn = Mathf.Lerp(0.16f, 0.95f, Mathf.SmoothStep(0, 1, t / length));
      World.NoorGlow = Mathf.Lerp(1, 0.4f, t / length);
      noor.Scale = Mathf.Lerp(0.95f, 1.9f, full);
      noor.Level = 0;
      visit.Caption(BreathGuide.Words[step], step == 1 ? "" : Mathf.CeilToInt(left).ToString());
      if (t > next && line < 6) { StartCoroutine(Say(line++)); next += 22; }
      yield return null;
    }
    visit.Caption(null);
    if (!visit.Leaving) yield return Say(6);
  }
}
}

using System.Collections;
using UnityEngine;

namespace Lumora {
/// Mindfulness: a mirror of still water under the galaxy, and one star to rest on.
public class Lake : Place {
  public override string Title => "The lake of stars";
  public override string Invitation => "Rest your eyes on a single star, and let everything else go quiet.";
  public override Ambience.Mood Mood => Ambience.Mood.Lake;
  public override string[] Lines => new[] {
    "You are sitting in the middle of a lake, under every star there is. The stone beneath you is steady.",
    "One star is warmer than the rest. When you find it, rest your eyes there.",
    "When it moves, follow it. That is all you have to do.",
    "If your mind wanders, nothing has gone wrong. Notice it, and come back to the star.",
    "Listen to how quiet it is here. Find the softest sound you can hear, and stay with it for a moment.",
    "Feel the air at the edge of your nose. Cool on the way in. Warm on the way out.",
    "The quieter you become, the more of the sky you can see.",
    "Look around you now. This attention is yours. You take it with you when you leave.",
  };
  static readonly int Focus = Shader.PropertyToID("_Focus"), Gather = Shader.PropertyToID("_Gather");
  Thread noor;
  float gather;

  protected override void Build() {
    Add(Shapes.Sky(), Make("Cosmos"));
    Add(Shapes.Field("Mirror", 60, 60, (_, _) => -0.32f, 600, 600, 600, 0), Make("Mirror"));
    var stone = Make("Stone");
    Add(Shapes.Disc(1.15f, 0.5f), stone);
    var rocks = new[] { Rock(0), Rock(1) };
    foreach (var (x, z, size) in new[] { (-3.4f, -4.8f, 0.55f), (4.4f, -6.5f, 0.8f), (-7.5f, -11f, 1.5f), (9f, -15f, 2.2f), (2.2f, 4.2f, 0.5f) })
      Add(rocks[size > 0.7f ? 0 : 1], stone, new Vector3(x, -0.36f, z), size * 500, size);
    var motes = Make("Mote");
    motes.SetFloat("_Size", 0.016f);
    motes.SetFloat("_Speed", 0.22f);
    motes.SetFloat("_Wander", 0.7f);
    motes.SetFloat("_Strength", 0.55f);
    Add(Shapes.Motes(3, 260, new Vector3(16, 4, 16), new Color(1, 0.62f, 0.40f), new Color(0.45f, 0.9f, 0.95f)), motes, new Vector3(0, -0.25f, -2));
    noor = Thread.Create(transform, 26, 200);
    noor.Width = 0.012f;
  }

  protected override void Arrive() {
    gather = 0;
    Shader.SetGlobalVector(Focus, Vector4.zero);
    Shader.SetGlobalFloat(Gather, 0);
    World.Noor = new Vector3(0, 7.5f, 21);
    noor.Shape = Thread.Form.Ring;
    noor.Scale = 5.5f;
    noor.Strength = 0.10f;
  }

  /// A slow, wandering path across the part of the sky a seated person can see.
  static Vector3 Path(float t) {
    float turn = 0.62f * Mathf.Sin(t * 0.052f) + 0.12f * Mathf.Sin(t * 0.13f), rise = 0.22f + 0.09f * Mathf.Sin(t * 0.041f + 0.8f);
    return new Vector3(Mathf.Sin(turn) * Mathf.Cos(rise), Mathf.Sin(rise), Mathf.Cos(turn) * Mathf.Cos(rise));
  }

  public override IEnumerator Guide(float seconds) {
    yield return Say(0);
    StartCoroutine(Say(1));
    float start = Time.time, path = 0, bright = 0, held = 0, next = 14;
    int line = 2, lamp = 0;
    for (float t = 0; t < seconds && !visit.Leaving; t = Time.time - start) {
      var star = Path(path);
      bool resting = Vector3.Angle(visit.Rig.Head.forward, star) < 17;
      // It waits for you, and never scolds
      path += Time.deltaTime * (resting && t > 12 ? 1f : 0.12f);
      gather = Mathf.MoveTowards(gather, 1, Time.deltaTime / (seconds * 0.7f) * (resting ? 1f : 0.35f));
      bright = Mathf.MoveTowards(bright, resting ? 0.75f : 1f + 0.35f * Mathf.Sin(Time.time * 2.2f), Time.deltaTime * 0.9f);
      World.Breath = BreathGuide.At(t).full;
      var d = World.Flip(star);
      Shader.SetGlobalVector(Focus, new Vector4(d.x, d.y, d.z, bright));
      Shader.SetGlobalFloat(Gather, gather);
      noor.Strength = Mathf.Lerp(0.08f, 0.20f, gather);
      // Attention you have given stays, as a small light on the water
      if (resting) held += Time.deltaTime;
      if (held > 12 && lamp < 8) {
        float a = -1.1f + lamp * 0.32f, r = 3.1f + (lamp % 3) * 0.9f;
        StartCoroutine(Kindle(lamp++, new Vector3(Mathf.Sin(a) * r, -0.20f, -Mathf.Cos(a) * r)));
        held = 0;
      }
      if (t > next && line < 7) { StartCoroutine(Say(line++)); next += 22; }
      yield return null;
    }
    Shader.SetGlobalFloat(Gather, 1);
    if (!visit.Leaving) yield return Say(7);
  }
  IEnumerator Kindle(int i, Vector3 at) {
    visit.Sound.Chime(i);
    for (float k = 0; k < 1; k += Time.deltaTime / 2.5f) { World.Lamps[i] = new Vector4(at.x, at.y, at.z, k * 0.8f); yield return null; }
  }
}
}

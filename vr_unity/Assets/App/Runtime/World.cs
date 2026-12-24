using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace Lumora {
/// The light, breath and time that every shader shares.
public static class World {
  static readonly int Clock = Shader.PropertyToID("_Clock"), DawnId = Shader.PropertyToID("_Dawn"), BreathId = Shader.PropertyToID("_Breath"),
    NoorId = Shader.PropertyToID("_Noor"), GlowId = Shader.PropertyToID("_NoorGlow"), Sun = Shader.PropertyToID("_SunDir"), Moon = Shader.PropertyToID("_MoonDir"),
    LampsId = Shader.PropertyToID("_Lamps"), FadeId = Shader.PropertyToID("_Fade"), Grain = Shader.PropertyToID("_Grain");
  public static readonly Vector4[] Lamps = new Vector4[8];
  public static Vector3 Noor = new(0, 1.4f, 3);
  public static float NoorGlow, Dawn, Breath, Fade;
  public static Vector3 SunDir = Vector3.forward;
  static Texture2D grain;

  /// Unity space to place space and back.
  public static Vector3 Flip(Vector3 p) => new(p.x, p.y, -p.z);

  public static void Prepare() {
    if (grain == null) {
      var random = new System.Random(7);
      var bytes = new byte[256 * 256];
      random.NextBytes(bytes);
      grain = new Texture2D(256, 256, TextureFormat.R8, false, true) { filterMode = FilterMode.Bilinear, wrapMode = TextureWrapMode.Repeat };
      grain.LoadRawTextureData(bytes);
      grain.Apply();
    }
    Shader.SetGlobalTexture(Grain, grain);
  }
  public static void ClearLamps() { for (int i = 0; i < 8; i++) Lamps[i] = new Vector4(0, -50, 0, 0); }

  public static void Push(float time) {
    Shader.SetGlobalFloat(Clock, time);
    Shader.SetGlobalFloat(DawnId, Dawn);
    Shader.SetGlobalFloat(BreathId, Breath);
    Shader.SetGlobalFloat(GlowId, NoorGlow);
    Shader.SetGlobalFloat(FadeId, 1);
    Shader.SetGlobalVector(NoorId, Flip(Noor));
    // The sun climbs as the morning comes
    float height = Mathf.Lerp(-0.06f, 0.19f, Mathf.SmoothStep(0, 1, Dawn));
    Shader.SetGlobalVector(Sun, Flip(SunDir == Vector3.forward ? new Vector3(0.28f, height, 0.95f).normalized : SunDir));
    Shader.SetGlobalVector(Moon, Flip(new Vector3(-0.55f, 0.50f, 0.66f).normalized));
    Shader.SetGlobalVectorArray(LampsId, Lamps);
  }
}

/// In for four, hold for four, out for six.
public static class BreathGuide {
  public const float Length = 14;
  public static readonly string[] Words = { "Breathe in", "Hold", "Breathe out" };
  public static (int step, float full, float left) At(float t) {
    t = Mathf.Repeat(t, Length);
    if (t < 4) return (0, Mathf.SmoothStep(0, 1, t / 4), 4 - t);
    if (t < 8) return (1, 1, 8 - t);
    return (2, 1 - Mathf.SmoothStep(0, 1, (t - 8) / 6), 14 - t);
  }
}

/// Somewhere to meditate. Built the first time it is needed.
public abstract class Place : MonoBehaviour {
  public abstract string Title { get; }
  public abstract string Invitation { get; }
  public abstract Ambience.Mood Mood { get; }
  /// Spoken guidance, in the order it is used; fetched before the journey starts.
  public abstract string[] Lines { get; }
  protected Visit visit;
  bool built;

  public void Enter(Visit owner) {
    visit = owner;
    World.ClearLamps();
    World.SunDir = Vector3.forward;
    World.NoorGlow = 0;
    if (!built) { Build(); built = true; }
    gameObject.SetActive(true);
    Arrive();
  }
  public void Exit() => gameObject.SetActive(false);
  protected abstract void Build();
  protected virtual void Arrive() { }
  /// The guided exercise. Ends by itself, or when visit.Leaving turns true.
  public abstract IEnumerator Guide(float seconds);

  protected static Material Make(string shader) {
    var found = Shader.Find("Lumora/" + shader);
    if (found == null) Debug.LogError("Missing shader " + shader);
    return new Material(found) { enableInstancing = true };
  }
  /// A scanned rock about two metres wide; a generated one if the scans are missing.
  protected static Mesh Rock(int kind) => Forest.Rocks != null && Forest.Rocks.Length > 1 ? Forest.Rocks[kind % Forest.Rocks.Length] : Shapes.Rock(4 + kind * 5);

  protected GameObject Add(Mesh mesh, Material material, Vector3 at = default, float turn = 0, float scale = 1, string label = null) {
    var o = new GameObject(label ?? mesh.name, typeof(MeshFilter), typeof(MeshRenderer));
    o.transform.SetParent(transform, false);
    // Given in place space, like the shapes themselves
    o.transform.SetLocalPositionAndRotation(World.Flip(at), Quaternion.Euler(0, turn, 0));
    o.transform.localScale = Vector3.one * scale;
    o.GetComponent<MeshFilter>().sharedMesh = mesh;
    var r = o.GetComponent<MeshRenderer>();
    r.sharedMaterial = material;
    r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
    r.receiveShadows = false;
    return o;
  }
  protected IEnumerator Say(int line) => visit.Voice(Lines[line]);
}

/// Noor as light: a tangled thread that settles as you do.
public class Thread : MonoBehaviour {
  public enum Form { Tangle, Ring, Line, Knot }
  static readonly int FormId = Shader.PropertyToID("_Form"), ScaleId = Shader.PropertyToID("_Scale"), LevelId = Shader.PropertyToID("_Level"),
    StrengthId = Shader.PropertyToID("_Strength"), WidthId = Shader.PropertyToID("_Width");
  public Form Shape = Form.Tangle;
  public float Scale = 1, Strength = 0.6f, Level, Width = 0.006f;
  Vector4 form = new(1, 0, 0, 0);
  float scale;
  Material material;

  public static Thread Create(Transform parent, int strands, int steps) {
    var o = new GameObject("Noor", typeof(MeshFilter), typeof(MeshRenderer));
    o.transform.SetParent(parent, false);
    o.GetComponent<MeshFilter>().sharedMesh = Shapes.Thread(strands, steps);
    var t = o.AddComponent<Thread>();
    o.GetComponent<MeshRenderer>().sharedMaterial = t.material = new Material(Shader.Find("Lumora/Thread"));
    return t;
  }
  void Update() {
    var to = new Vector4(Shape == Form.Tangle ? 1 : 0, Shape == Form.Ring ? 1 : 0, Shape == Form.Line ? 1 : 0, Shape == Form.Knot ? 1 : 0);
    form = Vector4.Lerp(form, to, 1 - Mathf.Exp(-Time.deltaTime * 1.4f));
    scale = Mathf.Lerp(scale, Scale, 1 - Mathf.Exp(-Time.deltaTime * 2.2f));
    material.SetVector(FormId, form);
    material.SetFloat(ScaleId, scale);
    material.SetFloat(LevelId, Level);
    material.SetFloat(StrengthId, Strength);
    material.SetFloat(WidthId, Width);
  }
}
}

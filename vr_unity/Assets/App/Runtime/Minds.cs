using System.Collections.Generic;
using UnityEngine;

namespace Lumora {
/// The models that worked together in this session, standing around you in the
/// order they took part, with what each one really did and how long it took.
public class Minds : MonoBehaviour {
  const float Far = 1.62f;
  readonly List<Board> boards = new();
  readonly List<Vector3> path = new();
  LineRenderer line;
  Transform spark;
  float born;

  public static Minds Create(Transform parent, Server.Mind[] minds) {
    var m = new GameObject("Minds").AddComponent<Minds>();
    m.transform.SetParent(parent, false);
    m.Build(minds);
    return m;
  }

  void Build(Server.Mind[] minds) {
    born = Time.time;
    var eye = new Vector3(0, Rig.EyeHeight, 0);
    for (int i = 0; i < minds.Length; i++) {
      // First four across the top from left to right, then back along the bottom
      bool top = i < 4;
      float turn = ((top ? i : 7 - i) - 1.5f) * 23 * Mathf.Deg2Rad;
      var at = new Vector3(Mathf.Sin(turn) * Far, top ? 1.66f : 1.10f, Mathf.Cos(turn) * Far);
      var b = Board.Create(transform, 0.56f);
      b.transform.SetPositionAndRotation(at, Quaternion.LookRotation(at - eye));
      var d = minds[i];
      bool used = d.calls > d.failures;
      string took = d.average_ms >= 1000 ? $"{d.average_ms / 1000:0.0} s" : d.average_ms >= 1 ? $"{d.average_ms:0} ms" : "under 1 ms";
      string did = !used ? d.failures > 0 ? "Could not answer this time" : "Not needed today"
        : $"{d.result}{(d.confidence > 0 ? $", {d.confidence * 100:0}% sure" : "")}\n{(d.calls - d.failures > 1 ? $"{d.calls - d.failures} times, {took} each" : took)}, on {d.engine}";
      b.Show(d.title, $"{d.role}\n{did}", null, 1, $"{i + 1}  {d.model}");
      boards.Add(b);
      path.Add(at + (at - eye).normalized * 0.03f);
    }
    line = new GameObject("Line").AddComponent<LineRenderer>();
    line.transform.SetParent(transform, false);
    line.sharedMaterial = new Material(Shader.Find("Sprites/Default"));
    line.sharedMaterial.renderQueue = 2900; // before the glass, so words stay clear
    line.widthMultiplier = 0.006f;
    line.numCapVertices = 4;
    line.startColor = line.endColor = new Color(Board.Tide.r, Board.Tide.g, Board.Tide.b, 0.75f);
    line.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
    var ball = GameObject.CreatePrimitive(PrimitiveType.Sphere);
    Destroy(ball.GetComponent<Collider>());
    spark = ball.transform;
    spark.SetParent(transform, false);
    spark.localScale = Vector3.one * 0.028f;
    ball.GetComponent<Renderer>().sharedMaterial = new Material(Shader.Find("Sprites/Default")) { color = Board.Ink, renderQueue = 2901 };
    Update();
  }

  Vector3 Along(float t) {
    int i = Mathf.Clamp((int)t, 0, path.Count - 2);
    return Vector3.Lerp(path[i], path[i + 1], Mathf.SmoothStep(0, 1, t - i));
  }
  void Update() {
    if (path.Count < 2) return;
    // The line grows from the first model to the last, then the spark keeps going round
    float drawn = Mathf.Min((Time.time - born) * 1.6f, path.Count - 1);
    int points = Mathf.Max(2, Mathf.CeilToInt(drawn * 12));
    line.positionCount = points;
    for (int i = 0; i < points; i++) line.SetPosition(i, Along(drawn * i / (points - 1)));
    spark.position = Along(drawn < path.Count - 1 ? drawn : (Time.time - born) * 0.9f % (path.Count - 1));
  }
}
}

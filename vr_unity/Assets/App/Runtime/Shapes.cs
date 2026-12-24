using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using Random = System.Random;

namespace Lumora {
/// Every landscape is generated here, the same on each visit. Points are given in
/// "place space", where the visitor looks towards -z, like the web version.
public class Shape {
  readonly List<Vector3> points = new();
  readonly List<Vector3> normals = new();
  readonly List<Color> colours = new();
  readonly List<Vector4> uvs = new();
  readonly List<int> index = new();

  public int Count => points.Count;
  public int Point(Vector3 p, Color c = default, Vector4 uv = default, Vector3 normal = default) {
    points.Add(new Vector3(p.x, p.y, -p.z));
    normals.Add(new Vector3(normal.x, normal.y, -normal.z));
    colours.Add(c);
    uvs.Add(uv);
    return points.Count - 1;
  }
  public void Triangle(int a, int b, int c) { index.Add(a); index.Add(c); index.Add(b); }
  public void Quad(int a, int b, int c, int d) { Triangle(a, b, c); Triangle(c, b, d); }

  public Mesh Build(string name, bool ownNormals = false, float padding = 0) {
    var mesh = new Mesh { name = name, indexFormat = points.Count > 65000 ? IndexFormat.UInt32 : IndexFormat.UInt16 };
    mesh.SetVertices(points);
    mesh.SetColors(colours);
    mesh.SetUVs(0, uvs);
    mesh.SetTriangles(index, 0);
    if (ownNormals) mesh.SetNormals(normals); else mesh.RecalculateNormals();
    mesh.RecalculateBounds();
    if (padding > 0) { var b = mesh.bounds; b.Expand(padding); mesh.bounds = b; }
    return mesh;
  }
}

public static class Shapes {
  // Not called Next: Random has its own Next, which gives whole numbers up to two billion
  static float Unit(this Random r) => (float)r.NextDouble();
  static float Range(this Random r, float a, float b) => a + (b - a) * r.Unit();

  /// Height of the cove. Keep in step with ground() in Shore.hlsl
  public static float Cove(float x, float z) {
    float inland = z + 0.045f * x * x / (1 + Mathf.Abs(x) * 0.03f);
    float h = inland * 0.07f + Mathf.Max(inland - 5, 0) * 0.06f;
    return Mathf.Max(h > 5 ? 5 + (h - 5) * 0.35f : h, -6);
  }
  /// Middle of the forest stream. Keep in step with bed() in Forest.hlsl
  public static float Bed(float x) => -2.75f + 0.55f * Mathf.Sin(x * 0.27f + 0.6f) + 0.22f * Mathf.Sin(x * 0.71f);
  public static float Woods(float x, float z) {
    float off = Mathf.Abs(z - Bed(x));
    float bank = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(0.35f, 1.7f, off));
    float roll = (Mathf.PerlinNoise(x * 0.13f + 40, z * 0.13f + 40) - 0.5f) * 1.5f + (Mathf.PerlinNoise(x * 0.6f + 9, z * 0.6f + 9) - 0.5f) * 0.22f;
    float seat = Mathf.InverseLerp(0.7f, 3.2f, new Vector2(x, z).magnitude); // level where the visitor sits
    float rise = Mathf.Max(Mathf.Abs(z + 2.5f) - 7, 0) * 0.13f;
    return Mathf.Lerp(-0.62f, roll * seat + rise * seat, bank);
  }

  /// A grid that is fine near the visitor and coarse far away.
  public static Mesh Field(string name, int xs, int zs, Func<float, float, float> height, float reach, float near, float far, float centre) {
    var s = new Shape();
    float Spread(float t, float r) => Mathf.Sign(t) * (Mathf.Abs(t) * 0.12f + Mathf.Pow(Mathf.Abs(t), 3) * 0.88f) * r;
    for (int j = 0; j < zs; j++) {
      float v = j / (zs - 1f) * 2 - 1, z = centre + Spread(v, v < 0 ? far : near);
      for (int i = 0; i < xs; i++) {
        float x = Spread(i / (xs - 1f) * 2 - 1, reach);
        s.Point(new Vector3(x, height(x, z), z));
      }
    }
    for (int j = 0; j < zs - 1; j++)
      for (int i = 0; i < xs - 1; i++) { int a = j * xs + i; s.Quad(a, a + xs, a + 1, a + xs + 1); }
    return s.Build(name, padding: 1);
  }

  public static Mesh Palm(int seed, float height, float lean) {
    var r = new Random(seed);
    var s = new Shape();
    Vector3 Spine(float t) => new(lean * Mathf.Pow(t, 1.7f), height * t, 0.25f * lean * Mathf.Sin(t * 2.4f));
    const int rings = 26, sides = 9;
    for (int i = 0; i <= rings; i++) {
      float t = i / (float)rings, shade = i % 2 == 1 ? 0.30f : 0.38f;
      float radius = (0.17f - 0.085f * t + 0.14f * Mathf.Exp(-t * 16)) * (i % 2 == 1 ? 1.07f : 0.95f);
      for (int k = 0; k < sides; k++) {
        float a = k / (float)sides * Mathf.PI * 2;
        s.Point(Spine(t) + new Vector3(Mathf.Cos(a), 0, Mathf.Sin(a)) * radius, new Color(shade * 1.1f, shade * 0.88f, shade * 0.68f, t * t * 0.5f));
        if (i == rings) continue;
        int p = i * sides + k, n = i * sides + (k + 1) % sides;
        s.Quad(p, p + sides, n, n + sides);
      }
    }
    var crown = Spine(1);
    const int fronds = 17, leaflets = 26;
    for (int f = 0; f < fronds; f++) {
      float turn = f / (float)fronds * Mathf.PI * 2 * 2.618f + r.Unit() * 0.4f;
      float rise = 0.95f - f / (float)fronds * 1.25f + r.Unit() * 0.15f, length = r.Range(2.5f, 3.3f);
      var outward = new Vector3(Mathf.Cos(turn), 0, Mathf.Sin(turn));
      var across = new Vector3(-outward.z, 0, outward.x);
      Vector3 At(float t) => crown + outward * (length * t * (1 - 0.18f * t * t)) + Vector3.up * (length * (rise * t - 1.05f * t * t));
      var green = Color.Lerp(new Color(r.Range(0.15f, 0.22f), r.Range(0.31f, 0.40f), 0.14f), new Color(0.42f, 0.34f, 0.17f), f > 13 ? 0.6f : 0.05f);
      for (int l = 1; l <= leaflets; l++) {
        float t = l / (float)leaflets, size = 0.62f * Mathf.Sin(Mathf.PI * Mathf.Min(0.12f + t * 0.86f, 1)) + 0.06f;
        Vector3 root = At(t), next = At(Mathf.Min(t + 0.03f, 1.03f));
        foreach (int side in new[] { -1, 1 }) {
          var tip = root + across * (side * size * 0.85f) + (next - root).normalized * (size * 0.55f) + Vector3.down * (size * (0.42f + 0.3f * t));
          int k = s.Point(root, new Color(green.r, green.g, green.b, 0.5f + t * 1.1f));
          s.Point(next, new Color(green.r, green.g, green.b, 0.5f + t * 1.1f));
          s.Point(tip, new Color(green.r * 1.25f, green.g * 1.25f, green.b * 1.25f, 0.6f + t * 1.7f));
          s.Triangle(k, k + 1, k + 2);
        }
      }
    }
    return s.Build("Palm", padding: 1);
  }

  public static Mesh Rock(int seed, Color? tint = null) {
    var r = new Random(seed);
    var waves = new (Vector3 way, float phase)[7];
    for (int i = 0; i < 7; i++) waves[i] = (new Vector3(r.Unit() - 0.5f, r.Unit() - 0.5f, r.Unit() - 0.5f) * 7, r.Unit() * 6);
    var s = new Shape();
    const int rows = 18, cols = 28;
    for (int j = 0; j <= rows; j++)
      for (int i = 0; i <= cols; i++) {
        float a = i / (float)cols * Mathf.PI * 2, b = j / (float)rows * Mathf.PI;
        var v = new Vector3(Mathf.Sin(b) * Mathf.Cos(a), Mathf.Cos(b), Mathf.Sin(b) * Mathf.Sin(a));
        float size = 1;
        foreach (var w in waves) size += 0.10f * Mathf.Abs(Mathf.Sin(Vector3.Dot(v, w.way) + w.phase)) - 0.05f;
        float shade = 0.20f + 0.10f * Mathf.Max(v.y, 0);
        s.Point(v * size, (tint ?? Color.white) * new Color(shade * 0.98f, shade, shade * 0.95f, 0), new Vector4(i / (float)cols * 4, j / (float)rows * 2));
      }
    for (int j = 0; j < rows; j++)
      for (int i = 0; i < cols; i++) { int k = j * (cols + 1) + i; s.Quad(k, k + 1, k + cols + 1, k + cols + 2); }
    return s.Build("Rock");
  }

  public static Mesh Grass(int seed, int blades = 16) {
    var r = new Random(seed);
    var s = new Shape();
    Color low = new(0.18f, 0.22f, 0.12f, 0), high = new(0.50f, 0.48f, 0.27f, 0.9f), mid = new(0.40f, 0.38f, 0.22f, 0.3f);
    for (int i = 0; i < blades; i++) {
      float a = r.Unit() * Mathf.PI * 2, height = r.Range(0.35f, 0.85f);
      var outward = new Vector3(Mathf.Cos(a), 0, Mathf.Sin(a));
      var across = new Vector3(-outward.z, 0, outward.x) * r.Range(0.007f, 0.013f);
      var root = outward * (r.Unit() * 0.12f);
      var middle = root + outward * (height * 0.18f) + Vector3.up * (height * 0.65f);
      int k = s.Point(root - across, low);
      s.Point(root + across, low);
      s.Point(middle - across, mid);
      s.Point(middle + across, mid);
      s.Point(root + outward * (height * 0.55f) + Vector3.up * height, high);
      s.Quad(k, k + 1, k + 2, k + 3);
      s.Triangle(k + 2, k + 3, k + 4);
    }
    return s.Build("Grass", padding: 0.3f);
  }

  public static Mesh Islands() {
    var s = new Shape();
    var c = new Color(0.10f, 0.17f, 0.15f, 0);
    foreach (var (x0, z, width, height, seed) in new[] { (-170f, -640f, 190f, 34f, 2.1f), (70f, -820f, 260f, 48f, 5.3f), (-20f, -900f, 120f, 18f, 8.8f) }) {
      const int n = 90;
      int from = s.Count;
      for (int i = 0; i <= n; i++) {
        float t = i / (float)n;
        float y = height * Mathf.Pow(Mathf.Sin(Mathf.PI * t), 0.8f) * (0.62f + 0.24f * Mathf.Sin(t * 9 + seed) + 0.12f * Mathf.Sin(t * 23 + seed * 2) + 0.05f * Mathf.Sin(t * 61 + seed));
        if (float.IsNaN(y)) y = 0;
        var up = new Vector3(0, 0.8f, 0.6f);
        s.Point(new Vector3(x0 + t * width, -1, z), c, default, up);
        s.Point(new Vector3(x0 + t * width, Mathf.Max(y, -1), z), c, default, up);
        if (i < n) { int k = from + i * 2; s.Quad(k, k + 2, k + 1, k + 3); }
      }
    }
    return s.Build("Islands", ownNormals: true);
  }

  /// The strands of Noor's thread. The shader bends them into shape.
  public static Mesh Thread(int strands, int steps) {
    var s = new Shape();
    for (int k = 0; k < strands; k++)
      for (int i = 0; i <= steps; i++) {
        float along = i / (float)steps, strand = (k + 0.5f) / strands;
        int p = s.Point(Vector3.zero, default, new Vector4(along, strand, -1));
        s.Point(Vector3.zero, default, new Vector4(along, strand, 1));
        if (i < steps) s.Quad(p, p + 2, p + 1, p + 3);
      }
    var mesh = s.Build("Thread", ownNormals: true);
    mesh.bounds = new Bounds(Vector3.zero, Vector3.one * 60);
    return mesh;
  }

  /// A paper lantern in a dark wooden frame. Red in the colour marks the lit paper.
  public static Mesh Lantern() {
    var s = new Shape();
    void Box(Vector3 low, Vector3 high, float turn, Color c) {
      Vector3 middle = (low + high) / 2, half = (high - low) / 2;
      Vector3 Turn(Vector3 p) => new(p.x * Mathf.Cos(turn) - p.z * Mathf.Sin(turn), p.y, p.x * Mathf.Sin(turn) + p.z * Mathf.Cos(turn));
      foreach (var way in new[] { Vector3.up, Vector3.down, Vector3.left, Vector3.right, Vector3.forward, Vector3.back }) {
        Vector3 a = way.y != 0 ? Vector3.right : Vector3.up, b = Vector3.Cross(way, a);
        int k = s.Count;
        foreach (var (i, j) in new[] { (-1, -1), (1, -1), (-1, 1), (1, 1) }) s.Point(Turn(middle + Vector3.Scale(way + a * i + b * j, half)), c);
        s.Quad(k, k + 1, k + 2, k + 3);
      }
    }
    const float w = 0.118f, h = 0.17f, post = 0.009f;
    Color paper = Color.white, wood = Color.black;
    Box(new Vector3(-w, -h, -w), new Vector3(w, h, w), 0, paper);
    foreach (int x in new[] { -1, 1 })
      foreach (int z in new[] { -1, 1 }) Box(new Vector3(x * w - post, -h - 0.022f, z * w - post), new Vector3(x * w + post, h, z * w + post), 0, wood);
    for (int side = 0; side < 4; side++) foreach (float y in new[] { -h + 0.012f, 0.03f, h - 0.012f }) Box(new Vector3(-w, y - post * 0.7f, w - post * 0.4f), new Vector3(w, y + post * 0.7f, w + post * 0.7f), side * Mathf.PI / 2, wood);
    Box(new Vector3(-w - 0.022f, h, -w - 0.022f), new Vector3(w + 0.022f, h + 0.020f, w + 0.022f), 0, wood);
    Box(new Vector3(-w * 0.55f, h + 0.020f, -w * 0.55f), new Vector3(w * 0.55f, h + 0.042f, w * 0.55f), 0, wood);
    return s.Build("Lantern");
  }

  /// A cloud of small lights; the shader moves each one.
  public static Mesh Motes(int seed, int count, Vector3 size, Color a, Color b) {
    var r = new Random(seed);
    var s = new Shape();
    for (int i = 0; i < count; i++) {
      var p = new Vector3((r.Unit() - 0.5f) * size.x, r.Unit() * size.y, (r.Unit() - 0.5f) * size.z);
      var c = Color.Lerp(a, b, r.Unit());
      var seedling = new Vector4(r.Unit(), r.Unit(), r.Unit());
      int k = s.Count;
      foreach (var corner in new[] { new Vector3(-1, -1), new Vector3(1, -1), new Vector3(-1, 1), new Vector3(1, 1) }) s.Point(p, c, seedling, corner);
      s.Quad(k, k + 1, k + 2, k + 3);
    }
    return s.Build("Motes", ownNormals: true, padding: 2);
  }

  public static Mesh Disc(float radius, float drop, int sides = 72) {
    var s = new Shape();
    int centre = s.Point(Vector3.zero, Color.white, default, Vector3.up);
    foreach (var (r, y, up) in new[] { (radius * 0.93f, 0f, 1f), (radius, -0.03f, 0.6f), (radius * 1.02f, -drop, 0f) })
      for (int i = 0; i <= sides; i++) {
        float a = i / (float)sides * Mathf.PI * 2;
        var way = new Vector3(Mathf.Cos(a), 0, Mathf.Sin(a));
        s.Point(way * r + Vector3.up * y, Color.white, default, (way * (1 - up) + Vector3.up * up).normalized);
      }
    int ring = sides + 1;
    for (int i = 0; i < sides; i++) {
      s.Triangle(centre, 1 + i + 1, 1 + i);
      for (int k = 0; k < 2; k++) { int a = 1 + k * ring + i; s.Quad(a, a + 1, a + ring, a + ring + 1); }
    }
    return s.Build("Disc", ownNormals: true);
  }

  /// A great tree: flared roots, ridged bark and a slight lean.
  public static Mesh Trunk(int seed, float height, float radius) {
    var r = new Random(seed);
    var s = new Shape();
    const int rings = 22, sides = 22;
    float p1 = r.Unit() * 6, p2 = r.Unit() * 6, lean = r.Range(-0.05f, 0.05f), leanZ = r.Range(-0.05f, 0.05f);
    for (int j = 0; j <= rings; j++) {
      float t = Mathf.Pow(j / (float)rings, 1.8f), y = t * height;
      for (int i = 0; i <= sides; i++) {
        float a = i / (float)sides * Mathf.PI * 2;
        float flare = 1 + 1.25f * Mathf.Exp(-y / (radius * 1.5f)) * (0.55f + 0.45f * Mathf.Sin(a * 5 + p1));
        float ridge = 1 + 0.045f * Mathf.Sin(a * 9 + p2 + y * 0.25f) + 0.03f * Mathf.Sin(a * 4 + p1 - y * 0.4f);
        float size = radius * (1 - 0.45f * t) * flare * ridge;
        s.Point(new Vector3(Mathf.Cos(a) * size + lean * y, y - 0.5f, Mathf.Sin(a) * size + leanZ * y), Color.white, new Vector4(i / (float)sides * Mathf.Max(2, Mathf.Round(radius * 5)), y * 0.42f));
      }
    }
    for (int j = 0; j < rings; j++)
      for (int i = 0; i < sides; i++) { int k = j * (sides + 1) + i; s.Quad(k, k + sides + 1, k + 1, k + sides + 2); }
    return s.Build("Trunk");
  }

  /// Boughs of small leaves, hung high between the trunks.
  public static Mesh Bough(int seed, int leaves, Vector3 size) {
    var r = new Random(seed);
    var s = new Shape();
    for (int i = 0; i < leaves; i++) {
      var p = new Vector3(Gauss(r) * size.x, Gauss(r) * size.y, Gauss(r) * size.z);
      p.y -= 0.12f * p.x * p.x / Mathf.Max(size.x, 0.1f);
      float a = r.Unit() * 6.283f, l = r.Range(0.07f, 0.145f);
      var way = new Vector3(Mathf.Cos(a), r.Range(-0.7f, 0.2f), Mathf.Sin(a)).normalized;
      var side = Vector3.Cross(way, new Vector3(r.Unit() - 0.5f, 1, r.Unit() - 0.5f)).normalized * (l * 0.27f);
      float shade = r.Range(0.75f, 1.15f);
      var c = new Color(0.30f * shade, 0.46f * shade, 0.13f * shade, 0.5f);
      int k = s.Point(p, c, new Vector4(0.5f, 0));
      s.Point(p + way * (l * 0.5f) + side, c, new Vector4(0, 0.5f));
      s.Point(p + way * (l * 0.5f) - side, c, new Vector4(1, 0.5f));
      s.Point(p + way * l, c, new Vector4(0.5f, 1));
      s.Quad(k, k + 1, k + 2, k + 3);
    }
    return s.Build("Bough", padding: 0.5f);
  }
  static float Gauss(Random r) => (r.Unit() + r.Unit() + r.Unit() - 1.5f) * 0.9f;

  /// One broad leaf that can carry a thought down the stream.
  public static Mesh Leaf(float length, float width) {
    var s = new Shape();
    const int n = 16;
    for (int i = 0; i <= n; i++) {
      float t = i / (float)n, half = width * Mathf.Pow(Mathf.Sin(Mathf.PI * Mathf.Clamp01(t * 0.97f + 0.015f)), 0.75f) * (1 - 0.25f * t);
      float curl = 0.10f * length * (Mathf.Pow(2 * t - 1, 2));
      foreach (int k in new[] { -1, 0, 1 }) {
        float vein = k == 0 ? 0.72f : 1f;
        s.Point(new Vector3((t - 0.5f) * length, curl + Mathf.Abs(k) * width * 0.16f, k * half), new Color(vein, vein, vein, 0), new Vector4(t, k * 0.5f + 0.5f));
      }
      if (i == n) continue;
      int p = i * 3;
      s.Quad(p, p + 1, p + 3, p + 4);
      s.Quad(p + 1, p + 2, p + 4, p + 5);
    }
    return s.Build("Leaf");
  }

  /// A flat sheet; uv runs 0-1, z carries a seed for flicker.
  public static Mesh Sheet(float width, float height, float seed) {
    var s = new Shape();
    int k = s.Point(new Vector3(-width / 2, 0, 0), Color.white, new Vector4(0, 0, seed));
    s.Point(new Vector3(width / 2, 0, 0), Color.white, new Vector4(1, 0, seed));
    s.Point(new Vector3(-width / 2, height, 0), Color.white, new Vector4(0, 1, seed));
    s.Point(new Vector3(width / 2, height, 0), Color.white, new Vector4(1, 1, seed));
    s.Quad(k, k + 1, k + 2, k + 3);
    return s.Build("Sheet");
  }

  public static Mesh Sky() {
    var s = new Shape();
    const int rows = 24, cols = 48;
    for (int j = 0; j <= rows; j++)
      for (int i = 0; i <= cols; i++) {
        float a = i / (float)cols * Mathf.PI * 2, b = j / (float)rows * Mathf.PI;
        s.Point(new Vector3(Mathf.Sin(b) * Mathf.Cos(a), Mathf.Cos(b), Mathf.Sin(b) * Mathf.Sin(a)));
      }
    for (int j = 0; j < rows; j++)
      for (int i = 0; i < cols; i++) { int k = j * (cols + 1) + i; s.Quad(k, k + 1, k + cols + 1, k + cols + 2); }
    var mesh = s.Build("Sky");
    mesh.bounds = new Bounds(Vector3.zero, Vector3.one * 4000);
    return mesh;
  }
}
}

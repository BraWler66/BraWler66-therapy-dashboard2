using System;
using System.Collections.Generic;
using TMPro;
using UnityEngine;

namespace Lumora {
/// Something that can be pointed at and pressed.
public class Button : MonoBehaviour {
  public Action Pressed;
  public bool Lit;
  public string Label;
  Material material;
  float glow;
  Vector3 home;
  public void Setup(Material m) { material = m; home = transform.localPosition; }
  public void Press() { glow = 1.6f; Pressed?.Invoke(); }
  void Update() {
    glow = Mathf.Lerp(glow, Lit ? 1 : 0, 1 - Mathf.Exp(-Time.deltaTime * 14));
    material.SetFloat("_Hover", glow);
    transform.localPosition = home + Vector3.back * (0.012f * Mathf.Min(glow, 1.2f));
  }
}

/// A pane of dark glass with words and choices.
public class Board : MonoBehaviour {
  public static readonly Color Ink = new Color32(0xEE, 0xF3, 0xEC, 255), Soft = new Color32(0xA9, 0xBC, 0xBA, 255),
    Tide = new Color32(0x86, 0xE4, 0xD6, 255), Ember = new Color32(0xFF, 0x92, 0x70, 255), Night = new Color(0.010f, 0.030f, 0.038f, 0.93f);
  public static TMP_FontAsset Font;
  Transform content;
  float show, target, width;
  readonly List<Material> materials = new();
  readonly List<TMP_Text> texts = new();
  public bool Open => target > 0;
  public string Heading { get; private set; } = "";
  public readonly List<Button> Buttons = new();

  public static Board Create(Transform parent, float width) {
    var b = new GameObject("Board").AddComponent<Board>();
    b.transform.SetParent(parent, false);
    b.width = width;
    return b;
  }

  public static TextMeshPro Text(Transform parent, string words, float size, Color colour, float width) {
    var o = new GameObject("Text", typeof(TextMeshPro));
    o.transform.SetParent(parent, false);
    var t = o.GetComponent<TextMeshPro>();
    if (Font != null) t.font = Font;
    t.text = words;
    t.fontSize = size * 10; // ten units to the metre
    t.color = colour;
    t.textWrappingMode = TextWrappingModes.Normal;
    t.alignment = TextAlignmentOptions.TopLeft;
    t.richText = false;
    t.rectTransform.pivot = new Vector2(0.5f, 1);
    t.rectTransform.sizeDelta = new Vector2(width, t.GetPreferredValues(words, width, 0).y);
    t.sortingOrder = 3;
    return t;
  }

  static Mesh quad;
  (GameObject, Material) Pane(Transform parent, Vector2 size, float radius, Color colour, Color edge, int order) {
    if (quad == null) {
      quad = new Mesh { name = "Pane", vertices = new[] { new Vector3(-0.5f, -0.5f), new Vector3(0.5f, -0.5f), new Vector3(-0.5f, 0.5f), new Vector3(0.5f, 0.5f) }, triangles = new[] { 0, 2, 1, 1, 2, 3 } };
      quad.RecalculateNormals();
    }
    var mesh = Instantiate(quad);
    var v = mesh.vertices;
    var uv = new Vector2[4];
    for (int i = 0; i < 4; i++) { v[i] = Vector3.Scale(v[i], new Vector3(size.x, size.y, 1)); uv[i] = v[i]; }
    mesh.vertices = v;
    mesh.uv = uv;
    mesh.RecalculateBounds();
    var o = new GameObject("Pane", typeof(MeshFilter), typeof(MeshRenderer));
    o.transform.SetParent(parent, false);
    o.GetComponent<MeshFilter>().sharedMesh = mesh;
    var m = new Material(Shader.Find("Lumora/Panel"));
    m.SetColor("_Color", colour);
    m.SetColor("_Edge", edge);
    m.SetVector("_Extent", size / 2);
    m.SetFloat("_Radius", radius);
    var r = o.GetComponent<MeshRenderer>();
    r.sharedMaterial = m;
    r.sortingOrder = order;
    materials.Add(m);
    return (o, m);
  }

  public class Choice {
    public string Label;
    public Action Do;
    public bool Strong, Warm;
    public Choice(string label, Action act, bool strong = false, bool warm = false) { Label = label; Do = act; Strong = strong; Warm = warm; }
  }

  void Clear() {
    if (content != null) Destroy(content.gameObject);
    foreach (var m in materials) Destroy(m);
    materials.Clear();
    texts.Clear();
    Buttons.Clear();
    content = new GameObject("Content").transform;
    content.SetParent(transform, false);
  }

  /// score: 0-100 draws a dial line under the heading; below 0 draws nothing.
  public bool Large; // a few big words, to be read without effort
  public void Show(string heading, string note, IReadOnlyList<Choice> choices, int columns = 1, string small = null, bool urgent = false, float score = -1) {
    Clear();
    Heading = heading;
    const float pad = 0.055f, gap = 0.014f;
    float inner = width - pad * 2, y = -pad;
    void Write(string words, float size, Color colour, float after) {
      if (string.IsNullOrEmpty(words)) return;
      var t = Text(content, words, size, colour, inner);
      t.transform.localPosition = new Vector3(0, y, -0.004f);
      texts.Add(t);
      y -= t.rectTransform.sizeDelta.y + after;
    }
    Write(small, 0.024f, Tide, 0.016f);
    Write(heading, Large && heading.Length < 24 ? 0.085f : heading.Length > 130 ? 0.034f : heading.Length > 70 ? 0.040f : 0.047f, urgent ? Ember : Ink, 0.022f);
    if (score >= 0) {
      var (bar, m) = Pane(content, new Vector2(inner, 0.022f), 0.011f, new Color(0.05f, 0.11f, 0.12f, 1), score >= 50 ? Tide : Ember, 1);
      m.SetFloat("_Fill", score / 100);
      bar.transform.localPosition = new Vector3(0, y - 0.014f, -0.004f);
      y -= 0.05f;
    }
    Write(note, 0.029f, Soft, 0.026f);
    if (choices != null && choices.Count > 0) {
      y -= 0.010f;
      float inset = columns > 4 ? 0.006f : 0.036f, cell = (inner - gap * (columns - 1)) / columns, size = columns > 4 ? 0.036f : 0.030f;
      for (int i = 0; i < choices.Count; i += columns) {
        float tall = 0.074f;
        for (int k = i; k < Mathf.Min(i + columns, choices.Count); k++) {
          var probe = Text(content, choices[k].Label, size, Ink, cell - inset);
          tall = Mathf.Max(tall, probe.rectTransform.sizeDelta.y + 0.036f);
          DestroyImmediate(probe.gameObject);
        }
        for (int k = i; k < Mathf.Min(i + columns, choices.Count); k++) {
          var c = choices[k];
          if (string.IsNullOrEmpty(c.Label)) continue;
          var accent = c.Warm ? Ember : Tide;
          var fill = c.Strong ? Color.Lerp(accent, Color.black, 0.72f) : new Color(0.028f, 0.066f, 0.075f);
          fill.a = 0.97f;
          var (o, m) = Pane(content, new Vector2(cell, tall), 0.024f, fill, new Color(accent.r, accent.g, accent.b, c.Strong ? 0.95f : 0.30f), 1);
          o.transform.localPosition = new Vector3(-inner / 2 + cell / 2 + (k - i) * (cell + gap), y - tall / 2, -0.008f);
          var t = Text(o.transform, c.Label, size, Ink, cell - inset);
          t.alignment = TextAlignmentOptions.Center;
          t.transform.localPosition = new Vector3(0, t.rectTransform.sizeDelta.y / 2, -0.004f);
          texts.Add(t);
          var box = o.AddComponent<BoxCollider>();
          box.size = new Vector3(cell, tall, 0.02f);
          var b = o.AddComponent<Button>();
          b.Label = c.Label;
          b.Setup(m);
          b.Pressed = c.Do;
          Buttons.Add(b);
        }
        y -= tall + gap;
      }
      y += gap;
    } else y += 0.02f;
    float height = -y + pad;
    var (back, _) = Pane(content, new Vector2(width, height), 0.045f, Night, new Color(Tide.r, Tide.g, Tide.b, 0.38f), 0);
    back.transform.localPosition = new Vector3(0, -height / 2, 0);
    content.localPosition = Vector3.up * height / 2;
    if (target == 0) show = 0;
    target = 1;
    Apply();
  }
  public void Hide() {
    target = 0;
    Heading = "";
    foreach (var b in Buttons) if (b != null) b.GetComponent<Collider>().enabled = false;
    Buttons.Clear();
  }
  void Update() {
    if (Mathf.Approximately(show, target)) return;
    show = Mathf.MoveTowards(show, target, Time.deltaTime * 3.5f);
    Apply();
    if (show == 0 && content != null) content.gameObject.SetActive(false);
  }
  void Apply() {
    float s = Mathf.SmoothStep(0, 1, show);
    foreach (var m in materials) m.SetFloat("_Show", s);
    foreach (var t in texts) if (t != null) t.alpha = s;
    if (content != null) content.localScale = Vector3.one * Mathf.Lerp(0.96f, 1, s);
  }
}
}

using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.XR;
using UnityEngine.XR;

namespace Lumora {
/// The visitor: head, hands or controllers, and what they point at.
/// On a computer without a headset the mouse looks and points.
public class Rig : MonoBehaviour {
  public const float EyeHeight = 1.18f; // seated, level with the doctor
  public Transform Head { get; private set; }
  public Camera Camera { get; private set; }
  public Button Hovered { get; private set; }
  public Renderer Veil { get; private set; } // closes and opens your eyes
  public bool InHeadset => XRSettings.isDeviceActive;
  class Hand {
    public InputAction position, rotation, press, tracked;
    public LineRenderer ray;
    public Transform dot;
    public bool down;
    public XRNode node;
  }
  Transform offset;
  readonly List<Hand> hands = new();
  Hand active;
  float yaw = 8, pitch; // on a screen, start with both the doctor and the panel in view
  float wantYaw = 8, wantPitch;
  Vector2 pressedAt, lastAt;
  bool dragging;
  TrackedPoseDriver pose;
  bool seated;

  public static Rig Create() {
    var rig = new GameObject("Visitor").AddComponent<Rig>();
    rig.Setup();
    return rig;
  }

  void Setup() {
    offset = new GameObject("Seat").transform;
    offset.SetParent(transform, false);
    var cam = new GameObject("Head", typeof(Camera), typeof(AudioListener)) { tag = "MainCamera" };
    Head = cam.transform;
    Head.SetParent(offset, false);
    Camera = cam.GetComponent<Camera>();
    Camera.nearClipPlane = 0.06f;
    Camera.farClipPlane = 1500;
    Camera.clearFlags = CameraClearFlags.SolidColor;
    Camera.backgroundColor = Color.black;
    Camera.allowHDR = false;
    Head.localPosition = Vector3.up * EyeHeight;

    var veil = GameObject.CreatePrimitive(PrimitiveType.Sphere);
    veil.name = "Veil";
    Destroy(veil.GetComponent<Collider>());
    veil.transform.SetParent(Head, false);
    veil.transform.localScale = Vector3.one * 0.6f;
    Veil = veil.GetComponent<Renderer>();
    Veil.sharedMaterial = new Material(Shader.Find("Lumora/Veil"));

    pose = cam.AddComponent<TrackedPoseDriver>();
    pose.positionInput = new InputActionProperty(new InputAction(binding: "<XRHMD>/centerEyePosition"));
    pose.rotationInput = new InputActionProperty(new InputAction(binding: "<XRHMD>/centerEyeRotation"));
    pose.trackingStateInput = new InputActionProperty(new InputAction(binding: "<XRHMD>/trackingState"));
    var glow = new Material(Shader.Find("Lumora/Panel"));
    foreach (var side in new[] { "RightHand", "LeftHand" }) {
      InputAction Read(params string[] paths) {
        var a = new InputAction();
        foreach (var p in paths) a.AddBinding(p);
        a.Enable();
        return a;
      }
      var hand = new Hand {
        node = side == "RightHand" ? XRNode.RightHand : XRNode.LeftHand,
        // Controllers first; with empty hands the pinch pointer takes over
        position = Read($"<XRController>{{{side}}}/pointerPosition", $"<HandInteraction>{{{side}}}/pointerPosition"),
        rotation = Read($"<XRController>{{{side}}}/pointerRotation", $"<HandInteraction>{{{side}}}/pointerRotation"),
        press = Read($"<XRController>{{{side}}}/{{TriggerButton}}", $"<XRController>{{{side}}}/{{PrimaryButton}}", $"<HandInteraction>{{{side}}}/pinchValue"),
        tracked = Read($"<XRController>{{{side}}}/isTracked", $"<HandInteraction>{{{side}}}/isTracked"),
      };
      var o = new GameObject(side, typeof(LineRenderer));
      o.transform.SetParent(offset, false);
      hand.ray = o.GetComponent<LineRenderer>();
      hand.ray.useWorldSpace = true;
      hand.ray.positionCount = 2;
      hand.ray.startWidth = 0.0035f;
      hand.ray.endWidth = 0.0012f;
      hand.ray.sharedMaterial = new Material(Shader.Find("Sprites/Default"));
      hand.ray.startColor = new Color(0.62f, 0.95f, 0.88f, 0.75f);
      hand.ray.endColor = new Color(0.62f, 0.95f, 0.88f, 0.05f);
      hand.dot = GameObject.CreatePrimitive(PrimitiveType.Sphere).transform;
      Destroy(hand.dot.GetComponent<Collider>());
      hand.dot.SetParent(offset, false);
      hand.dot.localScale = Vector3.one * 0.011f;
      hand.dot.GetComponent<Renderer>().sharedMaterial = hand.ray.sharedMaterial;
      hands.Add(hand);
    }
    active = hands[0];
  }

  IEnumerator Start() {
    // The headset needs a moment before it knows where it is
    for (float t = 0; t < 4 && !seated; t += Time.deltaTime) {
      if (InHeadset && Head.localRotation != Quaternion.identity) { yield return new WaitForSeconds(0.4f); Seat(); }
      yield return null;
    }
    var systems = new List<XRInputSubsystem>();
    SubsystemManager.GetSubsystems(systems);
    foreach (var s in systems) s.trackingOriginUpdated += _ => Seat();
  }
  void OnApplicationPause(bool paused) { if (!paused && seated) StartCoroutine(Again()); }
  IEnumerator Again() { yield return new WaitForSeconds(0.6f); Seat(); }

  /// Puts the visitor in the chair, facing the doctor, whatever way their real chair faces.
  public void Seat() {
    if (!InHeadset) return;
    seated = true;
    float turn = Head.localEulerAngles.y;
    offset.localRotation = Quaternion.Euler(0, -turn, 0);
    offset.localPosition = Vector3.up * EyeHeight - offset.localRotation * Head.localPosition;
  }

  void Update() {
    pose.enabled = InHeadset; // it would hold the camera still on a screen
    if (InHeadset) Point(); else Screen();
  }

  void Point() {
    Button found = null;
    foreach (var h in hands) {
      bool here = h.tracked.ReadValue<float>() > 0.5f;
      if (!here) { h.ray.enabled = false; h.dot.gameObject.SetActive(false); h.down = false; continue; }
      var from = offset.TransformPoint(h.position.ReadValue<Vector3>());
      var way = offset.rotation * h.rotation.ReadValue<Quaternion>() * Vector3.forward;
      float value = h.press.ReadValue<float>();
      bool press = h.down ? value > 0.45f : value > 0.75f, clicked = press && !h.down;
      h.down = press;
      if (clicked) active = h;
      bool hit = Physics.Raycast(from, way, out var at, 12);
      var over = hit ? at.collider.GetComponent<Button>() : null;
      bool mine = h == active;
      h.ray.enabled = mine;
      h.dot.gameObject.SetActive(mine && hit);
      if (!mine) continue;
      h.ray.SetPosition(0, from + way * 0.03f);
      h.ray.SetPosition(1, hit ? at.point : from + way * 0.9f);
      h.dot.position = at.point;
      found = over;
      if (over != Hovered && over != null) Buzz(h.node, 0.15f, 0.012f);
      if (clicked && over != null) { Buzz(h.node, 0.5f, 0.03f); over.Press(); }
    }
    Hover(found);
  }
  /// Turns the view gently on a flat screen. In a headset only you turn your head.
  public void Glance(float turn, float up, float wider = 0) { if (!InHeadset) { wantYaw = turn; wantPitch = -up; wantWider = wider; } }
  float wantWider, wider;

  /// Mouse, pen or finger: drag to look around, press to choose. The arrow keys look too.
  void Screen() {
    foreach (var h in hands) { h.ray.enabled = false; h.dot.gameObject.SetActive(false); }
    // A narrow window sees as much from side to side as a wide one does, within reason
    float aspect = Camera.aspect;
    Camera.fieldOfView = aspect >= 1.35f ? 60 : Mathf.Min(88, 2 * Mathf.Rad2Deg * Mathf.Atan(Mathf.Tan(30 * Mathf.Deg2Rad) * 1.35f / aspect));
    wider = Mathf.Lerp(wider, wantWider, 1 - Mathf.Exp(-3 * Time.deltaTime));
    Camera.fieldOfView = Mathf.Min(95, Camera.fieldOfView + wider);
    float perPixel = Camera.fieldOfView / Camera.pixelHeight;
    var pointer = Pointer.current;
    bool released = false;
    if (pointer != null) {
      var at = pointer.position.ReadValue();
      if (pointer.press.wasPressedThisFrame) { pressedAt = lastAt = at; dragging = false; }
      bool held = pointer.press.isPressed, right = Mouse.current?.rightButton.isPressed ?? false;
      if (held && (at - pressedAt).magnitude > Camera.pixelHeight * 0.012f) dragging = true;
      if (held && dragging || right) { var d = at - lastAt; wantYaw -= d.x * perPixel; wantPitch += d.y * perPixel; }
      lastAt = at;
      released = pointer.press.wasReleasedThisFrame && !dragging;
      var ray = Camera.ScreenPointToRay(at);
      Hover(!(held && dragging) && Physics.Raycast(ray, out var hit, 12) ? hit.collider.GetComponent<Button>() : null);
    }
    var keys = Keyboard.current;
    if (keys != null) {
      float turn = Time.deltaTime * 70;
      wantYaw += ((keys.rightArrowKey.isPressed ? 1 : 0) - (keys.leftArrowKey.isPressed ? 1 : 0)) * turn;
      wantPitch += ((keys.downArrowKey.isPressed ? 1 : 0) - (keys.upArrowKey.isPressed ? 1 : 0)) * turn;
    }
    wantPitch = Mathf.Clamp(wantPitch, -80, 80);
    float ease = 1 - Mathf.Exp(-Time.deltaTime * 16);
    yaw = Mathf.Lerp(yaw, wantYaw, ease);
    pitch = Mathf.Lerp(pitch, wantPitch, ease);
    Head.localRotation = Quaternion.Euler(pitch, yaw, 0);
    if (released && Hovered != null) Hovered.Press();
  }
  void Hover(Button b) {
    if (b == Hovered) return;
    if (Hovered != null) Hovered.Lit = false;
    Hovered = b;
    if (b != null) b.Lit = true;
  }
  static void Buzz(XRNode node, float strength, float seconds) => InputDevices.GetDeviceAtXRNode(node).SendHapticImpulse(0, strength, seconds);

  /// Points the view on a computer, for tests and pictures.
  public void Look(float turn, float up) { yaw = wantYaw = turn; pitch = wantPitch = -up; Head.localRotation = Quaternion.Euler(pitch, yaw, 0); }
}
}

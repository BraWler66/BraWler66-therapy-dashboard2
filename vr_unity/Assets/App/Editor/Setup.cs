using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using TMPro;
using Unity.XR.Management;
using UnityEditor;
using UnityEditor.Animations;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEditor.XR.Management;
using UnityEditor.XR.Management.Metadata;
using UnityEditor.XR.OpenXR.Features;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.XR.Management;
using UnityEngine.XR.OpenXR;
using UnityEngine.XR.OpenXR.Features;

namespace Lumora.EditorTools {
/// Builds the whole project from nothing: settings, materials, the doctor, her room and the apps.
/// Menu "Lumora", or from the command line with -executeMethod Lumora.EditorTools.Setup.Everything
public static class Setup {
  const string Made = "Assets/App/Made", Scene = "Assets/App/Visit.unity", Poly = "Assets/ThirdParty/PolyHaven", Rocket = "Assets/ThirdParty/Rocketbox";

  [MenuItem("Lumora/1 Set up the project")]
  public static void Everything() {
    Directory.CreateDirectory(Made);
    Settings();
    Pipeline();
    Headset();
    Models();
    Room();
    AssetDatabase.SaveAssets();
    Debug.Log("LUMORA setup finished");
  }

  // ------------------------------------------------------------ settings
  static void Settings() {
    PlayerSettings.companyName = "Lumora";
    PlayerSettings.productName = "Lumora";
    PlayerSettings.bundleVersion = "1.0.0";
    PlayerSettings.colorSpace = ColorSpace.Linear;
    PlayerSettings.insecureHttpOption = InsecureHttpOption.AlwaysAllowed; // the backend is on the same computer or Wi-Fi
    PlayerSettings.runInBackground = true;
    PlayerSettings.fullScreenMode = FullScreenMode.Windowed;
    PlayerSettings.defaultScreenWidth = 1600;
    PlayerSettings.defaultScreenHeight = 900;
    PlayerSettings.SplashScreen.showUnityLogo = false;
    PlayerSettings.SplashScreen.backgroundColor = Color.black;
    var android = NamedBuildTarget.Android;
    PlayerSettings.SetApplicationIdentifier(android, "com.lumora.therapy");
    PlayerSettings.SetScriptingBackend(android, ScriptingImplementation.IL2CPP);
    PlayerSettings.Android.targetArchitectures = AndroidArchitecture.ARM64;
    PlayerSettings.Android.minSdkVersion = (AndroidSdkVersions)32;
    PlayerSettings.Android.targetSdkVersion = (AndroidSdkVersions)36;
    PlayerSettings.Android.forceInternetPermission = true;
    PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android, false);
    PlayerSettings.SetGraphicsAPIs(BuildTarget.Android, new[] { GraphicsDeviceType.Vulkan });
    PlayerSettings.defaultInterfaceOrientation = UIOrientation.LandscapeLeft;
    EditorUserBuildSettings.androidBuildSubtarget = MobileTextureSubtarget.ASTC;
    // Input System only
    var player = new SerializedObject(Resources.FindObjectsOfTypeAll<PlayerSettings>()[0]);
    var input = player.FindProperty("activeInputHandler");
    if (input != null) { input.intValue = 1; player.ApplyModifiedPropertiesWithoutUndo(); }
    // Shaders found by name have to be named here, or a build leaves them out
    var graphics = new SerializedObject(AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/GraphicsSettings.asset")[0]);
    var list = graphics.FindProperty("m_AlwaysIncludedShaders");
    var wanted = AssetDatabase.FindAssets("t:Shader", new[] { "Assets/App/Shaders" }).Select(g => AssetDatabase.LoadAssetAtPath<Shader>(AssetDatabase.GUIDToAssetPath(g))).Append(Shader.Find("Sprites/Default"));
    foreach (var s in wanted.Where(s => s != null)) {
      bool there = false;
      for (int i = 0; i < list.arraySize; i++) there |= list.GetArrayElementAtIndex(i).objectReferenceValue == s;
      if (there) continue;
      list.arraySize++;
      list.GetArrayElementAtIndex(list.arraySize - 1).objectReferenceValue = s;
    }
    graphics.ApplyModifiedPropertiesWithoutUndo();
  }

  static void Pipeline() {
    string path = Made + "/Pipeline.asset";
    var asset = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(path);
    if (asset == null) {
      var renderer = ScriptableObject.CreateInstance<UniversalRendererData>();
      AssetDatabase.CreateAsset(renderer, Made + "/Renderer.asset");
      ResourceReloader.ReloadAllNullIn(renderer, UniversalRenderPipelineAsset.packagePath);
      asset = UniversalRenderPipelineAsset.Create(renderer);
      AssetDatabase.CreateAsset(asset, path);
    }
    asset.msaaSampleCount = 4;
    asset.supportsHDR = false;
    asset.renderScale = 1;
    asset.supportsCameraDepthTexture = false;
    asset.supportsCameraOpaqueTexture = false;
    asset.shadowDistance = 6;
    asset.maxAdditionalLightsCount = 2;
    EditorUtility.SetDirty(asset);
    GraphicsSettings.defaultRenderPipeline = asset;
    for (int i = 0; i < QualitySettings.names.Length; i++) { QualitySettings.SetQualityLevel(i, false); QualitySettings.renderPipeline = asset; QualitySettings.vSyncCount = 0; QualitySettings.globalTextureMipmapLimit = 0; }
  }

  static void Headset() {
    const string path = "Assets/XR/XRGeneralSettingsPerBuildTarget.asset";
    Directory.CreateDirectory("Assets/XR");
    var all = AssetDatabase.LoadAssetAtPath<XRGeneralSettingsPerBuildTarget>(path);
    if (all == null) {
      all = ScriptableObject.CreateInstance<XRGeneralSettingsPerBuildTarget>();
      AssetDatabase.CreateAsset(all, path);
    }
    EditorBuildSettings.AddConfigObject(XRGeneralSettings.k_SettingsKey, all, true);
    foreach (var group in new[] { BuildTargetGroup.Android, BuildTargetGroup.Standalone }) {
      if (!all.HasManagerSettingsForBuildTarget(group)) all.CreateDefaultManagerSettingsForBuildTarget(group);
      var manager = all.ManagerSettingsForBuildTarget(group);
      if (!XRPackageMetadataStore.AssignLoader(manager, typeof(OpenXRLoader).FullName, group)) Debug.LogError("LUMORA could not turn on OpenXR for " + group);
      all.SettingsForBuildTarget(group).InitManagerOnStart = true;
      FeatureHelpers.RefreshFeatures(group);
      var settings = OpenXRSettings.GetSettingsForBuildTargetGroup(group);
      settings.renderMode = OpenXRSettings.RenderMode.SinglePassInstanced;
      foreach (var f in settings.GetFeatures()) {
        string name = f.GetType().Name;
        bool on = name is "OculusTouchControllerProfile" or "MetaQuestTouchPlusControllerProfile" or "HandInteractionProfile" or "FoveatedRenderingFeature"
          || group == BuildTargetGroup.Android && name == "MetaQuestFeature";
        f.enabled = on;
        if (on) Debug.Log($"LUMORA {group}: {name}");
        if (name == "MetaQuestFeature") {
          // The app is asked to require eye tracking when the Quest Pro is on the list, and no other headset has it
          var o = new SerializedObject(f);
          var devices = o.FindProperty("targetDevices");
          for (int i = 0; i < devices.arraySize; i++) {
            var d = devices.GetArrayElementAtIndex(i);
            d.FindPropertyRelative("enabled").boolValue = d.FindPropertyRelative("manifestName").stringValue is "quest2" or "eureka" or "quest3s";
          }
          o.ApplyModifiedPropertiesWithoutUndo();
        }
        EditorUtility.SetDirty(f);
      }
      EditorUtility.SetDirty(settings);
    }
    EditorUtility.SetDirty(all);
    AssetDatabase.SaveAssets();
  }

  // ------------------------------------------------------------ models
  static void Models() {
    foreach (var guid in AssetDatabase.FindAssets("t:Texture2D", new[] { "Assets/ThirdParty" })) {
      string path = AssetDatabase.GUIDToAssetPath(guid), name = Path.GetFileNameWithoutExtension(path).ToLower();
      if (AssetImporter.GetAtPath(path) is not TextureImporter t) continue;
      bool normal = name.Contains("normal") || name.Contains("_nor_"), data = name.Contains("rough") || name.Contains("_arm_") || name.Contains("metal") || name.Contains("alpha") || name.Contains("opacity_1k") || name.Contains("specular");
      t.textureType = normal ? TextureImporterType.NormalMap : TextureImporterType.Default;
      t.sRGBTexture = !normal && !data;
      t.maxTextureSize = path.Contains("Doctor") ? 2048 : 1024;
      t.anisoLevel = 4;
      t.alphaIsTransparency = name.Contains("opacity_color");
      t.isReadable = name.Contains("_alpha_") || name.Contains("opacity_1k") || path.Contains("Models") && name.Contains("_diff");
      AssetDatabase.WriteImportSettingsIfDirty(path);
    }
    foreach (var guid in AssetDatabase.FindAssets("t:Model", new[] { "Assets/ThirdParty" })) {
      string path = AssetDatabase.GUIDToAssetPath(guid);
      var m = (ModelImporter)AssetImporter.GetAtPath(path);
      bool person = path.Contains("Rocketbox");
      m.importCameras = m.importLights = false;
      m.materialImportMode = path.Contains("Animations") ? ModelImporterMaterialImportMode.None : ModelImporterMaterialImportMode.ImportStandard;
      m.animationType = person ? ModelImporterAnimationType.Generic : ModelImporterAnimationType.None;
      m.importAnimation = path.Contains("Animations");
      m.importBlendShapes = path.Contains("Doctor");
      if (path.Contains("Doctor")) m.importBlendShapeNormals = ModelImporterNormals.None;
      // Only what stands in the room has baked light
      m.generateSecondaryUV = !person && !new[] { "fern", "shrub", "rock", "tree_", "Lantern" }.Any(path.Contains);
      m.isReadable = !person;
      if (path.Contains("Animations")) {
        var clips = m.defaultClipAnimations;
        foreach (var c in clips) { c.name = Path.GetFileNameWithoutExtension(path); c.loopTime = path.Contains("sit_chair") && !path.Contains("gestic"); c.loopPose = c.loopTime; }
        m.clipAnimations = clips;
      }
      AssetDatabase.WriteImportSettingsIfDirty(path);
    }
    AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
  }

  static readonly Dictionary<string, Material> cache = new();
  static Material Save(Material m, string name) {
    string path = $"{Made}/{name}.mat";
    AssetDatabase.DeleteAsset(path);
    AssetDatabase.CreateAsset(m, path);
    return cache[name] = m;
  }
  static Texture2D Tex(string path) => AssetDatabase.LoadAssetAtPath<Texture2D>(path);
  static Material Lit(string name, Texture2D colour, Texture2D normal, float smooth, Color tint, Vector2? tile = null, float metal = 0) {
    if (cache.TryGetValue(name, out var had) && had != null) return had;
    var m = new Material(Shader.Find("Universal Render Pipeline/Lit")) { enableInstancing = true };
    m.SetTexture("_BaseMap", colour);
    m.SetColor("_BaseColor", tint);
    m.SetFloat("_Smoothness", smooth);
    m.SetFloat("_Metallic", metal);
    if (normal != null) { m.SetTexture("_BumpMap", normal); m.EnableKeyword("_NORMALMAP"); }
    if (tile != null) m.SetTextureScale("_BaseMap", tile.Value);
    return Save(m, name);
  }
  static void Cut(Material m, float at) { m.SetFloat("_AlphaClip", 1); m.SetFloat("_Cutoff", at); m.EnableKeyword("_ALPHATEST_ON"); m.SetFloat("_Cull", 0); m.renderQueue = (int)RenderQueue.AlphaTest; m.SetOverrideTag("RenderType", "TransparentCutout"); }

  static Texture2D Find(string folder, string about, params string[] kinds) {
    var files = Directory.GetFiles(folder).Where(f => !f.EndsWith(".meta")).Select(f => f.Replace('\\', '/')).ToArray();
    foreach (var kind in kinds) {
      var hit = files.FirstOrDefault(f => Path.GetFileName(f).StartsWith(about, StringComparison.OrdinalIgnoreCase) && Path.GetFileName(f).Contains(kind)) ?? files.FirstOrDefault(f => Path.GetFileName(f).Contains(kind));
      if (hit != null) return Tex(hit);
    }
    return null;
  }
  /// Colour and cut-out in one picture, for leaves.
  static Texture2D WithAlpha(string name, Texture2D colour, Texture2D alpha) {
    string path = $"{Made}/{name}_leaf.png";
    if (!File.Exists(path)) {
      var o = new Texture2D(colour.width, colour.height, TextureFormat.RGBA32, true);
      var c = colour.GetPixels();
      for (int y = 0; y < o.height; y++) for (int x = 0; x < o.width; x++) c[y * o.width + x].a = alpha.GetPixelBilinear((x + 0.5f) / o.width, (y + 0.5f) / o.height).r;
      o.SetPixels(c);
      File.WriteAllBytes(path, o.EncodeToPNG());
      AssetDatabase.ImportAsset(path);
      var t = (TextureImporter)AssetImporter.GetAtPath(path);
      t.alphaIsTransparency = true;
      t.mipMapsPreserveCoverage = true;
      t.alphaTestReferenceValue = 0.4f;
      t.maxTextureSize = 1024;
      t.SaveAndReimport();
    }
    return Tex(path);
  }

  static GameObject Prop(string name, Transform parent, Vector3 at, float turn, float scale = 1, float smooth = 0.25f, Color? tint = null, bool still = true) {
    var model = AssetDatabase.LoadAssetAtPath<GameObject>($"{Poly}/Models/{name}/{name}.fbx");
    var holder = new GameObject(name);
    holder.transform.SetParent(parent, false);
    var o = (GameObject)PrefabUtility.InstantiatePrefab(model, holder.transform);
    string folder = $"{Poly}/Models/{name}/textures";
    foreach (var r in o.GetComponentsInChildren<MeshRenderer>()) {
      r.sharedMaterials = r.sharedMaterials.Select((m, i) => {
        string part = m != null ? m.name : name;
        var alpha = Find(folder, part, "_alpha_", "_opacity_");
        var colour = Find(folder, part, "_diff_", "_diffuse", "_col");
        if (alpha != null && colour != null) colour = WithAlpha(part, colour, alpha);
        var lit = Lit("prop_" + name + "_" + part, colour, Find(folder, part, "_nor_gl"), smooth, tint ?? Color.white);
        if (alpha != null) Cut(lit, 0.4f);
        return lit;
      }).ToArray();
      if (still) GameObjectUtility.SetStaticEditorFlags(r.gameObject, StaticEditorFlags.ContributeGI | StaticEditorFlags.BatchingStatic | StaticEditorFlags.ReflectionProbeStatic);
      r.scaleInLightmap = 0.5f;
    }
    var b = Size(holder);
    // Stood on its base, centred, whatever the file's own origin is
    o.transform.localPosition -= new Vector3(b.center.x, b.min.y, b.center.z);
    holder.transform.localScale = Vector3.one * scale;
    holder.transform.SetPositionAndRotation(at, Quaternion.Euler(0, turn, 0));
    Debug.Log($"LUMORA prop {name}: {b.size.x:0.00} x {b.size.y:0.00} x {b.size.z:0.00} m, {o.GetComponentsInChildren<MeshFilter>().Sum(f => f.sharedMesh.triangles.Length / 3)} triangles");
    return holder;
  }
  static Bounds Size(GameObject o) {
    var rs = o.GetComponentsInChildren<Renderer>();
    var b = rs[0].bounds;
    foreach (var r in rs) b.Encapsulate(r.bounds);
    return b;
  }

  // ------------------------------------------------------------ the doctor's room
  static GameObject Box(string name, Transform parent, Vector3 from, Vector3 to, Material m) {
    var size = to - from;
    var mesh = new Mesh { name = name };
    var v = new List<Vector3>(); var n = new List<Vector3>(); var uv = new List<Vector2>(); var t = new List<int>();
    foreach (var way in new[] { Vector3.up, Vector3.down, Vector3.left, Vector3.right, Vector3.forward, Vector3.back }) {
      Vector3 a = way.y != 0 ? Vector3.right : Vector3.up, b = Vector3.Cross(way, a);
      int k = v.Count;
      foreach (var (i, j) in new[] { (-1, -1), (1, -1), (-1, 1), (1, 1) }) {
        var p = Vector3.Scale((way + a * i + b * j) * 0.5f, size);
        v.Add(p); n.Add(way);
        var w = p + (from + to) / 2;
        uv.Add(way.y != 0 ? new Vector2(w.x, w.z) : way.x != 0 ? new Vector2(w.z, w.y) : new Vector2(w.x, w.y)); // one unit a metre
      }
      t.AddRange(new[] { k, k + 1, k + 2, k + 2, k + 1, k + 3 });
    }
    mesh.SetVertices(v); mesh.SetNormals(n); mesh.SetUVs(0, uv); mesh.SetTriangles(t, 0);
    mesh.RecalculateTangents(); mesh.RecalculateBounds();
    Unwrapping.GenerateSecondaryUVSet(mesh);
    AssetDatabase.CreateAsset(mesh, AssetDatabase.GenerateUniqueAssetPath($"{Made}/Room/{name}.asset"));
    var o = new GameObject(name, typeof(MeshFilter), typeof(MeshRenderer));
    o.transform.SetParent(parent, false);
    o.transform.localPosition = (from + to) / 2;
    o.GetComponent<MeshFilter>().sharedMesh = mesh;
    o.GetComponent<MeshRenderer>().sharedMaterial = m;
    GameObjectUtility.SetStaticEditorFlags(o, StaticEditorFlags.ContributeGI | StaticEditorFlags.BatchingStatic | StaticEditorFlags.ReflectionProbeStatic);
    return o;
  }
  static Material Surface(string texture, float smooth, Color tint, float perMetre) =>
    Lit("surface_" + texture + ColorUtility.ToHtmlStringRGB(tint), Tex($"{Poly}/Textures/{texture}_color.jpg"), Tex($"{Poly}/Textures/{texture}_normal.jpg"), smooth, tint, Vector2.one * perMetre);

  [MenuItem("Lumora/2 Rebuild the room")]
  public static void Room() {
    cache.Clear();
    AssetDatabase.DeleteAsset(Made + "/Room");
    AssetDatabase.CreateFolder(Made, "Room");
    var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
    var room = new GameObject("Room").transform;
    var wall = Surface("beige_wall_001", 0.08f, new Color(0.86f, 0.83f, 0.78f), 0.5f);
    var dark = Surface("oak_veneer_01", 0.32f, new Color(0.40f, 0.27f, 0.19f), 0.8f);
    var oak = Surface("oak_veneer_01", 0.30f, new Color(0.82f, 0.68f, 0.54f), 0.8f);
    var floor = Surface("laminate_floor_02", 0.46f, new Color(0.78f, 0.68f, 0.60f), 0.42f);
    var rug = Surface("poly_wool_herringbone", 0.05f, new Color(0.62f, 0.68f, 0.64f), 1.6f);
    var white = Lit("white", null, null, 0.1f, new Color(0.84f, 0.82f, 0.78f));

    // Six by seven metres, open to the sea ahead
    const float w = 3.1f, front = 4.3f, back = -2.6f, high = 2.9f;
    Box("Floor", room, new Vector3(-w, -0.1f, back), new Vector3(w, 0, front + 1.7f), floor);
    Box("Ceiling", room, new Vector3(-w, high, back), new Vector3(w, high + 0.15f, front + 0.5f), white);
    Box("Left", room, new Vector3(-w - 0.15f, 0, back), new Vector3(-w, high, front), wall);
    Box("Right", room, new Vector3(w, 0, back), new Vector3(w + 0.15f, high, front), wall);
    Box("Behind", room, new Vector3(-w, 0, back - 0.15f), new Vector3(w, high, back), wall);
    // Window wall: glass from the floor, thin oak posts
    Box("Head", room, new Vector3(-w, 2.55f, front), new Vector3(w, high, front + 0.16f), wall);
    foreach (float x in new[] { -w, -w / 3, w / 3, w }) Box("Post", room, new Vector3(x - 0.035f, 0, front), new Vector3(x + 0.035f, 2.55f, front + 0.12f), dark);
    Box("Sill", room, new Vector3(-w, 0, front), new Vector3(w, 0.06f, front + 0.12f), dark);
    // Terrace rail
    Box("Rail", room, new Vector3(-w, 0.92f, front + 1.6f), new Vector3(w, 0.96f, front + 1.66f), dark);
    for (int i = 0; i <= 8; i++) Box("Baluster", room, new Vector3(-w + i * w / 4 - 0.012f, 0, front + 1.61f), new Vector3(-w + i * w / 4 + 0.012f, 0.92f, front + 1.645f), dark);
    // Oak slats along the left
    for (int i = 0; i < 34; i++) Box("Slat", room, new Vector3(-w, 0.09f, 0.35f + i * 0.115f), new Vector3(-w + 0.035f, high, 0.35f + i * 0.115f + 0.055f), oak);
    foreach (float s in new[] { -1f, 1f }) Box("Skirting", room, new Vector3(s > 0 ? w - 0.015f : -w, 0, back), new Vector3(s > 0 ? w : -w + 0.015f, 0.09f, front), white);
    Box("Rug", room, new Vector3(-1.55f, 0, -0.75f), new Vector3(1.55f, 0.014f, 2.75f), rug);

    Prop("modern_arm_chair_01", room, new Vector3(-0.22f, 0.014f, 1.98f), 172, 1, 0.2f);
    Prop("modern_arm_chair_01", room, new Vector3(0, 0.014f, -0.12f), 0, 1, 0.2f);
    Prop("modern_coffee_table_01", room, new Vector3(0.74f, 0.014f, 1.06f), 90, 0.8f, 0.35f);
    Prop("side_table_01", room, new Vector3(-1.12f, 0, 2.18f), 0, 1, 0.3f);
    Prop("ceramic_vase_03", room, new Vector3(-1.12f, 0.55f, 2.18f), 20, 0.8f, 0.55f);
    Prop("wooden_display_shelves_01", room, new Vector3(w - 0.24f, 0, 1.55f), -90, 1, 0.25f);
    Prop("book_encyclopedia_set_01", room, new Vector3(w - 0.24f, 0.80f, 1.45f), -90, 1, 0.3f);
    Prop("sofa_03", room, new Vector3(w - 0.62f, 0, -0.75f), -90, 1, 0.15f);
    Prop("potted_plant_02", room, new Vector3(-w + 0.55f, 0, front - 0.62f), 40, 1, 0.3f);
    Prop("potted_plant_04", room, new Vector3(0.80f, 0.325f, 1.34f), 0, 0.6f, 0.3f);
    Prop("potted_plant_02", room, new Vector3(w - 0.50f, 0, front - 0.55f), 200, 0.9f, 0.3f);
    Prop("ceramic_vase_01", room, new Vector3(w - 0.25f, 1.25f, 1.80f), 0, 0.8f, 0.55f);
    var picture = Prop("hanging_picture_frame_01", room, new Vector3(w - 0.03f, 1.35f, -0.75f), -90, 1.3f, 0.4f);
    Prop("modern_ceiling_lamp_01", room, new Vector3(0.4f, high - 0.72f, 0.95f), 0, 1, 0.4f);

    // Light: sky and low sun through the window, one warm lamp
    RenderSettings.ambientMode = AmbientMode.Trilight;
    RenderSettings.ambientSkyColor = new Color(0.34f, 0.36f, 0.40f);
    RenderSettings.ambientEquatorColor = new Color(0.30f, 0.26f, 0.25f);
    RenderSettings.ambientGroundColor = new Color(0.14f, 0.12f, 0.11f);
    RenderSettings.skybox = null;
    Light Lamp(string name, LightType type, Color c, float power, LightmapBakeType mode) {
      var l = new GameObject(name).AddComponent<Light>();
      l.transform.SetParent(room, false);
      l.type = type; l.color = c; l.intensity = power; l.lightmapBakeType = mode;
      l.shadows = mode == LightmapBakeType.Baked ? LightShadows.Soft : LightShadows.None;
      return l;
    }
    var window = Lamp("Window", LightType.Rectangle, new Color(1, 0.88f, 0.80f), 2.1f, LightmapBakeType.Baked);
    window.areaSize = new Vector2(w * 2 - 0.2f, 2.4f);
    window.transform.SetPositionAndRotation(new Vector3(0, 1.3f, front - 0.02f), Quaternion.LookRotation(Vector3.back));
    var sun = Lamp("Low sun", LightType.Directional, new Color(1, 0.72f, 0.50f), 0.9f, LightmapBakeType.Baked);
    sun.transform.rotation = Quaternion.LookRotation(new Vector3(-0.42f, -0.30f, -0.95f));
    var lamp = Lamp("Ceiling lamp", LightType.Point, new Color(1, 0.82f, 0.64f), 0.9f, LightmapBakeType.Baked);
    lamp.transform.position = new Vector3(0.4f, high - 0.80f, 0.95f);
    lamp.range = 7;
    var corner = Lamp("Corner lamp", LightType.Point, new Color(1, 0.78f, 0.56f), 1.3f, LightmapBakeType.Baked);
    corner.transform.position = new Vector3(1.9f, 1.75f, -1.5f);
    corner.range = 6;
    // One live light so the doctor's face keeps its shape
    var key = Lamp("Face", LightType.Directional, new Color(1, 0.94f, 0.88f), 0.78f, LightmapBakeType.Realtime);
    key.transform.rotation = Quaternion.LookRotation(new Vector3(-0.55f, -0.42f, 0.75f));
    key.cullingMask = 1 << 3;
    var rim = Lamp("Rim", LightType.Point, new Color(1, 0.72f, 0.48f), 1.1f, LightmapBakeType.Realtime);
    rim.transform.position = new Vector3(0.9f, 1.9f, 3.0f);
    rim.range = 3;
    rim.cullingMask = 1 << 3;

    var probes = new GameObject("Probes").AddComponent<LightProbeGroup>();
    probes.transform.SetParent(room, false);
    var spots = new List<Vector3>();
    foreach (float x in new[] { -2.6f, -1.2f, 0, 1.2f, 2.5f }) foreach (float y in new[] { 0.2f, 0.9f, 1.4f, 2.4f }) foreach (float z in new[] { -2f, -0.6f, 0.8f, 1.9f, 2.8f, 3.9f }) spots.Add(new Vector3(x, y, z));
    probes.probePositions = spots.ToArray();
    var mirror = new GameObject("Reflections").AddComponent<ReflectionProbe>();
    mirror.transform.SetParent(room, false);
    mirror.transform.position = new Vector3(0, 1.4f, 1);
    mirror.size = new Vector3(6.4f, 3, 7);
    mirror.boxProjection = true;
    mirror.resolution = 128;

    var doctor = MakeDoctor(room);

    // The visit itself
    var visit = new GameObject("Visit").AddComponent<Visit>();
    visit.room = room.gameObject;
    visit.doctor = doctor;
    visit.roomLights = new[] { key, rim };
    var spot = new GameObject("Board spot").transform;
    spot.position = new Vector3(0.90f, 1.27f, 1.50f);
    spot.rotation = Quaternion.LookRotation(spot.position - new Vector3(0, Rig.EyeHeight, 0));
    visit.boardSpot = spot;
    visit.font = MakeFont();
    visit.forest = MakeForest();
    visit.gameObject.AddComponent<Trial>().visit = visit;

    var bake = new LightingSettings {
      name = "Baking", bakedGI = true, realtimeGI = false, lightmapper = LightingSettings.Lightmapper.ProgressiveCPU, mixedBakeMode = MixedLightingMode.IndirectOnly,
      lightmapResolution = 28, lightmapPadding = 3, lightmapMaxSize = 2048, directionalityMode = LightmapsMode.NonDirectional, lightmapCompression = LightmapCompression.HighQuality,
      directSampleCount = 32, indirectSampleCount = 256, environmentSampleCount = 128, maxBounces = 3, ao = true, aoMaxDistance = 0.6f, filteringMode = LightingSettings.FilterMode.Auto,
    };
    AssetDatabase.DeleteAsset(Made + "/Baking.lighting");
    AssetDatabase.CreateAsset(bake, Made + "/Baking.lighting");
    Lightmapping.lightingSettings = bake;
    EditorSceneManager.SaveScene(scene, Scene);
    EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(Scene, true) };
    var clock = System.Diagnostics.Stopwatch.StartNew();
    bool ok = Lightmapping.Bake();
    Debug.Log($"LUMORA light baked: {ok}, {LightmapSettings.lightmaps.Length} maps, {clock.Elapsed.TotalSeconds:0} s");
    EditorSceneManager.SaveScene(scene, Scene);
  }

  static TMP_FontAsset MakeFont() {
    if (!Directory.Exists("Assets/TextMesh Pro")) {
      AssetDatabase.ImportPackage("Packages/com.unity.ugui/Package Resources/TMP Essential Resources.unitypackage", false);
      AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
    }
    string path = Made + "/Text.asset";
    AssetDatabase.DeleteAsset(path);
    var source = AssetDatabase.LoadAssetAtPath<Font>("Assets/App/Fonts/HankenGrotesk.ttf");
    var font = TMP_FontAsset.CreateFontAsset(source, 72, 8, UnityEngine.TextCore.LowLevel.GlyphRenderMode.SDFAA, 1024, 1024, AtlasPopulationMode.Dynamic);
    var all = new string(Enumerable.Range(32, 95).Select(c => (char)c).Concat("“”‘’–—…éè·•°").ToArray());
    font.TryAddCharacters(all, out var missing);
    if (!string.IsNullOrEmpty(missing)) Debug.LogWarning("LUMORA font lacks: " + missing);
    AssetDatabase.CreateAsset(font, path);
    font.material.name = "Text material";
    AssetDatabase.AddObjectToAsset(font.material, font);
    foreach (var t in font.atlasTextures) { t.name = "Text atlas"; AssetDatabase.AddObjectToAsset(t, font); }
    EditorUtility.SetDirty(font);
    AssetDatabase.SaveAssets();
    return font;
  }

  static Forest MakeForest() {
    var f = new GameObject("Forest").AddComponent<Forest>();
    Texture2D T(string n) => Tex($"{Poly}/Textures/{n}.jpg");
    f.bark = T("bark_brown_02_color");
    f.barkNormal = T("bark_brown_02_normal");
    f.leaves = T("forest_leaves_02_color");
    f.leavesNormal = T("forest_leaves_02_normal");
    f.mud = T("brown_mud_leaves_01_color");
    var list = new List<Forest.Piece>();
    foreach (var (name, moss, bend, thin) in new[] { ("fern_02", 0f, 0.8f, 1.1f), ("shrub_sorrel_01", 0f, 0.5f, 1.0f), ("rock_07", 0.95f, 0f, 0f), ("rock_09", 0.95f, 0f, 0f), ("tree_stump_01", 0.7f, 0f, 0f) }) {
      var o = Prop(name, null, Vector3.zero, 0, 1, 0.2f, null, false);
      var parts = o.GetComponentsInChildren<MeshFilter>();
      // A set of plants lies side by side in its file: use the biggest single one
      var part = parts.OrderByDescending(p => p.sharedMesh.vertexCount).First();
      var mesh = UnityEngine.Object.Instantiate(part.sharedMesh);
      var v = mesh.vertices;
      var n = mesh.normals;
      var to = part.transform.localToWorldMatrix;
      for (int i = 0; i < v.Length; i++) { v[i] = to.MultiplyPoint3x4(v[i]); n[i] = to.MultiplyVector(n[i]).normalized; }
      var low = v.Aggregate(Vector3.Min);
      var top = v.Aggregate(Vector3.Max);
      for (int i = 0; i < v.Length; i++) v[i] -= new Vector3((low.x + top.x) / 2, low.y, (low.z + top.z) / 2);
      mesh.vertices = v;
      mesh.normals = n;
      mesh.uv2 = null;
      mesh.colors = null;
      mesh.RecalculateBounds();
      mesh.name = name;
      AssetDatabase.CreateAsset(mesh, $"{Made}/Room/{name}_piece.asset");
      var lit = part.GetComponent<MeshRenderer>().sharedMaterial;
      var m = new Material(Shader.Find("Lumora/Woodland")) { enableInstancing = true };
      m.SetTexture("_BaseMap", lit.GetTexture("_BaseMap"));
      m.SetFloat("_Cutoff", lit.IsKeywordEnabled("_ALPHATEST_ON") ? 0.4f : 0);
      if (moss > 0) { m.SetTexture("_BumpMap", lit.GetTexture("_BumpMap")); m.SetFloat("_Bump", 1); }
      m.SetFloat("_Moss", moss);
      m.SetFloat("_Bend", bend);
      m.SetFloat("_Thin", thin);
      float size = Mathf.Max(top.x - low.x, top.y - low.y, top.z - low.z);
      Debug.Log($"LUMORA forest {name}: {mesh.triangles.Length / 3} triangles, {size:0.00} m");
      list.Add(new Forest.Piece { name = name, mesh = mesh, material = Save(m, "forest_" + name), unit = (name.StartsWith("rock") || name.StartsWith("tree") ? 0.9f : name.StartsWith("fern") ? 0.75f : 0.24f) / size });
      UnityEngine.Object.DestroyImmediate(o);
    }
    f.pieces = list.ToArray();
    f.rocks = list.Where(p => p.name.StartsWith("rock")).Select(p => {
      var mesh = UnityEngine.Object.Instantiate(p.mesh);
      var b = mesh.bounds;
      float by = 2 / Mathf.Max(b.size.x, b.size.y, b.size.z);
      mesh.vertices = mesh.vertices.Select(v => (v - b.center) * by).ToArray();
      mesh.colors = mesh.vertices.Select(v => new Color(0.23f, 0.23f, 0.22f, 0)).ToArray();
      mesh.RecalculateBounds();
      mesh.name = p.name + " plain";
      AssetDatabase.CreateAsset(mesh, $"{Made}/Room/{p.name}_plain.asset");
      return mesh;
    }).ToArray();
    return f;
  }

  static Doctor MakeDoctor(Transform room) {
    string Skin(string part, string kind) => $"{Rocket}/Doctor/f153_{part}_{kind}.tga";
    var model = AssetDatabase.LoadAssetAtPath<GameObject>(Rocket + "/Doctor/Doctor.fbx");
    var o = (GameObject)PrefabUtility.InstantiatePrefab(model, room);
    o.name = "Doctor";
    o.transform.SetPositionAndRotation(new Vector3(-0.22f, 0.014f, 1.92f), Quaternion.Euler(0, 172, 0));
    foreach (var t in o.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = 3;
    var faces = new List<SkinnedMeshRenderer>();
    foreach (var r in o.GetComponentsInChildren<SkinnedMeshRenderer>(true)) {
      string low = r.name.ToLower();
      if (low.Contains("poly") && !low.Contains("hipoly")) { r.gameObject.SetActive(false); continue; }
      Debug.Log($"LUMORA doctor mesh {r.name}: {r.sharedMesh.vertexCount} points, {r.sharedMesh.blendShapeCount} shapes, materials {string.Join(", ", r.sharedMaterials.Select(m => m ? m.name : "none"))}");
      if (r.sharedMesh.blendShapeCount > 0) { faces.Add(r); Debug.Log("LUMORA shapes: " + string.Join(" ", Enumerable.Range(0, r.sharedMesh.blendShapeCount).Select(r.sharedMesh.GetBlendShapeName))); }
      r.sharedMaterials = r.sharedMaterials.Select(m => {
        string n = (m ? m.name : "body").ToLower();
        string part = n.Contains("head") ? "head" : n.Contains("opacity") ? "opacity" : n.Contains("stet") ? "stetoskop" : "body";
        var lit = Lit("doctor_" + part, Tex(Skin(part, "color")), part == "opacity" ? null : Tex(Skin(part, "normal")), part == "head" ? 0.36f : part == "stetoskop" ? 0.6f : 0.18f, Color.white);
        if (part == "opacity") { Cut(lit, 0.35f); lit.SetFloat("_Smoothness", 0.25f); lit.SetFloat("_AlphaToMask", 1); }
        return lit;
      }).ToArray();
      r.updateWhenOffscreen = true;
      r.lightProbeUsage = LightProbeUsage.BlendProbes;
      r.shadowCastingMode = ShadowCastingMode.Off;
      r.quality = SkinQuality.Bone4;
    }

    AnimationClip Clip(string name) => AssetDatabase.LoadAllAssetsAtPath($"{Rocket}/Animations/{name}.fbx").OfType<AnimationClip>().FirstOrDefault(c => !c.name.StartsWith("__"));
    string path = Made + "/Doctor.controller";
    AssetDatabase.DeleteAsset(path);
    var control = AnimatorController.CreateAnimatorControllerAtPath(path);
    var sit = control.layers[0].stateMachine;
    var names = new[] { "sit_chair_idle_neutral_01", "sit_chair_breathe_01", "sit_chair_idle_relaxed_01", "sit_chair_idle_neutral_02" };
    var states = names.Select(n => { var s = sit.AddState(n); s.motion = Clip(n); return s; }).ToArray();
    sit.defaultState = states[0];
    for (int i = 0; i < states.Length; i++) {
      var next = states[i].AddTransition(states[(i + 1) % states.Length]);
      next.hasExitTime = true; next.exitTime = 0.98f; next.hasFixedDuration = true; next.duration = 1.2f;
    }
    // Arms and head move with her words while she stays seated
    var mask = new AvatarMask { name = "Upper body" };
    var bones = o.GetComponentsInChildren<Transform>(true).Where(t => t != o.transform).ToArray();
    mask.transformCount = bones.Length;
    for (int i = 0; i < bones.Length; i++) {
      string p = AnimationUtility.CalculateTransformPath(bones[i], o.transform);
      mask.SetTransformPath(i, p);
      mask.SetTransformActive(i, p.Contains("Clavicle") || p.Contains("Neck"));
    }
    AssetDatabase.AddObjectToAsset(mask, control);
    var layer = new AnimatorControllerLayer { name = "Gestures", defaultWeight = 1, avatarMask = mask, blendingMode = AnimatorLayerBlendingMode.Override, stateMachine = new AnimatorStateMachine { name = "Gestures", hideFlags = HideFlags.HideInHierarchy } };
    AssetDatabase.AddObjectToAsset(layer.stateMachine, control);
    control.AddLayer(layer);
    var rest = layer.stateMachine.AddState("Rest"); // empty: lets the seated pose through
    layer.stateMachine.defaultState = rest;
    var talks = new[] { "gestic_talk_neutral_01", "gestic_talk_neutral_02", "gestic_talk_neutral_03", "gestic_talk_relaxed_01", "gestic_talk_relaxed_02", "gestic_talk_self-assured_01" };
    var nods = new[] { "gestic_listen_accept_01", "gestic_listen_accept_02", "gestic_listen_neutral_01", "gestic_listen_relaxed_01", "sit_chair_gestic_thoughtful" };
    foreach (var n in talks.Concat(nods)) {
      var clip = Clip(n);
      if (clip == null) { Debug.LogError("LUMORA missing clip " + n); continue; }
      var s = layer.stateMachine.AddState(n);
      s.motion = clip;
      var home = s.AddTransition(rest);
      home.hasExitTime = true; home.exitTime = 0.85f; home.hasFixedDuration = true; home.duration = 0.6f;
    }
    if (!o.TryGetComponent<Animator>(out var body)) body = o.AddComponent<Animator>();
    body.runtimeAnimatorController = control;
    body.applyRootMotion = false;
    body.cullingMode = AnimatorCullingMode.AlwaysAnimate;

    var head = bones.FirstOrDefault(b => b.name == "Bip01 Head") ?? o.transform;
    var mouth = new GameObject("Voice").AddComponent<AudioSource>();
    mouth.transform.SetParent(head, false);
    mouth.spatialBlend = 0.85f;
    mouth.minDistance = 1.6f;
    mouth.maxDistance = 12;
    mouth.playOnAwake = false;
    var d = o.AddComponent<Doctor>();
    d.body = body;
    d.voice = mouth;
    d.faces = faces.ToArray();
    d.talks = talks;
    d.nods = nods;
    d.idles = names;
    return d;
  }

  // ------------------------------------------------------------ shader check
  /// Compiles every shader for the PC and for both eyes of the headset, without a build.
  [MenuItem("Lumora/Check the shaders")]
  public static void Shaders() {
    int bad = 0;
    foreach (var guid in AssetDatabase.FindAssets("t:Shader", new[] { "Assets/App/Shaders" })) {
      var shader = AssetDatabase.LoadAssetAtPath<Shader>(AssetDatabase.GUIDToAssetPath(guid));
      var sub = ShaderUtil.GetShaderData(shader).GetSubshader(0);
      for (int i = 0; i < sub.PassCount; i++)
        foreach (var (platform, target, words) in new[] {
          (UnityEditor.Rendering.ShaderCompilerPlatform.D3D, BuildTarget.StandaloneWindows64, new string[0]),
          (UnityEditor.Rendering.ShaderCompilerPlatform.D3D, BuildTarget.StandaloneWindows64, new[] { "STEREO_INSTANCING_ON" }),
          (UnityEditor.Rendering.ShaderCompilerPlatform.GLES3x, BuildTarget.WebGL, new string[0]),
          (UnityEditor.Rendering.ShaderCompilerPlatform.Vulkan, BuildTarget.Android, new[] { "STEREO_MULTIVIEW_ON" }) })
          foreach (var part in new[] { UnityEditor.Rendering.ShaderType.Vertex, UnityEditor.Rendering.ShaderType.Fragment }) {
            var made = sub.GetPass(i).CompileVariant(part, words, platform, target);
            foreach (var m in made.Messages) if (m.severity == UnityEditor.Rendering.ShaderCompilerMessageSeverity.Error || !made.Success) Debug.Log($"LUMORA shader {shader.name} {platform} {part} {string.Join(" ", words)}: {m.message} ({Path.GetFileName(m.file)}:{m.line})");
            if (!made.Success) bad++;
          }
    }
    Debug.Log($"LUMORA shaders checked, {bad} failed");
  }

  // ------------------------------------------------------------ apps
  static void Make(BuildTarget target, string to) {
    Directory.CreateDirectory(Path.GetDirectoryName(to));
    var report = BuildPipeline.BuildPlayer(new BuildPlayerOptions { scenes = new[] { Scene }, target = target, locationPathName = to, options = BuildOptions.CompressWithLz4 });
    var s = report.summary;
    Debug.Log($"LUMORA build {target}: {s.result}, {s.totalErrors} errors, {s.totalSize / 1e6:0} MB, {s.totalTime.TotalMinutes:0.0} min");
    if (s.result != BuildResult.Succeeded && Application.isBatchMode) EditorApplication.Exit(3);
  }
  [MenuItem("Lumora/3 Build for Windows")] public static void Windows() => Make(BuildTarget.StandaloneWindows64, "Build/Windows/Lumora.exe");
  /// Goes straight into the website, which serves it at /game
  [MenuItem("Lumora/5 Build for browsers")]
  public static void Web() {
    var web = NamedBuildTarget.WebGL;
    PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.WebGL, false);
    PlayerSettings.SetGraphicsAPIs(BuildTarget.WebGL, new[] { GraphicsDeviceType.OpenGLES3 });
    PlayerSettings.WebGL.template = "PROJECT:Lumora";
    PlayerSettings.WebGL.compressionFormat = WebGLCompressionFormat.Brotli;
    PlayerSettings.WebGL.decompressionFallback = false;
    PlayerSettings.WebGL.nameFilesAsHashes = true;
    PlayerSettings.WebGL.dataCaching = true;
    PlayerSettings.WebGL.exceptionSupport = WebGLExceptionSupport.ExplicitlyThrownExceptionsOnly;
    PlayerSettings.SetManagedStrippingLevel(web, ManagedStrippingLevel.Low);
    EditorUserBuildSettings.webGLBuildSubtarget = WebGLTextureSubtarget.DXT;
    const string to = "../therapy-dashboard/public/game";
    if (Directory.Exists(to + "/Build")) Directory.Delete(to + "/Build", true); // file names change with every build
    Make(BuildTarget.WebGL, to);
  }
  [MenuItem("Lumora/4 Build for Quest")] public static void Quest() { Headset(); Make(BuildTarget.Android, "Build/Quest/Lumora.apk"); }
}
}

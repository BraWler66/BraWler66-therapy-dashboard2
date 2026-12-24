using System.IO;
using System.Xml;
using UnityEditor.Android;

namespace Lumora.EditorTools {
/// Tells the headset that the app uses the microphone and can be used with bare hands.
class Manifest : IPostGenerateGradleAndroidProject {
  public int callbackOrder => 10000;
  public void OnPostGenerateGradleAndroidProject(string path) {
    const string ns = "http://schemas.android.com/apk/res/android";
    string file = Path.Combine(path, "src/main/AndroidManifest.xml");
    var doc = new XmlDocument();
    doc.Load(file);
    void Need(string tag, string name, string required) {
      foreach (XmlElement e in doc.GetElementsByTagName(tag)) if (e.GetAttribute("name", ns) == name) return;
      var o = doc.CreateElement(tag);
      o.SetAttribute("name", ns, name);
      if (required != null) o.SetAttribute("required", ns, required);
      doc.DocumentElement.AppendChild(o);
    }
    Need("uses-permission", "android.permission.RECORD_AUDIO", null);
    Need("uses-permission", "com.oculus.permission.HAND_TRACKING", null);
    Need("uses-feature", "oculus.software.handtracking", "false");
    doc.Save(file);
  }
}
}

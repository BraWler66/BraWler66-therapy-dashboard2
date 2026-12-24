#if UNITY_WEBGL && !UNITY_EDITOR
using System.Runtime.InteropServices;

namespace Lumora {
/// What the web page does for the app. See Plugins/WebGL/Lumora.jslib.
static class Browser {
  [DllImport("__Internal")] public static extern string LumoraApi();
  [DllImport("__Internal")] public static extern string LumoraVisitor();
  [DllImport("__Internal")] public static extern int LumoraEntered();
  [DllImport("__Internal")] public static extern void LumoraStep(string step);
  [DllImport("__Internal")] public static extern void LumoraSubtitle(string words);
  [DllImport("__Internal")] public static extern void LumoraMicAsk();
  [DllImport("__Internal")] public static extern int LumoraMicState();
  [DllImport("__Internal")] public static extern void LumoraMicOpen();
  [DllImport("__Internal")] public static extern int LumoraMicRead(float[] into, int count);
  [DllImport("__Internal")] public static extern void LumoraMicClose();
  [DllImport("__Internal")] public static extern int LumoraDecode(byte[] mp3, int count);
  [DllImport("__Internal")] public static extern int LumoraDecoded(int id);
  [DllImport("__Internal")] public static extern int LumoraDecodedRate(int id);
  [DllImport("__Internal")] public static extern void LumoraDecodedCopy(int id, float[] into, int count);
  [DllImport("__Internal")] public static extern void LumoraSound(float[] levels);
  [DllImport("__Internal")] public static extern void LumoraNote(float pitch, float age, float level, float bend, int bird);
}
}
#endif

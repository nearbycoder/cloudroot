using System.Collections.Generic;
using System.Globalization;
#if UNITY_WEBGL && !UNITY_EDITOR
using System.Runtime.InteropServices;
#endif

namespace Cloudroot
{
    /// <summary>What the browser version does differently. Off the web, Active is false and the rest is never called.</summary>
    public static class Web
    {
#if UNITY_WEBGL && !UNITY_EDITOR
        public static bool Active => true;
        // Plugins/WebGL/Cloudroot.jslib
        [DllImport("__Internal")] static extern int CloudrootStore(string key, string value);
        [DllImport("__Internal")] static extern string CloudrootLoad(string key);
        [DllImport("__Internal")] static extern void CloudrootRemove(string key);
        [DllImport("__Internal")] static extern int CloudrootTouchFirst();
        [DllImport("__Internal")] static extern int CloudrootCanFullscreen();
        [DllImport("__Internal")] static extern int CloudrootIsFullscreen();
        [DllImport("__Internal")] static extern void CloudrootFullscreen(int on);
#else
        public static bool Active => false;
        static int CloudrootStore(string key, string value) => 0;
        static string CloudrootLoad(string key) => "";
        static void CloudrootRemove(string key) { }
        static int CloudrootTouchFirst() => 0;
        static int CloudrootCanFullscreen() => 0;
        static int CloudrootIsFullscreen() => 0;
        static void CloudrootFullscreen(int on) { }
#endif

        // Used when the browser refuses to store anything (blocked cookies, storage full): lasts until the tab closes.
        static readonly Dictionary<string, string> memory = new Dictionary<string, string>();
        static readonly Dictionary<string, float> numbers = new Dictionary<string, float>();

        /// <summary>False once the browser has refused to keep something.</summary>
        public static bool Keeps { get; private set; } = true;

        public static void Store(string key, string value)
        {
            Keeps = CloudrootStore(key, value) == 1;
            if (Keeps) memory.Remove(key); else memory[key] = value;
        }

        /// <summary>The stored text, or "" when there is none.</summary>
        public static string Load(string key) => memory.TryGetValue(key, out var v) ? v : CloudrootLoad(key);

        public static void Remove(string key) { memory.Remove(key); CloudrootRemove(key); }

        /// <summary>A setting. Volumes are read every frame, so these are remembered.</summary>
        public static float Number(string key, float def)
        {
            if (numbers.TryGetValue(key, out float v)) return v;
            return numbers[key] = float.TryParse(Load(key), NumberStyles.Float, CultureInfo.InvariantCulture, out v) ? v : def;
        }

        public static void SetNumber(string key, float v)
        {
            numbers[key] = v;
            Store(key, v.ToString(CultureInfo.InvariantCulture));
        }

        /// <summary>A phone or tablet: the main pointer is a finger.</summary>
        public static bool TouchFirst => CloudrootTouchFirst() == 1;

        public static bool CanFullscreen => CloudrootCanFullscreen() == 1;
        public static bool Fullscreen { get => CloudrootIsFullscreen() == 1; set => CloudrootFullscreen(value ? 1 : 0); }
    }
}

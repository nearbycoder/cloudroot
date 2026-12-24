using System;
using System.IO;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;

namespace Cloudroot.EditorTools
{
    /// <summary>Command-line builds: -executeMethod Cloudroot.EditorTools.BuildScript.BuildMac (etc).</summary>
    public static class BuildScript
    {
        static string Root => Path.GetFullPath(Path.Combine(Application.dataPath, "..", "..", "Builds"));
        static string[] Scenes => new[] { "Assets/Scenes/Main.unity" };

        static bool Dev => System.Environment.GetCommandLineArgs() is var a && Array.IndexOf(a, "-devBuild") >= 0;

        static void Build(BuildTarget target, BuildTargetGroup group, string path)
        {
            Directory.CreateDirectory(Path.GetDirectoryName(path));
            var opts = new BuildPlayerOptions
            {
                scenes = Scenes,
                target = target,
                targetGroup = group,
                locationPathName = path,
                options = Dev ? BuildOptions.Development : BuildOptions.None,
            };
            var report = BuildPipeline.BuildPlayer(opts);
            var s = report.summary;
            Debug.Log($"[Build] {target} -> {path}: {s.result}, {s.totalSize / (1024 * 1024)} MB, {s.totalTime.TotalSeconds:F0}s, errors={s.totalErrors}");
            if (s.result != BuildResult.Succeeded) throw new BuildFailedException($"{target} build failed");   // batch mode exits with 1
        }

        [MenuItem("Cloudroot/Build/macOS")]
        public static void BuildMac()
        {
            EditorUserBuildSettings.SetPlatformSettings("Standalone", "OSXUniversal", "Architecture", "x64ARM64");
            Build(BuildTarget.StandaloneOSX, BuildTargetGroup.Standalone, Path.Combine(Root, "mac", "Cloudroot.app"));
        }

        [MenuItem("Cloudroot/Build/Windows")]
        public static void BuildWindows() => Build(BuildTarget.StandaloneWindows64, BuildTargetGroup.Standalone, Path.Combine(Root, "windows", "Cloudroot.exe"));

        [MenuItem("Cloudroot/Build/Linux")]
        public static void BuildLinux() => Build(BuildTarget.StandaloneLinux64, BuildTargetGroup.Standalone, Path.Combine(Root, "linux", "Cloudroot.x86_64"));

        [MenuItem("Cloudroot/Build/Android APK")]
        public static void BuildAndroid()
        {
            EditorUserBuildSettings.buildAppBundle = false;
            Build(BuildTarget.Android, BuildTargetGroup.Android, Path.Combine(Root, "android", "Cloudroot.apk"));
        }

        /// <summary>The browser version, as a folder any plain file host can serve. tools/web.sh puts it on the website.</summary>
        [MenuItem("Cloudroot/Build/Web")]
        public static void BuildWeb()
        {
            PlayerSettings.WebGL.template = "PROJECT:Cloudroot";
            // GitHub Pages gzips these files itself, so the browser unpacks and compiles them as they arrive.
            PlayerSettings.WebGL.compressionFormat = WebGLCompressionFormat.Disabled;
            PlayerSettings.WebGL.decompressionFallback = false;
            PlayerSettings.WebGL.nameFilesAsHashes = true;     // a new version never mixes with files the browser kept
            PlayerSettings.WebGL.dataCaching = false;          // the browser's own cache does this, and keeps the compiled code too
            PlayerSettings.WebGL.threadsSupport = false;
            PlayerSettings.WebGL.wasm2023 = true;              // smaller and faster; Safari 16.4, Chrome 91, Firefox 89 and up
            PlayerSettings.WebGL.initialMemorySize = 128;
            PlayerSettings.WebGL.powerPreference = WebGLPowerPreference.HighPerformance;
            PlayerSettings.SetIl2CppCodeGeneration(NamedBuildTarget.WebGL, Il2CppCodeGeneration.OptimizeSize);
            PlayerSettings.SetManagedStrippingLevel(NamedBuildTarget.WebGL, ManagedStrippingLevel.Medium);
            EditorUserBuildSettings.SetPlatformSettings(BuildPipeline.GetBuildTargetName(BuildTarget.WebGL), "CodeOptimization", Dev ? "buildtimes" : "disksizelto");
            string path = Path.Combine(Root, "web");
            if (Directory.Exists(path)) Directory.Delete(path, true);   // hashed names would pile up
            // The music is a third of the download and nobody needs it to start playing, so Sfx.Fetch gets it afterwards.
            var all = AssetDatabase.LoadAssetAtPath<ArtLibrary>("Assets/Resources/ArtLibrary.asset").clips.ToArray();
            var music = Array.FindAll(all, c => c.name.StartsWith("music_"));
            SetClips(Array.FindAll(all, c => !c.name.StartsWith("music_")));
            try { Build(BuildTarget.WebGL, BuildTargetGroup.WebGL, path); }
            finally { SetClips(all); }
            Directory.CreateDirectory(Path.Combine(path, "StreamingAssets"));
            foreach (var m in music) File.Copy($"Assets/Audio/{m.name}.mp3", Path.Combine(path, "StreamingAssets", m.name + ".mp3"));
            // the loading screen needs to know how much is coming (servers only say how big the gzipped files are)
            string page = Path.Combine(path, "index.html"), html = File.ReadAllText(page);
            foreach (var kind in new[] { "data", "wasm" })
                html = html.Replace($"'{kind} bytes'", new FileInfo(Directory.GetFiles(Path.Combine(path, "Build"), "*." + kind)[0]).Length.ToString());
            File.WriteAllText(page, html);
        }

        static void SetClips(ArtLibrary.ClipEntry[] clips)
        {
            var lib = AssetDatabase.LoadAssetAtPath<ArtLibrary>("Assets/Resources/ArtLibrary.asset");
            lib.clips.Clear();
            lib.clips.AddRange(clips);
            EditorUtility.SetDirty(lib);
            AssetDatabase.SaveAssets();
        }

        [MenuItem("Cloudroot/Build/All")]
        public static void BuildAll() { BuildMac(); BuildWindows(); BuildLinux(); BuildAndroid(); BuildWeb(); }
    }
}

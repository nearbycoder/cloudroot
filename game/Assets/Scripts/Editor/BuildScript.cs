using System;
using System.IO;
using UnityEditor;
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
            if (s.result != BuildResult.Succeeded && Application.isBatchMode) EditorApplication.Exit(1);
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

        [MenuItem("Cloudroot/Build/All")]
        public static void BuildAll() { BuildMac(); BuildWindows(); BuildLinux(); BuildAndroid(); }
    }
}

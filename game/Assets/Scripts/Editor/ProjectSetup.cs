using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Cloudroot.EditorTools
{
    /// <summary>One-click (or -executeMethod) project setup: URP, materials, post FX, art library, scene, player settings.</summary>
    public static class ProjectSetup
    {
        const string Settings = "Assets/Settings";
        const string Mats = "Assets/Art/Materials";

        [MenuItem("Cloudroot/Setup Project (all)")]
        public static void SetupAll()
        {
            Dir(Settings); Dir(Mats); Dir("Assets/Scenes"); Dir("Assets/Art/Textures"); Dir("Assets/Audio");
            AssetDatabase.Refresh();
            SetupPlayer();
            SetupUrp();
            if (Directory.Exists("Assets/Resources/Sprites")) AssetDatabase.ImportAsset("Assets/Resources/Sprites", ImportAssetOptions.ImportRecursive | ImportAssetOptions.ForceUpdate);
            PaperOverlay();
            var lib = BuildLibrary();
            SetupScene();
            AssetDatabase.SaveAssets();
            int sprites = Directory.Exists("Assets/Resources/Sprites") ? Directory.GetFiles("Assets/Resources/Sprites", "*.png").Length : 0;
            Debug.Log($"[Setup] done. sprites={sprites} clips={lib.clips.Count}");
        }

        static void Dir(string p) { if (!Directory.Exists(p)) Directory.CreateDirectory(p); }

        /// <summary>UI paper texture derived from the Blender paper grain: light fibres as translucent white,
        /// dark fibres as translucent plum, so it can sit over any panel colour.</summary>
        static void PaperOverlay()
        {
            const string src = "Assets/Art/Textures/paper_grain.png", dst = "Assets/Resources/UI/paper_overlay.png";
            if (!File.Exists(src)) return;
            var g = new Texture2D(2, 2);
            g.LoadImage(File.ReadAllBytes(src));
            var px = g.GetPixels32();
            var o = new Color32[px.Length];
            for (int i = 0; i < px.Length; i++)
            {
                float v = px[i].r / 255f - 0.5f;
                byte a = (byte)Mathf.Clamp(Mathf.Abs(v) * 1.3f * 255f, 0, 255);
                o[i] = v > 0 ? new Color32(255, 255, 255, a) : new Color32(58, 53, 96, a);
            }
            var t = new Texture2D(g.width, g.height, TextureFormat.RGBA32, false);
            t.SetPixels32(o); t.Apply();
            Dir("Assets/Resources/UI");
            File.WriteAllBytes(dst, t.EncodeToPNG());
            AssetDatabase.ImportAsset(dst, ImportAssetOptions.ForceUpdate);
            var ti = (TextureImporter)AssetImporter.GetAtPath(dst);
            if (ti != null)
            {
                ti.textureType = TextureImporterType.Default; ti.wrapMode = TextureWrapMode.Repeat; ti.mipmapEnabled = false;
                ti.alphaIsTransparency = true; ti.textureCompression = TextureImporterCompression.Uncompressed; ti.SaveAndReimport();
            }
        }

        public static void SetupPlayer()
        {
            PlayerSettings.companyName = "nearbycoder";
            PlayerSettings.productName = "Cloudroot";
            PlayerSettings.bundleVersion = "1.1.0";
            PlayerSettings.SetApplicationIdentifier(NamedBuildTarget.Standalone, "com.nearbycoder.cloudroot");
            PlayerSettings.SetApplicationIdentifier(NamedBuildTarget.Android, "com.nearbycoder.cloudroot");
            PlayerSettings.SetApplicationIdentifier(NamedBuildTarget.iOS, "com.nearbycoder.cloudroot");
            PlayerSettings.colorSpace = ColorSpace.Linear;
            PlayerSettings.runInBackground = true;
            PlayerSettings.defaultScreenWidth = 1600;
            PlayerSettings.defaultScreenHeight = 900;
            PlayerSettings.fullScreenMode = FullScreenMode.FullScreenWindow;
            PlayerSettings.resizableWindow = true;
            PlayerSettings.SplashScreen.show = false;
            PlayerSettings.SplashScreen.showUnityLogo = false;
            PlayerSettings.defaultInterfaceOrientation = UIOrientation.AutoRotation;
            PlayerSettings.allowedAutorotateToPortrait = false;
            PlayerSettings.allowedAutorotateToPortraitUpsideDown = false;
            PlayerSettings.allowedAutorotateToLandscapeLeft = true;
            PlayerSettings.allowedAutorotateToLandscapeRight = true;
            PlayerSettings.SetScriptingBackend(NamedBuildTarget.Standalone, ScriptingImplementation.Mono2x);
            PlayerSettings.SetScriptingBackend(NamedBuildTarget.Android, ScriptingImplementation.IL2CPP);
            PlayerSettings.SetScriptingBackend(NamedBuildTarget.iOS, ScriptingImplementation.IL2CPP);
            PlayerSettings.Android.targetArchitectures = AndroidArchitecture.ARM64;
            PlayerSettings.Android.minSdkVersion = AndroidSdkVersions.AndroidApiLevel26;
            PlayerSettings.Android.bundleVersionCode = 2;
            PlayerSettings.iOS.buildNumber = "1";
            PlayerSettings.SetManagedStrippingLevel(NamedBuildTarget.Android, ManagedStrippingLevel.Low);
            var icon = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Art/AppIcon.png");
            if (icon != null)
            {
                PlayerSettings.SetIcons(NamedBuildTarget.Unknown, new[] { icon }, IconKind.Any);
            }
        }

        // ---------------- URP ----------------
        public static void SetupUrp()
        {
            var urp = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(Settings + "/URP.asset");
            if (urp == null)
            {
                var rd = ScriptableObject.CreateInstance<UniversalRendererData>();
                AssetDatabase.CreateAsset(rd, Settings + "/URP_Renderer.asset");
                var ppd = AssetDatabase.LoadAssetAtPath<PostProcessData>("Packages/com.unity.render-pipelines.universal/Runtime/Data/PostProcessData.asset");
                if (ppd != null) rd.postProcessData = ppd;
                EditorUtility.SetDirty(rd);
                urp = UniversalRenderPipelineAsset.Create(rd);
                AssetDatabase.CreateAsset(urp, Settings + "/URP.asset");
            }
            LeanPostProcess();
            // 2D: no real-time lights or shadows — lighting is done by the Cloudroot 2D shaders
            urp.supportsHDR = true;
            urp.msaaSampleCount = 4;
            urp.shadowDistance = 0f;
            var so = new SerializedObject(urp);
            var mainShadows = so.FindProperty("m_MainLightShadowsSupported"); if (mainShadows != null) mainShadows.boolValue = false;
            var addShadows = so.FindProperty("m_AdditionalLightShadowsSupported"); if (addShadows != null) addShadows.boolValue = false;
            var addl = so.FindProperty("m_AdditionalLightsRenderingMode"); if (addl != null) addl.intValue = (int)LightRenderingMode.Disabled;
            so.ApplyModifiedPropertiesWithoutUndo();
            urp.supportsCameraDepthTexture = false;
            urp.supportsCameraOpaqueTexture = false;
            EditorUtility.SetDirty(urp);
            GraphicsSettings.defaultRenderPipeline = urp;
            for (int i = 0; i < QualitySettings.names.Length; i++)
            {
                QualitySettings.SetQualityLevel(i, false);
                QualitySettings.renderPipeline = urp;
            }
            AssetDatabase.SaveAssets();
        }

        /// <summary>URP's post-processing data without the film grain and SMAA textures: the game uses neither, and
        /// they would add 2 MB to every download.</summary>
        static void LeanPostProcess()
        {
            const string path = Settings + "/PostProcess.asset";
            var data = AssetDatabase.LoadAssetAtPath<PostProcessData>(path);
            if (data == null)
            {
                AssetDatabase.CopyAsset("Packages/com.unity.render-pipelines.universal/Runtime/Data/PostProcessData.asset", path);
                data = AssetDatabase.LoadAssetAtPath<PostProcessData>(path);
            }
            data.textures.filmGrainTex = new Texture2D[0];
            data.textures.smaaAreaTex = data.textures.smaaSearchTex = null;
            EditorUtility.SetDirty(data);
            var rd = AssetDatabase.LoadAssetAtPath<UniversalRendererData>(Settings + "/URP_Renderer.asset");
            rd.postProcessData = data;
            EditorUtility.SetDirty(rd);
        }

        // ---------------- materials & library ----------------
        static Material Mat(string name, string shader, System.Action<Material> init = null)
        {
            string path = Mats + "/" + name + ".mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            var sh = Shader.Find(shader);
            if (sh == null) { Debug.LogError("Shader not found: " + shader); return null; }
            if (m == null) { m = new Material(sh); AssetDatabase.CreateAsset(m, path); }
            else m.shader = sh;
            init?.Invoke(m);
            EditorUtility.SetDirty(m);
            return m;
        }

        static Texture2D SoftDotAsset()
        {
            string path = "Assets/Art/Textures/softdot.png";
            if (!File.Exists(path))
            {
                const int S = 64;
                var t = new Texture2D(S, S, TextureFormat.RGBA32, false);
                for (int y = 0; y < S; y++)
                    for (int x = 0; x < S; x++)
                    {
                        float dx = (x - S / 2f + 0.5f) / (S / 2f), dy = (y - S / 2f + 0.5f) / (S / 2f);
                        float d = Mathf.Sqrt(dx * dx + dy * dy);
                        float a = Mathf.Clamp01(1f - d); a = a * a * (3 - 2 * a);
                        t.SetPixel(x, y, new Color(1, 1, 1, a));
                    }
                File.WriteAllBytes(path, t.EncodeToPNG());
                AssetDatabase.ImportAsset(path);
                var ti = (TextureImporter)AssetImporter.GetAtPath(path);
                ti.alphaIsTransparency = true; ti.wrapMode = TextureWrapMode.Clamp; ti.SaveAndReimport();
            }
            return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
        }

        static Color Hex(string h) { ColorUtility.TryParseHtmlString(h, out var c); return c; }

        public static ArtLibrary BuildLibrary()
        {
            Dir("Assets/Resources");
            string libPath = "Assets/Resources/ArtLibrary.asset";
            var lib = AssetDatabase.LoadAssetAtPath<ArtLibrary>(libPath);
            if (lib == null) { lib = ScriptableObject.CreateInstance<ArtLibrary>(); AssetDatabase.CreateAsset(lib, libPath); }

            lib.sprite = Mat("sprite", "Cloudroot/Sprite");
            lib.spriteAdd = Mat("sprite_add", "Cloudroot/SpriteAdd");
            lib.spriteBG = Mat("sprite_bg", "Cloudroot/SpriteBG");
            lib.ground = Mat("ground", "Cloudroot/Ground2D");
            lib.ghostIsland = Mat("ghost_island", "Cloudroot/GhostIsland");
            lib.islandShadow = Mat("island_shadow", "Cloudroot/IslandShadow");
            lib.skySea = Mat("sky_sea", "Cloudroot/SkySea", m => { m.SetFloat("_Scale", 6f); m.SetFloat("_Parallax", 0.55f); });
            lib.paperGrain = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Art/Textures/paper_grain.png");
            if (lib.paperGrain == null) Debug.LogWarning("[Setup] paper_grain.png missing; paper grain disabled");
            var dot = SoftDotAsset();
            lib.particle = Mat("particle", "Cloudroot/Particle", m => m.SetTexture("_MainTex", dot));
            lib.particleAdd = Mat("particle_add", "Cloudroot/ParticleAdd", m => m.SetTexture("_MainTex", dot));
            // remove stale 3D materials
            foreach (var guid in AssetDatabase.FindAssets("t:Material", new[] { Mats }))
            {
                var p = AssetDatabase.GUIDToAssetPath(guid);
                var n = Path.GetFileNameWithoutExtension(p);
                if (n.StartsWith("pal_") || n == "lit_base" || n == "flash" || n == "ghost" || n == "cloud_sea" || n == "sky") AssetDatabase.DeleteAsset(p);
            }

            // audio
            lib.clips.Clear();
            foreach (var guid in AssetDatabase.FindAssets("t:AudioClip", new[] { "Assets/Audio" }))
            {
                var path = AssetDatabase.GUIDToAssetPath(guid);
                var c = AssetDatabase.LoadAssetAtPath<AudioClip>(path);
                if (c != null) lib.clips.Add(new ArtLibrary.ClipEntry { name = Path.GetFileNameWithoutExtension(path), clip = c });
            }
            lib.font = AssetDatabase.LoadAssetAtPath<Font>("Assets/Resources/Fonts/Fredoka-SemiBold.ttf");
            lib.fontBold = AssetDatabase.LoadAssetAtPath<Font>("Assets/Resources/Fonts/Fredoka-Bold.ttf");
            lib.volume = PostProfile();
            EditorUtility.SetDirty(lib);
            AssetDatabase.SaveAssets();
            return lib;
        }

        static VolumeProfile PostProfile()
        {
            string path = Settings + "/PostFX.asset";
            var p = AssetDatabase.LoadAssetAtPath<VolumeProfile>(path);
            if (p != null) AssetDatabase.DeleteAsset(path);
            p = ScriptableObject.CreateInstance<VolumeProfile>();
            AssetDatabase.CreateAsset(p, path);
            T Add<T>() where T : VolumeComponent { var c = p.Add<T>(true); c.name = typeof(T).Name; AssetDatabase.AddObjectToAsset(c, p); return c; }
            // flat 2D art: keep colours exact (no tonemapping), only a soft glow on lights and a gentle vignette
            var bloom = Add<Bloom>(); bloom.intensity.Override(0.45f); bloom.threshold.Override(1.05f); bloom.scatter.Override(0.6f);
            var tone = Add<Tonemapping>(); tone.mode.Override(TonemappingMode.None);
            var vig = Add<Vignette>(); vig.intensity.Override(0.16f); vig.smoothness.Override(0.5f); vig.color.Override(new Color(0.12f, 0.08f, 0.2f));
            EditorUtility.SetDirty(p);
            return p;
        }

        // ---------------- scene ----------------
        public static void SetupScene()
        {
            string path = "Assets/Scenes/Main.unity";
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var go = new GameObject("Game");
            go.AddComponent<Game>();
            EditorSceneManager.SaveScene(scene, path);
            EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(path, true) };
        }
    }
}

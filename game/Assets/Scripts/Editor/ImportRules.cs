using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;

namespace Cloudroot.EditorTools
{
    /// <summary>Consistent import settings for the Blender-rendered 2D sprites, icons and ElevenLabs audio.</summary>
    public class ImportRules : AssetPostprocessor
    {
        public override uint GetVersion() => 5;

        const string SpriteDir = "Assets/Resources/Sprites";
        const string ManifestPath = "Assets/Art/sprite_manifest.json";

        struct SpriteSpec { public Vector2 pivot; public float ppu; }
        static Dictionary<string, SpriteSpec> manifest;
        static System.DateTime manifestTime;

        /// <summary>Per-sprite pivot and pixels-per-unit written by blender/sprites (sprite_manifest.json).</summary>
        static Dictionary<string, SpriteSpec> Manifest
        {
            get
            {
                if (!File.Exists(ManifestPath)) return manifest ??= new Dictionary<string, SpriteSpec>();
                var t = File.GetLastWriteTimeUtc(ManifestPath);
                if (manifest != null && t == manifestTime) return manifest;
                manifestTime = t;
                manifest = new Dictionary<string, SpriteSpec>();
                string json = File.ReadAllText(ManifestPath);
                float defPpu = 160f;
                var top = Regex.Match(json, "^\\s*\\{\\s*\"ppu\"\\s*:\\s*([0-9.]+)");
                if (top.Success) defPpu = F(top.Groups[1].Value);
                var rx = new Regex("\"([a-z0-9_]+)\"\\s*:\\s*\\{([^{}]*)\\}", RegexOptions.IgnoreCase);
                foreach (Match m in rx.Matches(json))
                {
                    string body = m.Groups[2].Value;
                    var pv = Regex.Match(body, "\"pivot\"\\s*:\\s*\\[\\s*([-0-9.eE+]+)\\s*,\\s*([-0-9.eE+]+)\\s*\\]");
                    var pp = Regex.Match(body, "\"ppu\"\\s*:\\s*([0-9.]+)");
                    manifest[m.Groups[1].Value] = new SpriteSpec
                    {
                        pivot = pv.Success ? new Vector2(F(pv.Groups[1].Value), F(pv.Groups[2].Value)) : new Vector2(0.5f, 0f),
                        ppu = pp.Success ? F(pp.Groups[1].Value) : defPpu,
                    };
                }
                return manifest;
            }
        }

        static float F(string s) => float.Parse(s, NumberStyles.Float, CultureInfo.InvariantCulture);

        static Vector2 DefaultPivot(string n)
        {
            if (n.StartsWith("item_") || n.StartsWith("ui_") || n.StartsWith("fx_") || n.StartsWith("icon_") || n.StartsWith("portrait_") || n.StartsWith("cloud") || n.StartsWith("bird_") || n.StartsWith("bridge_plank")) return new Vector2(0.5f, 0.5f);
            if (n.StartsWith("roots_")) return new Vector2(0.5f, 1f);
            return new Vector2(0.5f, 0.03f);
        }

        void OnPreprocessTexture()
        {
            var ti = (TextureImporter)assetImporter;
            if (assetPath.StartsWith(SpriteDir))
            {
                string n = Path.GetFileNameWithoutExtension(assetPath);
                var spec = Manifest.TryGetValue(n, out var s) ? s : new SpriteSpec { pivot = DefaultPivot(n), ppu = 160f };
                ti.textureType = TextureImporterType.Sprite;
                ti.spriteImportMode = SpriteImportMode.Single;
                var st = new TextureImporterSettings();
                ti.ReadTextureSettings(st);
                st.spriteAlignment = (int)SpriteAlignment.Custom;
                st.spritePivot = spec.pivot;
                st.spritePixelsPerUnit = spec.ppu > 0 ? spec.ppu : 160f;
                st.spriteMeshType = SpriteMeshType.FullRect;
                st.spriteExtrude = 1;
                st.spriteGenerateFallbackPhysicsShape = false;
                ti.SetTextureSettings(st);
                ti.alphaIsTransparency = true;
                ti.mipmapEnabled = true;
                ti.mipMapsPreserveCoverage = false;
                ti.filterMode = FilterMode.Trilinear;
                ti.wrapMode = TextureWrapMode.Clamp;
                ti.maxTextureSize = 1024;
                ti.textureCompression = TextureImporterCompression.CompressedHQ;
                ti.sRGBTexture = true;
                ti.isReadable = false;
            }
            else if (assetPath.StartsWith("Assets/Resources/Icons"))
            {
                ti.textureType = TextureImporterType.Default;
                ti.alphaIsTransparency = true;
                ti.mipmapEnabled = true;
                ti.wrapMode = TextureWrapMode.Clamp;
                ti.maxTextureSize = 256;
                ti.textureCompression = TextureImporterCompression.CompressedHQ;
                ti.sRGBTexture = true;
            }
            else if (assetPath.EndsWith("paper_grain.png"))
            {
                // linear grey data sampled in world space: no sRGB, tiling, full mip chain
                ti.textureType = TextureImporterType.Default;
                ti.sRGBTexture = false;
                ti.alphaSource = TextureImporterAlphaSource.None;
                ti.wrapMode = TextureWrapMode.Repeat;
                ti.mipmapEnabled = true;
                ti.filterMode = FilterMode.Trilinear;
                ti.anisoLevel = 2;
                ti.maxTextureSize = 512;
                ti.textureCompression = TextureImporterCompression.Uncompressed;
            }
            else if (assetPath.EndsWith("AppIcon.png"))
            {
                ti.textureType = TextureImporterType.Default;
                ti.maxTextureSize = 1024;
                ti.textureCompression = TextureImporterCompression.Uncompressed;
            }
        }

        void OnPreprocessAudio()
        {
            if (!assetPath.StartsWith("Assets/Audio")) return;
            var ai = (AudioImporter)assetImporter;
            string n = Path.GetFileNameWithoutExtension(assetPath);
            bool longClip = n.StartsWith("music_") || n.StartsWith("amb_");
            var s = ai.defaultSampleSettings;
            s.loadType = longClip ? AudioClipLoadType.Streaming : AudioClipLoadType.DecompressOnLoad;
            s.compressionFormat = AudioCompressionFormat.Vorbis;
            s.quality = longClip ? 0.55f : 0.7f;
            s.preloadAudioData = !longClip;
            ai.defaultSampleSettings = s;
            // Browsers can't stream clips out of the build, and they download every one before the game starts.
            s.loadType = longClip ? AudioClipLoadType.CompressedInMemory : AudioClipLoadType.DecompressOnLoad;
            s.compressionFormat = AudioCompressionFormat.AAC;
            s.quality = longClip ? 0.3f : 0.5f;
            ai.SetOverrideSampleSettings("WebGL", s);
            ai.forceToMono = !longClip;
            ai.loadInBackground = longClip;
        }
    }
}

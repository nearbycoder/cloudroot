using System.Collections.Generic;
using UnityEngine;

namespace Cloudroot
{
    /// <summary>Runtime access to sprites, icons, materials and clips with graceful fallbacks.</summary>
    public static class Art
    {
        static ArtLibrary lib;
        static readonly Dictionary<string, Sprite> sprites = new Dictionary<string, Sprite>();
        static readonly Dictionary<string, Texture2D> icons = new Dictionary<string, Texture2D>();
        static readonly Dictionary<string, AudioClip> clips = new Dictionary<string, AudioClip>();
        static Material spriteMat, spriteAddMat, spriteBGMat;

        public static ArtLibrary Lib
        {
            get
            {
                if (lib == null)
                {
                    lib = Resources.Load<ArtLibrary>("ArtLibrary");
                    if (lib == null) { lib = ScriptableObject.CreateInstance<ArtLibrary>(); Debug.LogWarning("ArtLibrary missing — using fallbacks"); }
                    foreach (var c in lib.clips) if (c.clip) clips[c.name] = c.clip;
                }
                return lib;
            }
        }

        static Material Fallback(ref Material cache, Material libMat, string shader)
        {
            if (cache != null) return cache;
            cache = libMat != null ? libMat : new Material(Shader.Find(shader));
            return cache;
        }
        public static Material SpriteMat => Fallback(ref spriteMat, Lib.sprite, "Cloudroot/Sprite");
        public static Material SpriteAddMat => Fallback(ref spriteAddMat, Lib.spriteAdd, "Cloudroot/SpriteAdd");
        public static Material SpriteBGMat => Fallback(ref spriteBGMat, Lib.spriteBG, "Cloudroot/SpriteBG");

        // ---------------- sprites ----------------
        /// <summary>Sprite from Resources/Sprites, or null.</summary>
        public static Sprite Sprite(string name)
        {
            if (string.IsNullOrEmpty(name)) return null;
            if (sprites.TryGetValue(name, out var s)) return s;
            s = Resources.Load<Sprite>("Sprites/" + name);
            sprites[name] = s;
            return s;
        }

        public static bool HasSprite(string name) => Sprite(name) != null;

        static readonly Dictionary<Color, Sprite> blobs = new Dictionary<Color, Sprite>();
        /// <summary>Placeholder blob sprite (bottom pivot) for assets that don't exist yet.</summary>
        public static Sprite Blob(Color c)
        {
            if (blobs.TryGetValue(c, out var s)) return s;
            var t = CircleIcon(c);
            s = UnityEngine.Sprite.Create(t, new Rect(0, 0, t.width, t.height), new Vector2(0.5f, 0.1f), 80f);
            blobs[c] = s;
            return s;
        }

        /// <summary>Create an upright world sprite (pivot = ground point). localOrder is relative to the owner's depth.</summary>
        public static SpriteRenderer MakeSprite(string name, Transform parent, Color fallback = default, int localOrder = 0)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            var sr = go.AddComponent<SpriteRenderer>();
            sr.sharedMaterial = SpriteMat;
            var s = Sprite(name);
            sr.sprite = s != null ? s : Blob(fallback == default ? new Color(0.8f, 0.5f, 0.8f) : fallback);
            sr.spriteSortPoint = SpriteSortPoint.Pivot;
            sr.sortingOrder = localOrder;
            sr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            sr.receiveShadows = false;
            return sr;
        }

        /// <summary>A sprite lying flat on the ground plane (bridges, shadows, light pools).</summary>
        public static SpriteRenderer MakeFlat(Sprite s, Transform parent, Material mat, int order)
        {
            var go = new GameObject(s != null ? s.name : "flat");
            go.transform.SetParent(parent, false);
            go.transform.localRotation = Quaternion.Euler(90f, 0, 0);
            var sr = go.AddComponent<SpriteRenderer>();
            sr.sharedMaterial = mat;
            sr.sprite = s;
            sr.sortingOrder = order;
            sr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            sr.receiveShadows = false;
            return sr;
        }

        static Sprite ellipse;
        /// <summary>Soft-edged ellipse used for blob shadows and glow pools (1 unit wide, centre pivot).</summary>
        public static Sprite Ellipse
        {
            get
            {
                if (ellipse != null) return ellipse;
                const int S = 128;
                var t = new Texture2D(S, S, TextureFormat.RGBA32, true) { wrapMode = TextureWrapMode.Clamp, name = "ellipse" };
                var px = new Color32[S * S];
                for (int y = 0; y < S; y++)
                    for (int x = 0; x < S; x++)
                    {
                        float dx = (x - S / 2f + 0.5f) / (S / 2f), dy = (y - S / 2f + 0.5f) / (S / 2f);
                        float d = Mathf.Sqrt(dx * dx + dy * dy);
                        float a = Mathf.Clamp01((1f - d) * 7f);
                        px[y * S + x] = new Color32(255, 255, 255, (byte)(a * 255));
                    }
                t.SetPixels32(px); t.Apply();
                ellipse = UnityEngine.Sprite.Create(t, new Rect(0, 0, S, S), new Vector2(0.5f, 0.5f), S);
                return ellipse;
            }
        }

        static Sprite softDotSprite;
        public static Sprite SoftDotSprite
        {
            get
            {
                if (softDotSprite == null) softDotSprite = UnityEngine.Sprite.Create(SoftDot, new Rect(0, 0, SoftDot.width, SoftDot.height), new Vector2(0.5f, 0.5f), SoftDot.width);
                return softDotSprite;
            }
        }

        public static readonly Color ShadowColor = new Color(0.23f, 0.21f, 0.38f, 0.13f);   // paper shadow (#3A3560); sprites bake their own cast shadow

        /// <summary>Blob shadow under an object. width/depth in world units.</summary>
        public static SpriteRenderer Shadow(Transform parent, float width, float depth = -1f)
        {
            var sr = MakeFlat(Ellipse, parent, SpriteMat, Depth.Shadow);
            sr.name = "Shadow";
            sr.color = ShadowColor;
            sr.transform.localPosition = new Vector3(0.06f, 0.01f, -0.02f);   // light from the upper left
            sr.transform.localScale = new Vector3(width, depth > 0 ? depth : width * 0.42f, 1f);
            return sr;
        }

        // ---------------- icons ----------------
        static string IconSpriteName(string id)
        {
            if (id.StartsWith("struct_")) return id.Substring(7);
            if (id.StartsWith("node_")) return id.Substring(5);
            if (id.StartsWith("island_")) return "icon_" + id;
            if (id == "portrait_wisp") return "wisp";
            if (id == "item_bag") return "ui_bag";
            if (id.StartsWith("tool_") || id.StartsWith("ui_") || id.StartsWith("icon_") || id.StartsWith("portrait_") || id.StartsWith("item_")) return id;
            return "item_" + id;
        }

        public static Texture2D IconOrNull(string id)
        {
            if (string.IsNullOrEmpty(id)) return null;
            var s = Sprite(IconSpriteName(id));
            if (s != null) return s.texture;
            return Resources.Load<Texture2D>("Icons/" + id);
        }

        public static Texture2D Icon(string id)
        {
            if (string.IsNullOrEmpty(id)) return null;
            if (icons.TryGetValue(id, out var t)) return t;
            t = IconOrNull(id);
            if (t == null)
            {
                var item = Db.Item(id);
                Color c = item != null ? item.color : new Color(0.75f, 0.75f, 0.85f);
                t = CircleIcon(c);
            }
            icons[id] = t;
            return t;
        }

        static Texture2D CircleIcon(Color c)
        {
            const int S = 64;
            var t = new Texture2D(S, S, TextureFormat.RGBA32, false);
            var px = new Color32[S * S];
            var ink = new Color(0.18f, 0.14f, 0.25f);
            for (int y = 0; y < S; y++)
                for (int x = 0; x < S; x++)
                {
                    float dx = (x - S / 2f + 0.5f) / (S / 2f), dy = (y - S / 2f + 0.5f) / (S / 2f);
                    float d = Mathf.Sqrt(dx * dx + dy * dy);
                    float a = Mathf.Clamp01((0.86f - d) * 20f);
                    Color col = dx * 0.5f + dy * 0.5f > 0.15f ? Color.Lerp(c, Color.white, 0.25f) : (dx * 0.5f + dy * 0.5f < -0.25f ? c * 0.8f : c);
                    if (d > 0.72f) col = ink;
                    col.a = a;
                    px[y * S + x] = col;
                }
            t.SetPixels32(px); t.Apply();
            return t;
        }

        // ---------------- audio ----------------
        public static AudioClip Clip(string name)
        {
            var _ = Lib;
            if (clips.TryGetValue(name, out var c)) return c;
            c = Resources.Load<AudioClip>("Audio/" + name);
            clips[name] = c;
            return c;
        }

        public static AudioClip AddClip(string name, AudioClip c) => clips[name] = c;

        static Texture2D softDot;
        public static Texture2D SoftDot
        {
            get
            {
                if (softDot != null) return softDot;
                const int S = 64;
                softDot = new Texture2D(S, S, TextureFormat.RGBA32, true);
                for (int y = 0; y < S; y++)
                    for (int x = 0; x < S; x++)
                    {
                        float dx = (x - S / 2f + 0.5f) / (S / 2f), dy = (y - S / 2f + 0.5f) / (S / 2f);
                        float d = Mathf.Sqrt(dx * dx + dy * dy);
                        float a = Mathf.Clamp01(1f - d); a = a * a * (3 - 2 * a);
                        softDot.SetPixel(x, y, new Color(1, 1, 1, a));
                    }
                softDot.Apply();
                softDot.wrapMode = TextureWrapMode.Clamp;
                return softDot;
            }
        }
    }

    /// <summary>Painter's-order sorting for the oblique 2D view: further north (higher z) draws first.</summary>
    public static class Depth
    {
        public const int Roots = -31800, Ground = -31000, Shadow = -30600, Fx = 31000, Top = 32000;
        public static int Of(float z, int local = 0) => Mathf.Clamp(-Mathf.RoundToInt(z * 40f) * 8 + local, -30000, 30000);
        public static bool IsAbsolute(int order) => order <= -30500 || order >= 30500;
    }

    /// <summary>Per-renderer shader tweaks (hit flash, glow, fill) through property blocks.</summary>
    public static class SpriteFx
    {
        static MaterialPropertyBlock mpb;
        static readonly int FlashId = Shader.PropertyToID("_Flash"), GlowId = Shader.PropertyToID("_Glow"), FillId = Shader.PropertyToID("_Fill"), FillColorId = Shader.PropertyToID("_FillColor");

        static void Set(Renderer r, int id, float v)
        {
            if (r == null) return;
            if (mpb == null) mpb = new MaterialPropertyBlock();
            r.GetPropertyBlock(mpb);
            mpb.SetFloat(id, v);
            r.SetPropertyBlock(mpb);
        }

        public static void Flash(Renderer[] rs, float v) { if (rs != null) foreach (var r in rs) Set(r, FlashId, v); }
        public static void Glow(Renderer r, float v) => Set(r, GlowId, v);
        public static void Glow(Renderer[] rs, float v) { if (rs != null) foreach (var r in rs) Set(r, GlowId, v); }
        public static void Fill(Renderer[] rs, Color c, float v)
        {
            if (rs == null) return;
            if (mpb == null) mpb = new MaterialPropertyBlock();
            foreach (var r in rs)
            {
                if (r == null) continue;
                r.GetPropertyBlock(mpb);
                mpb.SetFloat(FillId, v);
                mpb.SetColor(FillColorId, c);
                r.SetPropertyBlock(mpb);
            }
        }
    }
}

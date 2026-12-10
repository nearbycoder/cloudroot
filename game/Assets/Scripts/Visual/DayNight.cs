using System.Collections.Generic;
using UnityEngine;

namespace Cloudroot
{
    /// <summary>2D day/night: ambient tint, cloud-sea colours, stars and soft point lights (Glow2D).</summary>
    public class DayNight : MonoBehaviour
    {
        public float time01 = 0.12f;
        public bool frozen;

        struct Key { public float t; public Color amb, seaBase, seaDeep, cloudLit, cloudShade; }
        Key[] keys;

        public bool IsNight => time01 >= Balance.NightStart && time01 < Balance.NightEnd;
        /// <summary>The day the player sees: a new day starts when night ends (dawn), not when the cycle wraps.</summary>
        public int DisplayDay => time01 >= Balance.NightEnd ? Day + 1 : Day;
        public float Darkness { get; private set; }
        public Color Ambient { get; private set; } = Color.white;
        public int Day { get; private set; } = 1;
        public event System.Action NightBegan, DayBegan;
        bool wasNight;

        static readonly int AmbientId = Shader.PropertyToID("_CR_Ambient"), SeaBaseId = Shader.PropertyToID("_CR_SeaBase"),
            SeaDeepId = Shader.PropertyToID("_CR_SeaDeep"), CloudLitId = Shader.PropertyToID("_CR_CloudLit"),
            CloudShadeId = Shader.PropertyToID("_CR_CloudShade"), StarsId = Shader.PropertyToID("_CR_Stars"),
            LightsId = Shader.PropertyToID("_CR_Lights"), LightColsId = Shader.PropertyToID("_CR_LightCols"), LightCountId = Shader.PropertyToID("_CR_LightCount");
        const int MaxLights = 16;
        readonly Vector4[] lightPos = new Vector4[MaxLights], lightCol = new Vector4[MaxLights];
        readonly List<Glow2D> sorted = new List<Glow2D>();

        static Color H(string h) { ColorUtility.TryParseHtmlString(h, out var c); return c; }

        public void Init()
        {
            // columns: ambient, sky paper, darker strip, lighter strip, cloud-sheet tint
            keys = new[]
            {
                K(0.00f, "#F2D9E0", "#F1C3CB", "#E3A8B8", "#F8DCE0", "#FFF0F0"),
                K(0.08f, "#FFFFFF", "#8CCFE6", "#74BBD8", "#B5E2EE", "#FFFFFF"),
                K(0.40f, "#FFFFFF", "#8CCFE6", "#74BBD8", "#B5E2EE", "#FFFFFF"),
                K(0.60f, "#FFF6EA", "#9CCDE3", "#86B8D5", "#C4E3EC", "#FFF8F0"),
                K(0.68f, "#FFDCC6", "#F2B6A0", "#E39A8C", "#F9D2BF", "#FFE3D3"),
                K(0.74f, "#B9A3C8", "#8A70AE", "#6E5896", "#A68DC2", "#C9B2D6"),
                K(0.80f, "#6A74B8", "#2A336E", "#20285C", "#3A4785", "#6E78B0"),
                K(0.90f, "#646EB0", "#262F68", "#1D2457", "#36427F", "#6A73AA"),
                K(0.96f, "#A898BE", "#6E5C9C", "#574883", "#8A78B2", "#B7A6CC"),
                K(1.00f, "#F2D9E0", "#F1C3CB", "#E3A8B8", "#F8DCE0", "#FFF0F0"),
            };
            var grain = Art.Lib != null ? Art.Lib.paperGrain : null;
            Shader.SetGlobalTexture("_CR_Grain", grain != null ? grain : Texture2D.grayTexture);
            Shader.SetGlobalFloat("_CR_GrainAmt", grain != null ? 0.38f : 0f);   // grain std ~0.04 -> ~3% brightness variation
            Shader.SetGlobalVectorArray(LightsId, lightPos);
            Shader.SetGlobalVectorArray(LightColsId, lightCol);
            Apply();
        }

        static Key K(float t, string amb, string sb, string sd, string cl, string cs) =>
            new Key { t = t, amb = H(amb), seaBase = H(sb), seaDeep = H(sd), cloudLit = H(cl), cloudShade = H(cs) };

        void Update()
        {
            if (Game.I == null) return;
            if (!frozen && Game.I.state == GameState.Playing)
            {
                time01 += Time.deltaTime / Balance.DayLength;
                if (time01 >= 1f) { time01 -= 1f; Day++; }
            }
            Apply();
            bool n = IsNight;
            if (n != wasNight)
            {
                wasNight = n;
                if (n) NightBegan?.Invoke(); else DayBegan?.Invoke();
            }
        }

        void LateUpdate() { PackLights(); }

        public void Apply()
        {
            if (keys == null) return;
            int i = 0;
            while (i < keys.Length - 2 && time01 > keys[i + 1].t) i++;
            var a = keys[i]; var b = keys[i + 1];
            float k = Mathf.InverseLerp(a.t, b.t, time01);
            k = k * k * (3 - 2 * k);
            Ambient = Color.Lerp(a.amb, b.amb, k);
            Color seaBase = Color.Lerp(a.seaBase, b.seaBase, k), seaDeep = Color.Lerp(a.seaDeep, b.seaDeep, k);
            Color lit = Color.Lerp(a.cloudLit, b.cloudLit, k), shade = Color.Lerp(a.cloudShade, b.cloudShade, k);
            float lum = Ambient.r * 0.3f + Ambient.g * 0.55f + Ambient.b * 0.15f;
            Darkness = Mathf.Clamp01((1f - lum) / 0.48f);

            Shader.SetGlobalColor(AmbientId, Ambient.linear);
            Shader.SetGlobalColor(SeaBaseId, seaBase.linear);
            Shader.SetGlobalColor(SeaDeepId, seaDeep.linear);
            Shader.SetGlobalColor(CloudLitId, lit.linear);
            Shader.SetGlobalColor(CloudShadeId, shade.linear);
            Shader.SetGlobalFloat(StarsId, Mathf.Clamp01((Darkness - 0.45f) * 2f));
            RenderSettings.fog = false;
            if (Game.I != null && Game.I.cam != null && Game.I.cam.cam != null) Game.I.cam.cam.backgroundColor = seaBase;
        }

        /// <summary>Upload the brightest nearby Glow2D lights to the sprite/ground shaders.</summary>
        void PackLights()
        {
            Vector3 focus = Game.I != null && Game.I.cam != null ? Game.I.cam.Focus : Vector3.zero;
            float scale = 0.12f + 0.88f * Darkness;
            sorted.Clear();
            foreach (var g in Glow2D.All) if (g != null && g.isActiveAndEnabled && g.Current > 0.01f) sorted.Add(g);
            if (sorted.Count > MaxLights) sorted.Sort((x, y) => (x.transform.position - focus).sqrMagnitude.CompareTo((y.transform.position - focus).sqrMagnitude));
            int n = Mathf.Min(MaxLights, sorted.Count);
            for (int i = 0; i < n; i++)
            {
                var g = sorted[i];
                var p = g.transform.position;
                lightPos[i] = new Vector4(p.x, p.y, p.z, g.radius);
                Color c = g.color.linear * (g.Current * scale);
                lightCol[i] = new Vector4(c.r, c.g, c.b, 1);
            }
            Shader.SetGlobalVectorArray(LightsId, lightPos);
            Shader.SetGlobalVectorArray(LightColsId, lightCol);
            Shader.SetGlobalFloat(LightCountId, n);
        }

        public string ClockLabel
        {
            get
            {
                if (IsNight) return "Night";
                if (time01 < 0.06f || time01 > 0.95f) return "Dawn";
                if (time01 > 0.64f) return "Dusk";
                return "Day";
            }
        }
    }
}

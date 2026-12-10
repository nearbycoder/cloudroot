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
            keys = new[]
            {
                K(0.00f, "#F2D9E0", "#F4C1CB", "#E6A9BE", "#FFF1EC", "#E9BCD0"),
                K(0.08f, "#FFFFFF", "#A9DBFF", "#8EC8FA", "#FFFFFF", "#D2E2F7"),
                K(0.40f, "#FFFFFF", "#9FD6FF", "#84C2F7", "#FFFFFF", "#CFE0F7"),
                K(0.60f, "#FFF6EA", "#B4D7F5", "#9CC3EE", "#FFF9F0", "#DCD8EC"),
                K(0.68f, "#FFDCC6", "#F7B99A", "#E79A8F", "#FFE5CF", "#E8A9A8"),
                K(0.74f, "#B9A3C8", "#8C6FB0", "#6A5598", "#D4B5D8", "#9A7BB5"),
                K(0.80f, "#6A74B8", "#232C66", "#1A2154", "#4F5D9E", "#36417F"),
                K(0.90f, "#646EB0", "#1F285E", "#171E4E", "#4A5796", "#323C78"),
                K(0.96f, "#A898BE", "#6C5A9A", "#54477F", "#B9A0C8", "#8670A8"),
                K(1.00f, "#F2D9E0", "#F4C1CB", "#E6A9BE", "#FFF1EC", "#E9BCD0"),
            };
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

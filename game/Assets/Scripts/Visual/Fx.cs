using System.Collections;
using UnityEngine;

namespace Cloudroot
{
    /// <summary>Juice: pooled particle emitters, pop-in tweens, shake, floating text.</summary>
    public class Fx : MonoBehaviour
    {
        static Fx I;
        ParticleSystem chips, leaves, puffs, sparks, clouds, smoke, fireflies;
        bool hasChipArt;

        public static void Create(Transform parent)
        {
            var go = new GameObject("FX");
            go.transform.SetParent(parent, false);
            I = go.AddComponent<Fx>();
            I.Build();
        }

        ParticleSystem Make(string name, Material mat, float gravity, bool grow, float drag, int max = 600, int order = Depth.Fx)
        {
            var go = new GameObject(name);
            go.transform.SetParent(transform, false);
            var ps = go.AddComponent<ParticleSystem>();
            ps.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            var main = ps.main;
            main.playOnAwake = false;
            main.loop = false;
            main.simulationSpace = ParticleSystemSimulationSpace.World;
            main.gravityModifier = gravity;
            main.maxParticles = max;
            main.startLifetime = 1f;
            main.startSpeed = 0;
            main.scalingMode = ParticleSystemScalingMode.Hierarchy;
            var em = ps.emission; em.enabled = false;
            var sh = ps.shape; sh.enabled = false;
            var col = ps.colorOverLifetime; col.enabled = true;
            var grad = new Gradient();
            grad.SetKeys(new[] { new GradientColorKey(Color.white, 0), new GradientColorKey(Color.white, 1) },
                         new[] { new GradientAlphaKey(1, 0), new GradientAlphaKey(1, 0.6f), new GradientAlphaKey(0, 1) });
            col.color = grad;
            var sol = ps.sizeOverLifetime; sol.enabled = true;
            sol.size = grow ? new ParticleSystem.MinMaxCurve(1f, AnimationCurve.EaseInOut(0, 0.6f, 1, 1.5f))
                            : new ParticleSystem.MinMaxCurve(1f, AnimationCurve.Linear(0, 1f, 1, 0.2f));
            if (drag > 0) { var lim = ps.limitVelocityOverLifetime; lim.enabled = true; lim.drag = drag; lim.limit = 100f; }
            var r = go.GetComponent<ParticleSystemRenderer>();
            r.sharedMaterial = mat;
            r.renderMode = ParticleSystemRenderMode.Billboard;
            r.alignment = ParticleSystemRenderSpace.View;
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            r.receiveShadows = false;
            r.sortingOrder = order;
            r.minParticleSize = 0f;
            r.maxParticleSize = 5f;
            ps.Play();
            return ps;
        }

        static Material Tex(Material baseMat, string sprite, Texture fallback)
        {
            var m = new Material(baseMat);
            var s = Art.Sprite(sprite);
            m.SetTexture("_MainTex", s != null ? s.texture : fallback);
            return m;
        }

        void Build()
        {
            var lib = Art.Lib;
            Material pm = lib.particle != null ? lib.particle : new Material(Shader.Find("Cloudroot/Particle"));
            Material pa = lib.particleAdd != null ? lib.particleAdd : new Material(Shader.Find("Cloudroot/ParticleAdd"));
            var dot = Art.SoftDot;
            var chipMat = Tex(pm, "fx_chip", dot);
            var puffMat = Tex(pm, "fx_puff", dot);
            var starMat = Tex(pa, "fx_star", dot);
            var glowMat = Tex(pa, "__none__", dot);
            var cloudMat = Tex(pm, "fx_puff", dot);   // round scalloped paper puff (cloud_puff is a flat-bottomed strip)
            cloudMat.SetFloat("_Lit", 0.6f);
            chips = Make("Chips", chipMat, 2.4f, false, 0.6f);
            leaves = Make("Leaves", Tex(pm, "fx_leaf", dot), 0.5f, false, 2.2f, 300);
            puffs = Make("Puffs", puffMat, -0.05f, true, 2.5f, 600, Depth.Fx - 5);
            sparks = Make("Sparks", starMat, 0.15f, false, 1.5f);
            clouds = Make("Clouds", cloudMat, -0.02f, true, 1.5f, 400, Depth.Fx + 5);
            smoke = Make("Smoke", puffMat, -0.12f, true, 0.8f, 200, Depth.Fx - 10);
            fireflies = Make("Fireflies", glowMat, 0f, false, 0f, 200);
            var sol = fireflies.sizeOverLifetime; sol.size = new ParticleSystem.MinMaxCurve(1f, AnimationCurve.EaseInOut(0, 0, 0.5f, 1));
            var noise = fireflies.noise; noise.enabled = true; noise.strength = 0.6f; noise.frequency = 0.4f;
            hasChipArt = Art.HasSprite("fx_chip");
        }

        static void Emit(ParticleSystem ps, Vector3 pos, Vector3 vel, Color c, float size, float life, float spin = 0f)
        {
            if (ps == null) return;
            var ep = new ParticleSystem.EmitParams { position = pos, velocity = vel, startColor = c, startSize = size, startLifetime = life, applyShapeToPosition = false };
            if (spin != 0f) { ep.rotation = Random.Range(0f, 360f); ep.angularVelocity = Random.Range(-spin, spin); }
            ps.Emit(ep, 1);
        }

        public static void Chips(Vector3 pos, Color c, HitKind kind, int n)
        {
            if (I == null) return;
            for (int i = 0; i < n; i++)
            {
                var v = new Vector3(Random.Range(-1f, 1f), Random.Range(0.9f, 1.9f), Random.Range(-0.4f, 0.4f)) * Random.Range(2f, 3.4f);
                var cc = Color.Lerp(c, Color.white, Random.Range(0f, 0.2f));
                Emit(I.chips, pos, v, cc, Random.Range(0.12f, 0.22f) * (I.hasChipArt ? 1.2f : 1f), Random.Range(0.4f, 0.65f), 540f);
            }
            if (kind == HitKind.Plant || kind == HitKind.Wood)
                for (int i = 0; i < n / 2; i++) Emit(I.leaves, pos + Vector3.up * 0.7f, new Vector3(Random.Range(-1.6f, 1.6f), Random.Range(0.6f, 2f), Random.Range(-0.3f, 0.3f)), new Color(0.45f, 0.8f, 0.35f), Random.Range(0.16f, 0.24f), Random.Range(0.8f, 1.2f), 360f);
        }

        public static void Burst(Vector3 pos, Color c, int n, float speed)
        {
            if (I == null) return;
            for (int i = 0; i < n; i++)
            {
                var v = Random.onUnitSphere; v.y = Mathf.Abs(v.y) * 1.2f + 0.3f; v.z *= 0.4f;
                Emit(I.chips, pos, v * speed * Random.Range(0.5f, 1f), Color.Lerp(c, Color.white, Random.Range(0f, 0.3f)), Random.Range(0.13f, 0.26f), Random.Range(0.45f, 0.8f), 600f);
            }
            for (int i = 0; i < n / 3; i++)
                Emit(I.puffs, pos + Random.insideUnitSphere * 0.3f, Random.insideUnitSphere * 1.2f, new Color(1, 1, 1, 0.8f), Random.Range(0.4f, 0.7f), Random.Range(0.4f, 0.7f), 90f);
        }

        public static void Puff(Vector3 pos, int n, Color c)
        {
            if (I == null) return;
            for (int i = 0; i < n; i++)
                Emit(I.puffs, pos + new Vector3(Random.Range(-0.15f, 0.15f), 0.05f, Random.Range(-0.15f, 0.15f)), new Vector3(Random.Range(-0.6f, 0.6f), Random.Range(0.2f, 0.8f), Random.Range(-0.6f, 0.6f)), c, Random.Range(0.22f, 0.4f), Random.Range(0.35f, 0.6f));
        }

        public static void Sparkle(Vector3 pos, Color c, int n)
        {
            if (I == null) return;
            for (int i = 0; i < n; i++)
            {
                var v = Random.onUnitSphere * Random.Range(1f, 3.5f); v.y = Mathf.Abs(v.y) + 0.5f;
                Emit(I.sparks, pos, v, Color.Lerp(c, Color.white, Random.Range(0f, 0.5f)), Random.Range(0.14f, 0.3f), Random.Range(0.6f, 1.1f), 200f);
            }
        }

        public static void Ring(Vector3 pos, Color c, int n, float speed)
        {
            if (I == null) return;
            for (int i = 0; i < n; i++)
            {
                float a = i / (float)n * Mathf.PI * 2f;
                var v = new Vector3(Mathf.Cos(a), 0.15f, Mathf.Sin(a)) * speed;
                Emit(I.sparks, pos, v, c, 0.26f, 0.7f, 120f);
            }
        }

        public static void CloudBurst(Vector3 pos, int n, float size)
        {
            if (I == null) return;
            for (int i = 0; i < n; i++)
            {
                var off = Random.insideUnitSphere * size * 0.5f; off.y *= 0.4f;
                Emit(I.clouds, pos + off, new Vector3(off.x, Mathf.Abs(off.y) + 0.5f, off.z) * 0.6f, new Color(1, 1, 1, 0.95f), Random.Range(size * 0.3f, size * 0.5f), Random.Range(1.0f, 1.8f), 6f);
            }
        }

        public static void DustRing(Vector3 center, float radius, int n)
        {
            if (I == null) return;
            for (int i = 0; i < n; i++)
            {
                float a = i / (float)n * Mathf.PI * 2f;
                var dir = new Vector3(Mathf.Cos(a), 0, Mathf.Sin(a));
                // follow the rounded square edge roughly
                float sq = radius / Mathf.Max(Mathf.Abs(dir.x), Mathf.Abs(dir.z));
                float rr = Mathf.Lerp(radius, sq, 0.6f) * 0.78f;
                Emit(I.clouds, center + dir * rr + Vector3.down * 0.2f, dir * 1.6f + Vector3.up * 0.4f, new Color(1, 1, 1, 0.9f), Random.Range(0.8f, 1.3f), Random.Range(0.8f, 1.2f), 8f);
            }
        }

        public static void Smoke(Vector3 pos, Color c)
        {
            if (I == null) return;
            Emit(I.smoke, pos, new Vector3(Random.Range(-0.12f, 0.12f), 0.8f, 0), c, Random.Range(0.28f, 0.42f), 1.6f, 60f);
        }

        public static void Firefly(Vector3 pos)
        {
            if (I == null) return;
            Emit(I.fireflies, pos, new Vector3(Random.Range(-0.2f, 0.2f), Random.Range(0f, 0.2f), Random.Range(-0.2f, 0.2f)), new Color(1f, 0.95f, 0.5f), Random.Range(0.08f, 0.14f), Random.Range(2.5f, 4f));
        }

        public static void Shake(float amount) { if (Game.I != null && Game.I.cam != null) Game.I.cam.AddShake(amount); }

        public static void FloatText(Vector3 pos, string text, Color c, string icon = null, float scale = 1f)
        {
            if (Game.I != null && Game.I.ui != null) Game.I.ui.FloatText(pos, text, c, icon, scale);
        }

        public static IEnumerator PopIn(Transform t, float dur, float delay, Vector3? target = null)
        {
            if (t == null) yield break;
            Vector3 s = target ?? t.localScale;
            if (s == Vector3.zero) s = Vector3.one;
            t.localScale = Vector3.zero;
            if (delay > 0) yield return new WaitForSeconds(delay);
            for (float e = 0; e < dur; e += Time.deltaTime)
            {
                if (t == null) yield break;
                t.localScale = s * Ease.OutBack(Mathf.Clamp01(e / dur), 2.2f);
                yield return null;
            }
            if (t != null) t.localScale = s;
        }
    }
}

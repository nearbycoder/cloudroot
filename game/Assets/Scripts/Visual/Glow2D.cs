using System.Collections.Generic;
using UnityEngine;

namespace Cloudroot
{
    /// <summary>A soft 2D point light (lantern, kiln mouth, wisp). Lights sprites and ground around it
    /// and paints an additive glow pool on the ground at night.</summary>
    public class Glow2D : MonoBehaviour
    {
        public static readonly List<Glow2D> All = new List<Glow2D>();
        public float radius = 4f;
        public Color color = new Color(1f, 0.78f, 0.45f);
        public float intensity = 1f;      // target set by the owner
        public float flicker = 0.05f;
        public float poolScale = 1f;      // size of the visible glow pool relative to radius
        public float Current { get; private set; }
        SpriteRenderer pool;
        float phase;

        public static Glow2D Add(Transform parent, Vector3 localPos, float radius, Color color, float intensity)
        {
            var go = new GameObject("Glow");
            go.transform.SetParent(parent, false);
            go.transform.localPosition = localPos;
            var g = go.AddComponent<Glow2D>();
            g.radius = radius; g.color = color; g.intensity = intensity;
            return g;
        }

        void OnEnable() { All.Add(this); }
        void OnDisable() { All.Remove(this); }

        void Start()
        {
            phase = Random.value * 10f;
            pool = Art.MakeFlat(Art.SoftDotSprite, transform, Art.SpriteAddMat, Depth.Shadow + 10);
            pool.name = "GlowPool";
            // flat on the ground directly below the light
            pool.transform.position = new Vector3(transform.position.x, 0.02f, transform.position.z);
        }

        void Update()
        {
            float dt = Time.deltaTime;
            float target = intensity * (1f + Mathf.Sin(Time.time * 7.3f + phase) * flicker + Mathf.Sin(Time.time * 13.1f + phase * 2f) * flicker * 0.5f);
            Current = Mathf.Lerp(Current, target, 1f - Mathf.Exp(-dt * 6f));
            if (pool != null)
            {
                float dark = Game.I != null && Game.I.dayNight != null ? Game.I.dayNight.Darkness : 0f;
                float s = radius * 2.1f * poolScale;
                pool.transform.position = new Vector3(transform.position.x, 0.02f, transform.position.z);
                pool.transform.localScale = new Vector3(s, s, 1f) * (1f / Mathf.Max(0.01f, transform.lossyScale.x));
                var c = color; c.a = Mathf.Clamp01(Current * dark * 0.32f);
                pool.color = c;
                pool.enabled = c.a > 0.005f;
            }
        }
    }
}

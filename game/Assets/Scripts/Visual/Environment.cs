using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Cloudroot
{
    /// <summary>The 2D backdrop: an endless cartoon cloud sea far below, parallax cloud sprites
    /// drifting under the islands and the odd flock of sky birds.</summary>
    public class Environment : MonoBehaviour
    {
        Transform sea;
        class Cloud { public Transform t; public SpriteRenderer sr; public Vector2 basePos; public float speed, parallax, y; }
        readonly List<Cloud> clouds = new List<Cloud>();
        class Bird { public Transform t; public SpriteRenderer sr; public Vector3 vel; public float phase; }
        readonly List<Bird> birds = new List<Bird>();
        float birdT = 8f;
        const float WrapX = 34f, WrapZ = 26f;

        public void Init()
        {
            var lib = Art.Lib;
            // cloud sea: a big quad that follows the camera far below the islands
            var go = new GameObject("CloudSea");
            go.transform.SetParent(transform, false);
            var mf = go.AddComponent<MeshFilter>();
            mf.sharedMesh = Quad(150f);
            var mr = go.AddComponent<MeshRenderer>();
            mr.sharedMaterial = lib.skySea != null ? lib.skySea : new Material(Shader.Find("Cloudroot/SkySea"));
            mr.shadowCastingMode = ShadowCastingMode.Off;
            mr.receiveShadows = false;
            sea = go.transform;

            // parallax cloud sprites (two depths)
            var rng = new System.Random(42);
            string[] names = { "cloud_a", "cloud_b", "cloud_c" };
            for (int i = 0; i < 30; i++)
            {
                bool deep = i < 18;
                var n = names[rng.Next(3)];
                var sr = Art.MakeSprite(n, transform, Color.white);
                sr.sharedMaterial = Art.SpriteBGMat;
                if (!Art.HasSprite(n)) sr.sprite = Art.SoftDotSprite;
                float s = deep ? 0.8f + (float)rng.NextDouble() * 0.7f : 1.2f + (float)rng.NextDouble() * 0.9f;
                if (!Art.HasSprite(n)) s *= 3.5f;
                sr.transform.localScale = new Vector3(rng.NextDouble() < 0.5 ? -s : s, s, 1f);
                sr.color = new Color(1, 1, 1, deep ? 0.55f : 0.9f);
                sr.sortingOrder = deep ? -32000 + i : -31900 + i;
                clouds.Add(new Cloud
                {
                    t = sr.transform, sr = sr,
                    basePos = new Vector2(((float)rng.NextDouble() * 2 - 1) * WrapX, ((float)rng.NextDouble() * 2 - 1) * WrapZ),
                    speed = deep ? 0.12f + (float)rng.NextDouble() * 0.15f : 0.25f + (float)rng.NextDouble() * 0.3f,
                    parallax = deep ? 0.55f : 0.35f,
                    y = deep ? -9f : -4.5f,
                });
            }
        }

        static Mesh Quad(float size)
        {
            var m = new Mesh { name = "SeaQuad" };
            float h = size * 0.5f;
            m.vertices = new[] { new Vector3(-h, 0, -h), new Vector3(-h, 0, h), new Vector3(h, 0, h), new Vector3(h, 0, -h) };
            m.normals = new[] { Vector3.up, Vector3.up, Vector3.up, Vector3.up };
            m.uv = new[] { Vector2.zero, Vector2.up, Vector2.one, Vector2.right };
            m.triangles = new[] { 0, 1, 2, 0, 2, 3 };
            m.bounds = new Bounds(Vector3.zero, new Vector3(size, 1, size));
            return m;
        }

        static float Wrap(float v, float half)
        {
            float w = half * 2f;
            v = (v + half) % w; if (v < 0) v += w;
            return v - half;
        }

        void LateUpdate()
        {
            var g = Game.I;
            if (g == null || g.cam == null) return;
            float dt = Time.deltaTime;
            Vector3 f = g.cam.Focus;
            const float seaY = -14f;
            sea.position = new Vector3(f.x, seaY, f.z - CameraRig.K * seaY);
            foreach (var c in clouds)
            {
                c.basePos.x += c.speed * dt;
                float rx = Wrap(c.basePos.x - f.x * (1f - c.parallax), WrapX);
                float rz = Wrap(c.basePos.y - f.z * (1f - c.parallax), WrapZ);
                // place so the sprite appears at screen offset (rx, rz) from the focus
                c.t.position = new Vector3(f.x + rx, c.y, f.z + rz - CameraRig.K * c.y);
            }
            UpdateBirds(dt, f);
        }

        void UpdateBirds(float dt, Vector3 f)
        {
            birdT -= dt;
            if (birdT <= 0 && Art.HasSprite("bird_a") && Game.I.state != GameState.Victory)
            {
                birdT = Random.Range(18f, 40f);
                int n = Random.Range(2, 6);
                bool right = Random.value < 0.5f;
                float z0 = f.z + Random.Range(-4f, 5f);
                for (int i = 0; i < n; i++)
                {
                    var sr = Art.MakeSprite("bird_a", transform, Color.white);
                    sr.sortingOrder = Depth.Top - 10;
                    float s = Random.Range(0.8f, 1.05f);
                    sr.transform.localScale = new Vector3(right ? s : -s, s, 1);
                    var p = new Vector3(f.x + (right ? -18f : 18f) - i * (right ? 0.9f : -0.9f), 3f, z0 + Random.Range(-1.2f, 1.2f) - 3f);
                    sr.transform.position = p;
                    birds.Add(new Bird { t = sr.transform, sr = sr, vel = new Vector3(right ? 3.2f : -3.2f, 0, Random.Range(-0.3f, 0.5f)), phase = Random.value * 6f });
                }
            }
            Sprite a = Art.Sprite("bird_a"), b = Art.Sprite("bird_b");
            for (int i = birds.Count - 1; i >= 0; i--)
            {
                var bd = birds[i];
                bd.phase += dt * 9f;
                bd.t.position += (bd.vel + Vector3.up * Mathf.Sin(bd.phase * 0.35f) * 0.3f) * dt;
                if (b != null) bd.sr.sprite = Mathf.Sin(bd.phase) > 0 ? a : b;
                if (Mathf.Abs(bd.t.position.x - f.x) > 26f) { Destroy(bd.t.gameObject); birds.RemoveAt(i); }
            }
        }
    }

    /// <summary>Quality presets and post-processing.</summary>
    public static class Settings
    {
        public static void ApplyQuality(int level)
        {
            var urp = GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;
            if (urp == null) return;
            switch (level)
            {
                case 0: urp.msaaSampleCount = 1; urp.renderScale = 0.8f; break;
                case 1: urp.msaaSampleCount = 2; urp.renderScale = 1f; break;
                default: urp.msaaSampleCount = 4; urp.renderScale = 1f; break;
            }
        }

        public static void SetupPost(Camera cam)
        {
            var data = cam.GetUniversalAdditionalCameraData();
            data.renderPostProcessing = true;
            data.antialiasing = AntialiasingMode.None;
            data.renderShadows = false;
            var profile = Art.Lib.volume;
            if (profile == null) return;
            var go = new GameObject("PostFX");
            go.transform.SetParent(cam.transform.parent, false);
            var v = go.AddComponent<Volume>();
            v.isGlobal = true;
            v.priority = 1;
            v.sharedProfile = profile;
        }
    }
}

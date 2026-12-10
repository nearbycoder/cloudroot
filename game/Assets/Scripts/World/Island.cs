using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace Cloudroot
{
    /// <summary>One island slot in the 5×5 archipelago (owned, purchasable ghost, or hidden).</summary>
    public class Island : MonoBehaviour
    {
        public int ix, iz;
        public Biome biome;
        public int ring;
        public bool owned;     // purchased
        public bool ready;     // finished rising, walkable
        public int bloom, bloomLevel;
        public float spawnTimer;
        public int nodeCount;
        public GameObject visual, ghost;
        readonly List<GameObject> decos = new List<GameObject>();
        readonly List<Transform> puffs = new List<Transform>();
        float bobPhase;

        public Vector3 Center => new Vector3((ix - Db.Home) * Db.Pitch, 0, (iz - Db.Home) * Db.Pitch);
        public int Cap => Balance.BaseNodeCap + bloomLevel * 2 + (Game.I != null && Game.I.prog.Has("wild_bounty") ? 3 : 0);

        public void Init(int ix, int iz)
        {
            this.ix = ix; this.iz = iz;
            biome = Db.BiomeAt(ix, iz);
            ring = Mathf.Max(Mathf.Abs(ix - Db.Home), Mathf.Abs(iz - Db.Home));
            transform.position = Center;
            name = $"Island {ix},{iz} ({biome})";
            bobPhase = (ix * 7 + iz * 13) * 0.37f;
            spawnTimer = Random.Range(0.5f, Balance.SpawnInterval);
        }

        // ---------------- 2D visuals ----------------
        public const float CliffH = 1.5f, CornerRadius = 1.9f;
        static Mesh mesh;
        static readonly Dictionary<Biome, Material> mats = new Dictionary<Biome, Material>();
        Material ghostMat;
        Transform decoRoot;

        static Color Hx(string h) { ColorUtility.TryParseHtmlString(h, out var c); return c; }

        /// <summary>Ground palette per biome: grassA, grassB, grassDark, lip, path, pathB, soilA, soilB.</summary>
        static string[] Pal(Biome b)
        {
            switch (b)
            {
                case Biome.Frost: return new[] { "#F3F7FF", "#E4ECF8", "#C3D4EC", "#FFFFFF", "#B9CBE0", "#ADC0D8", "#9DB3C9", "#6C83A0" };
                case Biome.Dunes: return new[] { "#F2D28B", "#ECC77E", "#D9AE62", "#F9E3AA", "#E3B46A", "#DAA860", "#E0A458", "#B5733A" };
                case Biome.Mire: return new[] { "#5E9E7E", "#579575", "#457C63", "#74B392", "#8C7B8F", "#827188", "#4B3B5C", "#33283F" };
                case Biome.Ember: return new[] { "#5E5663", "#665E6C", "#48414D", "#776E7C", "#8A7E82", "#7F7377", "#3A3540", "#25212A" };
                default: return new[] { "#7BC74D", "#72BE46", "#58A63B", "#96D865", "#E2C391", "#D8B784", "#9B6B43", "#6B472C" };
            }
        }

        public static Material GroundMaterial(Biome b)
        {
            if (mats.TryGetValue(b, out var m) && m != null) return m;
            var baseMat = Art.Lib.ground;
            m = baseMat != null ? new Material(baseMat) : new Material(Shader.Find("Cloudroot/Ground2D"));
            var p = Pal(b);
            m.SetColor("_GrassA", Hx(p[0])); m.SetColor("_GrassB", Hx(p[1])); m.SetColor("_GrassDark", Hx(p[2]));
            m.SetColor("_Lip", Hx(p[3])); m.SetColor("_Path", Hx(p[4])); m.SetColor("_PathB", Hx(p[5]));
            m.SetColor("_SoilA", Hx(p[6])); m.SetColor("_SoilB", Hx(p[7]));
            m.SetColor("_Outline", Hx("#2E2340"));
            m.SetFloat("_Half", Db.IslandTiles * 0.5f); m.SetFloat("_Radius", CornerRadius); m.SetFloat("_CliffH", CliffH);
            m.SetFloat("_Speckle", b == Biome.Frost ? 0.03f : 0.07f);
            m.name = "Ground " + b;
            mats[b] = m;
            return m;
        }

        /// <summary>Rounded-rect slab: flat top (fan) + vertical cliff walls with smooth horizontal normals.</summary>
        public static Mesh SlabMesh
        {
            get
            {
                if (mesh != null) return mesh;
                float h = Db.IslandTiles * 0.5f, r = CornerRadius;
                const int seg = 14;
                var ring = new List<Vector3>(); var nrm = new List<Vector3>();
                Vector2[] centers = { new Vector2(h - r, h - r), new Vector2(-(h - r), h - r), new Vector2(-(h - r), -(h - r)), new Vector2(h - r, -(h - r)) };
                for (int c = 0; c < 4; c++)
                    for (int i = 0; i <= seg; i++)
                    {
                        float a = (c * 90f + i * 90f / seg) * Mathf.Deg2Rad;
                        var d = new Vector2(Mathf.Cos(a), Mathf.Sin(a));
                        ring.Add(new Vector3(centers[c].x + d.x * r, 0, centers[c].y + d.y * r));
                        nrm.Add(new Vector3(d.x, 0, d.y));
                    }
                var v = new List<Vector3>(); var n = new List<Vector3>(); var tris = new List<int>();
                // top
                v.Add(Vector3.zero); n.Add(Vector3.up);
                foreach (var p in ring) { v.Add(p); n.Add(Vector3.up); }
                int cnt = ring.Count;
                for (int i = 0; i < cnt; i++) { tris.Add(0); tris.Add(1 + (i + 1) % cnt); tris.Add(1 + i); }
                // walls (outward normals, wound to face out)
                int b0 = v.Count;
                for (int i = 0; i < cnt; i++)
                {
                    v.Add(ring[i]); n.Add(nrm[i]);
                    v.Add(ring[i] + Vector3.down * CliffH); n.Add(nrm[i]);
                }
                for (int i = 0; i < cnt; i++)
                {
                    int a0 = b0 + i * 2, a1 = b0 + ((i + 1) % cnt) * 2;
                    tris.Add(a0); tris.Add(a1); tris.Add(a1 + 1);
                    tris.Add(a0); tris.Add(a1 + 1); tris.Add(a0 + 1);
                }
                mesh = new Mesh { name = "IslandSlab" };
                mesh.SetVertices(v); mesh.SetNormals(n); mesh.SetTriangles(tris, 0);
                mesh.RecalculateBounds();
                return mesh;
            }
        }

        static GameObject Slab(Transform parent, Material mat, string name)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.AddComponent<MeshFilter>().sharedMesh = SlabMesh;
            var mr = go.AddComponent<MeshRenderer>();
            mr.sharedMaterial = mat;
            mr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            mr.receiveShadows = false;
            return go;
        }

        public void EnsureVisual()
        {
            if (visual != null) return;
            visual = Slab(transform, GroundMaterial(biome), "Ground");
            visual.transform.localPosition = Vector3.zero;
        }

        public void ShowGhost(bool on)
        {
            if (on && ghost == null)
            {
                var gm = Art.Lib.ghostIsland;
                ghostMat = gm != null ? new Material(gm) : new Material(Shader.Find("Cloudroot/GhostIsland"));
                ghostMat.SetFloat("_Half", Db.IslandTiles * 0.5f); ghostMat.SetFloat("_Radius", CornerRadius); ghostMat.SetFloat("_CliffH", CliffH);
                ghost = Slab(transform, ghostMat, "Ghost");
                ghost.transform.localScale = new Vector3(0.9f, 1f, 0.9f);
            }
            if (ghost != null) ghost.SetActive(on);
        }

        void Update()
        {
            for (int i = 0; i < puffs.Count; i++)
            {
                var p = puffs[i]; if (p == null) continue;
                var lp = p.localPosition;
                lp.x += Mathf.Sin(Time.time * 0.35f + i * 1.7f + bobPhase) * 0.0015f;
                p.localPosition = lp;
            }
            if (ghost != null && ghost.activeSelf)
            {
                float t = Time.time * 0.6f + bobPhase;
                ghost.transform.localPosition = new Vector3(0, -0.35f + Mathf.Sin(t) * 0.18f, 0);
            }
        }

        public void SetOwnedImmediate()
        {
            owned = true; ready = true;
            ShowGhost(false);
            EnsureVisual();
            visual.transform.localPosition = Vector3.zero;
            RefreshDecorations();
        }

        public IEnumerator Raise()
        {
            owned = true;
            // the ghost outline fades and sinks into the clouds
            if (ghost != null)
            {
                var g = ghost.transform; Vector3 p0 = g.localPosition; Vector3 s0 = g.localScale;
                for (float t = 0; t < 0.35f; t += Time.deltaTime)
                {
                    float k = t / 0.35f;
                    g.localPosition = p0 + Vector3.down * (k * k * 3f);
                    g.localScale = s0 * (1f - 0.2f * k);
                    if (ghostMat != null) ghostMat.SetFloat("_Alpha", 1f - k);
                    yield return null;
                }
                ShowGhost(false);
                if (ghostMat != null) ghostMat.SetFloat("_Alpha", 1f);
            }
            Fx.CloudBurst(Center + new Vector3(0, -3f, -5f), 22, 6f);
            Sfx.Play("island_rise", Center, 0f, 1f);
            EnsureVisual();
            var v = visual.transform;
            const float dur = 1.6f;
            for (float t = 0; t < dur; t += Time.deltaTime)
            {
                float k = Mathf.Clamp01(t / dur);
                float e = Ease.OutBack(k, 1.3f);
                v.localPosition = new Vector3(0, Mathf.LerpUnclamped(-12f, 0f, e), 0);
                float s = Mathf.LerpUnclamped(0.82f, 1f, e);
                v.localScale = new Vector3(s, 1f, s);
                if (Random.value < 0.4f) Fx.CloudBurst(Center + new Vector3(Random.Range(-6f, 6f), v.localPosition.y - 1.2f, Random.Range(-6.5f, -4.5f)), 2, 3f);
                Fx.Shake(0.05f * (1 - k));
                yield return null;
            }
            v.localPosition = Vector3.zero; v.localScale = Vector3.one;
            Fx.Shake(0.35f);
            Fx.DustRing(Center, 7.5f, 40);
            ready = true;
            RefreshDecorations();
        }

        public void AddBloom(int pts)
        {
            if (!owned) return;
            bloom += pts;
            while (bloomLevel < Balance.BloomThresholds.Length && bloom >= Balance.BloomThresholds[bloomLevel])
            {
                bloomLevel++;
                Game.I.OnIslandBloom(this);
                RefreshDecorations();
            }
        }

        public float BloomFrac
        {
            get
            {
                if (bloomLevel >= Balance.BloomThresholds.Length) return 1f;
                int lo = bloomLevel == 0 ? 0 : Balance.BloomThresholds[bloomLevel - 1];
                int hi = Balance.BloomThresholds[bloomLevel];
                return Mathf.Clamp01((bloom - lo) / (float)(hi - lo));
            }
        }

        public void RefreshDecorations()
        {
            foreach (var d in decos) if (d) Destroy(d);
            decos.Clear();
            if (decoRoot != null) Destroy(decoRoot.gameObject);
            if (!owned) return;
            decoRoot = new GameObject("Decor").transform;
            decoRoot.SetParent(transform, false);
            var rng = new System.Random(ix * 1000 + iz * 31 + 7);
            int count = 16 + bloomLevel * 9;
            string[] names = DecoNames(biome);
            for (int i = 0; i < count; i++)
            {
                // place on tile corners (between tile centers) to avoid overlapping nodes
                int cx = rng.Next(1, Db.IslandTiles), cz = rng.Next(1, Db.IslandTiles);
                float lx = cx - Db.IslandTiles / 2f, lz = cz - Db.IslandTiles / 2f;
                if (Mathf.Abs(lx) < 1f || Mathf.Abs(lz) < 1f) continue; // keep paths clean
                int dx = Mathf.Min(cx, Db.IslandTiles - cx), dz = Mathf.Min(cz, Db.IslandTiles - cz);
                if (dx + dz < 3) continue;
                string n = names[rng.Next(names.Length)];
                if (bloomLevel > 0 && rng.NextDouble() < 0.25 * bloomLevel) n = BloomDeco(biome);
                if (rng.NextDouble() < 0.5 && Art.HasSprite(n + "_b")) n += "_b";
                var sr = Art.MakeSprite(n, decoRoot, new Color(0.4f, 0.75f, 0.35f));
                if (!Art.HasSprite(n)) sr.transform.localScale = Vector3.one * 0.25f;
                var p = new Vector3(lx + (float)(rng.NextDouble() - 0.5) * 0.3f, 0, lz + (float)(rng.NextDouble() - 0.5) * 0.3f);
                sr.transform.localPosition = p;
                float s = 0.85f + (float)rng.NextDouble() * 0.35f;
                sr.transform.localScale = new Vector3(rng.NextDouble() < 0.5 ? -s : s, s, 1f) * (Art.HasSprite(n) ? 1f : 0.25f);
                sr.sortingOrder = Depth.Of(transform.position.z + p.z, -1);
                decos.Add(sr.gameObject);
            }
            // soft clouds hugging the bottom of the cliff
            puffs.Clear();
            if (Art.HasSprite("cloud_puff"))
            {
                int np = 6;
                for (int i = 0; i < np; i++)
                {
                    var sr = Art.MakeSprite("cloud_puff", decoRoot);
                    float x = -5.6f + 11.2f * (i + 0.5f) / np + (float)(rng.NextDouble() - 0.5) * 1.2f;
                    float ax = Mathf.Abs(x) - (Db.IslandTiles * 0.5f - CornerRadius);
                    float edge = ax > 0 ? CornerRadius - Mathf.Sqrt(Mathf.Max(0f, CornerRadius * CornerRadius - ax * ax)) : 0f;
                    float y = -CliffH - 0.05f + edge * 0.35f + (float)(rng.NextDouble() - 0.5) * 0.4f;
                    sr.transform.localPosition = new Vector3(x, y, -Db.IslandTiles * 0.5f + edge - 0.05f);
                    float s = 1.1f + (float)rng.NextDouble() * 0.9f;
                    sr.transform.localScale = new Vector3(rng.NextDouble() < 0.5 ? -s : s, s * (0.75f + (float)rng.NextDouble() * 0.2f), 1f);
                    sr.color = new Color(1, 1, 1, 0.8f + (float)rng.NextDouble() * 0.2f);
                    sr.sortingOrder = Depth.Roots + 60 + (int)(s * 10);
                    puffs.Add(sr.transform);
                    decos.Add(sr.gameObject);
                }
            }
            // dangling roots under the south cliff
            int roots = 4 + rng.Next(3);
            for (int i = 0; i < roots; i++)
            {
                string rn = "roots_" + (char)('a' + rng.Next(3));
                if (!Art.HasSprite(rn)) break;
                var sr = Art.MakeSprite(rn, decoRoot);
                float x = -3.3f + 6.6f * (i + (float)rng.NextDouble() * 0.6f) / roots;
                sr.transform.localPosition = new Vector3(x, -CliffH + 0.3f, -Db.IslandTiles * 0.5f - 0.02f);
                float s = 0.8f + (float)rng.NextDouble() * 0.5f;
                sr.transform.localScale = new Vector3(rng.NextDouble() < 0.5 ? -s : s, s, 1f);
                sr.sortingOrder = Depth.Roots + i;
                decos.Add(sr.gameObject);
            }
        }

        static string[] DecoNames(Biome b)
        {
            switch (b)
            {
                case Biome.Frost: return new[] { "deco_frost", "deco_frost", "pebble" };
                case Biome.Dunes: return new[] { "deco_dunes", "deco_dunes", "pebble" };
                case Biome.Mire: return new[] { "deco_mire", "deco_mire", "pebble" };
                case Biome.Ember: return new[] { "deco_ember", "deco_ember", "pebble" };
                default: return new[] { "deco_meadow", "deco_meadow", "deco_meadow_flower", "pebble" };
            }
        }

        static string BloomDeco(Biome b) => b == Biome.Meadow ? "deco_meadow_flower" : b == Biome.Mire ? "deco_mire" : b == Biome.Frost ? "deco_frost" : b == Biome.Dunes ? "deco_dunes" : "deco_ember";
    }

    public static class Ease
    {
        public static float OutBack(float t, float s = 1.70158f) { t -= 1; return t * t * ((s + 1) * t + s) + 1; }
        public static float OutCubic(float t) { t -= 1; return t * t * t + 1; }
        public static float InOutSine(float t) => -(Mathf.Cos(Mathf.PI * t) - 1) / 2;
        public static float OutElastic(float t)
        {
            if (t <= 0) return 0; if (t >= 1) return 1;
            return Mathf.Pow(2, -10 * t) * Mathf.Sin((t * 10 - 0.75f) * (2 * Mathf.PI / 3)) + 1;
        }
    }
}

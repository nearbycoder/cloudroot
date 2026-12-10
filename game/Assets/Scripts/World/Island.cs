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

        // ---------------- 2D visuals (cut paper) ----------------
        public const float CliffH = 1.2f, KeelH = 1.6f, Chamfer = 1.8f;
        public const float CornerRadius = Chamfer;   // used by decoration placement
        static Mesh mesh;
        static readonly Dictionary<Biome, Material> mats = new Dictionary<Biome, Material>();
        static Material shadowMat;
        Material ghostMat;
        Transform decoRoot;

        static Color Hx(string h) { ColorUtility.TryParseHtmlString(h, out var c); return c; }

        /// <summary>Paper palette per biome: top, scraps, hem, path, pebble, cliff band, cliff base, keel outer, keel inner, accent.</summary>
        static string[] Pal(Biome b)
        {
            switch (b)
            {
                case Biome.Frost: return new[] { "#EEF6FB", "#D6E8F4", "#BFD8EA", "#C9DCEC", "#A9C3DA", "#8DB4D6", "#6189B5", "#3F4F86", "#2D3866", "#9FE8FF" };
                case Biome.Dunes: return new[] { "#F2C879", "#F8DA98", "#D9A24F", "#E08A5C", "#C26D45", "#E57C4E", "#B5533A", "#7A3B5E", "#58294A", "#FFD447" };
                case Biome.Mire: return new[] { "#4F8F6C", "#6BAA72", "#3A6E55", "#9C82AE", "#7C6394", "#8B6A9C", "#64487A", "#3B2A50", "#29203B", "#7BF2D9" };
                case Biome.Ember: return new[] { "#57505E", "#6A6170", "#3B3542", "#8C6B5C", "#6E5246", "#B8452F", "#7A2C27", "#2E2633", "#1E1924", "#FF8A3D" };
                default: return new[] { "#47A85A", "#68BE5C", "#2F8A4C", "#E2A967", "#C98A4E", "#D2693C", "#A84C34", "#5E3A5A", "#43294A", "#FFD447" };
            }
        }

        static float BiomeIndex(Biome b) => b == Biome.Frost ? 1 : b == Biome.Dunes ? 2 : b == Biome.Mire ? 3 : b == Biome.Ember ? 4 : 0;

        public static Material GroundMaterial(Biome b)
        {
            if (mats.TryGetValue(b, out var m) && m != null) return m;
            var baseMat = Art.Lib.ground;
            m = baseMat != null ? new Material(baseMat) : new Material(Shader.Find("Cloudroot/Ground2D"));
            var p = Pal(b);
            string[] ids = { "_Top", "_Patch", "_Hem", "_Path", "_Pebble", "_CliffA", "_CliffB", "_Keel1", "_Keel2", "_Accent" };
            for (int i = 0; i < ids.Length; i++) m.SetColor(ids[i], Hx(p[i]));
            m.SetFloat("_Half", Db.IslandTiles * 0.5f); m.SetFloat("_Chamfer", Chamfer);
            m.SetFloat("_CliffH", CliffH); m.SetFloat("_KeelH", KeelH); m.SetFloat("_Biome", BiomeIndex(b));
            m.name = "Ground " + b;
            mats[b] = m;
            return m;
        }

        static Material ShadowMaterial()
        {
            if (shadowMat != null) return shadowMat;
            var baseMat = Art.Lib.islandShadow;
            shadowMat = baseMat != null ? new Material(baseMat) : new Material(Shader.Find("Cloudroot/IslandShadow"));
            shadowMat.SetFloat("_Half", Db.IslandTiles * 0.5f); shadowMat.SetFloat("_Chamfer", Chamfer);
            shadowMat.SetFloat("_CliffH", CliffH); shadowMat.SetFloat("_KeelH", KeelH);
            shadowMat.SetColor("_Color", new Color(0.23f, 0.21f, 0.38f, 0.3f));
            return shadowMat;
        }

        /// <summary>Octagonal paper slab: flat top (fan) + faceted walls deep enough for cliff and keel (the shader cuts the keel shape).</summary>
        public static Mesh SlabMesh
        {
            get
            {
                if (mesh != null) return mesh;
                float h = Db.IslandTiles * 0.5f, c = Chamfer;
                var ring = new List<Vector3>
                {
                    new Vector3(h, 0, h - c), new Vector3(h - c, 0, h), new Vector3(-(h - c), 0, h), new Vector3(-h, 0, h - c),
                    new Vector3(-h, 0, -(h - c)), new Vector3(-(h - c), 0, -h), new Vector3(h - c, 0, -h), new Vector3(h, 0, -(h - c)),
                };
                var v = new List<Vector3>(); var n = new List<Vector3>(); var tris = new List<int>();
                // top
                v.Add(Vector3.zero); n.Add(Vector3.up);
                foreach (var p in ring) { v.Add(p); n.Add(Vector3.up); }
                int cnt = ring.Count;
                for (int i = 0; i < cnt; i++) { tris.Add(0); tris.Add(1 + (i + 1) % cnt); tris.Add(1 + i); }
                // walls: one flat quad per edge, outward normal
                float depth = CliffH + KeelH + 0.1f;
                for (int i = 0; i < cnt; i++)
                {
                    Vector3 a = ring[i], b = ring[(i + 1) % cnt];
                    Vector3 e = b - a;
                    Vector3 nrm = new Vector3(e.z, 0, -e.x).normalized;
                    int b0 = v.Count;
                    v.Add(a); v.Add(b); v.Add(b + Vector3.down * depth); v.Add(a + Vector3.down * depth);
                    for (int k = 0; k < 4; k++) n.Add(nrm);
                    tris.Add(b0); tris.Add(b0 + 1); tris.Add(b0 + 2);
                    tris.Add(b0); tris.Add(b0 + 2); tris.Add(b0 + 3);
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
            // the island's soft drop shadow on the sky sheet far below (down-right)
            var sh = Slab(visual.transform, ShadowMaterial(), "DropShadow");
            sh.transform.localPosition = new Vector3(0.45f, -0.75f, 0f);
        }

        public void ShowGhost(bool on)
        {
            if (on && ghost == null)
            {
                var gm = Art.Lib.ghostIsland;
                ghostMat = gm != null ? new Material(gm) : new Material(Shader.Find("Cloudroot/GhostIsland"));
                ghostMat.SetFloat("_Half", Db.IslandTiles * 0.5f); ghostMat.SetFloat("_Chamfer", Chamfer); ghostMat.SetFloat("_CliffH", CliffH);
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
                v.localPosition = new Vector3(0, Mathf.LerpUnclamped(-9f, 0f, e), 0);
                // pop-up book: the sheet rises while unfolding from a thin strip (depth) to its full size
                float s = Mathf.LerpUnclamped(0.86f, 1f, e);
                float fold = Ease.OutBack(Mathf.Clamp01((t - 0.15f) / (dur - 0.15f)), 1.7f);
                v.localScale = new Vector3(s, 1f, Mathf.Max(0.04f, Mathf.LerpUnclamped(0.04f, 1f, fold)));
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
            // a few paper cloud puffs tucked against the keel's sides
            puffs.Clear();
            if (Art.HasSprite("cloud_puff"))
            {
                float h = Db.IslandTiles * 0.5f;
                int np = 2 + rng.Next(2);
                for (int i = 0; i < np; i++)
                {
                    var sr = Art.MakeSprite("cloud_puff", decoRoot);
                    float side = i % 2 == 0 ? -1f : 1f;
                    float x = side * (3.6f + (float)rng.NextDouble() * 1.9f);
                    float wallZ = -h + Mathf.Max(0f, Mathf.Abs(x) - (h - Chamfer));
                    float y = -CliffH - 0.15f - (float)rng.NextDouble() * 0.5f;
                    sr.transform.localPosition = new Vector3(x, y, wallZ - 0.05f);
                    float s = 1.0f + (float)rng.NextDouble() * 0.7f;
                    sr.transform.localScale = new Vector3(rng.NextDouble() < 0.5 ? -s : s, s, 1f);
                    sr.sortingOrder = Depth.Roots + 60 + (int)(s * 10);
                    puffs.Add(sr.transform);
                    decos.Add(sr.gameObject);
                }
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

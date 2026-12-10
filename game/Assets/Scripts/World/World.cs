using System.Collections.Generic;
using UnityEngine;

namespace Cloudroot
{
    /// <summary>
    /// The archipelago: island slots, the global tile grid (occupancy, walkability), resource spawning,
    /// continuous movement collision and A* pathfinding.
    /// Tile (gx,gz) world center = (gx - Origin, 0, gz - Origin). Home island center tile = (Origin, Origin) = world (0,0,0).
    /// </summary>
    public class World : MonoBehaviour
    {
        public const int N = Db.WorldSize;
        public const int P = Db.Pitch;
        public const int T = Db.IslandTiles;
        public const int H = T / 2;                 // 5
        public const int GridN = (N - 1) * P + T;   // 67
        public const int Origin = Db.Home * P + H;  // 33

        public Island[,] islands = new Island[N, N];
        readonly object[,] occ = new object[GridN, GridN];
        public readonly List<ResourceNode> nodes = new List<ResourceNode>();
        public readonly List<Structure> structures = new List<Structure>();
        readonly Dictionary<int, GameObject> bridges = new Dictionary<int, GameObject>();
        public System.Random rng = new System.Random(1);
        float chestTimer = 90f;

        // ---------------- coordinates ----------------
        public static Vector3 TileCenter(int gx, int gz) => new Vector3(gx - Origin, 0, gz - Origin);
        public static Vector3 TileCenter(Vector2Int t) => TileCenter(t.x, t.y);
        public static Vector2Int ToTile(Vector3 p) => new Vector2Int(Mathf.RoundToInt(p.x) + Origin, Mathf.RoundToInt(p.z) + Origin);
        public static bool InGrid(int gx, int gz) => gx >= 0 && gz >= 0 && gx < GridN && gz < GridN;
        public static bool Trimmed(int tx, int tz) { int dx = Mathf.Min(tx, T - 1 - tx), dz = Mathf.Min(tz, T - 1 - tz); return dx + dz < 2; }
        public static bool IsPathTile(int tx, int tz) => tx == H || tz == H;
        public static Vector2Int IslandOrigin(int ix, int iz) => new Vector2Int(ix * P, iz * P);

        public Island IslandOfTile(int gx, int gz, out int tx, out int tz)
        {
            tx = tz = -1;
            if (!InGrid(gx, gz)) return null;
            int ix = gx / P, iz = gz / P;
            tx = gx - ix * P; tz = gz - iz * P;
            if (tx >= T || tz >= T || ix >= N || iz >= N) return null;
            return islands[ix, iz];
        }

        public Island IslandAt(Vector3 p)
        {
            var t = ToTile(p);
            return IslandOfTile(t.x, t.y, out _, out _);
        }

        public Island NearestIslandSlot(Vector3 p)
        {
            int ix = Mathf.Clamp(Mathf.RoundToInt(p.x / P) + Db.Home, 0, N - 1);
            int iz = Mathf.Clamp(Mathf.RoundToInt(p.z / P) + Db.Home, 0, N - 1);
            return islands[ix, iz];
        }

        public bool IsBridgeTile(int gx, int gz)
        {
            if (!InGrid(gx, gz)) return false;
            int ix = gx / P, iz = gz / P;
            int tx = gx - ix * P, tz = gz - iz * P;
            if (tx >= T && tz == H && ix + 1 < N && iz < N) return Ready(ix, iz) && Ready(ix + 1, iz);
            if (tz >= T && tx == H && iz + 1 < N && ix < N) return Ready(ix, iz) && Ready(ix, iz + 1);
            return false;
        }

        bool Ready(int ix, int iz) => ix >= 0 && iz >= 0 && ix < N && iz < N && islands[ix, iz] != null && islands[ix, iz].ready;
        public bool Owned(int ix, int iz) => ix >= 0 && iz >= 0 && ix < N && iz < N && islands[ix, iz] != null && islands[ix, iz].owned;

        public bool TileStandable(int gx, int gz)
        {
            var isl = IslandOfTile(gx, gz, out int tx, out int tz);
            if (isl != null) return isl.ready && !Trimmed(tx, tz);
            return IsBridgeTile(gx, gz);
        }

        public bool TileFree(int gx, int gz) => TileStandable(gx, gz) && occ[gx, gz] == null;
        public object Occupant(int gx, int gz) => InGrid(gx, gz) ? occ[gx, gz] : null;
        public void SetOcc(int gx, int gz, object o) { if (InGrid(gx, gz)) occ[gx, gz] = o; }

        public bool CanPlace(int gx, int gz, int size, out Island island)
        {
            island = null;
            for (int x = 0; x < size; x++)
                for (int z = 0; z < size; z++)
                {
                    var isl = IslandOfTile(gx + x, gz + z, out int tx, out int tz);
                    if (isl == null || !isl.ready) return false;
                    if (island == null) island = isl; else if (island != isl) return false;
                    if (Trimmed(tx, tz) || IsPathTile(tx, tz)) return false;
                    if (occ[gx + x, gz + z] != null) return false;
                }
            return true;
        }

        // ---------------- setup ----------------
        public void Build(int seed)
        {
            rng = new System.Random(seed);
            for (int ix = 0; ix < N; ix++)
                for (int iz = 0; iz < N; iz++)
                {
                    var go = new GameObject();
                    go.transform.SetParent(transform, false);
                    var isl = go.AddComponent<Island>();
                    isl.Init(ix, iz);
                    islands[ix, iz] = isl;
                }
        }

        public Island Home => islands[Db.Home, Db.Home];

        public bool IsPurchasable(Island isl)
        {
            if (isl == null || isl.owned) return false;
            return Owned(isl.ix - 1, isl.iz) || Owned(isl.ix + 1, isl.iz) || Owned(isl.ix, isl.iz - 1) || Owned(isl.ix, isl.iz + 1);
        }

        public void RefreshGhosts()
        {
            foreach (var isl in islands) isl.ShowGhost(IsPurchasable(isl));
        }

        public void RefreshBridges(bool animate)
        {
            for (int ix = 0; ix < N; ix++)
                for (int iz = 0; iz < N; iz++)
                {
                    TryBridge(ix, iz, ix + 1, iz, animate);
                    TryBridge(ix, iz, ix, iz + 1, animate);
                }
        }

        void TryBridge(int ax, int az, int bx, int bz, bool animate)
        {
            if (bx >= N || bz >= N) return;
            int key = (ax * N + az) * 100 + (bx * N + bz);
            if (bridges.ContainsKey(key)) return;
            if (!Ready(ax, az) || !Ready(bx, bz)) return;
            var a = islands[ax, az].Center; var b = islands[bx, bz].Center;
            var go = BuildBridge((a + b) * 0.5f, bx != ax);
            bridges[key] = go;
            if (animate) Game.I.StartCoroutine(Fx.PopIn(go.transform, 0.45f, 0.25f));
        }

        /// <summary>2D rope bridge: flat planks across the gap, posts at the ends and two sagging ropes.</summary>
        GameObject BuildBridge(Vector3 center, bool alongX)
        {
            var go = new GameObject(alongX ? "Bridge EW" : "Bridge NS");
            go.transform.SetParent(transform, false);
            go.transform.position = center;
            float span = P - T + 1.2f;                 // gap plus overlap onto both islands
            var plank = Art.Sprite("bridge_plank");
            const float step = 0.36f;
            int count = Mathf.CeilToInt(span / step);
            var rng = new System.Random((int)(center.x * 13 + center.z * 7));
            for (int i = 0; i < count; i++)
            {
                float o = -span * 0.5f + (i + 0.5f) * span / count;
                SpriteRenderer sr;
                if (plank != null) sr = Art.MakeFlat(plank, go.transform, Art.SpriteMat, Depth.Ground + i);
                else
                {
                    sr = Art.MakeFlat(Art.Ellipse, go.transform, Art.SpriteMat, Depth.Ground + i);
                    sr.color = new Color(0.75f, 0.54f, 0.33f);
                }
                float jitter = (float)(rng.NextDouble() - 0.5) * 0.05f;
                float wob = (float)(rng.NextDouble() - 0.5) * 4f;
                if (alongX)
                {
                    sr.transform.localPosition = new Vector3(o, 0.01f, jitter);
                    sr.transform.localRotation = Quaternion.Euler(90f, 0, 90f + wob);
                }
                else
                {
                    sr.transform.localPosition = new Vector3(jitter, 0.01f, o);
                    sr.transform.localRotation = Quaternion.Euler(90f, 0, wob);
                }
                if (plank == null) sr.transform.localScale = alongX ? new Vector3(1.2f, 0.3f, 1) : new Vector3(1.2f, 0.3f, 1);
            }
            // posts and ropes
            float half = span * 0.5f - 0.25f;
            var rope = new Color(0.85f, 0.75f, 0.55f);
            for (int side = -1; side <= 1; side += 2)
            {
                Vector3 p0 = alongX ? new Vector3(-half, 0, side * 0.62f) : new Vector3(side * 0.62f, 0, -half);
                Vector3 p1 = alongX ? new Vector3(half, 0, side * 0.62f) : new Vector3(side * 0.62f, 0, half);
                foreach (var pp in new[] { p0, p1 })
                {
                    var post = Art.MakeSprite("bridge_post", go.transform, new Color(0.55f, 0.38f, 0.24f));
                    post.transform.localPosition = pp;
                    if (!Art.HasSprite("bridge_post")) post.transform.localScale = new Vector3(0.18f, 0.5f, 1);
                    post.sortingOrder = Depth.Of(center.z + pp.z, 2);
                }
                var lr = new GameObject("Rope").AddComponent<LineRenderer>();
                lr.transform.SetParent(go.transform, false);
                lr.useWorldSpace = false;
                lr.positionCount = 9;
                for (int i = 0; i < 9; i++)
                {
                    float k = i / 8f;
                    Vector3 p = Vector3.Lerp(p0, p1, k) + Vector3.up * (0.42f - Mathf.Sin(k * Mathf.PI) * 0.16f);
                    lr.SetPosition(i, p);
                }
                lr.widthMultiplier = 0.05f;
                lr.sharedMaterial = Art.SpriteMat;
                lr.startColor = lr.endColor = rope;
                lr.alignment = LineAlignment.View;
                lr.numCapVertices = 2;
                lr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                lr.receiveShadows = false;
                // ropes along X: the front rope draws over Sprig, the back one behind. Ropes along Z sit just above the planks.
                lr.sortingOrder = alongX ? Depth.Of(center.z + side * 0.62f, 3) : Depth.Ground + 200;
            }
            return go;
        }

        // ---------------- spawning ----------------
        public string PickNodeType(Island isl)
        {
            float total = 0;
            bool treasure = Game.I != null && Game.I.prog.Has("treasure_sense");
            bool bounty = Game.I != null && Game.I.prog.Has("wild_bounty");
            foreach (var n in Db.Nodes.Values)
            {
                if (n.id == "chest") continue;
                if (n.weights.TryGetValue(isl.biome, out float w)) total += w * (n.rare && bounty ? 2f : 1f);
            }
            float r = (float)rng.NextDouble() * total;
            foreach (var n in Db.Nodes.Values)
            {
                if (n.id == "chest") continue;
                if (!n.weights.TryGetValue(isl.biome, out float w)) continue;
                w *= (n.rare && bounty ? 2f : 1f);
                if (r < w) return n.id;
                r -= w;
            }
            return "rock_boulder";
        }

        public bool RandomFreeTile(Island isl, out Vector2Int tile, Vector3? avoid = null, float avoidDist = 1.5f)
        {
            var o = IslandOrigin(isl.ix, isl.iz);
            for (int attempt = 0; attempt < 40; attempt++)
            {
                int tx = rng.Next(0, T), tz = rng.Next(0, T);
                if (Trimmed(tx, tz) || IsPathTile(tx, tz)) continue;
                int gx = o.x + tx, gz = o.y + tz;
                if (occ[gx, gz] != null) continue;
                if (avoid.HasValue && (TileCenter(gx, gz) - avoid.Value).sqrMagnitude < avoidDist * avoidDist) continue;
                // keep at least one open neighbour so nothing gets walled-in
                tile = new Vector2Int(gx, gz);
                return true;
            }
            tile = default;
            return false;
        }

        public ResourceNode SpawnNode(string id, Vector2Int tile, bool pop, int hp = -1)
        {
            if (!Db.Nodes.TryGetValue(id, out var def)) return null;
            if (!InGrid(tile.x, tile.y) || occ[tile.x, tile.y] != null) return null;
            var isl = IslandOfTile(tile.x, tile.y, out _, out _);
            var go = new GameObject(def.name);
            go.transform.SetParent(transform, false);
            var node = go.AddComponent<ResourceNode>();
            node.Init(def, tile, isl, hp, pop, rng);
            occ[tile.x, tile.y] = node;
            nodes.Add(node);
            if (isl != null) isl.nodeCount++;
            return node;
        }

        public void RemoveNode(ResourceNode n)
        {
            if (InGrid(n.tile.x, n.tile.y) && occ[n.tile.x, n.tile.y] == n) occ[n.tile.x, n.tile.y] = null;
            nodes.Remove(n);
            if (n.island != null) n.island.nodeCount--;
        }

        public void Populate(Island isl, int count, bool pop, bool withChest)
        {
            var player = Game.I != null && Game.I.player != null ? Game.I.player.transform.position : (Vector3?)null;
            for (int i = 0; i < count; i++)
                if (RandomFreeTile(isl, out var t, player, 1.6f)) SpawnNode(PickNodeType(isl), t, pop);
            if (withChest && RandomFreeTile(isl, out var ct, player, 1.6f)) SpawnNode("chest", ct, pop);
        }

        void Update()
        {
            if (Game.I == null || Game.I.state != GameState.Playing) return;
            float dt = Time.deltaTime;
            float rate = Game.I.prog.Has("green_thumb") ? 1.4f : 1f;
            Vector3 pp = Game.I.player.transform.position;
            foreach (var isl in islands)
            {
                if (!isl.ready) continue;
                isl.spawnTimer -= dt * rate;
                if (isl.spawnTimer <= 0)
                {
                    isl.spawnTimer = Balance.SpawnInterval * (0.75f + (float)rng.NextDouble() * 0.5f);
                    if (isl.nodeCount < isl.Cap && RandomFreeTile(isl, out var t, pp, 1.4f))
                        SpawnNode(PickNodeType(isl), t, true);
                }
            }
            // occasional treasure chest somewhere
            chestTimer -= dt * (Game.I.prog.Has("treasure_sense") ? 1.8f : 1f);
            if (chestTimer <= 0)
            {
                chestTimer = 150f + (float)rng.NextDouble() * 120f;
                var owned = new List<Island>();
                foreach (var isl in islands) if (isl.ready) owned.Add(isl);
                if (owned.Count > 0)
                {
                    var isl = owned[rng.Next(owned.Count)];
                    if (RandomFreeTile(isl, out var t, pp, 2f)) SpawnNode("chest", t, true);
                }
            }
        }

        // ---------------- continuous collision ----------------
        const float CornerR = 1.6f;

        public bool PointWalkable(Vector3 p, float r)
        {
            int ix = Mathf.RoundToInt(p.x / P) + Db.Home;
            int iz = Mathf.RoundToInt(p.z / P) + Db.Home;
            if (ix < 0 || iz < 0 || ix >= N || iz >= N) return false;
            float lx = p.x - (ix - Db.Home) * P;
            float lz = p.z - (iz - Db.Home) * P;
            float half = T / 2f;
            if (Ready(ix, iz))
            {
                float L = half - r;
                float ax = Mathf.Abs(lx), az = Mathf.Abs(lz);
                if (ax <= L && az <= L)
                {
                    float c = L - CornerR;
                    if (ax <= c || az <= c) return true;
                    float dx = ax - c, dz = az - c;
                    if (dx * dx + dz * dz <= CornerR * CornerR) return true;
                }
            }
            // bridges (deck half-width 0.55)
            const float bw = 0.55f;
            if (Mathf.Abs(lz) <= bw && Mathf.Abs(lx) >= half - 1.2f)
            {
                int nx = lx > 0 ? ix + 1 : ix - 1;
                if (Ready(ix, iz) && Ready(nx, iz)) return true;
            }
            if (Mathf.Abs(lx) <= bw && Mathf.Abs(lz) >= half - 1.2f)
            {
                int nz = lz > 0 ? iz + 1 : iz - 1;
                if (Ready(ix, iz) && Ready(ix, nz)) return true;
            }
            return false;
        }

        /// <summary>Move with sliding against island edges and obstacles. Sub-stepped for high timescales.</summary>
        public Vector3 Move(Vector3 pos, Vector3 delta, float r)
        {
            float len = delta.magnitude;
            int steps = Mathf.Max(1, Mathf.CeilToInt(len / 0.12f));
            Vector3 step = delta / steps;
            for (int i = 0; i < steps; i++)
            {
                Vector3 next = pos + step;
                if (!PointWalkable(next, r))
                {
                    Vector3 nx = pos + new Vector3(step.x, 0, 0);
                    Vector3 nz = pos + new Vector3(0, 0, step.z);
                    if (PointWalkable(nx, r)) next = nx;
                    else if (PointWalkable(nz, r)) next = nz;
                    else next = pos;
                }
                next = PushOut(next, r);
                if (!PointWalkable(next, r)) next = pos;
                pos = next;
            }
            return pos;
        }

        public Vector3 PushOut(Vector3 p, float r)
        {
            var t = ToTile(p);
            for (int x = t.x - 2; x <= t.x + 2; x++)
                for (int z = t.y - 2; z <= t.y + 2; z++)
                {
                    if (!InGrid(x, z)) continue;
                    var o = occ[x, z];
                    if (o == null) continue;
                    if (o is ResourceNode n)
                    {
                        Vector3 c = TileCenter(x, z);
                        float rr = n.BlockRadius + r;
                        Vector3 d = p - c; d.y = 0;
                        float m = d.magnitude;
                        if (m < rr)
                        {
                            if (m < 0.0001f) d = Vector3.right; else d /= m;
                            p = c + d * rr;
                        }
                    }
                    else if (o is Structure s)
                    {
                        // tile AABB pushout (each occupied tile is a box)
                        Vector3 c = TileCenter(x, z);
                        float hx = 0.5f + r, hz = 0.5f + r;
                        float dx = p.x - c.x, dz = p.z - c.z;
                        if (Mathf.Abs(dx) < hx && Mathf.Abs(dz) < hz)
                        {
                            float px = hx - Mathf.Abs(dx), pz = hz - Mathf.Abs(dz);
                            if (px < pz) p.x += Mathf.Sign(dx == 0 ? 1 : dx) * px;
                            else p.z += Mathf.Sign(dz == 0 ? 1 : dz) * pz;
                        }
                    }
                }
            return p;
        }

        // ---------------- pathfinding ----------------
        static readonly int[] DX = { 1, -1, 0, 0, 1, 1, -1, -1 };
        static readonly int[] DZ = { 0, 0, 1, -1, 1, -1, 1, -1 };
        float[] gScore; int[] cameFrom; int[] heapIdx; bool[] closed;

        bool Passable(int gx, int gz) => InGrid(gx, gz) && TileStandable(gx, gz) && (occ[gx, gz] == null || (digMode && occ[gx, gz] is ResourceNode));
        bool digMode;   // FindPath variant that walks through resource nodes (to find what to chop when walled in)

        /// <summary>When no clean path exists, the first resource node standing between the player and the goal.</summary>
        public ResourceNode FirstBlockingNode(Vector3 from, Vector2Int goal, bool adjacent)
        {
            digMode = true;
            List<Vector3> p;
            try { p = FindPath(from, goal, adjacent); }
            finally { digMode = false; }
            if (p == null) return null;
            foreach (var w in p)
            {
                var t = ToTile(w);
                if (occ[t.x, t.y] is ResourceNode n && !n.dead) return n;
            }
            return null;
        }

        /// <summary>A* from a world position to a goal tile. If adjacent=true, stops on any free tile next to goal.</summary>
        public List<Vector3> FindPath(Vector3 from, Vector2Int goal, bool adjacent, int maxExpand = 6000)
        {
            int n = GridN * GridN;
            if (gScore == null) { gScore = new float[n]; cameFrom = new int[n]; closed = new bool[n]; }
            for (int i = 0; i < n; i++) { gScore[i] = float.MaxValue; cameFrom[i] = -1; closed[i] = false; }
            var s = ToTile(from);
            if (!InGrid(s.x, s.y)) return null;
            Vector3? lead = null;
            if (!Passable(s.x, s.y))
            {
                // standing on a tile the grid treats as blocked (rounded corner, edge of a node): start from the
                // nearest open tile instead, or the search can never leave the start
                float bd = float.MaxValue; Vector2Int best = s;
                for (int dx = -2; dx <= 2; dx++)
                    for (int dz = -2; dz <= 2; dz++)
                    {
                        int x = s.x + dx, z = s.y + dz;
                        if (!Passable(x, z)) continue;
                        float d = (TileCenter(x, z) - from).sqrMagnitude;
                        if (d < bd) { bd = d; best = new Vector2Int(x, z); }
                    }
                if (bd < float.MaxValue) { s = best; lead = TileCenter(s.x, s.y); }
            }
            int start = s.x * GridN + s.y;
            gScore[start] = 0;
            var open = new MinHeap();
            open.Push(start, Heur(s.x, s.y, goal));
            int found = -1, expanded = 0;
            while (open.Count > 0 && expanded < maxExpand)
            {
                int cur = open.Pop();
                if (closed[cur]) continue;
                closed[cur] = true; expanded++;
                int cx = cur / GridN, cz = cur % GridN;
                if (adjacent ? (Mathf.Abs(cx - goal.x) <= 1 && Mathf.Abs(cz - goal.y) <= 1 && !(cx == goal.x && cz == goal.y)) : (cx == goal.x && cz == goal.y))
                { found = cur; break; }
                for (int d = 0; d < 8; d++)
                {
                    int nx = cx + DX[d], nz = cz + DZ[d];
                    if (!InGrid(nx, nz)) continue;
                    bool isGoal = nx == goal.x && nz == goal.y;
                    if (!Passable(nx, nz) && !(isGoal && !adjacent)) continue;
                    if (d >= 4 && (!Passable(cx + DX[d], cz) || !Passable(cx, cz + DZ[d]))) continue;
                    int ni = nx * GridN + nz;
                    if (closed[ni]) continue;
                    float g = gScore[cur] + (d >= 4 ? 1.4142f : 1f) + (digMode && occ[nx, nz] is ResourceNode ? 6f : 0f);
                    if (g < gScore[ni])
                    {
                        gScore[ni] = g; cameFrom[ni] = cur;
                        open.Push(ni, g + Heur(nx, nz, goal));
                    }
                }
            }
            if (found < 0) return null;
            var path = new List<Vector3>();
            for (int c = found; c != -1 && c != start; c = cameFrom[c]) path.Add(TileCenter(c / GridN, c % GridN));
            if (lead.HasValue) path.Add(lead.Value);
            path.Reverse();
            return path;
        }

        static float Heur(int x, int z, Vector2Int g)
        {
            int dx = Mathf.Abs(x - g.x), dz = Mathf.Abs(z - g.y);
            return (dx + dz) + (1.4142f - 2f) * Mathf.Min(dx, dz);
        }

        class MinHeap
        {
            readonly List<int> items = new List<int>();
            readonly List<float> pri = new List<float>();
            public int Count => items.Count;
            public void Push(int item, float p)
            {
                items.Add(item); pri.Add(p);
                int i = items.Count - 1;
                while (i > 0)
                {
                    int parent = (i - 1) / 2;
                    if (pri[parent] <= pri[i]) break;
                    Swap(i, parent); i = parent;
                }
            }
            public int Pop()
            {
                int top = items[0];
                int last = items.Count - 1;
                items[0] = items[last]; pri[0] = pri[last];
                items.RemoveAt(last); pri.RemoveAt(last);
                int i = 0;
                while (true)
                {
                    int l = i * 2 + 1, r = l + 1, m = i;
                    if (l < items.Count && pri[l] < pri[m]) m = l;
                    if (r < items.Count && pri[r] < pri[m]) m = r;
                    if (m == i) break;
                    Swap(i, m); i = m;
                }
                return top;
            }
            void Swap(int a, int b)
            {
                int t = items[a]; items[a] = items[b]; items[b] = t;
                float tp = pri[a]; pri[a] = pri[b]; pri[b] = tp;
            }
        }
    }
}

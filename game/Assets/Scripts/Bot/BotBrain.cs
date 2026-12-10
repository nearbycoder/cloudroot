using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace Cloudroot
{
    public class BotInput : IInputSource
    {
        public Vector2 move; public bool action, interact, dash, eat;
        bool last;
        public InputFrame Read()
        {
            var f = new InputFrame { move = move, action = action, interact = interact, dash = dash, eat = eat };
            f.actionPressed = action && !last; last = action;
            interact = dash = eat = false;
            return f;
        }
    }

    /// <summary>
    /// Autopilot that plays Cloudroot through the same input + command layer as a human.
    /// Launch with: -bot [-botTime 3600] [-timeScale 8] [-botShots 90] [-botOut dir] [-seed N] [-nosave]
    /// </summary>
    public class BotBrain : MonoBehaviour
    {
        enum Kind { None, Harvest, Build, Visit, Deliver, Fight, Collect }
        class Task
        {
            public Kind kind; public ResourceNode node; public Structure structure; public StructureDef def; public Vector2Int tile;
            public Wisp wisp; public Gloomling enemy; public Drop drop; public float started; public string why;
            public bool trip;   // harvesting a needed biome-only material: crafting errands wait until it's done
            public List<ResourceNode> clear;
        }

        Game g;
        BotInput input;
        public BotMetrics metrics;
        Task task;
        List<Vector3> path; int pathIdx;
        float decideT, stuckT, repathT, uiTourT = 45f, taskTime;
        Vector3 lastPos;
        int stuckCount;
        readonly Dictionary<object, float> blacklist = new Dictionary<object, float>();
        readonly Dictionary<object, int> failCount = new Dictionary<object, int>();
        float timeLimit;
        bool ended;

        static readonly string[] SkillOrder =
        {
            "sturdy_swing", "smithing", "hearthcraft", "weaving", "trading", "haggler", "glimsmith", "lantern_lore",
            "green_thumb", "quick_fire", "vitality", "automation", "treasure_sense", "magnet_paws", "banking", "mending",
            "lucky_harvest", "starcaller", "efficient_fuel", "tycoon", "sky_dash", "wild_bounty", "skyheart", "master_crafter"
        };

        public void Begin()
        {
            g = Game.I;
            input = new BotInput();
            g.player.input = input;
            timeLimit = Args.Float("-botTime", 1800f);
            Time.timeScale = Args.Float("-timeScale", 6f);
            Time.maximumDeltaTime = 0.1f * Time.timeScale;
            metrics = gameObject.AddComponent<BotMetrics>();
            metrics.Init(this);
            lastPos = g.player.transform.position;
        }

        void Update()
        {
            if (g == null || ended) return;
            if (g.state == GameState.Victory) { metrics.Shot("victory"); g.ui.ClosePanel(); g.ContinueAfterVictory(); }
            if (g.state != GameState.Playing) return;
            if (g.playTime >= timeLimit) { End("time limit"); return; }
            float dt = Time.deltaTime;
            foreach (var k in blacklist.Keys.ToList()) { blacklist[k] -= dt; if (blacklist[k] <= 0) blacklist.Remove(k); }
            UiTour(dt);
            if (g.ui.PanelOpen) return;
            decideT -= dt;
            if (task == null || decideT <= 0) { decideT = 0.6f; Housekeeping(); if (task == null || Interruptible()) Decide(); }
            Execute(dt);
        }

        void End(string why)
        {
            ended = true;
            input.move = Vector2.zero; input.action = false;
            metrics.Finish(why);
        }

        // ---------------- needs ----------------
        Dictionary<string, int> Needs()
        {
            var n = new Dictionary<string, int>();
            void Need(string id, int c) { n.TryGetValue(id, out int v); n[id] = v + c; }
            Need("wood", 25); Need("stone", 20); Need("coal", 8); Need("berry", 6);
            var b = NextBuild();
            if (b != null) foreach (var a in b.cost) Need(a.id, a.n);
            var tool = NextToolRecipe();
            if (tool != null) foreach (var a in tool.inputs) Need(a.id, a.n);
            // a wish for a beacon material waits until the beacon is up (DeliverableWish): don't farm for it twice
            foreach (var w in Wisp.All) if (w && BeaconReserve(w.item) == 0) Need(w.item, w.count);
            if (BeaconPending()) foreach (var a in Db.Structures["beacon"].cost) Need(a.id, a.n);
            Expand(n);
            return n;
        }

        /// <summary>Expand shortfalls of craftable items into their raw ingredients (glass -> sand + coal, steel -> iron ore + ember core ...).</summary>
        void Expand(Dictionary<string, int> n)
        {
            void Need(string id, int c) { n.TryGetValue(id, out int v); n[id] = v + c; }
            var open = new Queue<(string id, int depth)>();
            foreach (var id in n.Keys.ToList()) open.Enqueue((id, 0));
            var expanded = new HashSet<string>();
            while (open.Count > 0)
            {
                var (id, depth) = open.Dequeue();
                if (depth >= 3 || !expanded.Add(id)) continue;
                int shortfall = n[id] - g.inv.Get(id);
                if (shortfall <= 0) continue;
                var r = Db.Recipes.Find(x => x.output == id && !x.isTool && !x.isSkillPoint && x.output != "glim");
                if (r == null) continue;
                int times = Mathf.CeilToInt(shortfall / (float)Mathf.Max(1, r.outCount));
                foreach (var a in r.inputs) { Need(a.id, a.n * times); open.Enqueue((a.id, depth + 1)); }
            }
        }

        float Weight(string item, Dictionary<string, int> needs)
        {
            int have = g.inv.Get(item);
            needs.TryGetValue(item, out int need);
            float w = have < need ? 2.2f + Mathf.Min(need - have, 25) * 0.04f : 0.35f;
            // biome-only materials (frost crystal, ember core, sand, glowcap ...) never show up on the home islands,
            // so a needed one is worth a trip: without this the bot farms meadow rocks forever and never tiers up
            if (have < need && ExpeditionItem(item)) w *= 3f;
            // Glims (and the gold that becomes Glims) only matter while there is land left to buy
            bool glims = GlimsWanted();
            if (item == "gold_ore" && glims) w += 2.5f;
            if (item == "glim") w = glims ? 3f : 0.3f;
            if (item == "star_shard") w = 5f;
            if (item == "berry" && g.player.energy < g.player.MaxEnergy * 0.4f && g.inv.Get("berry") < 4) w += 2f;
            return w;
        }

        static HashSet<string> expeditionItems;
        static bool ExpeditionItem(string item)
        {
            if (expeditionItems == null)
            {
                var meadow = new HashSet<string>();
                foreach (var n in Db.Nodes.Values)
                    if (n.weights.TryGetValue(Biome.Meadow, out float wt) && wt > 0) foreach (var d in n.drops) meadow.Add(d.item);
                expeditionItems = new HashSet<string>();
                foreach (var n in Db.Nodes.Values) foreach (var d in n.drops) if (!meadow.Contains(d.item) && !n.rare) expeditionItems.Add(d.item);
            }
            return expeditionItems.Contains(item);
        }

        // ---------------- planning ----------------
        StructureDef NextBuild()
        {
            var plan = new List<(string id, int count)>
            {
                ("kiln", 1), ("mint", 1), ("workbench", 1), ("cookpot", 1), ("loom", 1), ("market", 1),
                ("kiln", g.islandsBought >= 3 ? 2 : 1), ("lantern", Mathf.Min(8, g.islandsBought)), ("drone_hut", Mathf.Min(4, 1 + g.islandsBought / 4)),
                ("vault", Mathf.Min(3, g.islandsBought / 5)), ("mint", g.islandsBought >= 6 ? 2 : 1), ("star_shrine", 1), ("beacon", 1),
            };
            foreach (var (id, count) in plan)
            {
                var d = Db.Structures[id];
                if (!g.CanBuild(d)) continue;
                if (g.CountStructures(id) >= count) continue;
                return d;
            }
            return null;
        }

        RecipeDef NextToolRecipe()
        {
            foreach (var r in Db.RecipesFor("workbench"))
            {
                if (!r.isTool) continue;
                var t = Db.ToolById(r.output);
                if (t.tier == g.player.toolTier + 1) return r;
            }
            return null;
        }

        bool Interruptible() => task == null || task.kind == Kind.Harvest || task.kind == Kind.Collect;

        void Housekeeping()
        {
            // skills
            if (g.prog.skillPoints > 0)
                foreach (var id in SkillOrder) if (g.prog.CanLearn(Db.Skills[id])) { g.LearnSkill(id); break; }
            // eat
            if (g.player.energy < g.player.MaxEnergy * 0.25f || (g.player.hp <= 2 && g.player.hp < g.player.maxHp))
            {
                var f = g.BestFood();
                if (f != null) g.Eat(f);
            }
            // buy islands (pick the most useful purchasable one)
            Island best = null; float bestScore = float.MinValue;
            foreach (var isl in g.world.islands)
            {
                if (!g.world.IsPurchasable(isl)) continue;
                float s = -(isl.Center.magnitude) * 0.05f;
                if (!g.biomesReached.Contains(isl.biome)) s += 3f;
                if (s > bestScore) { bestScore = s; best = isl; }
            }
            if (best != null && g.inv.Get("glim") >= g.IslandCost(best)) g.BuyIsland(best);
        }

        void Decide()
        {
            var p = g.player;
            if (p.dead) { task = null; return; }
            Vector3 pp = p.transform.position;

            // fight nearby gloomlings
            foreach (var e in Gloomling.All)
                if (e && (e.Pos - pp).magnitude < 4.5f) { SetTask(new Task { kind = Kind.Fight, enemy = e, why = "fight" }); return; }

            // deliver wishes
            foreach (var w in Wisp.All)
                if (w && DeliverableWish(w) && !Black(w)) { SetTask(new Task { kind = Kind.Deliver, wisp = w, why = "wish" }); return; }

            // build
            var b = NextBuild();
            if (b != null && g.inv.Has(b.cost))
            {
                var spot = FindBuildSpot(b, out var clear);
                if (spot.HasValue) { SetTask(new Task { kind = Kind.Build, def = b, tile = spot.Value, clear = clear, why = "build " + b.id }); return; }
            }

            // a needed biome-only material (beacon parts, tool upgrades) beats routine crafting errands;
            // without this the late game turns into endless market/mint loops and the beacon never gets built
            if (task != null && task.kind == Kind.Harvest && task.trip && task.node != null && !task.node.dead && Time.time - task.started < 60f) return;
            // once the archipelago is complete the beacon is the only goal left: any trip beats chests and home chores
            var bestNode = PickNode(out bool isTrip, out var bestTripNode);
            var tripNode = isTrip ? bestNode : BeaconPending() && !GlimsWanted() ? bestTripNode : null;
            if (tripNode != null) { SetTask(new Task { kind = Kind.Harvest, node = tripNode, trip = true, why = "trip " + tripNode.def.id }); return; }

            // crafting visits
            var visit = PickVisit();
            if (visit != null) { SetTask(new Task { kind = Kind.Visit, structure = visit, why = "visit " + visit.def.id }); return; }

            // collect loose drops nearby
            Drop nearest = null; float nd = 7f;
            foreach (var d in Drop.All) { if (!d) continue; float dd = (d.transform.position - pp).magnitude; if (dd < nd && dd > g.player.PickupRadius * 0.8f) { nd = dd; nearest = d; } }
            if (nearest != null && task?.kind != Kind.Harvest) { SetTask(new Task { kind = Kind.Collect, drop = nearest, why = "collect" }); return; }

            // harvest
            if (task != null && task.kind == Kind.Harvest && task.node != null && !task.node.dead && Time.time - task.started < 30f) return;
            var node = PickNode(out _, out _);
            if (node != null) { SetTask(new Task { kind = Kind.Harvest, node = node, why = "harvest " + node.def.id }); return; }
            task = null;
        }

        void SetTask(Task t)
        {
            if (task != null && t.kind == task.kind && t.node == task.node && t.structure == task.structure && t.wisp == task.wisp && t.enemy == task.enemy && t.drop == task.drop) return;
            t.started = Time.time;
            task = t; path = null; pathIdx = 0; repathT = 0; stuckT = 0; stuckCount = 0; taskTime = 0;
        }

        bool Black(object o) => o != null && blacklist.ContainsKey(o);

        ResourceNode PickNode(out bool bestTrip, out ResourceNode tripNode)
        {
            bestTrip = false; tripNode = null; float tripU = 0;
            var needs = Needs();
            var p = g.player;
            Vector3 pp = p.transform.position;
            ResourceNode best = null; float bestU = 0;
            int dmg = p.Damage;
            var farm = FarmBiomes(needs);
            foreach (var n in g.world.nodes)
            {
                if (n.dead || Black(n) || n.island == null || !n.island.ready) continue;
                float value = 0; bool trip = false;
                // no node of a needed biome material left anywhere: clear that biome's islands so new ones can sprout
                if (farm != null && farm.Contains(n.island.biome)) { value += 3f; trip = true; }
                foreach (var d in n.def.drops)
                {
                    value += d.chance * (d.min + d.max) * 0.5f * Weight(d.item, needs);
                    if (ExpeditionItem(d.item) && d.chance >= 0.25f) { needs.TryGetValue(d.item, out int nd); if (g.inv.Get(d.item) < nd) trip = true; }
                }
                if (n.def.id == "chest") value += GlimsWanted() ? 25f : 3f;
                value += n.def.xp * 0.15f;
                float dist = (n.Pos - pp).magnitude;
                // a needed biome-only material is worth the walk: once there, the whole island is full of it
                float time = Mathf.Ceil(n.hp / (float)dmg) * Balance.SwingTime + dist / Balance.MoveSpeed * (trip ? 0.25f : 1.3f) + 0.5f;
                float u = value / time;
                if (u > bestU) { bestU = u; best = n; bestTrip = trip; }
                if (trip && u > tripU) { tripU = u; tripNode = n; }
            }
            return best;
        }

        /// <summary>Biomes to clear when a needed biome-only material has no live node anywhere (islands are capped,
        /// so a Mire full of mushrooms never grows another glowshroom until something is harvested).</summary>
        HashSet<Biome> FarmBiomes(Dictionary<string, int> needs)
        {
            // per item: a live obsidian rock must not stop the Mire from being cleared for glowcaps
            var shortItems = new HashSet<string>();
            foreach (var kv in needs) if (ExpeditionItem(kv.Key) && g.inv.Get(kv.Key) < kv.Value) shortItems.Add(kv.Key);
            if (shortItems.Count == 0) return null;
            static bool Supplies(NodeDef d, string item) => d.drops.Any(x => x.item == item && x.chance >= 0.25f);
            foreach (var n in g.world.nodes)
                if (!n.dead && !Black(n) && n.island != null && n.island.ready) shortItems.RemoveWhere(item => Supplies(n.def, item));
            if (shortItems.Count == 0) return null;
            var farm = new HashSet<Biome>();
            foreach (var d in Db.Nodes.Values)
                if (shortItems.Any(item => Supplies(d, item)))
                    foreach (var kv in d.weights) if (kv.Value > 0) farm.Add(kv.Key);
            return farm.Count > 0 ? farm : null;
        }

        Structure PickVisit()
        {
            Structure best = null; float bestScore = 0;
            Vector3 pp = g.player.transform.position;
            foreach (var s in Structure.All)
            {
                if (s == null || Black(s)) continue;
                int work = PlanCrafts(s, false);
                if (work <= 0) continue;
                float score = work / (2f + Game.DistToStructure(s, pp));
                if (score > bestScore) { bestScore = score; best = s; }
            }
            return best;
        }

        /// <summary>Count (or actually queue, when doIt) the crafts the bot wants at this structure.</summary>
        int PlanCrafts(Structure s, bool doIt)
        {
            if (s.queue.Count >= 4 && s.def.id != "market") return 0;
            var inv = g.inv;
            var needs = Needs();
            int total = 0;
            int Q(string output, int times, string recipeId = null)
            {
                if (times <= 0) return 0;
                var r = Db.Recipes.Find(x => x.structure == s.def.id && (recipeId != null ? x.id == recipeId : x.output == output));
                if (r == null) return 0;
                times = Mathf.Min(times, inv.MaxTimes(r.inputs), 12);
                if (times <= 0) return 0;
                if (doIt) times = g.QueueRecipe(s, r, times);
                total += times;
                return times;
            }
            // already-queued output counts as owned (Glim-funded offerings would otherwise be re-queued every visit)
            int NeedOf(string id) { needs.TryGetValue(id, out int v); return Mathf.Max(0, v - inv.Get(id) - Queued(id)); }
            switch (s.def.id)
            {
                case "kiln":
                    if (GlimsWanted() || NeedOf("gold_ingot") > 0) Q("gold_ingot", inv.Get("gold_ore") / 2);
                    Q("iron_ingot", Mathf.Min(inv.Get("iron_ore") / 2, NeedOf("iron_ingot") + 2));
                    if (inv.Get("coal") < 6 && inv.Get("wood") > 12) Q("coal", 3);
                    if (NeedOf("brick") > 0 || inv.Get("brick") < 6) Q("brick", Mathf.Min((inv.Get("stone") - 8) / 2, NeedOf("brick") + 4));
                    if (inv.Get("clay") >= 2) Q(null, inv.Get("clay") / 2, "kiln:brick_clay");
                    if (NeedOf("glass") > 0) Q("glass", NeedOf("glass"));
                    break;
                case "mint":
                    if (!GlimsWanted()) break;
                    Q("glim", inv.Get("gold_ingot") - (NeedOf("gold_ingot") > 0 ? 0 : 0) - Reserve("gold_ingot"));
                    break;
                case "workbench":
                    var tool = NextToolRecipe();
                    if (tool != null && inv.Has(tool.inputs)) { if (doIt) g.QueueRecipe(s, tool, 1); total++; }
                    if (NeedOf("gear") > 0) Q("gear", NeedOf("gear"));
                    if (NeedOf("steel") > 0) Q("steel", NeedOf("steel"));
                    break;
                case "cookpot":
                    int food = inv.Get("jam") + inv.Get("stew");
                    if (food < 6) { Q("jam", 3); Q("stew", 3); }
                    break;
                case "loom":
                    if (NeedOf("thread") > 0 || inv.Get("fiber") > 40) Q("thread", Mathf.Max(NeedOf("thread"), (inv.Get("fiber") - 30) / 3));
                    break;
                case "star_shrine":
                {
                    // shards the beacon / Star Pick still need stay in the bag; skill points only while a skill is left to learn
                    needs.TryGetValue("star_shard", out int shardNeed);
                    bool skillsLeft = g.prog.skillPoints == 0 && Db.SkillList.Any(k => !g.prog.Has(k.id));
                    if (skillsLeft && inv.Get("star_shard") >= shardNeed + 2) Q("skill_point", (inv.Get("star_shard") - shardNeed) / 2);
                    // Starlight Offering: spare Glims buy the shards that wishes didn't drop (never the next island's Glims)
                    int spare = inv.Get("glim") - (GlimsWanted() ? NextIslandCost() : 0);
                    int shardsWanted = NeedOf("star_shard") + (skillsLeft && !GlimsWanted() ? 2 : 0);
                    if (shardsWanted > 0 && spare >= Balance.StarOfferingCost) Q("star_shard", Mathf.Min(shardsWanted, spare / Balance.StarOfferingCost));
                    break;
                }
                case "market":
                    if (!GlimsWanted()) break;
                    foreach (var kv in inv.All().ToList())
                    {
                        int keep = SellKeep(kv.Key, needs);
                        if (keep < 0 || kv.Value <= keep) continue;
                        if (doIt) g.Sell(kv.Key, kv.Value - keep);
                        total++;
                    }
                    break;
            }
            return total;
        }

        static int Queued(string output)
        {
            int c = 0;
            foreach (var st in Structure.All)
            {
                if (!st) continue;
                foreach (var id in st.queue) { var r = Db.Recipes.Find(x => x.id == id); if (r != null && r.output == output) c += r.outCount; }
            }
            return c;
        }

        int Reserve(string id)
        {
            int r = 0;
            var b = NextBuild();
            if (b != null) foreach (var a in b.cost) if (a.id == id) r += a.n;
            var t = NextToolRecipe(); if (t != null) foreach (var a in t.inputs) if (a.id == id) r += a.n;
            return r;
        }

        /// <summary>Is there still land to buy? Once the archipelago is complete, Glims have no use and minting/selling is busywork.</summary>
        bool GlimsWanted()
        {
            if (glimsFrame != Time.frameCount) { glimsFrame = Time.frameCount; glimsWanted = g.world.islands.Cast<Island>().Any(i => i != null && !i.owned); }
            return glimsWanted;
        }
        bool glimsWanted; int glimsFrame = -1;

        int NextIslandCost()
        {
            int best = int.MaxValue;
            foreach (var isl in g.world.islands) if (g.world.IsPurchasable(isl)) best = Mathf.Min(best, g.IslandCost(isl));
            return best == int.MaxValue ? 0 : best;
        }

        /// <summary>The Skyheart Beacon is unlocked but not built yet: its materials are spoken for.</summary>
        bool BeaconPending() => g.prog.Has("skyheart") && g.CountStructures("beacon") == 0;

        /// <summary>How many of an item the pending beacon still claims, raw ingredients included
        /// (a wish for 4 ember cores must not eat the cores the beacon's steel needs).</summary>
        int BeaconReserve(string item)
        {
            if (!BeaconPending()) return 0;
            if (beaconFrame != Time.frameCount)
            {
                beaconFrame = Time.frameCount;
                beaconNeeds.Clear();
                foreach (var a in Db.Structures["beacon"].cost) beaconNeeds[a.id] = a.n;
                Expand(beaconNeeds);
            }
            beaconNeeds.TryGetValue(item, out int v);
            return v;
        }
        readonly Dictionary<string, int> beaconNeeds = new Dictionary<string, int>(); int beaconFrame = -1;

        /// <summary>Wisps pay in Glims and XP, but must not eat the beacon's glowcaps (long4 lost 26 that way).</summary>
        bool DeliverableWish(Wisp w) => g.inv.Get(w.item) - w.count >= BeaconReserve(w.item);

        int SellKeep(string id, Dictionary<string, int> needs)
        {
            if (id == "glim" || id == "star_shard" || id == "gold_ore" || id == "gold_ingot") return -1;
            var d = Db.Item(id); if (d == null) return -1;
            needs.TryGetValue(id, out int need);
            int keep = Mathf.Max(need, 40);
            if (d.IsFood) keep = Mathf.Max(keep, 12);
            return keep;
        }

        Vector2Int? FindBuildSpot(StructureDef d, out List<ResourceNode> clear)
        {
            clear = null;
            int s = d.size;
            Vector2Int? best = null; float bestD = float.MaxValue;
            Vector2Int? bestC = null; float bestCD = float.MaxValue; List<ResourceNode> bestClear = null;
            foreach (var isl in g.world.islands)
            {
                if (!isl.ready) continue;
                var o = World.IslandOrigin(isl.ix, isl.iz);
                Vector3 anchor = d.id == "lantern" ? isl.Center : Vector3.zero;
                if (d.id == "lantern" && LanternOn(isl)) continue;
                for (int tx = 0; tx <= World.T - s; tx++)
                    for (int tz = 0; tz <= World.T - s; tz++)
                    {
                        var t = new Vector2Int(o.x + tx, o.y + tz);
                        Vector3 c = World.TileCenter(t) + new Vector3((s - 1) * 0.5f, 0, (s - 1) * 0.5f);
                        float dist = (c - anchor).magnitude + (isl == g.world.Home ? 0 : 6f);
                        if (d.id != "lantern" && !NextToPath(tx, tz, s)) dist += 3f;
                        if (TouchesStructure(t, s)) dist += 10f;   // leave a walkway: packed structures wall each other in
                        if (g.world.CanPlace(t.x, t.y, s, out _)) { if (dist < bestD) { bestD = dist; best = t; } }
                        else if (dist + 4f < bestCD)
                        {
                            var nodes = BlockingNodes(t, s);
                            if (nodes != null) { bestCD = dist + 4f; bestC = t; bestClear = nodes; }
                        }
                    }
                if (d.id == "lantern" && best.HasValue) break;
            }
            if (best.HasValue && bestD <= bestCD) return best;
            if (bestC.HasValue) { clear = bestClear; return bestC; }
            return best;
        }

        bool TouchesStructure(Vector2Int t, int s)
        {
            for (int x = -1; x <= s; x++)
                for (int z = -1; z <= s; z++)
                {
                    if (x >= 0 && x < s && z >= 0 && z < s) continue;
                    if (g.world.Occupant(t.x + x, t.y + z) is Structure) return true;
                }
            return false;
        }

        static bool NextToPath(int tx, int tz, int s) { for (int i = 0; i < s; i++) { if (tx + i == World.H - 1 || tx + i == World.H + 1 || tz + i == World.H - 1 || tz + i == World.H + 1) return true; } return false; }

        bool LanternOn(Island isl) { foreach (var st in Structure.All) if (st && st.def.id == "lantern" && st.island == isl) return true; return isl == g.world.Home; }

        List<ResourceNode> BlockingNodes(Vector2Int t, int s)
        {
            var list = new List<ResourceNode>();
            for (int x = 0; x < s; x++)
                for (int z = 0; z < s; z++)
                {
                    var isl = g.world.IslandOfTile(t.x + x, t.y + z, out int tx, out int tz);
                    if (isl == null || !isl.ready || World.Trimmed(tx, tz) || World.IsPathTile(tx, tz)) return null;
                    var o = g.world.Occupant(t.x + x, t.y + z);
                    if (o is Structure) return null;
                    if (o is ResourceNode n) list.Add(n);
                }
            return list;
        }

        // ---------------- execution ----------------
        void Execute(float dt)
        {
            input.action = false;
            input.move = Vector2.zero;
            var p = g.player;
            if (task == null || p.dead) return;
            taskTime += dt;
            Vector3 pp = p.transform.position;
            switch (task.kind)
            {
                case Kind.Harvest:
                    if (task.node == null || task.node.dead) { task = null; decideT = 0; return; }
                    if (InReach(task.node)) { p.preferTarget = task.node; Face(task.node.Pos); input.action = true; Unstick(); }
                    else MoveTo(task.node.tile, true);
                    if (taskTime > 40f) Fail(task.node, "harvest timeout");
                    break;
                case Kind.Fight:
                    if (task.enemy == null) { task = null; decideT = 0; return; }
                    if ((task.enemy.Pos - pp).magnitude < Balance.Reach) { Face(task.enemy.Pos); input.action = true; Unstick(); }
                    else Steer(task.enemy.Pos);
                    if (taskTime > 15f) task = null;
                    break;
                case Kind.Collect:
                    if (task.drop == null) { task = null; decideT = 0; return; }
                    Steer(task.drop.transform.position);
                    if (taskTime > 4f) task = null;
                    break;
                case Kind.Deliver:
                    if (task.wisp == null) { task = null; return; }
                    if ((task.wisp.Pos - pp).magnitude < 2.2f) { g.DeliverWish(task.wisp); task = null; decideT = 0; }
                    else MoveTo(World.ToTile(task.wisp.Pos), true);
                    if (taskTime > 60f) Fail(task.wisp, "deliver timeout");
                    break;
                case Kind.Visit:
                    if (task.structure == null) { task = null; return; }
                    if (Game.DistToStructure(task.structure, pp) < 2.4f)
                    {
                        PlanCrafts(task.structure, true);
                        g.Log("bot visit " + task.structure.def.id);
                        task = null; decideT = 0;
                    }
                    else MoveTo(NearestFootprintTile(task.structure, pp), true);
                    if (task != null && taskTime > 60f) Fail(task.structure, "visit timeout");
                    break;
                case Kind.Build:
                    if (task.clear != null)
                    {
                        task.clear.RemoveAll(n => n == null || n.dead);
                        if (task.clear.Count > 0)
                        {
                            var n = task.clear[0];
                            if (InReach(n)) { p.preferTarget = n; Face(n.Pos); input.action = true; Unstick(); }
                            else MoveTo(n.tile, true);
                            if (taskTime > 90f) { Fail(null, "clear timeout"); }
                            return;
                        }
                    }
                    Vector3 c = World.TileCenter(task.tile);
                    if ((c - pp).magnitude < 7f)
                    {
                        if (!g.world.CanPlace(task.tile.x, task.tile.y, task.def.size, out _)) { task = null; return; }
                        // don't build on top of ourselves
                        var st = g.PlaceStructure(task.def, task.tile);
                        if (st == null) g.Log("bot build failed " + task.def.id);
                        else if (st.def.id == "beacon") metrics.Shot("beacon");
                        task = null; decideT = 0;
                    }
                    else MoveTo(task.tile, true);
                    if (task != null && taskTime > 90f) Fail(null, "build timeout");
                    break;
            }
        }

        bool InReach(ResourceNode n) => (n.Pos - g.player.transform.position).magnitude <= Balance.Reach + n.BlockRadius - 0.05f;

        void Face(Vector3 target)
        {
            Vector3 d = target - g.player.transform.position; d.y = 0;
            if (d.sqrMagnitude > 0.001f) g.player.facing = d.normalized;
        }

        Vector2Int NearestFootprintTile(Structure s, Vector3 from)
        {
            Vector2Int best = s.tile; float bd = float.MaxValue;
            for (int x = 0; x < s.def.size; x++)
                for (int z = 0; z < s.def.size; z++)
                {
                    var t = new Vector2Int(s.tile.x + x, s.tile.y + z);
                    float d = (World.TileCenter(t) - from).sqrMagnitude;
                    if (d < bd) { bd = d; best = t; }
                }
            return best;
        }

        void MoveTo(Vector2Int goal, bool adjacent)
        {
            var p = g.player;
            repathT -= Time.deltaTime;
            if (path == null || repathT <= 0)
            {
                repathT = 2.5f;
                path = g.world.FindPath(p.transform.position, goal, adjacent);
                pathIdx = 0;
                if (path == null)
                {
                    // walled in by nodes? chop the first one in the way instead of giving up
                    var blocker = g.world.FirstBlockingNode(p.transform.position, goal, adjacent);
                    if (blocker != null && blocker != task?.node && !Black(blocker))
                    {
                        if (InReach(blocker)) { SetTask(new Task { kind = Kind.Harvest, node = blocker, why = "dig out" }); return; }
                        var bp = g.world.FindPath(p.transform.position, blocker.tile, true);
                        if (bp != null) { SetTask(new Task { kind = Kind.Harvest, node = blocker, why = "dig out" }); return; }
                    }
                    Fail(task?.node ?? (object)task?.structure ?? task?.wisp, "no path");
                    return;
                }
            }
            if (pathIdx >= path.Count) { Steer(World.TileCenter(goal)); return; }
            Vector3 wp = path[pathIdx];
            Vector3 d = wp - p.transform.position; d.y = 0;
            if (d.magnitude < 0.3f) { pathIdx++; return; }
            Steer(wp);
        }

        void Steer(Vector3 target)
        {
            var p = g.player;
            Vector3 d = target - p.transform.position; d.y = 0;
            if (d.sqrMagnitude < 0.0025f) return;
            Vector3 n = d.normalized;
            input.move = new Vector2(n.x, n.z);
            // stuck detection
            stuckT += Time.deltaTime;
            if (stuckT > 2.5f)
            {
                float moved = (p.transform.position - lastPos).magnitude;
                lastPos = p.transform.position;
                stuckT = 0;
                if (moved < 0.3f)
                {
                    stuckCount++;
                    path = null; // repath
                    if (stuckCount >= 3) Fail(task?.node ?? (object)task?.structure ?? task?.wisp, "stuck");
                }
                else stuckCount = 0;
            }
        }

        void Unstick() { stuckT = 0; lastPos = g.player.transform.position; stuckCount = 0; }

        void Fail(object target, string why)
        {
            metrics.Problem(why + " " + (task != null ? task.why : "") + " at " + g.player.transform.position.ToString("F1"));
            if (target != null)
            {
                failCount.TryGetValue(target, out int fc); failCount[target] = ++fc;
                blacklist[target] = 30f * Mathf.Min(fc, 8);   // back off harder on targets that keep failing
            }
            task = null; path = null; decideT = 0;
        }

        // ---------------- UI tour (exercises every panel for exceptions & screenshots) ----------------
        int tourStep;
        void UiTour(float dt)
        {
            if (!Args.Has("-botUiTour")) return;
            uiTourT -= dt;
            if (uiTourT > 0) return;
            uiTourT = 120f;
            var ui = g.ui;
            switch (tourStep++ % 6)
            {
                case 0: ui.SendMessage("OpenBuild"); break;
                case 1: ui.SendMessage("OpenSkills"); break;
                case 2: ui.SendMessage("OpenBag"); break;
                case 3: ui.SendMessage("OpenMap"); break;
                case 4: { var s = Structure.All.FirstOrDefault(x => x && x.def.id == "kiln"); if (s) ui.OpenStructure(s); else ui.SendMessage("OpenMap"); break; }
                case 5: { var s = Structure.All.FirstOrDefault(x => x && x.def.id == "market"); if (s) ui.OpenStructure(s); else ui.SendMessage("OpenSkills"); break; }
            }
            metrics.Shot("ui" + tourStep, () => ui.ClosePanel());
        }
    }
}

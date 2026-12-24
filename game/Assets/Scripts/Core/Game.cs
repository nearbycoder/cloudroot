using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace Cloudroot
{
    public enum GameState { Title, Playing, Paused, Victory }

    /// <summary>Bootstrap + central hub. Everything is created from code so the scene stays empty.</summary>
    public class Game : MonoBehaviour
    {
        public static Game I;
        public GameState state = GameState.Title;
        public World world;
        public Player player;
        public CameraRig cam;
        public DayNight dayNight;
        public UIRoot ui;
        public Inventory inv = new Inventory();
        public Progression prog = new Progression();
        public Stats stats = new Stats();
        public Objectives objectives;
        public float playTime;
        public int islandsBought;
        public bool beaconBuilt;
        public int seed;
        public readonly HashSet<string> feats = new HashSet<string>();
        public readonly HashSet<string> seenTips = new HashSet<string>();
        public readonly Dictionary<string, int> crafted = new Dictionary<string, int>();
        public readonly HashSet<Biome> biomesReached = new HashSet<Biome>();
        public event Action<string> Event;   // for bot metrics / logs
        public bool botMode;
        float autosaveT, gloomT, wishT, ambientT;

        public Vector3 HomeSpawn => new Vector3(0, 0, -1f);

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void AutoBoot()
        {
            if (I != null || FindAnyObjectByType<Game>() != null) return;
            new GameObject("Game").AddComponent<Game>();
        }

        void Awake()
        {
            if (I != null && I != this) { Destroy(gameObject); return; }
            I = this;
            Application.targetFrameRate = Web.Active ? -1 : Application.isMobilePlatform ? 60 : 120;   // a browser sets its own pace
            QualitySettings.vSyncCount = Application.isMobilePlatform ? 0 : 1;
            Input.multiTouchEnabled = true;
            botMode = Args.Has("-bot");
            if (botMode || Args.Has("-mute")) Sfx.Muted = true;
            BuildScene();
        }

        void BuildScene()
        {
            RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat;
            RenderSettings.ambientLight = Color.white;
            RenderSettings.skybox = null;

            var camGo = new GameObject("Camera");
            camGo.transform.SetParent(transform, false);
            cam = camGo.AddComponent<CameraRig>();
            cam.Init();

            Fx.Create(transform);
            Sfx.Create(transform);

            var envGo = new GameObject("Environment");
            envGo.transform.SetParent(transform, false);
            var env = envGo.AddComponent<Environment>();
            env.Init();

            dayNight = gameObject.AddComponent<DayNight>();
            dayNight.Init();
            dayNight.NightBegan += () => { if (state == GameState.Playing) { ui?.Toast("Night falls… gloomlings stir in the far isles.", new Color(0.7f, 0.75f, 1f)); Sfx.Music("music_night"); Log("night"); } };
            dayNight.DayBegan += () => { if (state == GameState.Playing) { ui?.Toast($"Day {dayNight.DisplayDay} — good morning, Sprig!", new Color(1f, 0.9f, 0.6f)); Sfx.Music("music_day"); Sfx.Play("day_start"); } };

            var wgo = new GameObject("World");
            wgo.transform.SetParent(transform, false);
            world = wgo.AddComponent<World>();

            var pgo = new GameObject("Sprig");
            pgo.transform.SetParent(transform, false);
            player = pgo.AddComponent<Player>();
            player.input = new DeviceInput();

            Settings.ApplyQuality(Prefs.Quality);
            Settings.SetupPost(cam.cam);

            objectives = new Objectives();

            ui = UIRoot.Create(transform, Application.isMobilePlatform || Web.Active && Web.TouchFirst || Args.Has("-touch"));

            prog.LeveledUp += OnLevelUp;
            prog.SkillLearned += s => { Sfx.Play("skill"); Log("skill " + s.id); player.maxHp = player.MaxHpCalc; if (s.id == "mending") player.hp += 2; ui.Refresh(); };
            inv.Changed += (id, d) => ui?.OnInventoryChanged(id, d);

            // title screen: show the home island orbiting
            StartTitle();
        }

        void Start()
        {
            if (Args.Has("-titleShot")) { StartCoroutine(TitleShot()); return; }
            if (botMode)
            {
                if (Args.Has("-continue") && SaveSystem.Exists()) ContinueGame(); else NewGame(Args.Int("-seed", 12345));
                var bot = gameObject.AddComponent<BotBrain>();
                bot.Begin();
            }
        }

        /// <summary>Screenshot the title screen (and a night variant) to -botOut, then quit. Used for store/README art.</summary>
        IEnumerator TitleShot()
        {
            string dir = Args.Str("-botOut", System.IO.Path.Combine(Application.persistentDataPath, "shots"));
            System.IO.Directory.CreateDirectory(dir);
            yield return new WaitForSecondsRealtime(4f);
            ScreenCapture.CaptureScreenshot(System.IO.Path.Combine(dir, "title.png"));
            yield return new WaitForSecondsRealtime(1f);
            Application.Quit();
        }

        // ---------------- lifecycle ----------------
        public void StartTitle()
        {
            state = GameState.Title;
            ClearWorld();
            world.Build(777);
            world.Home.SetOwnedImmediate();
            foreach (var n in new[] { new Vector2Int(Db.Home + 1, Db.Home), new Vector2Int(Db.Home, Db.Home + 1) })
                world.islands[n.x, n.y].SetOwnedImmediate();
            world.RefreshBridges(false);
            foreach (var isl in world.islands) if (isl.ready) world.Populate(isl, 12, false, false);
            player.transform.position = HomeSpawn;
            player.Init();
            player.gameObject.SetActive(true);
            cam.orbit = true; cam.orbitCenter = new Vector3(5, 0, 4); cam.target = player.transform; cam.Snap();
            dayNight.time01 = 0.62f; dayNight.frozen = true; dayNight.Apply();
            ui.ShowTitle(true);
            Sfx.Music("music_title");
            Sfx.Ambience("amb_wind", 0.35f);
        }

        void ClearWorld()
        {
            // Returning to the title can interrupt an island rise or the victory sequence.
            StopAllCoroutines();
            Sfx.Duck(1f);
            if (world != null)
            {
                foreach (Transform c in world.transform) Destroy(c.gameObject);
                world.nodes.Clear(); world.structures.Clear();
                var wgo = world.gameObject;
                Destroy(world);
                world = wgo.AddComponent<World>();
            }
            foreach (var d in Drop.All.ToArray()) if (d) Destroy(d.gameObject);
            foreach (var e in Gloomling.All.ToArray()) if (e) Destroy(e.gameObject);
            foreach (var w in Wisp.All.ToArray()) if (w) Destroy(w.gameObject);
            Drop.All.Clear(); Gloomling.All.Clear(); Wisp.All.Clear(); Structure.All.Clear();
        }

        public void NewGame(int seedValue = 0)
        {
            seed = seedValue != 0 ? seedValue : UnityEngine.Random.Range(1, 999999);
            UnityEngine.Random.InitState(seed);
            ClearWorld();
            inv.Clear(); prog = ResetProg(); stats = new Stats(); feats.Clear(); seenTips.Clear(); crafted.Clear(); biomesReached.Clear();
            playTime = 0; islandsBought = 0; beaconBuilt = false;
            objectives = new Objectives();
            world.Build(seed);
            world.Home.SetOwnedImmediate();
            biomesReached.Add(Biome.Meadow);
            world.RefreshGhosts();
            world.Populate(world.Home, Balance.StartNodes, false, false);
            // guarantee a friendly start: a tree, a rock and a bush near spawn
            EnsureStarter();
            player.toolTier = 0; player.hp = 0; player.Init();
            player.energy = player.MaxEnergy;
            player.Teleport(HomeSpawn);
            player.facing = Vector3.back;
            dayNight.time01 = 0.1f; dayNight.frozen = false;
            BeginPlay();
            ui.Toast("Welcome to Cloudroot! Gather, build, and raise the sky isles.", new Color(0.8f, 1f, 0.7f));
            Log("newgame seed=" + seed);
            Save();
        }

        void EnsureStarter()
        {
            var want = new[] { ("tree_oak", new Vector2Int(-2, 2)), ("rock_boulder", new Vector2Int(2, 2)), ("bush_berry", new Vector2Int(-2, -2)), ("rock_gold", new Vector2Int(3, -2)), ("tree_oak_b", new Vector2Int(-3, 3)), ("rock_coal", new Vector2Int(2, 3)) };
            foreach (var (id, off) in want)
            {
                var t = new Vector2Int(World.Origin + off.x, World.Origin + off.y);
                var o = world.Occupant(t.x, t.y);
                if (o is ResourceNode rn) { world.RemoveNode(rn); Destroy(rn.gameObject); }
                world.SpawnNode(id, t, false);
            }
        }

        Progression ResetProg()
        {
            var p = new Progression();
            p.LeveledUp += OnLevelUp;
            p.SkillLearned += s => { Sfx.Play("skill"); Log("skill " + s.id); player.maxHp = player.MaxHpCalc; if (s.id == "mending") player.hp += 2; ui.Refresh(); };
            return p;
        }

        void BeginPlay()
        {
            state = GameState.Playing;
            cam.orbit = false; cam.target = player.transform; cam.Snap();
            ui.ShowTitle(false);
            ui.Refresh();
            Sfx.Music(dayNight.IsNight ? "music_night" : "music_day");
            Sfx.Ambience("amb_wind", 0.25f);
            autosaveT = 60f; gloomT = 5f; wishT = 120f;
            if (!Web.Active) return;
            Web.Store("playing", Guid.NewGuid().ToString());   // other tabs hear this: see WebTakenOver
            if (!Web.Keeps) ui.Toast("This browser won't keep your sky after you close the tab. Private windows and blocked cookies do that.", new Color(1f, 0.75f, 0.6f), 10f);
        }

        public void ContinueGame()
        {
            var d = SaveSystem.Read();
            if (d == null) { NewGame(); return; }
            ClearWorld();
            Load(d);
            BeginPlay();
            ui.Toast("Welcome back, Sprig!", new Color(0.8f, 1f, 0.7f));
            Log("continue");
        }

        public void Pause(bool on)
        {
            if (state == GameState.Title || state == GameState.Victory) return;
            state = on ? GameState.Paused : GameState.Playing;
            if (on) Save();
        }

        public void QuitToTitle() { Save(); StartTitle(); }

        void OnApplicationPause(bool paused) { if (paused && state == GameState.Playing) Save(); }
        void OnApplicationQuit() { if (state == GameState.Playing || state == GameState.Paused) Save(); }

        // ---------------- messages from the web page (WebGLTemplates/Cloudroot) ----------------
        /// <summary>The tab was hidden or is closing. This may be the last thing the game gets to do.</summary>
        void WebHidden() => OnApplicationQuit();

        /// <summary>The page covered the game, to ask for the phone to be turned.</summary>
        void WebPause() => ui.OpenPause();

        /// <summary>The game was started in another tab. Stop here without saving, so this tab can't overwrite that one.</summary>
        void WebTakenOver() { if (state != GameState.Title) StartTitle(); }

        // ---------------- main loop ----------------
        void Update()
        {
            if (state != GameState.Playing) return;
            float dt = Time.deltaTime;
            playTime += dt;
            autosaveT -= dt;
            if (autosaveT <= 0) { autosaveT = 60f; Save(); }
            UpdateGloomlings(dt);
            UpdateWishes(dt);
            objectives.Tick();
            Feats.Tick();
            // night ambience: fireflies around Sprig
            ambientT -= dt;
            if (ambientT <= 0)
            {
                ambientT = 0.12f;
                if (dayNight.Darkness > 0.5f) Fx.Firefly(player.transform.position + new Vector3(UnityEngine.Random.Range(-7f, 7f), UnityEngine.Random.Range(0.3f, 1.6f), UnityEngine.Random.Range(-5f, 7f)));
            }
        }

        // ---------------- harvesting & items ----------------
        public void OnNodeHarvested(ResourceNode n, Vector3 from, bool remote)
        {
            stats.nodesHarvested++;
            Count("node:" + n.def.id, 1);
            if (n.def.id == "chest") stats.chestsOpened++;
            bool lucky = prog.Has("lucky_harvest") && UnityEngine.Random.value < 0.2f;
            var drops = new List<(string, int)>();
            foreach (var d in n.def.drops)
            {
                if (UnityEngine.Random.value > d.chance) continue;
                int c = UnityEngine.Random.Range(d.min, d.max + 1);
                if (d.item == "glim" && n.def.id == "glim_crystal") c += n.island != null ? n.island.ring * 2 : 0;
                if (d.item == "glim" && n.def.id == "chest") c += islandsBought * 2;
                if (lucky) c *= 2;
                drops.Add((d.item, c));
            }
            if (n.def.hit == HitKind.Stone && prog.Has("treasure_sense") && UnityEngine.Random.value < 0.12f) drops.Add(("glim", UnityEngine.Random.Range(1, 4)));
            float shardChance = n.def.id == "chest" ? 0.25f : n.def.rare ? 0.1f : 0.004f;
            if (prog.Has("starcaller")) shardChance *= 2f;
            if (UnityEngine.Random.value < shardChance) drops.Add(("star_shard", 1));
            if (n.def.id == "chest")
            {
                // chests also hold a handful of biome loot
                var isl = n.island;
                string[] pool = isl == null ? new[] { "wood" } : LootPool(isl.biome);
                drops.Add((pool[UnityEngine.Random.Range(0, pool.Length)], UnityEngine.Random.Range(3, 7)));
            }
            if (remote)
            {
                foreach (var (item, c) in drops) { inv.Add(item, c); Count("got:" + item, c); if (item == "glim") stats.glimsEarned += c; }
                if (drops.Count > 0) Fx.FloatText(n.Pos + Vector3.up * 1.2f, "+" + drops[0].Item2, Db.Item(drops[0].Item1)?.color ?? Color.white, drops[0].Item1, 0.75f);
            }
            else
            {
                foreach (var (item, c) in drops)
                {
                    int pieces = Mathf.Min(c, item == "glim" ? 8 : 5);
                    int per = c / pieces, extra = c % pieces;
                    for (int i = 0; i < pieces; i++)
                    {
                        Vector3 target = n.Pos + new Vector3(UnityEngine.Random.Range(-0.9f, 0.9f), 0, UnityEngine.Random.Range(-0.9f, 0.9f));
                        if (!world.PointWalkable(target, 0.1f)) target = n.Pos + (from - n.Pos).normalized * 0.6f;
                        Drop.Spawn(item, per + (i < extra ? 1 : 0), n.Pos + Vector3.up * 0.5f, target);
                    }
                }
            }
            prog.AddXp(Mathf.RoundToInt(n.def.xp * (remote ? 0.5f : 1f)));
            if (!remote) Fx.FloatText(n.Pos + Vector3.up * 1.6f, "+" + n.def.xp + " xp", new Color(0.75f, 0.95f, 1f), null, 0.7f);
            n.island?.AddBloom(1);
            Log("harvest " + n.def.id);
        }

        static string[] LootPool(Biome b)
        {
            switch (b)
            {
                case Biome.Frost: return new[] { "frost_crystal", "iron_ore", "iron_ingot" };
                case Biome.Dunes: return new[] { "gold_ore", "sand", "glass", "sunfruit" };
                case Biome.Mire: return new[] { "glowcap", "clay", "mushroom" };
                case Biome.Ember: return new[] { "obsidian", "ember_core", "coal" };
                default: return new[] { "wood", "stone", "coal", "berry", "gold_ore" };
            }
        }

        public void Count(string key, int n) { crafted.TryGetValue(key, out int c); crafted[key] = c + n; }

        public void Collect(string item, int count, Vector3 pos)
        {
            inv.Add(item, count);
            Count("got:" + item, count);
            if (item == "glim") stats.glimsEarned += count;
            Sfx.Pickup(item == "glim");
            player.Cheer(item == "glim" ? 0.45f : 0.25f);
            ui?.PickupFeed(item, count);
        }

        public void GainGlims(int n, Vector3 pos, bool loud = true)
        {
            inv.Add("glim", n);
            stats.glimsEarned += n;
            Fx.FloatText(pos, "+" + n, Db.Item("glim").color, "glim", loud ? 1f : 0.7f);
            if (loud) Sfx.Pickup(true);
        }

        void OnLevelUp(int lvl)
        {
            Sfx.Play("levelup");
            player.Cheer(1.4f, true);
            Fx.Sparkle(player.transform.position + Vector3.up * 0.8f, new Color(1f, 0.92f, 0.5f), 50);
            Fx.Ring(player.transform.position + Vector3.up * 0.2f, new Color(1f, 0.95f, 0.6f), 32, 6f);
            Fx.Shake(0.2f);
            ui?.Banner($"Level {lvl}!", "+1 Skill Point — open Skills to learn a skill", new Color(1f, 0.85f, 0.35f));
            player.energy = Mathf.Max(player.energy, player.MaxEnergy * 0.6f);
            Log("level " + lvl);
        }

        public void OnCraftComplete(Structure s, RecipeDef r)
        {
            int n = r.outCount;
            if (r.structure == "mint" && prog.Has("glimsmith")) n = Mathf.RoundToInt(n * 1.5f);
            if (r.structure == "kiln" && prog.Has("efficient_fuel") && UnityEngine.Random.value < 0.35f) n *= 2;
            if (r.isTool)
            {
                var t = Db.ToolById(r.output);
                if (t != null && t.tier > player.toolTier) { player.toolTier = t.tier; player.RefreshTool(); }
                ui?.Banner(t != null ? t.name + "!" : "New tool!", "Your swings hit harder.", new Color(0.7f, 0.9f, 1f));
                Sfx.Play("levelup", null, 0, 0.6f, 1.2f);
            }
            else if (r.isSkillPoint)
            {
                prog.skillPoints++;
                ui?.Banner("Starlight!", "+1 Skill Point", new Color(0.75f, 0.68f, 1f));
            }
            else
            {
                inv.Add(r.output, n);
                if (r.output == "glim") stats.glimsEarned += n;
                ui?.PickupFeed(r.output, n);
            }
            crafted.TryGetValue(r.output, out int c); crafted[r.output] = c + n;
            stats.itemsCrafted += n;
            int xp = r.xp * (prog.Has("master_crafter") ? 2 : 1);
            prog.AddXp(xp);
            Fx.FloatText(s.Center + Vector3.up * 2.2f, "+" + n, Db.Item(r.output)?.color ?? Color.white, r.output, 0.9f);
            Fx.Sparkle(s.Center + Vector3.up * 1.6f, new Color(1f, 0.9f, 0.6f), 8);
            Sfx.Play(r.output == "glim" ? "coin_press" : "craft_done", s.Center, 0.06f, 0.8f);
            s.island?.AddBloom(1);
            Log("craft " + r.output + " x" + n);
        }

        public void OnIslandBloom(Island isl)
        {
            int reward = 6 + isl.bloomLevel * 8 + islandsBought * 3;
            GainGlims(reward, isl.Center + Vector3.up * 2f);
            prog.AddXp(20 * isl.bloomLevel);
            if (isl.bloomLevel == 3) inv.Add("star_shard", 1);
            Fx.Sparkle(isl.Center + Vector3.up * 0.5f, new Color(1f, 0.6f, 0.85f), 60);
            ui?.Banner($"{Db.BiomeName(isl.biome)} bloomed!", $"Bloom {isl.bloomLevel}/3 — more resources grow here" + (isl.bloomLevel == 3 ? " (+1 Star Shard)" : ""), new Color(1f, 0.6f, 0.85f));
            Sfx.Play("bloom");
            Log("bloom " + isl.ix + "," + isl.iz + " L" + isl.bloomLevel);
        }

        public void OnEnemyKilled(Gloomling g)
        {
            stats.enemiesDefeated++;
            int n = UnityEngine.Random.Range(1, 3);
            Drop.Spawn("gloom", n, g.Pos + Vector3.up * 0.4f, g.Pos);
            prog.AddXp(6 + g.island.ring * 2);
            Log("kill gloomling");
        }

        // ---------------- targeting / interaction ----------------
        public object FindTarget(Vector3 pos, Vector3 facing, object prefer)
        {
            object best = null; float bestScore = float.MaxValue;
            var t = World.ToTile(pos);
            for (int x = t.x - 2; x <= t.x + 2; x++)
                for (int z = t.y - 2; z <= t.y + 2; z++)
                {
                    if (!(world.Occupant(x, z) is ResourceNode n) || n.dead) continue;
                    Vector3 d = n.Pos - pos; d.y = 0;
                    float dist = d.magnitude;
                    if (dist > Balance.Reach + n.BlockRadius) continue;
                    float score = dist - 0.7f * Vector3.Dot(facing, d.normalized);
                    if (prefer == (object)n) score -= 10f;
                    if (score < bestScore) { bestScore = score; best = n; }
                }
            foreach (var e in Gloomling.All)
            {
                if (e == null) continue;
                Vector3 d = e.Pos - pos; d.y = 0;
                float dist = d.magnitude;
                if (dist > Balance.Reach + 0.3f) continue;
                float score = dist - 1.5f; // enemies get priority
                if (score < bestScore) { bestScore = score; best = e; }
            }
            return best;
        }

        /// <summary>What the cursor is over. In the 2D view sprites stand "up" the screen (+z), so a click on a
        /// tree's canopy lands a tile or two north of its trunk: test sprite boxes and prefer the front-most.</summary>
        public object ObjectAt(Vector3 p)
        {
            foreach (var e in Gloomling.All)
                if (e && Mathf.Abs(e.Pos.x - p.x) < 0.5f && p.z - e.Pos.z > -0.4f && p.z - e.Pos.z < 0.9f) return e;
            object best = null; float bestZ = float.MaxValue;
            var t = World.ToTile(p);
            for (int dz = -3; dz <= 1; dz++)
                for (int dx = -2; dx <= 2; dx++)
                {
                    var o = world.Occupant(t.x + dx, t.y + dz);
                    if (o is ResourceNode n && !n.dead && n.HitBox(p) && n.Pos.z < bestZ) { best = n; bestZ = n.Pos.z; }
                    else if (o is Structure s && s.HitBox(p) && s.Center.z - s.def.size * 0.5f < bestZ) { best = s; bestZ = s.Center.z - s.def.size * 0.5f; }
                }
            return best;
        }

        public void Interact(Vector3 pos, Vector3? aim)
        {
            // aimed object first
            if (aim.HasValue)
            {
                if (ObjectAt(aim.Value) is Structure s && DistToStructure(s, pos) < 3f) { ui.OpenStructure(s); return; }
                foreach (var w in Wisp.All) if (w && (w.Pos - aim.Value).magnitude < 1f && (w.Pos - pos).magnitude < 4f) { TalkToWisp(w); return; }
            }
            Structure bestS = null; float bd = 2.6f;
            foreach (var s in Structure.All)
            {
                float d = DistToStructure(s, pos);
                if (d < bd) { bd = d; bestS = s; }
            }
            Wisp bestW = null;
            foreach (var w in Wisp.All) { if (!w) continue; float d = (w.Pos - pos).magnitude; if (d < bd) { bd = d; bestW = w; bestS = null; } }
            if (bestW != null) TalkToWisp(bestW);
            else if (bestS != null) ui.OpenStructure(bestS);
        }

        public static float DistToStructure(Structure s, Vector3 p)
        {
            float half = s.def.size * 0.5f;
            Vector3 c = s.Center;
            float dx = Mathf.Max(0, Mathf.Abs(p.x - c.x) - half), dz = Mathf.Max(0, Mathf.Abs(p.z - c.z) - half);
            return Mathf.Sqrt(dx * dx + dz * dz);
        }

        public object NearestInteractable(Vector3 pos, float range = 2.6f)
        {
            object best = null; float bd = range;
            foreach (var s in Structure.All) { float d = DistToStructure(s, pos); if (d < bd) { bd = d; best = s; } }
            foreach (var w in Wisp.All) { if (!w) continue; float d = (w.Pos - pos).magnitude; if (d < bd) { bd = d; best = w; } }
            return best;
        }

        public bool IsLit(Vector3 p)
        {
            foreach (var s in Structure.All)
                if (s.def.id == "lantern" || s.def.id == "beacon")
                    if ((s.Center - p).sqrMagnitude < (s.def.id == "beacon" ? 400f : s.def.light * s.def.light)) return true;
            return false;
        }

        public Vector3 NearestLight(Vector3 p)
        {
            Vector3 best = p + Vector3.forward * 100; float bd = float.MaxValue;
            foreach (var s in Structure.All)
                if (s.def.light > 0) { float d = (s.Center - p).sqrMagnitude; if (d < bd) { bd = d; best = s.Center; } }
            return best;
        }

        // ---------------- commands (UI + bot) ----------------
        public int IslandCost(Island isl) => Balance.IslandCost(islandsBought, prog.Has("haggler"), isl.ring);

        public bool BuyIsland(Island isl)
        {
            if (state != GameState.Playing || !world.IsPurchasable(isl)) return false;
            int cost = IslandCost(isl);
            if (inv.Get("glim") < cost) { Sfx.Play("error"); ui?.Toast($"Need {cost} Glims to raise this island.", new Color(1f, 0.7f, 0.6f)); return false; }
            inv.Add("glim", -cost);
            islandsBought++;
            StartCoroutine(RaiseIsland(isl));
            Log($"buy island {isl.ix},{isl.iz} {isl.biome} cost={cost} total={islandsBought}");
            return true;
        }

        IEnumerator RaiseIsland(Island isl)
        {
            Sfx.Play("buy");
            Sfx.Duck(0.35f);
            player.Cheer(2.2f, true);
            yield return isl.Raise();
            Sfx.Duck(1f);
            world.RefreshBridges(true);
            world.RefreshGhosts();
            world.Populate(isl, Balance.StartNodes, true, UnityEngine.Random.value < 0.35f);
            prog.AddXp(Balance.IslandXp(islandsBought));
            bool newBiome = biomesReached.Add(isl.biome);
            if (newBiome) ui?.Banner(Db.BiomeName(isl.biome) + " discovered!", BiomeBlurb(isl.biome), new Color(0.7f, 0.95f, 1f));
            else ui?.Banner("Island raised!", Db.BiomeName(isl.biome), new Color(0.8f, 1f, 0.8f));
            if (Wisp.All.Count < 3 && UnityEngine.Random.value < 0.45f) SpawnWisp(isl);
            Save();
        }

        static string BiomeBlurb(Biome b)
        {
            switch (b)
            {
                case Biome.Frost: return "Frost crystals and iron glitter in the snow.";
                case Biome.Dunes: return "Gold and sand bake under a sunny sky.";
                case Biome.Mire: return "Glowing mushrooms and squishy clay.";
                case Biome.Ember: return "Obsidian and ember cores — handle with care!";
                default: return "Green and gentle.";
            }
        }

        public bool CanBuild(StructureDef d) => (d.reqSkill == null || prog.Has(d.reqSkill)) && CountStructures(d.id) < d.max;
        public int CountStructures(string id) { int c = 0; foreach (var s in Structure.All) if (s.def.id == id) c++; return c; }

        public Structure PlaceStructure(StructureDef d, Vector2Int tile)
        {
            if (state != GameState.Playing || !CanBuild(d)) return null;
            if (!world.CanPlace(tile.x, tile.y, d.size, out var isl)) { Sfx.Play("error"); return null; }
            if (!inv.TrySpend(d.cost)) { Sfx.Play("error"); ui?.Toast("Not enough materials.", new Color(1f, 0.7f, 0.6f)); return null; }
            var s = SpawnStructure(d, tile, isl, true);
            stats.structuresBuilt++;
            prog.AddXp(d.xp);
            isl.AddBloom(6);
            Fx.DustRing(s.Center, 1.6f, 18);
            Fx.Shake(0.15f);
            Sfx.Play("build", s.Center);
            Log("build " + d.id);
            if (d.id == "beacon") StartCoroutine(Victory(s));
            return s;
        }

        Structure SpawnStructure(StructureDef d, Vector2Int tile, Island isl, bool animate)
        {
            var go = new GameObject(d.name);
            go.transform.SetParent(world.transform, false);
            var s = go.AddComponent<Structure>();
            s.Init(d, tile, isl, animate);
            for (int x = 0; x < d.size; x++) for (int z = 0; z < d.size; z++) world.SetOcc(tile.x + x, tile.y + z, s);
            world.structures.Add(s);
            return s;
        }

        public int QueueRecipe(Structure s, RecipeDef r, int times)
        {
            if (r.reqSkill != null && !prog.Has(r.reqSkill)) return 0;
            if (r.isTool) { var t = Db.ToolById(r.output); if (t == null || t.tier <= player.toolTier || s.QueuedOf(r) > 0) return 0; times = 1; }
            int n = s.Enqueue(r, times);
            if (n > 0) { Sfx.Play("ui_click"); Log($"queue {r.output} x{n}"); }
            else Sfx.Play("error");
            return n;
        }

        public bool LearnSkill(string id)
        {
            bool ok = prog.Learn(id);
            if (!ok) Sfx.Play("error");
            return ok;
        }

        public bool Eat(string id)
        {
            var d = Db.Item(id);
            if (d == null || !d.IsFood || inv.Get(id) <= 0) return false;
            inv.Add(id, -1);
            float e = d.energy * (id == "berry" && prog.Has("hearthcraft") ? 1.5f : 1f);
            player.energy = Mathf.Min(player.MaxEnergy, player.energy + e);
            player.hp = Mathf.Min(player.maxHp, player.hp + d.heal);
            stats.foodEaten++;
            Sfx.Play("eat", null, 0.1f);
            Fx.FloatText(player.transform.position + Vector3.up * 1.3f, "+" + Mathf.RoundToInt(e) + " energy", new Color(1f, 0.85f, 0.35f), id, 0.85f);
            return true;
        }

        public string BestFood()
        {
            string best = null; int bestE = 0;
            float missing = player.MaxEnergy - player.energy;
            foreach (var id in Db.ItemOrder)
            {
                var d = Db.Items[id];
                if (!d.IsFood || inv.Get(id) <= 0) continue;
                // prefer the smallest food that fills the gap, else the biggest
                int e = d.energy;
                if (best == null || (e <= missing && e > bestE) || (bestE > missing && e < bestE)) { best = id; bestE = e; }
            }
            return best;
        }

        public void EatBest()
        {
            var f = BestFood();
            if (f == null) { ui?.Toast("No food! Pick berries from bushes.", new Color(1f, 0.75f, 0.6f)); Sfx.Play("error"); return; }
            Eat(f);
        }

        public bool HasMarket => CountStructures("market") > 0;

        public int SellPrice(string id)
        {
            var d = Db.Item(id);
            if (d == null || id == "glim") return 0;
            return Mathf.Max(1, Mathf.RoundToInt(d.value * (prog.Has("tycoon") ? 1.5f : 1f)));
        }

        public int Sell(string id, int n)
        {
            if (!HasMarket) return 0;
            n = Mathf.Min(n, inv.Get(id));
            if (n <= 0) return 0;
            int price = SellPrice(id) * n;
            inv.Add(id, -n);
            inv.Add("glim", price);
            stats.glimsEarned += price;
            Sfx.Pickup(true);
            Log($"sell {id} x{n} for {price}");
            return price;
        }

        // ---------------- wisps (wishes) ----------------
        void UpdateWishes(float dt)
        {
            wishT -= dt;
            if (wishT > 0) return;
            wishT = 150f;
            if (Wisp.All.Count >= 2 || islandsBought < 1) return;
            var owned = new List<Island>();
            foreach (var isl in world.islands) if (isl.ready) owned.Add(isl);
            SpawnWisp(owned[UnityEngine.Random.Range(0, owned.Count)]);
        }

        public void SpawnWisp(Island isl)
        {
            // stand on the path near the island center (never blocks)
            var o = World.IslandOrigin(isl.ix, isl.iz);
            int k = UnityEngine.Random.Range(1, 4) * (UnityEngine.Random.value < 0.5f ? -1 : 1);
            bool alongX = UnityEngine.Random.value < 0.5f;
            var tile = new Vector2Int(o.x + World.H + (alongX ? k : 0), o.y + World.H + (alongX ? 0 : k));
            Vector3 pos = World.TileCenter(tile) + new Vector3(alongX ? 0 : 0.42f, 0, alongX ? 0.42f : 0);
            var (item, count) = PickWish();
            int value = Mathf.Max(1, Db.Item(item).value) * count;
            int reward = Mathf.RoundToInt(value * 1.6f + 8 + islandsBought * 4);
            var go = new GameObject("Wisp");
            go.transform.SetParent(world.transform, false);
            var w = go.AddComponent<Wisp>();
            w.Init(isl, pos, item, count, reward);
            Sfx.Play("wisp_appear", pos);
            ui?.Toast($"A wisp on {Db.BiomeName(isl.biome)} wishes for {count} {Db.ItemName(item)}.", new Color(0.65f, 0.95f, 1f));
            Log($"wisp {item} x{count}");
        }

        (string, int) PickWish()
        {
            var c = new List<(string, int)> { ("wood", 25), ("stone", 25), ("berry", 12), ("coal", 10), ("brick", 8), ("fiber", 15) };
            if (CountStructures("kiln") > 0) { c.Add(("gold_ingot", 3)); c.Add(("iron_ingot", 3)); }
            if (CountStructures("cookpot") > 0) c.Add(("jam", 3));
            if (CountStructures("loom") > 0) c.Add(("thread", 6));
            if (biomesReached.Contains(Biome.Frost)) c.Add(("frost_crystal", 5));
            if (biomesReached.Contains(Biome.Dunes)) { c.Add(("sand", 15)); c.Add(("sunfruit", 5)); }
            if (biomesReached.Contains(Biome.Mire)) { c.Add(("mushroom", 8)); c.Add(("glowcap", 4)); }
            if (biomesReached.Contains(Biome.Ember)) { c.Add(("obsidian", 5)); c.Add(("ember_core", 3)); }
            var pick = c[UnityEngine.Random.Range(0, c.Count)];
            // scarce biome materials grow slowly: a 12-glowcap wish would eat the beacon's supply
            bool scarce = Db.Item(pick.Item1).value >= 5 && pick.Item1 != "brick";
            float scale = 1f + islandsBought * (scarce ? 0.025f : 0.08f);
            return (pick.Item1, Mathf.Max(1, Mathf.RoundToInt(pick.Item2 * scale)));
        }

        public void TalkToWisp(Wisp w)
        {
            if (inv.Get(w.item) >= w.count) DeliverWish(w);
            else { ui?.Toast($"The wisp wishes for {w.count} {Db.ItemName(w.item)} (you have {inv.Get(w.item)}).", new Color(0.65f, 0.95f, 1f)); Sfx.Play("wisp_talk", w.Pos); }
        }

        public bool DeliverWish(Wisp w)
        {
            if (w == null || inv.Get(w.item) < w.count) return false;
            inv.Add(w.item, -w.count);
            int reward = w.reward * (prog.Has("tycoon") ? 2 : 1);
            GainGlims(reward, w.Pos + Vector3.up * 1.5f);
            prog.AddXp(25 + islandsBought * 3);
            bool shard = UnityEngine.Random.value < (prog.Has("starcaller") ? 0.65f : 0.4f);
            if (shard) { inv.Add("star_shard", 1); ui?.PickupFeed("star_shard", 1); }
            stats.wishesGranted++;
            Sfx.Play("wish_complete");
            ui?.Banner("Wish granted!", $"+{reward} Glims" + (shard ? " · +1 Star Shard" : ""), new Color(0.65f, 0.95f, 1f));
            w.Vanish();
            Log("wish " + w.item);
            return true;
        }

        // ---------------- gloomlings ----------------
        void UpdateGloomlings(float dt)
        {
            if (!dayNight.IsNight) return;
            gloomT -= dt;
            if (gloomT > 0) return;
            gloomT = Balance.GloomSpawnInterval;
            if (Gloomling.All.Count >= Balance.MaxGloomlings) return;
            var candidates = new List<Island>();
            foreach (var isl in world.islands) if (isl.ready && isl.ring >= 1 && isl != world.Home) candidates.Add(isl);
            if (candidates.Count == 0) return;
            var target = candidates[UnityEngine.Random.Range(0, candidates.Count)];
            if (world.RandomFreeTile(target, out var t, player.transform.position, 5f))
            {
                var p = World.TileCenter(t);
                if (IsLit(p)) return;
                var go = new GameObject("Gloomling");
                go.transform.SetParent(world.transform, false);
                go.AddComponent<Gloomling>().Init(target, p);
            }
        }

        // ---------------- victory ----------------
        IEnumerator Victory(Structure beacon)
        {
            beaconBuilt = true;
            Log("victory");
            yield return new WaitForSeconds(1.2f);
            for (int i = 0; i < 6; i++)
            {
                Fx.Sparkle(beacon.Center + Vector3.up * (2 + i), new Color(0.75f, 0.7f, 1f), 40);
                Fx.Shake(0.2f);
                yield return new WaitForSeconds(0.25f);
            }
            foreach (var isl in world.islands) if (isl.ready) isl.AddBloom(500);
            Sfx.Play("victory");
            state = GameState.Victory;
            ui?.ShowVictory();
        }

        public void ContinueAfterVictory() { state = GameState.Playing; ui?.Refresh(); }

        // ---------------- save / load ----------------
        public void Save()
        {
            if (state == GameState.Title || botMode && Args.Has("-nosave")) return;
            SaveSystem.Write(ToSave());
        }

        public SaveData ToSave()
        {
            var d = new SaveData
            {
                seed = seed, playTime = playTime, dayTime = dayNight.time01,
                playerPos = player.transform.position, energy = player.energy, hp = player.hp, toolTier = player.toolTier,
                items = inv.ToList(), level = prog.level, xp = prog.xp, skillPoints = prog.skillPoints,
                skills = new List<string>(prog.learned), islandsBought = islandsBought, beaconBuilt = beaconBuilt,
                feats = new List<string>(feats), seenTips = new List<string>(seenTips), stats = stats
            };
            foreach (var isl in world.islands) if (isl.owned) d.islands.Add(new IslandSave { ix = isl.ix, iz = isl.iz, bloom = isl.bloom, bloomLevel = isl.bloomLevel });
            foreach (var n in world.nodes) if (!n.dead) d.nodes.Add(new NodeSave { id = n.def.id, gx = n.tile.x, gz = n.tile.y, hp = n.hp });
            foreach (var s in world.structures) if (s) d.structures.Add(new StructSave { id = s.def.id, gx = s.tile.x, gz = s.tile.y, queue = new List<string>(s.queue), progress = s.progress, timer = s.timer });
            foreach (var w in Wisp.All) if (w) d.wishes.Add(new WishSave { ix = w.island.ix, iz = w.island.iz, item = w.item, count = w.count, reward = w.reward });
            foreach (var kv in crafted) d.counters.Add(new KV { k = kv.Key, v = kv.Value });
            objectives.Save(d);
            return d;
        }

        void Load(SaveData d)
        {
            seed = d.seed;
            world.Build(seed + 1);
            inv.FromList(d.items);
            prog = ResetProg();
            prog.level = d.level; prog.xp = d.xp; prog.skillPoints = d.skillPoints;
            foreach (var s in d.skills) prog.Grant(s);
            stats = d.stats ?? new Stats();
            playTime = d.playTime; islandsBought = d.islandsBought; beaconBuilt = d.beaconBuilt;
            feats.Clear(); foreach (var f in d.feats) feats.Add(f);
            seenTips.Clear(); foreach (var f in d.seenTips) seenTips.Add(f);
            biomesReached.Clear();
            crafted.Clear();
            if (d.counters != null) foreach (var kv in d.counters) crafted[kv.k] = kv.v;
            foreach (var i in d.islands)
            {
                var isl = world.islands[i.ix, i.iz];
                isl.bloom = i.bloom; isl.bloomLevel = i.bloomLevel;
                isl.SetOwnedImmediate();
                biomesReached.Add(isl.biome);
            }
            world.RefreshBridges(false);
            world.RefreshGhosts();
            foreach (var s in d.structures)
            {
                if (!Db.Structures.TryGetValue(s.id, out var def)) continue;
                var isl = world.IslandOfTile(s.gx, s.gz, out _, out _);
                var st = SpawnStructure(def, new Vector2Int(s.gx, s.gz), isl, false);
                st.queue.AddRange(s.queue); st.progress = s.progress; st.timer = s.timer;
            }
            foreach (var n in d.nodes) world.SpawnNode(n.id, new Vector2Int(n.gx, n.gz), false, n.hp);
            foreach (var w in d.wishes)
            {
                var isl = world.islands[w.ix, w.iz];
                var go = new GameObject("Wisp"); go.transform.SetParent(world.transform, false);
                var o = World.IslandOrigin(isl.ix, isl.iz);
                go.AddComponent<Wisp>().Init(isl, World.TileCenter(o.x + World.H + 2, o.y + World.H) + new Vector3(0, 0, 0.42f), w.item, w.count, w.reward);
            }
            player.toolTier = d.toolTier; player.hp = d.hp; player.Init();
            player.energy = d.energy;
            player.Teleport(world.PointWalkable(d.playerPos, Player.Radius) ? d.playerPos : HomeSpawn);
            dayNight.time01 = d.dayTime; dayNight.frozen = false;
            objectives = new Objectives(); objectives.Load(d);
        }

        // ---------------- logging ----------------
        public void Log(string e) { Event?.Invoke(e); }

        public void ShowTip(string id, string text)
        {
            if (seenTips.Contains(id)) return;
            seenTips.Add(id);
            ui?.Toast(text, new Color(0.85f, 0.95f, 1f), 6f);
        }
    }

    public static class Args
    {
        static string[] args;
        static string[] A => args ??= System.Environment.GetCommandLineArgs();
        public static bool Has(string a) { foreach (var x in A) if (x == a) return true; return false; }
        public static string Str(string a, string def)
        {
            var arr = A;
            for (int i = 0; i < arr.Length - 1; i++) if (arr[i] == a) return arr[i + 1];
            return def;
        }
        public static int Int(string a, int def) => int.TryParse(Str(a, null), out int v) ? v : def;
        public static float Float(string a, float def) => float.TryParse(Str(a, null), System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out float v) ? v : def;
    }
}

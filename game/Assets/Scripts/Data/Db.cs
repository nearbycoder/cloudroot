using System.Collections.Generic;
using UnityEngine;

namespace Cloudroot
{
    public enum Biome { Meadow, Frost, Dunes, Mire, Ember }
    public enum SkillBranch { Gathering, Industry, Commerce, Arcana }
    public enum HitKind { Wood, Stone, Plant, Crystal, Chest }

    public struct Amount
    {
        public string id; public int n;
        public Amount(string id, int n) { this.id = id; this.n = n; }
    }

    public struct DropSpec
    {
        public string item; public int min, max; public float chance;
        public DropSpec(string item, int min, int max, float chance = 1f) { this.item = item; this.min = min; this.max = max; this.chance = chance; }
    }

    public class ItemDef
    {
        public string id, name, desc;
        public Color color;
        public int value;      // market sell price (glims)
        public int energy;     // food energy restored
        public int heal;       // half-hearts healed
        public int order;
        public bool IsFood => energy > 0;
    }

    public class NodeDef
    {
        public string id, name, model;
        public int hp, xp;
        public HitKind hit;
        public DropSpec[] drops;
        public Dictionary<Biome, float> weights = new Dictionary<Biome, float>();
        public float scale = 1f;
        public bool rare;
        public Color chip;
    }

    public class RecipeDef
    {
        public string id, structure, output, reqSkill;
        public Amount[] inputs;
        public int outCount = 1, xp = 1;
        public float time = 3f;
        public bool isTool;   // output is a tool upgrade (applied instantly)
        public bool isSkillPoint;
    }

    public class StructureDef
    {
        public string id, name, model, desc, reqSkill;
        public Amount[] cost;
        public int size = 2;   // footprint (size x size tiles)
        public int xp = 10;
        public int max = 99;
        public float light;    // light radius (lanterns etc.)
    }

    public class SkillDef
    {
        public string id, name, desc, icon;
        public SkillBranch branch;
        public int tier;
    }

    public class ToolDef
    {
        public string id, name; public int damage; public int tier;
    }

    /// <summary>Static game data. Everything that defines the game's content lives here.</summary>
    public static class Db
    {
        public static readonly Dictionary<string, ItemDef> Items = new Dictionary<string, ItemDef>();
        public static readonly Dictionary<string, NodeDef> Nodes = new Dictionary<string, NodeDef>();
        public static readonly Dictionary<string, StructureDef> Structures = new Dictionary<string, StructureDef>();
        public static readonly List<StructureDef> StructureList = new List<StructureDef>();
        public static readonly List<RecipeDef> Recipes = new List<RecipeDef>();
        public static readonly Dictionary<string, SkillDef> Skills = new Dictionary<string, SkillDef>();
        public static readonly List<SkillDef> SkillList = new List<SkillDef>();
        public static readonly List<ToolDef> Tools = new List<ToolDef>();
        public static readonly List<string> ItemOrder = new List<string>();

        public const int WorldSize = 5;       // islands per side
        public const int IslandTiles = 11;    // tiles per island side
        public const int Pitch = 14;          // island spacing in tiles
        public const int Home = 2;            // home island coordinate

        static Db() { Build(); }

        static Color C(string hex) { ColorUtility.TryParseHtmlString(hex, out var c); return c; }

        static void Item(string id, string name, string hex, int value, string desc, int energy = 0, int heal = 0)
        {
            var d = new ItemDef { id = id, name = name, color = C(hex), value = value, desc = desc, energy = energy, heal = heal, order = ItemOrder.Count };
            Items[id] = d; ItemOrder.Add(id);
        }

        static NodeDef Node(string id, string name, string model, int hp, int xp, HitKind hit, string chip, params DropSpec[] drops)
        {
            var n = new NodeDef { id = id, name = name, model = model, hp = hp, xp = xp, hit = hit, drops = drops, chip = C(chip) };
            Nodes[id] = n; return n;
        }

        static void Struct(string id, string name, string desc, string req, int xp, params Amount[] cost)
        {
            var s = new StructureDef { id = id, name = name, model = id, desc = desc, reqSkill = req, xp = xp, cost = cost };
            Structures[id] = s; StructureList.Add(s);
        }

        static RecipeDef Recipe(string structure, string output, int outCount, float time, int xp, params Amount[] inputs)
        {
            var r = new RecipeDef { id = structure + ":" + output, structure = structure, output = output, outCount = outCount, time = time, xp = xp, inputs = inputs };
            Recipes.Add(r); return r;
        }

        static void Skill(string id, string name, SkillBranch b, int tier, string icon, string desc)
        {
            var s = new SkillDef { id = id, name = name, branch = b, tier = tier, icon = icon, desc = desc };
            Skills[id] = s; SkillList.Add(s);
        }

        static Amount A(string id, int n) => new Amount(id, n);
        static DropSpec D(string id, int min, int max, float chance = 1f) => new DropSpec(id, min, max, chance);

        static void Build()
        {
            // ---------------- Items ----------------
            Item("glim", "Glim", "#FFE66B", 1, "Glowing sky-coins. Spend them to raise new islands.");
            Item("wood", "Wood", "#B07A4A", 1, "Sturdy oak logs.");
            Item("stone", "Stone", "#9A9CA6", 1, "Plain cloudstone.");
            Item("coal", "Coal", "#3A3A42", 2, "Fuel for the kiln.");
            Item("fiber", "Fiber", "#B9D77A", 1, "Tough plant fibers.");
            Item("berry", "Berry", "#E5455B", 1, "Sweet and juicy. Restores a little energy.", energy: 6);
            Item("petal", "Petal", "#FF8FB1", 2, "Soft flower petals.");
            Item("iron_ore", "Iron Ore", "#B8C2CC", 3, "Smelt it in a kiln.");
            Item("gold_ore", "Gold Ore", "#FFC83D", 3, "Smelt it, then press it into Glims.");
            Item("sand", "Sand", "#F2D28B", 1, "Warm dune sand.");
            Item("sunfruit", "Sunfruit", "#FF9F1C", 3, "Tangy desert fruit. Restores energy.", energy: 14, heal: 1);
            Item("frost_crystal", "Frost Crystal", "#9FE8FF", 7, "Forever-cold crystal.");
            Item("mushroom", "Mushroom", "#C2549E", 2, "Earthy and filling.", energy: 8);
            Item("clay", "Clay", "#C98B6B", 2, "Squishy mire clay.");
            Item("glowcap", "Glowcap", "#7CF5E1", 6, "A mushroom that glows from within.");
            Item("obsidian", "Obsidian", "#3D3350", 8, "Volcanic glass, razor sharp.");
            Item("ember_core", "Ember Core", "#FFB13B", 12, "A heart of living flame.");
            Item("gloom", "Gloom", "#6B3E8F", 6, "Wispy essence left by gloomlings.");
            Item("star_shard", "Star Shard", "#B9A6FF", 40, "A fallen sliver of starlight.");
            Item("brick", "Brick", "#C4573E", 4, "Kiln-fired building block.");
            Item("iron_ingot", "Iron Ingot", "#C9D3DD", 9, "Refined iron.");
            Item("gold_ingot", "Gold Ingot", "#FFD24D", 6, "Press it at the Mint for Glims.");
            Item("glass", "Glass", "#BFEFFF", 6, "Clear as a summer sky.");
            Item("thread", "Thread", "#E8E0D0", 4, "Spun plant fiber.");
            Item("steel", "Steel", "#8E9AA6", 28, "Iron forged with ember heat.");
            Item("gear", "Gear", "#A7B1BC", 20, "Precision iron gear.");
            Item("jam", "Berry Jam", "#D93A63", 9, "Restores lots of energy.", energy: 32, heal: 1);
            Item("stew", "Mire Stew", "#A0603A", 16, "Hearty! Restores energy and health.", energy: 55, heal: 4);

            // ---------------- Tools ----------------
            Tools.Add(new ToolDef { id = "tool_twig", name = "Twig Pick", damage = 1, tier = 0 });
            Tools.Add(new ToolDef { id = "tool_iron", name = "Iron Pick", damage = 2, tier = 1 });
            Tools.Add(new ToolDef { id = "tool_frost", name = "Frost Pick", damage = 3, tier = 2 });
            Tools.Add(new ToolDef { id = "tool_obsidian", name = "Obsidian Pick", damage = 5, tier = 3 });
            Tools.Add(new ToolDef { id = "tool_star", name = "Star Pick", damage = 8, tier = 4 });

            // ---------------- Resource nodes ----------------
            NodeDef n;
            n = Node("tree_oak", "Oak Tree", "tree_oak", 6, 3, HitKind.Wood, "#6E9E3A", D("wood", 2, 3), D("berry", 1, 1, 0.08f)); n.weights[Biome.Meadow] = 16;
            n = Node("tree_oak_b", "Oak Tree", "tree_oak_b", 6, 3, HitKind.Wood, "#6E9E3A", D("wood", 2, 3), D("fiber", 1, 1, 0.15f)); n.weights[Biome.Meadow] = 14;
            n = Node("rock_boulder", "Boulder", "rock_boulder", 7, 3, HitKind.Stone, "#9A9CA6", D("stone", 2, 3), D("coal", 1, 1, 0.25f)); n.weights[Biome.Meadow] = 22; n.weights[Biome.Mire] = 4;
            n = Node("rock_coal", "Coal Rock", "rock_coal", 9, 4, HitKind.Stone, "#3A3A42", D("coal", 2, 3), D("stone", 1, 1)); n.weights[Biome.Meadow] = 9; n.weights[Biome.Frost] = 5;
            n = Node("rock_iron", "Iron Rock", "rock_iron", 12, 6, HitKind.Stone, "#B8C2CC", D("iron_ore", 2, 3), D("stone", 1, 1)); n.weights[Biome.Meadow] = 6; n.weights[Biome.Frost] = 12; n.weights[Biome.Ember] = 8;
            n = Node("rock_gold", "Gold Rock", "rock_gold", 12, 7, HitKind.Stone, "#FFC83D", D("gold_ore", 2, 3), D("stone", 1, 1)); n.weights[Biome.Meadow] = 9; n.weights[Biome.Dunes] = 14;
            n = Node("bush_berry", "Berry Bush", "bush_berry", 3, 2, HitKind.Plant, "#4FAE45", D("berry", 2, 3), D("fiber", 1, 1, 0.5f)); n.weights[Biome.Meadow] = 13; n.weights[Biome.Mire] = 4;
            n = Node("flowers", "Wildflowers", "flowers", 2, 2, HitKind.Plant, "#FF8FB1", D("petal", 1, 2), D("fiber", 1, 2)); n.weights[Biome.Meadow] = 11;
            n = Node("pine_frost", "Frost Pine", "pine_frost", 8, 4, HitKind.Wood, "#2F8C6E", D("wood", 3, 4), D("frost_crystal", 1, 1, 0.06f)); n.weights[Biome.Frost] = 26;
            n = Node("rock_ice", "Ice Rock", "rock_ice", 9, 4, HitKind.Crystal, "#A8E3FF", D("stone", 2, 3), D("frost_crystal", 1, 1, 0.3f)); n.weights[Biome.Frost] = 22;
            n = Node("crystal_frost", "Frost Crystal", "crystal_frost", 12, 8, HitKind.Crystal, "#9FE8FF", D("frost_crystal", 2, 3)); n.weights[Biome.Frost] = 12;
            n = Node("cactus", "Cactus", "cactus", 5, 3, HitKind.Plant, "#57A863", D("fiber", 2, 3), D("sunfruit", 1, 1, 0.35f)); n.weights[Biome.Dunes] = 22;
            n = Node("rock_sandstone", "Sandstone", "rock_sandstone", 7, 4, HitKind.Stone, "#E0A458", D("sand", 2, 3), D("gold_ore", 1, 1, 0.3f)); n.weights[Biome.Dunes] = 26;
            n = Node("sunbloom", "Sunbloom", "sunbloom", 3, 3, HitKind.Plant, "#FF9F1C", D("sunfruit", 1, 2)); n.weights[Biome.Dunes] = 12;
            n = Node("mushroom_giant", "Giant Mushroom", "mushroom_giant", 6, 4, HitKind.Plant, "#C2549E", D("mushroom", 2, 3)); n.weights[Biome.Mire] = 24;
            n = Node("clay_mound", "Clay Mound", "clay_mound", 6, 4, HitKind.Stone, "#C98B6B", D("clay", 2, 3)); n.weights[Biome.Mire] = 20;
            n = Node("glowshroom", "Glowshroom", "glowshroom", 4, 6, HitKind.Crystal, "#7CF5E1", D("glowcap", 1, 2)); n.weights[Biome.Mire] = 13;
            n = Node("reeds", "Bog Reeds", "reeds", 2, 2, HitKind.Plant, "#5E9E7E", D("fiber", 2, 3)); n.weights[Biome.Mire] = 14;
            n = Node("tree_charred", "Charred Tree", "tree_charred", 8, 5, HitKind.Wood, "#59515E", D("coal", 2, 3), D("wood", 1, 2)); n.weights[Biome.Ember] = 26;
            n = Node("rock_obsidian", "Obsidian", "rock_obsidian", 16, 9, HitKind.Crystal, "#3D3350", D("obsidian", 2, 3), D("iron_ore", 1, 1, 0.3f)); n.weights[Biome.Ember] = 22;
            n = Node("ember_vent", "Ember Vent", "ember_vent", 14, 10, HitKind.Stone, "#FF6A2B", D("ember_core", 1, 2)); n.weights[Biome.Ember] = 13;
            n = Node("glim_crystal", "Glim Crystal", "glim_crystal", 10, 10, HitKind.Crystal, "#FFE66B", D("glim", 3, 5)); n.rare = true;
            foreach (Biome b in System.Enum.GetValues(typeof(Biome))) n.weights[b] = 1.2f;
            n = Node("chest", "Treasure Chest", "chest", 1, 15, HitKind.Chest, "#FFC83D", D("glim", 6, 12)); n.rare = true;

            // ---------------- Structures ----------------
            Struct("kiln", "Kiln", "Smelts ore, fires bricks and bakes glass.", null, 15, A("stone", 10), A("wood", 4));
            Struct("mint", "Mint", "Presses gold ingots into shiny Glims.", null, 20, A("brick", 5), A("wood", 6));
            Struct("workbench", "Workbench", "Craft better picks, gears and steel.", "smithing", 20, A("wood", 15), A("stone", 6));
            Struct("cookpot", "Cookpot", "Cook hearty food for energy.", "hearthcraft", 15, A("stone", 8), A("brick", 3));
            Struct("loom", "Loom", "Spin fiber into thread.", "weaving", 15, A("wood", 12), A("fiber", 8));
            Struct("market", "Market", "Sell goods for Glims.", "trading", 30, A("wood", 20), A("brick", 8), A("thread", 4));
            Struct("lantern", "Lantern", "Lights the night and keeps gloomlings away.", "lantern_lore", 6, A("wood", 3), A("coal", 2));
            Struct("drone_hut", "Drone Hut", "Home to a helpful harvesting drone.", "automation", 40, A("iron_ingot", 5), A("gear", 2), A("brick", 6));
            Struct("vault", "Vault", "Glims stored here earn interest.", "banking", 40, A("brick", 12), A("gold_ingot", 4), A("iron_ingot", 3));
            Struct("star_shrine", "Star Shrine", "Trade Star Shards for skill points.", "starcaller", 40, A("brick", 10), A("glass", 4), A("frost_crystal", 3));
            Struct("beacon", "Skyheart Beacon", "Relight the sky. The ultimate goal.", "skyheart", 500,
                A("steel", 10), A("glass", 10), A("obsidian", 10), A("frost_crystal", 10), A("glowcap", 10), A("star_shard", 3), A("brick", 20));
            Structures["lantern"].size = 1; Structures["lantern"].light = 4.5f;
            Structures["beacon"].max = 1;
            Structures["star_shrine"].max = 1;
            Structures["kiln"].light = 2f;

            // ---------------- Recipes ----------------
            Recipe("kiln", "coal", 1, 2.5f, 1, A("wood", 2));
            Recipe("kiln", "brick", 1, 2.5f, 1, A("stone", 2));
            Recipe("kiln", "gold_ingot", 1, 3.5f, 2, A("gold_ore", 2), A("coal", 1));
            Recipe("kiln", "iron_ingot", 1, 3.5f, 2, A("iron_ore", 2), A("coal", 1));
            Recipe("kiln", "glass", 1, 3f, 2, A("sand", 2), A("coal", 1));
            Recipe("kiln", "brick", 2, 3f, 2, A("clay", 2)).id = "kiln:brick_clay";
            Recipe("mint", "glim", 6, 3f, 2, A("gold_ingot", 1));
            Recipe("workbench", "gear", 1, 4f, 3, A("iron_ingot", 2));
            Recipe("workbench", "steel", 1, 5f, 5, A("iron_ingot", 2), A("ember_core", 1));
            var t = Recipe("workbench", "tool_iron", 1, 6f, 20, A("iron_ingot", 4), A("wood", 10)); t.isTool = true;
            t = Recipe("workbench", "tool_frost", 1, 8f, 40, A("iron_ingot", 6), A("frost_crystal", 6)); t.isTool = true;
            t = Recipe("workbench", "tool_obsidian", 1, 10f, 80, A("obsidian", 8), A("steel", 2)); t.isTool = true;
            t = Recipe("workbench", "tool_star", 1, 12f, 150, A("star_shard", 3), A("steel", 4), A("gold_ingot", 6)); t.isTool = true;
            Recipe("cookpot", "jam", 1, 3f, 2, A("berry", 3), A("petal", 1));
            Recipe("cookpot", "stew", 1, 4f, 3, A("mushroom", 2), A("berry", 1));
            Recipe("loom", "thread", 1, 2.5f, 1, A("fiber", 3));
            var sp = Recipe("star_shrine", "skill_point", 1, 6f, 25, A("star_shard", 2)); sp.isSkillPoint = true;
            // Starlight Offering: the late-game Glim sink. Once the archipelago is bought, Glims pile up with nothing
            // to buy; star shards are the one material you can't farm (wishes and lucky drops only).
            Recipe("star_shrine", "star_shard", 1, 8f, 10, A("glim", Balance.StarOfferingCost));

            // ---------------- Skills ----------------
            Skill("sturdy_swing", "Sturdy Swing", SkillBranch.Gathering, 1, "tool_iron", "+1 damage on every hit.");
            Skill("hearthcraft", "Hearthcraft", SkillBranch.Gathering, 2, "struct_cookpot", "Unlocks the Cookpot. Berries restore +50% energy.");
            Skill("green_thumb", "Green Thumb", SkillBranch.Gathering, 3, "node_tree_oak", "Resources regrow 40% faster.");
            Skill("magnet_paws", "Magnet Paws", SkillBranch.Gathering, 4, "glim", "Pick up drops from twice as far.");
            Skill("lucky_harvest", "Lucky Harvest", SkillBranch.Gathering, 5, "berry", "20% chance for double drops.");
            Skill("wild_bounty", "Wild Bounty", SkillBranch.Gathering, 6, "node_glim_crystal", "+3 resources per island. Glim crystals appear more often.");

            Skill("smithing", "Smithing", SkillBranch.Industry, 1, "struct_workbench", "Unlocks the Workbench: better picks, gears & steel.");
            Skill("weaving", "Weaving", SkillBranch.Industry, 2, "struct_loom", "Unlocks the Loom.");
            Skill("quick_fire", "Quick Fire", SkillBranch.Industry, 3, "coal", "All crafting is 40% faster.");
            Skill("automation", "Automation", SkillBranch.Industry, 4, "struct_drone_hut", "Unlocks Drone Huts. Drones harvest for you.");
            Skill("efficient_fuel", "Efficient Fuel", SkillBranch.Industry, 5, "iron_ingot", "Kiln recipes have a 35% chance to make double.");
            Skill("master_crafter", "Master Crafter", SkillBranch.Industry, 6, "gear", "Drones work twice as fast. Crafting gives double XP.");

            Skill("trading", "Trading", SkillBranch.Commerce, 1, "struct_market", "Unlocks the Market: sell anything for Glims.");
            Skill("haggler", "Haggler", SkillBranch.Commerce, 2, "glim", "Islands cost 15% less.");
            Skill("glimsmith", "Glimsmith", SkillBranch.Commerce, 3, "struct_mint", "The Mint presses +50% Glims.");
            Skill("treasure_sense", "Treasure Sense", SkillBranch.Commerce, 4, "struct_chest", "Rocks sometimes drop Glims. Chests appear more often.");
            Skill("banking", "Banking", SkillBranch.Commerce, 5, "struct_vault", "Unlocks the Vault: earn interest on Glims.");
            Skill("tycoon", "Tycoon", SkillBranch.Commerce, 6, "gold_ingot", "Market prices +50%. Wisp rewards doubled.");

            Skill("lantern_lore", "Lantern Lore", SkillBranch.Arcana, 1, "struct_lantern", "Unlocks Lanterns that light the night and ward off gloomlings.");
            Skill("vitality", "Vitality", SkillBranch.Arcana, 2, "jam", "+50% max energy.");
            Skill("mending", "Mending", SkillBranch.Arcana, 3, "portrait_sprig", "+1 heart. Slowly regenerate health.");
            Skill("starcaller", "Starcaller", SkillBranch.Arcana, 4, "struct_star_shrine", "Unlocks the Star Shrine. Star shards fall more often.");
            Skill("sky_dash", "Sky Dash", SkillBranch.Arcana, 5, "portrait_wisp", "Dash with Shift (or the dash button). Move 15% faster.");
            Skill("skyheart", "Skyheart Lore", SkillBranch.Arcana, 6, "struct_beacon", "Reveals the Skyheart Beacon blueprint.");
        }

        // ---------------- Helpers ----------------
        public static ItemDef Item(string id) => Items.TryGetValue(id, out var d) ? d : null;
        public static string ItemName(string id)
        {
            if (Items.TryGetValue(id, out var d)) return d.name;
            var tool = Tools.Find(t => t.id == id); if (tool != null) return tool.name;
            if (id == "skill_point") return "Skill Point";
            return id;
        }
        public static ToolDef Tool(int tier) => Tools[Mathf.Clamp(tier, 0, Tools.Count - 1)];
        public static ToolDef ToolById(string id) => Tools.Find(t => t.id == id);

        public static Biome BiomeAt(int ix, int iz)
        {
            int dx = ix - Home, dz = iz - Home;
            if (Mathf.Abs(dx) <= 1 && Mathf.Abs(dz) <= 1) return Biome.Meadow;
            // outer ring: pick by dominant direction (corners split)
            if (Mathf.Abs(dz) >= Mathf.Abs(dx)) return dz > 0 ? Biome.Frost : Biome.Mire;
            return dx > 0 ? Biome.Dunes : Biome.Ember;
        }

        public static string BiomeName(Biome b)
        {
            switch (b)
            {
                case Biome.Meadow: return "Meadow";
                case Biome.Frost: return "Frostpeak";
                case Biome.Dunes: return "Sunscorch Dunes";
                case Biome.Mire: return "Glowshroom Mire";
                default: return "Emberfall";
            }
        }

        public static IEnumerable<RecipeDef> RecipesFor(string structure)
        {
            foreach (var r in Recipes) if (r.structure == structure) yield return r;
        }
    }
}

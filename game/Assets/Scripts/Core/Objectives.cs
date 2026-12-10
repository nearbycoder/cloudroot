using System;
using System.Collections.Generic;
using UnityEngine;

namespace Cloudroot
{
    /// <summary>A gentle chain of goals that teaches the loop and always gives the player a next step.</summary>
    public class Objectives
    {
        public class Goal
        {
            public string id, text, hint;
            public Func<int> progress;
            public int target;
            public int glims, xp;
        }

        public readonly List<Goal> goals = new List<Goal>();
        public int index;
        public event Action<Goal> Completed;
        float checkT;

        static Game G => Game.I;
        static int Harvested(string prefix)
        {
            // counted through crafted dictionary trick: we track node harvests in Game.crafted under "node:<id>"
            int c = 0;
            foreach (var kv in G.crafted) if (kv.Key.StartsWith("node:" + prefix)) c += kv.Value;
            return c;
        }

        public Objectives()
        {
            Add("chop", "Chop a tree", "Walk up to a tree and hold SPACE, click it, or hold the action button", () => Harvested("tree"), 1, 1, 2);
            Add("stone", "Gather 10 Stone", "Boulders give stone (and sometimes coal)", () => Got("stone"), 10, 2, 4);
            Add("kiln", "Build a Kiln", "Open BUILD (B) and place a Kiln", () => G.CountStructures("kiln"), 1, 2, 7);
            Add("bricks", "Fire 5 Bricks", "Use the Kiln (E or tap it) to fire stone into bricks", () => Crafted("brick"), 5, 2, 5);
            Add("mint", "Build a Mint", "The Mint presses gold into Glims", () => G.CountStructures("mint"), 1, 5, 10);
            Add("gold", "Smelt a Gold Ingot", "Mine gold rocks, then smelt the ore in the Kiln (needs coal)", () => Crafted("gold_ingot"), 1, 2, 5);
            Add("glims", "Press 6 Glims", "Put the gold ingot in the Mint", () => Crafted("glim"), 6, 0, 5);
            Add("island", "Raise a new island", "Tap a cloud island's price tag (or open the MAP)", () => G.islandsBought, 1, 5, 0);
            Add("skill", "Learn a skill", "Level up, then open SKILLS (K)", () => G.prog.learned.Count, 1, 5, 0);
            Add("islands3", "Raise 3 islands", "More land means more resources", () => G.islandsBought, 3, 15, 15);
            Add("biome", "Discover a new biome", "Outer islands hold frost, dunes, mire and embers", () => G.biomesReached.Count - 1, 1, 18, 20);
            Add("wish", "Grant a wisp's wish", "Wisps appear on new islands — bring what they ask for", () => G.stats.wishesGranted, 1, 12, 15);
            Add("bloom", "Make an island bloom", "Harvest and build on one island", () => MaxBloom(), 1, 18, 20);
            Add("tool", "Craft an Iron Pick", "Learn Smithing, build a Workbench", () => G.player.toolTier, 1, 18, 25);
            Add("islands8", "Raise 8 islands", "The archipelago grows!", () => G.islandsBought, 8, 48, 40);
            Add("biomes5", "Reach all five biomes", "Meadow, Frostpeak, Dunes, Mire and Emberfall", () => G.biomesReached.Count, 5, 90, 75);
            Add("steel", "Forge 5 Steel", "Iron ingots + ember cores at the Workbench", () => Crafted("steel"), 5, 72, 60);
            Add("islands16", "Raise 16 islands", "Almost the whole sky!", () => G.islandsBought, 16, 180, 125);
            Add("beacon", "Build the Skyheart Beacon", "Learn Skyheart Lore (Arcana) and gather every biome's treasures", () => G.beaconBuilt ? 1 : 0, 1, 300, 250);
            Add("islands24", "Raise every island", "Restore the whole archipelago", () => G.islandsBought, 24, 600, 250);
        }

        static int Crafted(string id) => G.crafted.TryGetValue(id, out int c) ? c : 0;
        static int Got(string id) => G.crafted.TryGetValue("got:" + id, out int c) ? c : 0;
        static int MaxBloom() { int m = 0; foreach (var i in G.world.islands) if (i.owned) m = Mathf.Max(m, i.bloomLevel); return m; }

        void Add(string id, string text, string hint, Func<int> p, int target, int glims, int xp)
        {
            goals.Add(new Goal { id = id, text = text, hint = hint, progress = p, target = target, glims = glims, xp = xp });
        }

        public Goal Current => index < goals.Count ? goals[index] : null;

        public void Tick()
        {
            checkT -= Time.deltaTime;
            if (checkT > 0) return;
            checkT = 0.3f;
            int guard = 0;
            while (Current != null && Current.progress() >= Current.target && guard++ < 5)
            {
                var g = Current;
                index++;
                if (g.glims > 0) G.GainGlims(g.glims, G.player.transform.position + Vector3.up * 1.6f);
                if (g.xp > 0) G.prog.AddXp(g.xp);
                Sfx.Play("objective");
                G.ui?.ObjectiveDone(g);
                G.Log("objective " + g.id);
                Completed?.Invoke(g);
            }
        }

        public void Save(SaveData d) { d.feats.RemoveAll(f => f.StartsWith("obj:")); d.feats.Add("obj:" + index); }
        public void Load(SaveData d)
        {
            foreach (var f in d.feats) if (f.StartsWith("obj:") && int.TryParse(f.Substring(4), out int i)) index = i;
        }
    }

    /// <summary>Achievements with small rewards.</summary>
    public static class Feats
    {
        public class Feat { public string id, name, desc; public Func<bool> done; public int reward; }
        public static readonly List<Feat> All = new List<Feat>();
        static float t;

        static Feats()
        {
            F("first_steps", "First Steps", "Harvest your first resource", () => G.stats.nodesHarvested >= 1, 3);
            F("busy_paws", "Busy Paws", "Harvest 250 resources", () => G.stats.nodesHarvested >= 250, 30);
            F("tireless", "Tireless", "Harvest 1,000 resources", () => G.stats.nodesHarvested >= 1000, 100);
            F("maker", "Maker", "Craft 100 items", () => G.stats.itemsCrafted >= 100, 30);
            F("architect", "Architect", "Build 10 structures", () => G.stats.structuresBuilt >= 10, 40);
            F("glimmering", "Glimmering", "Earn 1,000 Glims", () => G.stats.glimsEarned >= 1000, 50);
            F("tycoon", "Sky Tycoon", "Earn 25,000 Glims", () => G.stats.glimsEarned >= 25000, 250);
            F("night_owl", "Night Owl", "Defeat 10 gloomlings", () => G.stats.enemiesDefeated >= 10, 30);
            F("wishmaker", "Wishmaker", "Grant 5 wishes", () => G.stats.wishesGranted >= 5, 50);
            F("treasure", "Treasure Hunter", "Open 10 chests", () => G.stats.chestsOpened >= 10, 50);
            F("full_bloom", "Full Bloom", "Bring an island to Bloom 3", () => { foreach (var i in G.world.islands) if (i.bloomLevel >= 3) return true; return false; }, 60);
            F("explorer", "Explorer", "Reach all five biomes", () => G.biomesReached.Count >= 5, 75);
            F("scholar", "Scholar", "Learn 12 skills", () => G.prog.learned.Count >= 12, 75);
            F("sage", "Sage", "Learn every skill", () => G.prog.learned.Count >= Db.SkillList.Count, 250);
            F("star_pick", "Starstruck", "Craft the Star Pick", () => G.player.toolTier >= 4, 150);
            F("skyheart", "Skyheart", "Relight the sky", () => G.beaconBuilt, 500);
        }

        static Game G => Game.I;
        static void F(string id, string name, string desc, Func<bool> done, int reward) => All.Add(new Feat { id = id, name = name, desc = desc, done = done, reward = reward });

        public static void Tick()
        {
            t -= Time.deltaTime;
            if (t > 0) return;
            t = 1f;
            foreach (var f in All)
            {
                if (G.feats.Contains(f.id)) continue;
                if (!f.done()) continue;
                G.feats.Add(f.id);
                G.GainGlims(f.reward, G.player.transform.position + Vector3.up * 1.8f, false);
                G.ui?.FeatUnlocked(f);
                Sfx.Play("feat");
                G.Log("feat " + f.id);
            }
        }
    }
}

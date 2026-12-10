using System.Collections.Generic;
using NUnit.Framework;
using UnityEngine;

namespace Cloudroot.Tests
{
    public class DataTests
    {
        static bool ItemOrTool(string id) => Db.Items.ContainsKey(id) || Db.ToolById(id) != null || id == "skill_point";

        [Test]
        public void RecipesReferenceRealThings()
        {
            foreach (var r in Db.Recipes)
            {
                Assert.IsTrue(Db.Structures.ContainsKey(r.structure), r.id + " structure");
                Assert.IsTrue(ItemOrTool(r.output), r.id + " output");
                foreach (var a in r.inputs) Assert.IsTrue(Db.Items.ContainsKey(a.id), r.id + " input " + a.id);
            }
        }

        [Test]
        public void NodeDropsAndStructureCostsExist()
        {
            foreach (var n in Db.Nodes.Values) foreach (var d in n.drops) Assert.IsTrue(Db.Items.ContainsKey(d.item), n.id + " drop " + d.item);
            foreach (var s in Db.StructureList)
            {
                foreach (var a in s.cost) Assert.IsTrue(Db.Items.ContainsKey(a.id), s.id + " cost " + a.id);
                if (s.reqSkill != null) Assert.IsTrue(Db.Skills.ContainsKey(s.reqSkill), s.id + " skill " + s.reqSkill);
            }
        }

        [Test]
        public void SkillTreeIsFourBySix()
        {
            Assert.AreEqual(24, Db.SkillList.Count);
            foreach (SkillBranch b in System.Enum.GetValues(typeof(SkillBranch)))
                for (int t = 1; t <= 6; t++)
                    Assert.AreEqual(1, Db.SkillList.FindAll(s => s.branch == b && s.tier == t).Count, $"{b} tier {t}");
        }

        [Test]
        public void EveryBiomeHasResourcesAndAppears()
        {
            var seen = new HashSet<Biome>();
            for (int x = 0; x < Db.WorldSize; x++) for (int z = 0; z < Db.WorldSize; z++) seen.Add(Db.BiomeAt(x, z));
            Assert.AreEqual(5, seen.Count);
            foreach (Biome b in System.Enum.GetValues(typeof(Biome)))
            {
                int count = 0;
                foreach (var n in Db.Nodes.Values) if (!n.rare && n.weights.ContainsKey(b)) count++;
                Assert.GreaterOrEqual(count, 3, b.ToString());
            }
        }

        [Test]
        public void BeaconIngredientsAreObtainable()
        {
            var obtainable = new HashSet<string>();
            foreach (var n in Db.Nodes.Values) foreach (var d in n.drops) obtainable.Add(d.item);
            obtainable.Add("gloom"); obtainable.Add("star_shard");
            bool changed = true;
            while (changed)
            {
                changed = false;
                foreach (var r in Db.Recipes)
                {
                    if (obtainable.Contains(r.output)) continue;
                    bool ok = true; foreach (var a in r.inputs) ok &= obtainable.Contains(a.id);
                    if (ok) { obtainable.Add(r.output); changed = true; }
                }
            }
            foreach (var s in Db.StructureList) foreach (var a in s.cost) Assert.IsTrue(obtainable.Contains(a.id), s.id + " needs unobtainable " + a.id);
        }

        [Test]
        public void GlimPurchasesCantBeResoldAtAProfit()
        {
            // Glim-funded recipes (Starlight Offering) are a sink: even with Tycoon (+50% market prices) they never pay back
            foreach (var r in Db.Recipes)
                foreach (var a in r.inputs)
                    if (a.id == "glim" && Db.Items.TryGetValue(r.output, out var item))
                        Assert.Greater(a.n, item.value * 1.5f * r.outCount, r.id);
        }

        [Test]
        public void CurvesIncrease()
        {
            for (int i = 1; i < 40; i++) Assert.Greater(Balance.XpToNext(i + 1), Balance.XpToNext(i));
            for (int i = 0; i < 24; i++) Assert.Greater(Balance.IslandCost(i + 1, false, 1), Balance.IslandCost(i, false, 1));
            Assert.Less(Balance.IslandCost(5, true, 1), Balance.IslandCost(5, false, 1));
        }
    }

    public class LogicTests
    {
        [Test]
        public void InventorySpendAndHas()
        {
            var inv = new Inventory();
            inv.Add("wood", 5);
            var cost = new[] { new Amount("wood", 3) };
            Assert.IsTrue(inv.Has(cost));
            Assert.IsTrue(inv.TrySpend(cost));
            Assert.AreEqual(2, inv.Get("wood"));
            Assert.IsFalse(inv.TrySpend(cost));
            Assert.AreEqual(2, inv.Get("wood"));
            Assert.AreEqual(0, inv.MaxTimes(cost));
            inv.Add("wood", 10);
            Assert.AreEqual(4, inv.MaxTimes(cost));
        }

        [Test]
        public void LevelsGrantSkillPointsAndPrereqsApply()
        {
            var p = new Progression();
            p.AddXp(Balance.XpToNext(1) + Balance.XpToNext(2));
            Assert.AreEqual(3, p.level);
            Assert.AreEqual(2, p.skillPoints);
            Assert.IsFalse(p.Learn("hearthcraft"), "tier 2 needs tier 1");
            Assert.IsTrue(p.Learn("sturdy_swing"));
            Assert.IsTrue(p.Learn("hearthcraft"));
            Assert.AreEqual(0, p.skillPoints);
        }

        [Test]
        public void WorldPathsConnectEveryIslandWhenOwned()
        {
            var go = new GameObject("TestWorld");
            try
            {
                var w = go.AddComponent<World>();
                w.Build(1);
                foreach (var isl in w.islands) { isl.owned = true; isl.ready = true; }
                var home = World.TileCenter(World.Origin, World.Origin);
                foreach (var isl in w.islands)
                {
                    var o = World.IslandOrigin(isl.ix, isl.iz);
                    var goal = new Vector2Int(o.x + World.H, o.y + World.H);
                    var path = w.FindPath(home, goal, false, 20000);
                    Assert.IsNotNull(path, $"no path to island {isl.ix},{isl.iz}");
                    // every waypoint must be walkable continuously too
                    foreach (var p in path) Assert.IsTrue(w.PointWalkable(p, Player.Radius), $"waypoint {p} not walkable");
                }
                // unowned neighbours are not walkable
                foreach (var isl in w.islands) { isl.owned = false; isl.ready = false; }
                w.islands[Db.Home, Db.Home].ready = true;
                Assert.IsFalse(w.PointWalkable(new Vector3(Db.Pitch, 0, 0), Player.Radius));
                Assert.IsTrue(w.PointWalkable(Vector3.zero, Player.Radius));
            }
            finally { Object.DestroyImmediate(go); }
        }

        [Test]
        public void PlacementRespectsPathsAndCorners()
        {
            var go = new GameObject("TestWorld2");
            try
            {
                var w = go.AddComponent<World>();
                w.Build(2);
                w.islands[Db.Home, Db.Home].owned = true; w.islands[Db.Home, Db.Home].ready = true;
                var o = World.IslandOrigin(Db.Home, Db.Home);
                Assert.IsTrue(w.CanPlace(o.x + 2, o.y + 2, 2, out _));
                Assert.IsFalse(w.CanPlace(o.x + 4, o.y + 2, 2, out _), "overlaps path column");
                Assert.IsFalse(w.CanPlace(o.x, o.y, 2, out _), "corner trimmed");
                Assert.IsFalse(w.CanPlace(o.x + 10, o.y + 2, 2, out _), "off island edge");
            }
            finally { Object.DestroyImmediate(go); }
        }
    }
}

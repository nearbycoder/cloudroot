using System;
using System.Collections.Generic;
using UnityEngine;

namespace Cloudroot
{
    /// <summary>XP, levels, skill points and learned skills.</summary>
    public class Progression
    {
        public int level = 1;
        public int xp;
        public int skillPoints;
        public readonly HashSet<string> learned = new HashSet<string>();

        public event Action<int> LeveledUp;      // new level
        public event Action<int> XpGained;       // amount
        public event Action<SkillDef> SkillLearned;

        public int XpToNext => Balance.XpToNext(level);
        public float XpFrac => Mathf.Clamp01(xp / (float)XpToNext);

        public bool Has(string skill) => learned.Contains(skill);

        public void AddXp(int amount)
        {
            if (amount <= 0) return;
            xp += amount;
            XpGained?.Invoke(amount);
            int guard = 0;
            while (xp >= XpToNext && guard++ < 100)
            {
                xp -= XpToNext;
                level++;
                skillPoints++;
                LeveledUp?.Invoke(level);
            }
        }

        public bool PrereqMet(SkillDef s)
        {
            if (s.tier <= 1) return true;
            foreach (var o in Db.SkillList)
                if (o.branch == s.branch && o.tier == s.tier - 1) return learned.Contains(o.id);
            return true;
        }

        public bool CanLearn(SkillDef s) => s != null && !learned.Contains(s.id) && skillPoints > 0 && PrereqMet(s);

        public bool Learn(string id)
        {
            if (!Db.Skills.TryGetValue(id, out var s) || !CanLearn(s)) return false;
            skillPoints--;
            learned.Add(id);
            SkillLearned?.Invoke(s);
            return true;
        }

        public void Grant(string id) { if (Db.Skills.ContainsKey(id)) learned.Add(id); }
    }
}

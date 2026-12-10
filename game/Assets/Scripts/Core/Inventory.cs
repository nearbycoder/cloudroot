using System;
using System.Collections.Generic;

namespace Cloudroot
{
    /// <summary>Simple counted inventory (no slots, no cap) — friendly on touch screens.</summary>
    public class Inventory
    {
        readonly Dictionary<string, int> counts = new Dictionary<string, int>();
        public event Action<string, int> Changed; // id, delta

        public int Get(string id) => counts.TryGetValue(id, out var n) ? n : 0;

        public void Add(string id, int n)
        {
            if (n == 0 || string.IsNullOrEmpty(id)) return;
            int v = Get(id) + n;
            if (v < 0) v = 0;
            counts[id] = v;
            Changed?.Invoke(id, n);
        }

        public bool Has(IList<Amount> cost, int mult = 1)
        {
            if (cost == null) return true;
            foreach (var a in cost) if (Get(a.id) < a.n * mult) return false;
            return true;
        }

        public bool TrySpend(IList<Amount> cost, int mult = 1)
        {
            if (!Has(cost, mult)) return false;
            foreach (var a in cost) Add(a.id, -a.n * mult);
            return true;
        }

        /// <summary>How many times the cost can be paid.</summary>
        public int MaxTimes(IList<Amount> cost)
        {
            int best = int.MaxValue;
            foreach (var a in cost) best = Math.Min(best, a.n <= 0 ? int.MaxValue : Get(a.id) / a.n);
            return best == int.MaxValue ? 0 : best;
        }

        public IEnumerable<KeyValuePair<string, int>> All()
        {
            foreach (var kv in counts) if (kv.Value > 0) yield return kv;
        }

        public void Clear() { counts.Clear(); }

        public List<KV> ToList()
        {
            var l = new List<KV>();
            foreach (var kv in counts) if (kv.Value > 0) l.Add(new KV { k = kv.Key, v = kv.Value });
            return l;
        }

        public void FromList(List<KV> l)
        {
            counts.Clear();
            if (l == null) return;
            foreach (var kv in l) counts[kv.k] = kv.v;
        }
    }

    [Serializable] public struct KV { public string k; public int v; }
}

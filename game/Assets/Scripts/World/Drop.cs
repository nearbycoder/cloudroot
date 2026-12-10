using System.Collections.Generic;
using UnityEngine;

namespace Cloudroot
{
    /// <summary>An item lying in the world. Pops out in an arc, bobs, then magnetizes to Sprig.</summary>
    public class Drop : MonoBehaviour
    {
        public static readonly List<Drop> All = new List<Drop>();
        public string item;
        public int count = 1;
        Vector3 start, target;
        float t, flightTime, arcHeight, age;
        bool landed, magnet;
        float magnetSpeed;
        Transform model;
        SpriteRenderer shadow;
        float spin, baseSize;

        public static Drop Spawn(string item, int count, Vector3 from, Vector3 target)
        {
            var go = new GameObject("Drop " + item);
            var d = go.AddComponent<Drop>();
            d.item = item; d.count = count;
            d.start = from; d.target = target;
            d.flightTime = Random.Range(0.42f, 0.55f);
            d.arcHeight = Random.Range(1.0f, 1.6f);
            go.transform.position = from;
            var def = Db.Item(item);
            var sr = Art.MakeSprite("item_" + item, go.transform, def != null ? def.color : Color.white);
            if (!Art.HasSprite("item_" + item)) { sr.sprite = Art.Blob(def != null ? def.color : Color.white); }
            d.model = sr.transform;
            d.baseSize = Art.HasSprite("item_" + item) ? (item == "glim" ? 0.42f : 0.5f) / Mathf.Max(0.01f, sr.sprite.bounds.size.x) : 0.4f;
            d.model.localScale = Vector3.one * d.baseSize;
            if (item == "glim" || item == "star_shard" || item == "ember_core" || item == "glowcap") SpriteFx.Glow(sr, 0.7f);
            d.shadow = Art.Shadow(go.transform, 0.36f);
            go.AddComponent<YSort>();
            d.spin = Random.Range(-1f, 1f) > 0 ? 1f : -1f;
            All.Add(d);
            return d;
        }

        void OnDestroy() { All.Remove(this); }

        void Update()
        {
            var g = Game.I;
            if (g == null || g.player == null) return;
            float dt = Time.deltaTime;
            age += dt;
            Vector3 pp = g.player.transform.position + Vector3.up * 0.35f;
            if (!landed)
            {
                t += dt;
                float k = Mathf.Clamp01(t / flightTime);
                Vector3 p = Vector3.Lerp(start, target, k);
                p.y = Mathf.Lerp(start.y, target.y, k) + Mathf.Sin(k * Mathf.PI) * arcHeight;
                transform.position = p;
                model.localRotation = Quaternion.Euler(0, 0, -spin * k * 360f);
                if (shadow) shadow.transform.position = new Vector3(p.x, 0.01f, p.z + 0.02f);
                if (k >= 1f) { landed = true; model.localRotation = Quaternion.identity; Fx.Puff(target, 3, new Color(1, 1, 1, 0.5f)); }
                return;
            }
            float radius = g.player.PickupRadius;
            float dist = Vector3.Distance(transform.position, pp);
            if (!magnet && (age > 0.45f && dist < radius || age > 25f)) { magnet = true; magnetSpeed = 3f; }
            if (magnet)
            {
                magnetSpeed += dt * 28f;
                transform.position = Vector3.MoveTowards(transform.position, pp, magnetSpeed * dt);
                model.localScale = Vector3.Lerp(model.localScale, Vector3.one * baseSize * 0.7f, dt * 6f);
                if (shadow) shadow.enabled = false;
                if (Vector3.Distance(transform.position, pp) < 0.3f) Collect();
                return;
            }
            // idle bob, and glims flip like coins
            float bob = Mathf.Abs(Mathf.Sin(age * 3.2f)) * 0.12f;
            transform.position = new Vector3(target.x, target.y + bob + 0.05f, target.z);
            if (shadow) shadow.transform.position = new Vector3(target.x, 0.01f, target.z + 0.02f);
            float flip = item == "glim" ? Mathf.Cos(age * 3.4f) : 1f;
            model.localScale = new Vector3(baseSize * (Mathf.Abs(flip) < 0.15f ? 0.15f * Mathf.Sign(flip + 1e-4f) : flip), baseSize, 1f);
        }

        void Collect()
        {
            Game.I.Collect(item, count, transform.position);
            Destroy(gameObject);
        }
    }
}

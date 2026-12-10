using System.Collections;
using UnityEngine;

namespace Cloudroot
{
    /// <summary>A harvestable thing (tree, rock, bush, crystal, chest) sitting on one tile.</summary>
    public class ResourceNode : MonoBehaviour
    {
        public NodeDef def;
        public Vector2Int tile;
        public Island island;
        public int hp, maxHp;
        public bool dead;
        Transform model;
        SpriteRenderer sprite;
        Renderer[] rends;
        Vector3 baseScale;
        float punch, shakeT, flashT;
        float swayPhase;

        public float BlockRadius => def.hit == HitKind.Plant ? 0.33f : 0.42f;
        public Vector3 Pos => transform.position;
        public float HpFrac => maxHp <= 0 ? 0 : hp / (float)maxHp;

        public void Init(NodeDef d, Vector2Int t, Island isl, int startHp, bool pop, System.Random rng)
        {
            def = d; tile = t; island = isl;
            maxHp = d.hp; hp = startHp > 0 ? startHp : d.hp;
            transform.position = World.TileCenter(t) + new Vector3(((float)rng.NextDouble() - 0.5f) * 0.12f, 0, ((float)rng.NextDouble() - 0.5f) * 0.12f);
            sprite = Art.MakeSprite(d.model, transform, d.chip);
            model = sprite.transform;
            float s = d.scale * (0.92f + (float)rng.NextDouble() * 0.16f);
            if (!Art.HasSprite(d.model)) s *= d.hit == HitKind.Wood ? 1.5f : 1f;
            bool flip = rng.NextDouble() < 0.5 && d.id != "chest";
            baseScale = new Vector3(flip ? -s : s, s, 1f);
            model.localScale = baseScale;
            swayPhase = (float)rng.NextDouble() * 10f;
            Art.Shadow(transform, d.hit == HitKind.Wood ? 1.0f : 0.8f);
            rends = new Renderer[] { sprite };
            if (Glows(d.id)) SpriteFx.Glow(sprite, 0.85f);
            if (Glows(d.id) && d.id != "crystal_frost") Glow2D.Add(transform, new Vector3(0, 0.5f, 0), 2.2f, d.chip, 0.6f);
            var ys = gameObject.AddComponent<YSort>(); ys.dynamicSort = false;
            if (pop) StartCoroutine(Fx.PopIn(model, 0.35f, (float)rng.NextDouble() * 0.15f, baseScale));
        }

        /// <summary>Is the ground point under the cursor over this node's sprite (as drawn on screen)?</summary>
        public bool HitBox(Vector3 p)
        {
            float w = 0.45f, h = 0.9f;
            if (sprite != null && sprite.sprite != null)
            {
                var b = sprite.sprite.bounds.size;
                w = Mathf.Max(0.4f, b.x * Mathf.Abs(baseScale.x) * 0.42f);
                h = Mathf.Max(0.7f, b.y * baseScale.y * 0.9f) * CameraRig.K;
            }
            float dz = p.z - Pos.z;
            return Mathf.Abs(p.x - Pos.x) < w && dz > -0.5f && dz < h;
        }

        static bool Glows(string id) => id == "glim_crystal" || id == "glowshroom" || id == "ember_vent" || id == "crystal_frost";

        public void Hit(int damage, Vector3 from, bool remote = false)
        {
            if (dead) return;
            hp -= damage;
            punch = 1f; shakeT = 0.22f; flashT = 0.07f;
            Vector3 dir = (Pos - from); dir.y = 0; dir.Normalize();
            Fx.Chips(Pos + Vector3.up * 0.45f - dir * 0.2f, def.chip, def.hit, remote ? 3 : 7);
            Sfx.Play(HitSfx(def.hit), Pos, 0.12f, remote ? 0.35f : 1f);
            if (!remote) Game.I.cam.Kick(dir * 0.06f);
            if (hp <= 0) Break(from, remote);
        }

        static string HitSfx(HitKind k)
        {
            switch (k)
            {
                case HitKind.Wood: return "hit_wood";
                case HitKind.Plant: return "hit_plant";
                case HitKind.Crystal: return "hit_crystal";
                case HitKind.Chest: return "chest_open";
                default: return "hit_stone";
            }
        }

        static string BreakSfx(HitKind k)
        {
            switch (k)
            {
                case HitKind.Wood: return "break_wood";
                case HitKind.Plant: return "break_plant";
                case HitKind.Crystal: return "break_crystal";
                case HitKind.Chest: return "chest_open";
                default: return "break_stone";
            }
        }

        void Break(Vector3 from, bool remote)
        {
            dead = true;
            Game.I.world.RemoveNode(this);
            Game.I.OnNodeHarvested(this, from, remote);
            Sfx.Play(BreakSfx(def.hit), Pos, 0.1f);
            Fx.Burst(Pos + Vector3.up * 0.5f, def.chip, 16, 4.5f);
            if (def.id == "chest") Fx.Sparkle(Pos + Vector3.up * 0.6f, new Color(1f, 0.85f, 0.3f), 24);
            StartCoroutine(Die());
        }

        IEnumerator Die()
        {
            var shadow = transform.Find("Shadow");
            if (shadow) shadow.gameObject.SetActive(false);
            float dir = Random.value < 0.5f ? -1f : 1f;
            for (float t = 0; t < 0.22f; t += Time.deltaTime)
            {
                float k = t / 0.22f;
                float sq = Mathf.Lerp(1.15f, 0f, k * k);
                model.localScale = new Vector3(baseScale.x * sq * (1f + k * 0.3f), baseScale.y * sq, 1f);
                model.localRotation = Quaternion.Euler(0, 0, dir * k * 25f);
                yield return null;
            }
            Destroy(gameObject);
        }

        void Update()
        {
            if (dead || model == null) return;
            // hit punch (squash & stretch) and shake
            if (punch > 0)
            {
                punch = Mathf.Max(0, punch - Time.deltaTime * 7f);
                float p = Mathf.Sin(punch * Mathf.PI) * punch;
                model.localScale = new Vector3(baseScale.x * (1 + p * 0.2f), baseScale.y * (1 - p * 0.18f), 1f);
            }
            else model.localScale = baseScale;
            if (shakeT > 0)
            {
                shakeT -= Time.deltaTime;
                float a = shakeT * 40f;
                model.localPosition = new Vector3(Mathf.Sin(Time.time * 90f) * 0.035f * a, 0, 0);
                model.localRotation = Quaternion.Euler(0, 0, Mathf.Sin(Time.time * 70f) * a * 1.2f);
            }
            else
            {
                model.localPosition = Vector3.zero;
                float s = 0f;
                if (def.hit == HitKind.Wood || def.hit == HitKind.Plant) s = Mathf.Sin(Time.time * 1.3f + swayPhase) * 1.6f; // gentle wind sway
                model.localRotation = Quaternion.Euler(0, 0, s);
            }
            if (flashT > 0)
            {
                flashT -= Time.deltaTime;
                SetFlash(flashT > 0);
            }
        }

        bool flashing;
        void SetFlash(bool on)
        {
            if (on == flashing) return;
            flashing = on;
            SpriteFx.Flash(rends, on ? 0.85f : 0f);
        }
    }
}

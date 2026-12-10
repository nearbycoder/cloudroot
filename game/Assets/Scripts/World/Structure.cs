using System.Collections.Generic;
using UnityEngine;

namespace Cloudroot
{
    /// <summary>A placed building. Handles its crafting queue and special behaviour (vault interest, drones, light).</summary>
    public class Structure : MonoBehaviour
    {
        public StructureDef def;
        public Vector2Int tile;   // min corner
        public Island island;
        public readonly List<string> queue = new List<string>();
        public float progress;    // seconds into current recipe
        public float timer;       // generic timer (vault, smoke)
        public Transform model;
        SpriteRenderer sprite;
        Glow2D lamp;
        Drone drone;
        float smokeT, idleT;
        Vector3 baseScale = Vector3.one;
        Vector3 SmokeOffset => def.id == "kiln" ? new Vector3(0.45f, 2.1f, 0) : def.id == "cookpot" ? new Vector3(0, 1.3f, 0) : new Vector3(0.4f, 1.8f, 0);
        public static readonly List<Structure> All = new List<Structure>();

        public Vector3 Center
        {
            get
            {
                var a = World.TileCenter(tile);
                float o = (def.size - 1) * 0.5f;
                return a + new Vector3(o, 0, o);
            }
        }

        /// <summary>World point just above the top of the building's (trimmed) sprite, for interact prompts.</summary>
        public Vector3 LabelAnchor
        {
            get
            {
                float h = sprite != null && sprite.sprite != null ? sprite.sprite.bounds.max.y * baseScale.y : def.size;
                float front = model != null ? model.localPosition.z : 0f;
                return transform.position + new Vector3(0, h + 0.4f, front);
            }
        }

        public bool Busy => queue.Count > 0;
        public RecipeDef Current => queue.Count > 0 ? Db.Recipes.Find(r => r.id == queue[0]) : null;
        public float CurrentFrac { get { var r = Current; return r == null ? 0 : Mathf.Clamp01(progress / RecipeTime(r)); } }

        public void Init(StructureDef d, Vector2Int t, Island isl, bool animate)
        {
            def = d; tile = t; island = isl;
            transform.position = Center;
            name = d.name;
            sprite = Art.MakeSprite(d.model, transform, new Color(0.8f, 0.55f, 0.4f));
            model = sprite.transform;
            if (!Art.HasSprite(d.model)) model.localScale = Vector3.one * d.size * 1.2f;
            baseScale = model.localScale;
            // 3/4 view: the facade stands on the front (south) edge of the footprint
            float front = -d.size * 0.5f + (d.size > 1 ? 0.3f : 0f);
            model.localPosition = new Vector3(0, 0, front);
            var sh = Art.Shadow(transform, d.size * 1.0f, d.size * 0.5f);
            sh.transform.localPosition = new Vector3(0, 0.01f, front + 0.25f);
            if (d.id == "beacon" || d.id == "star_shrine") SpriteFx.Glow(sprite, 0.35f);
            if (d.light > 0 || d.id == "kiln" || d.id == "cookpot" || d.id == "beacon")
            {
                bool lantern = d.id == "lantern";
                Color c = lantern ? new Color(1f, 0.78f, 0.45f) : d.id == "beacon" ? new Color(0.55f, 0.95f, 1f) : new Color(1f, 0.55f, 0.25f);
                float r = d.light > 0 ? d.light * 1.25f : d.id == "beacon" ? 9f : 3.2f;
                lamp = Glow2D.Add(transform, new Vector3(0, lantern ? 1.3f : 0.6f, 0), r, c, 0f);
            }
            var ys = gameObject.AddComponent<YSort>(); ys.dynamicSort = false; ys.bias = front;
            if (d.id == "drone_hut")
            {
                var dgo = new GameObject("Drone");
                drone = dgo.AddComponent<Drone>();
                drone.Init(this);
            }
            All.Add(this);
            if (animate) StartCoroutine(Fx.PopIn(model, 0.5f, 0f, baseScale));
        }

        void OnDestroy() { All.Remove(this); if (drone) Destroy(drone.gameObject); }

        /// <summary>Footprint or facade under the cursor's ground point.</summary>
        public bool HitBox(Vector3 p)
        {
            var c = Center; float half = def.size * 0.5f;
            if (Mathf.Abs(p.x - c.x) > half + 0.1f) return false;
            float h = sprite != null && sprite.sprite != null ? sprite.sprite.bounds.size.y * model.localScale.y : def.size;
            float front = c.z - half;
            return p.z > front - 0.3f && p.z < front + Mathf.Max(def.size, h * 0.92f * CameraRig.K);
        }

        public float RecipeTime(RecipeDef r)
        {
            float t = r.time;
            if (Game.I.prog.Has("quick_fire")) t *= 0.6f;
            return t;
        }

        public int Enqueue(RecipeDef r, int times)
        {
            int done = 0;
            for (int i = 0; i < times; i++)
            {
                if (queue.Count >= 99) break;
                if (!Game.I.inv.TrySpend(r.inputs)) break;
                queue.Add(r.id);
                done++;
            }
            return done;
        }

        public void CancelAll()
        {
            foreach (var id in queue)
            {
                var r = Db.Recipes.Find(x => x.id == id);
                if (r != null) foreach (var a in r.inputs) Game.I.inv.Add(a.id, a.n);
            }
            queue.Clear(); progress = 0;
        }

        public int QueuedOf(RecipeDef r) { int c = 0; foreach (var q in queue) if (q == r.id) c++; return c; }

        void Update()
        {
            var g = Game.I;
            if (g == null || g.state != GameState.Playing) return;
            float dt = Time.deltaTime;
            var r = Current;
            if (r != null)
            {
                progress += dt;
                smokeT -= dt;
                if (smokeT <= 0) { smokeT = 0.35f; Fx.Smoke(Center + SmokeOffset, def.id == "kiln" ? new Color(0.85f, 0.85f, 0.9f, 0.6f) : new Color(1, 1, 1, 0.45f)); }
                idleT += dt * 9f;
                model.localScale = new Vector3(baseScale.x * (1f + Mathf.Sin(idleT) * 0.02f), baseScale.y * (1f - Mathf.Sin(idleT) * 0.025f), 1f);
                if (progress >= RecipeTime(r))
                {
                    progress = 0;
                    queue.RemoveAt(0);
                    g.OnCraftComplete(this, r);
                }
            }
            else model.localScale = Vector3.Lerp(model.localScale, baseScale, dt * 8f);

            if (lamp != null)
                lamp.intensity = def.id == "lantern" ? 1.1f : def.id == "beacon" ? 1.2f : (r != null ? 0.9f : 0f);

            if (def.id == "vault")
            {
                timer += dt;
                if (timer >= 10f)
                {
                    timer -= 10f;
                    int held = g.inv.Get("glim");
                    int perMin = Mathf.Min(Balance.VaultCapPerMin, Balance.VaultBasePerMin + Mathf.RoundToInt(held * Balance.VaultInterestPerMin));
                    int gain = Mathf.Max(1, perMin / 6);
                    g.GainGlims(gain, Center + Vector3.up * 1.6f, false);
                }
            }
        }
    }
}

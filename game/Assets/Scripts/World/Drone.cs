using System.Collections.Generic;
using UnityEngine;

namespace Cloudroot
{
    /// <summary>Little flying helper that harvests nodes near its hut and sends loot straight to the bag.</summary>
    public class Drone : MonoBehaviour
    {
        Structure hut;
        ResourceNode target;
        Transform model, prop;
        SpriteRenderer shadow;
        float faceSign = 1f;
        float hitT, retargetT, bob;
        Vector3 vel;
        const float Range = 18f;

        public void Init(Structure h)
        {
            hut = h;
            transform.position = h.Center + Vector3.up * 2f;
            model = Art.MakeSprite("drone", transform, new Color(0.6f, 0.85f, 0.5f)).transform;
            model.localScale = Vector3.one;
            shadow = Art.Shadow(transform, 0.5f);
            gameObject.AddComponent<YSort>();
            bob = Random.value * 10f;
        }

        static Transform FindDeep(Transform t, string n)
        {
            foreach (Transform c in t) { if (c.name.StartsWith(n)) return c; var r = FindDeep(c, n); if (r) return r; }
            return null;
        }

        void Update()
        {
            var g = Game.I;
            if (g == null || g.state != GameState.Playing || hut == null) return;
            float dt = Time.deltaTime;
            bob += dt;
            if (shadow) shadow.transform.position = new Vector3(transform.position.x, 0.01f, transform.position.z + 0.02f);
            retargetT -= dt;
            if (target == null || target.dead || retargetT <= 0)
            {
                retargetT = 2f;
                target = FindTarget();
            }
            Vector3 goal = target != null ? target.Pos + Vector3.up * 1.6f : hut.Center + new Vector3(Mathf.Sin(bob * 0.7f) * 1.5f, 2.2f, Mathf.Cos(bob * 0.7f) * 1.5f);
            Vector3 to = goal - transform.position;
            vel = Vector3.Lerp(vel, to.normalized * Mathf.Min(6f, to.magnitude * 3f), dt * 3f);
            transform.position += vel * dt + Vector3.up * Mathf.Sin(bob * 4f) * 0.004f;
            if (Mathf.Abs(vel.x) > 0.2f) faceSign = Mathf.Sign(vel.x);
            model.localRotation = Quaternion.Euler(0, 0, -Mathf.Clamp(vel.x * 4f, -14f, 14f));
            if (target != null && to.magnitude < 0.5f)
            {
                hitT -= dt * (g.prog.Has("master_crafter") ? 2f : 1f);
                if (hitT <= 0)
                {
                    hitT = Balance.DroneHitInterval;
                    model.localScale = new Vector3(faceSign * 1.25f, 0.8f, 1f);
                    target.Hit(Balance.DroneDamage, transform.position, true);
                }
            }
            model.localScale = Vector3.Lerp(model.localScale, new Vector3(faceSign, 1f, 1f), dt * 10f);
        }

        ResourceNode FindTarget()
        {
            ResourceNode best = null; float bd = Range * Range;
            foreach (var n in Game.I.world.nodes)
            {
                if (n.dead || n.def.id == "chest" || n.def.rare) continue;
                if (Drone.Claimed(n, this)) continue;
                float d = (n.Pos - hut.Center).sqrMagnitude;
                if (d < bd) { bd = d; best = n; }
            }
            return best;
        }

        static readonly List<Drone> drones = new List<Drone>();
        void OnEnable() { drones.Add(this); }
        void OnDisable() { drones.Remove(this); }
        static bool Claimed(ResourceNode n, Drone self) { foreach (var d in drones) if (d != self && d.target == n) return true; return false; }
    }
}

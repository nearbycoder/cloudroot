using System.Collections.Generic;
using UnityEngine;

namespace Cloudroot
{
    /// <summary>Night-time shadow blob. Chases Sprig, nibbles hearts, drops Gloom.</summary>
    public class Gloomling : MonoBehaviour
    {
        public static readonly List<Gloomling> All = new List<Gloomling>();
        public int hp, maxHp;
        public Island island;
        Transform model;
        SpriteRenderer sprite;
        float faceSign = 1f;
        Vector3 wander;
        float wanderT, hurtT, attackCd, hop, spawnT;
        bool dying;
        public Vector3 Pos => transform.position;

        public void Init(Island isl, Vector3 pos)
        {
            island = isl;
            maxHp = hp = 4 + isl.ring * 3;
            transform.position = pos;
            sprite = Art.MakeSprite("gloomling", transform, new Color(0.17f, 0.11f, 0.23f));
            SpriteFx.Glow(sprite, 0.45f);
            model = sprite.transform;
            Art.Shadow(transform, 0.6f);
            gameObject.AddComponent<YSort>();
            StartCoroutine(Fx.PopIn(model, 0.4f, 0f));
            Fx.Puff(pos + Vector3.up * 0.3f, 10, new Color(0.35f, 0.2f, 0.45f, 0.8f));
            Sfx.Play("enemy_spawn", pos, 0.15f);
            All.Add(this);
        }

        void OnDestroy() { All.Remove(this); }

        public void Hit(int dmg, Vector3 from)
        {
            if (dying) return;
            hp -= dmg;
            hurtT = 0.25f;
            SpriteFx.Flash(new Renderer[] { sprite }, 0.9f);
            Vector3 k = (Pos - from); k.y = 0; k.Normalize();
            transform.position = Game.I.world.Move(transform.position, k * 0.6f, 0.3f);
            Fx.Burst(Pos + Vector3.up * 0.4f, new Color(0.5f, 0.25f, 0.65f), 8, 3f);
            Sfx.Play("enemy_hit", Pos, 0.15f);
            if (hp <= 0) Die(true);
        }

        public void Die(bool killed)
        {
            if (dying) return;
            dying = true;
            Fx.Puff(Pos + Vector3.up * 0.3f, 16, new Color(0.35f, 0.2f, 0.45f, 0.9f));
            Sfx.Play("enemy_die", Pos, 0.1f);
            if (killed) Game.I.OnEnemyKilled(this);
            Destroy(gameObject);
        }

        void Update()
        {
            var g = Game.I;
            if (g == null || g.state != GameState.Playing || dying) return;
            float dt = Time.deltaTime;
            spawnT += dt;
            if (!g.dayNight.IsNight && spawnT > 2f) { Die(false); return; }
            var p = g.player;
            Vector3 to = p.transform.position - Pos; to.y = 0;
            float dist = to.magnitude;
            Vector3 move;
            bool chasing = dist < 6.5f && !p.dead && !g.IsLit(Pos);
            if (chasing) move = to.normalized * 2.1f;
            else
            {
                wanderT -= dt;
                if (wanderT <= 0) { wanderT = Random.Range(1.5f, 3f); wander = new Vector3(Random.Range(-1f, 1f), 0, Random.Range(-1f, 1f)).normalized * 0.8f; }
                move = wander;
                if (g.IsLit(Pos)) { var away = Pos - g.NearestLight(Pos); away.y = 0; move = away.normalized * 1.6f; }
            }
            if (hurtT > 0) { hurtT -= dt; move *= 0.2f; if (hurtT <= 0.15f) SpriteFx.Flash(new Renderer[] { sprite }, 0f); }
            transform.position = g.world.Move(Pos, move * dt, 0.3f);
            hop += dt * (chasing ? 9f : 5f);
            float h = Mathf.Abs(Mathf.Sin(hop)) * 0.18f;
            model.localPosition = new Vector3(0, h, 0);
            if (Mathf.Abs(move.x) > 0.1f) faceSign = Mathf.Sign(move.x);
            float sq = (0.18f - h) * 0.6f;
            model.localScale = new Vector3(faceSign * (1 + sq), 1 - sq, 1f) * (hurtT > 0 ? 1.15f : 1f);
            attackCd -= dt;
            if (chasing && dist < 0.75f && attackCd <= 0)
            {
                attackCd = 1.1f;
                p.Hurt(1, Pos);
            }
        }
    }
}

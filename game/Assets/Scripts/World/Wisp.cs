using System.Collections.Generic;
using UnityEngine;

namespace Cloudroot
{
    /// <summary>A friendly spirit with a wish. Bring it what it asks for to earn a reward.</summary>
    public class Wisp : MonoBehaviour
    {
        public static readonly List<Wisp> All = new List<Wisp>();
        public Island island;
        public string item;
        public int count;
        public int reward;
        Transform model;
        float t;
        public Vector3 Pos => transform.position;

        public void Init(Island isl, Vector3 pos, string item, int count, int reward)
        {
            island = isl; this.item = item; this.count = count; this.reward = reward;
            transform.position = pos;
            var sr = Art.MakeSprite("wisp", transform, new Color(0.62f, 0.94f, 1f));
            SpriteFx.Glow(sr, 1f);
            model = sr.transform;
            Art.Shadow(transform, 0.5f);
            Glow2D.Add(transform, Vector3.up * 0.5f, 2.6f, new Color(0.6f, 0.95f, 1f), 0.9f);
            gameObject.AddComponent<YSort>();
            t = Random.value * 10f;
            All.Add(this);
            StartCoroutine(Fx.PopIn(model, 0.5f, 0.3f));
        }

        void OnDestroy() { All.Remove(this); }

        void Update()
        {
            t += Time.deltaTime;
            if (model) model.localPosition = new Vector3(0, 0.2f + Mathf.Sin(t * 2f) * 0.1f, 0);
            var p = Game.I != null ? Game.I.player : null;
            if (p != null && model)
            {
                float dx = p.transform.position.x - Pos.x;
                float s = Mathf.Abs(model.localScale.y);   // y is never flipped, so it holds the true size
                if (Mathf.Abs(dx) > 0.3f) model.localScale = new Vector3(Mathf.MoveTowards(model.localScale.x, Mathf.Sign(dx) * s, Time.deltaTime * 8f), model.localScale.y, 1f);
                model.localRotation = Quaternion.Euler(0, 0, Mathf.Sin(t * 1.3f) * 4f);
            }
        }

        public void Vanish()
        {
            Fx.Sparkle(Pos + Vector3.up * 0.6f, new Color(0.6f, 0.95f, 1f), 30);
            Destroy(gameObject);
        }
    }
}

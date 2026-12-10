using UnityEngine;

namespace Cloudroot
{
    /// <summary>Keeps every child SpriteRenderer sorted by this object's ground z.</summary>
    public class YSort : MonoBehaviour
    {
        public bool dynamicSort = true;
        public float bias;
        SpriteRenderer[] rends;
        int[] locals;
        int lastOrder = int.MinValue;

        public void Collect()
        {
            if (rends != null)
                for (int i = 0; i < rends.Length; i++) if (rends[i] && !Depth.IsAbsolute(locals[i])) rends[i].sortingOrder = locals[i];
            rends = GetComponentsInChildren<SpriteRenderer>(true);
            locals = new int[rends.Length];
            for (int i = 0; i < rends.Length; i++) locals[i] = rends[i].sortingOrder;
            lastOrder = int.MinValue;
            Apply();
        }

        void Start() { if (rends == null) Collect(); }

        void LateUpdate() { if (dynamicSort) Apply(); }

        public void Apply()
        {
            if (rends == null) return;
            int o = Depth.Of(transform.position.z + bias);
            if (o == lastOrder) return;
            lastOrder = o;
            for (int i = 0; i < rends.Length; i++)
            {
                if (rends[i] == null || Depth.IsAbsolute(locals[i])) continue;
                rends[i].sortingOrder = o + locals[i];
            }
        }
    }
}

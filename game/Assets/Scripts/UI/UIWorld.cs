using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace Cloudroot
{
    public partial class UIRoot
    {
        // pools of world labels
        readonly Dictionary<Island, VisualElement> priceTags = new Dictionary<Island, VisualElement>();
        readonly Dictionary<Structure, VisualElement> bubbles = new Dictionary<Structure, VisualElement>();
        readonly Dictionary<Wisp, VisualElement> wishBubbles = new Dictionary<Wisp, VisualElement>();
        readonly List<VisualElement> hpBars = new List<VisualElement>();
        VisualElement promptEl; Label promptLabel;
        VisualElement targetRing;

        class FloatEntry { public VisualElement el; public Vector3 pos; public float t, life; }
        readonly List<FloatEntry> floats = new List<FloatEntry>();

        void BuildWorldLayer()
        {
            promptEl = E("wlabel prompt row", worldLayer);
            promptLabel = L("", null, promptEl);
            promptEl.style.display = DisplayStyle.None;
        }

        bool ToPanel(Vector3 world, out Vector2 p)
        {
            p = default;
            var sp = Game.I.cam.WorldToScreen(world);
            p = RuntimePanelUtils.ScreenToPanel(root.panel, new Vector2(sp.x, Screen.height - sp.y));
            return true;
        }

        void Place(VisualElement e, Vector3 world)
        {
            if (ToPanel(world, out var p)) { e.style.left = p.x; e.style.top = p.y; e.style.visibility = Visibility.Visible; }
            else e.style.visibility = Visibility.Hidden;
        }

        void UpdateWorldLabels()
        {
            var g = Game.I;
            if (root.panel == null || g.cam == null) return;
            bool playing = g.state == GameState.Playing || g.state == GameState.Paused;
            UpdateFloats();
            if (!playing) return;

            // price tags on purchasable ghost islands
            foreach (var isl in g.world.islands)
            {
                bool show = g.world.IsPurchasable(isl);
                priceTags.TryGetValue(isl, out var tag);
                if (!show) { if (tag != null) { tag.RemoveFromHierarchy(); priceTags.Remove(isl); } continue; }
                if (tag == null)
                {
                    var target = isl;
                    tag = new Button(() => { Sfx.Play("ui_click"); Game.I.BuyIsland(target); });
                    tag.AddToClassList("wlabel"); tag.AddToClassList("price-tag");
                    Icon("glim", "icon-m", tag);
                    var t = L("", "t", tag); t.name = "cost";
                    var h = L("", "raise-hint", tag); h.name = "hint";
                    worldLayer.Add(tag);
                    priceTags[isl] = tag;
                }
                int cost = g.IslandCost(isl);
                bool can = g.inv.Get("glim") >= cost;
                tag.Q<Label>("cost").text = cost.ToString("N0");
                tag.Q<Label>("hint").text = can ? "Raise!" : "";
                tag.EnableInClassList("afford", can);
                tag.EnableInClassList("cant", !can);
                float bob = Mathf.Sin(Time.unscaledTime * 2f + isl.ix) * 0.15f;
                Place(tag, isl.Center + new Vector3(0, -0.6f + bob, -1.5f));
                if (can) g.ShowTip("canbuy", "You can afford a new island! Choose a price tag on the Sky Map.");
            }

            // structure bubbles (current craft + progress)
            foreach (var s in Structure.All)
            {
                bubbles.TryGetValue(s, out var b);
                var cur = s.Current;
                if (cur == null) { if (b != null) b.style.display = DisplayStyle.None; continue; }
                if (b == null)
                {
                    b = E("wlabel bubble col", worldLayer);
                    var top = E("row", b);
                    var ic = E("icon icon-s", top); ic.name = "ic";
                    var ql = L("", "t-tiny", top); ql.name = "q"; ql.style.marginLeft = 4;
                    var pb = E("pbar", b); pb.style.width = 54; pb.style.height = 8;
                    var pf = E("pbar-fill", pb); pf.name = "pf";
                    bubbles[s] = b;
                }
                b.style.display = DisplayStyle.Flex;
                b.Q("ic").style.backgroundImage = new StyleBackground(Art.Icon(cur.output));
                b.Q<Label>("q").text = s.queue.Count > 1 ? "x" + s.queue.Count : "";
                b.Q("pf").style.width = new Length(s.CurrentFrac * 100f, LengthUnit.Percent);
                Place(b, s.Center + Vector3.up * (s.def.size > 1 ? 2.6f : 1.8f));
            }
            var deadS = new List<Structure>();
            foreach (var kv in bubbles) if (kv.Key == null) { kv.Value.RemoveFromHierarchy(); deadS.Add(kv.Key); }
            foreach (var k in deadS) bubbles.Remove(k);

            // wisp wish bubbles
            foreach (var w in Wisp.All)
            {
                if (w == null) continue;
                if (!wishBubbles.TryGetValue(w, out var b))
                {
                    var wisp = w;
                    var btn = new Button(() => Game.I.TalkToWisp(wisp));
                    btn.AddToClassList("wlabel"); btn.AddToClassList("bubble");
                    Icon(w.item, "icon-m", btn);
                    var l = L("", "t-small", btn); l.name = "n";
                    worldLayer.Add(btn);
                    wishBubbles[w] = b = btn;
                }
                int have = g.inv.Get(w.item);
                b.Q<Label>("n").text = $"{Mathf.Min(have, w.count)}/{w.count}";
                b.EnableInClassList("ok", have >= w.count);
                Place(b, w.Pos + Vector3.up * 1.7f);
            }
            var deadW = new List<Wisp>();
            foreach (var kv in wishBubbles) if (kv.Key == null) { kv.Value.RemoveFromHierarchy(); deadW.Add(kv.Key); }
            foreach (var k in deadW) wishBubbles.Remove(k);

            // hp bars on damaged nodes near the player
            int used = 0;
            Vector3 pp = g.player.transform.position;
            foreach (var n in g.world.nodes)
            {
                if (n.dead || n.hp >= n.maxHp || n.def.id == "chest") continue;
                if ((n.Pos - pp).sqrMagnitude > 64f) continue;
                if (used >= hpBars.Count) { var hb = E("wlabel hpbar", worldLayer); E("hpbar-fill", hb); hpBars.Add(hb); }
                var bar = hpBars[used++];
                bar.style.display = DisplayStyle.Flex;
                bar[0].style.width = new Length(n.HpFrac * 100f, LengthUnit.Percent);
                Place(bar, n.Pos + Vector3.up * (n.def.hit == HitKind.Wood ? 2.7f : 1.3f));
            }
            for (int i = used; i < hpBars.Count; i++) hpBars[i].style.display = DisplayStyle.None;

            // interact prompt
            var near = g.state == GameState.Playing && !PanelOpen && !IsPlacing ? g.NearestInteractable(pp) : null;
            if (near != null && (!touchMode || UsingGamepad))
            {
                promptEl.style.display = DisplayStyle.Flex;
                string key = UsingGamepad ? "" : "E  ";
                if (near is Structure ns) { promptLabel.text = key + "Use " + ns.def.name; Place(promptEl, ns.LabelAnchor); }
                else if (near is Wisp nw) { promptLabel.text = key + (g.inv.Get(nw.item) >= nw.count ? "Grant wish" : "Talk"); Place(promptEl, nw.Pos + Vector3.up * 2.4f); }
            }
            else promptEl.style.display = DisplayStyle.None;
            if (touchMode && interactBtn != null)
            {
                interactBtn.style.display = near != null ? DisplayStyle.Flex : DisplayStyle.None;
                if (near is Structure ns2) interactLabel.text = "Use";
                else if (near is Wisp) interactLabel.text = "Wish";
            }
        }

        public void FloatText(Vector3 pos, string text, Color c, string icon, float scale)
        {
            if (root == null || Game.I.state == GameState.Title) return;
            if (floats.Count > 40) { floats[0].el.RemoveFromHierarchy(); floats.RemoveAt(0); }
            var el = E("ftext", worldLayer);
            if (!string.IsNullOrEmpty(icon)) Icon(icon, "icon-s", el).style.marginRight = 2;
            var l = L(text, null, el);
            l.style.color = c;
            el.style.fontSize = 26 * scale;
            floats.Add(new FloatEntry { el = el, pos = pos + new Vector3(Random.Range(-0.2f, 0.2f), 0, 0), t = 0, life = 1.0f });
        }

        void UpdateFloats()
        {
            float dt = Time.unscaledDeltaTime;
            for (int i = floats.Count - 1; i >= 0; i--)
            {
                var f = floats[i];
                f.t += dt;
                float k = f.t / f.life;
                Place(f.el, f.pos + Vector3.up * (Ease.OutCubic(Mathf.Min(1, k * 1.4f)) * 1.1f));
                f.el.style.opacity = k < 0.7f ? 1f : 1f - (k - 0.7f) / 0.3f;
                float s = k < 0.15f ? Mathf.Lerp(0.5f, 1.15f, k / 0.15f) : Mathf.Lerp(1.15f, 1f, Mathf.Min(1, (k - 0.15f) * 5));
                f.el.style.scale = new Scale(new Vector3(s, s, 1));
                if (k >= 1f) { f.el.RemoveFromHierarchy(); floats.RemoveAt(i); }
            }
        }

        // ---------------- touch controls ----------------
        VisualElement joyBase, joyKnob, actionBtn, interactBtn, eatBtn, dashBtn, actionIcon;
        Label interactLabel, eatCount;
        int joyPointer = -1;
        Vector2 joyCenter;

        void BuildTouch()
        {
            joyBase = E("joy-base", touchLayer, true);
            joyBase.style.left = 70; joyBase.style.bottom = 70;
            joyKnob = E("joy-knob", joyBase);
            // a bigger invisible capture zone on the left third of the screen
            var zone = E(null, touchLayer, true);
            zone.style.position = Position.Absolute; zone.style.left = 0; zone.style.bottom = 0; zone.style.width = new Length(40, LengthUnit.Percent); zone.style.height = new Length(60, LengthUnit.Percent);
            zone.SendToBack();
            zone.RegisterCallback<PointerDownEvent>(e => { joyPointer = e.pointerId; zone.CapturePointer(e.pointerId); MoveJoyBase(e.localPosition, zone); UpdateJoy(e.position); });
            zone.RegisterCallback<PointerMoveEvent>(e => { if (e.pointerId == joyPointer) UpdateJoy(e.position); });
            zone.RegisterCallback<PointerUpEvent>(e => { if (e.pointerId == joyPointer) { joyPointer = -1; zone.ReleasePointer(e.pointerId); DeviceInput.TouchMove = Vector2.zero; joyKnob.style.left = 55; joyKnob.style.top = 55; } });

            actionBtn = TouchButton(176, 64, 64, null);
            actionIcon = Icon("tool_twig", "icon-xl", actionBtn);
            actionBtn.RegisterCallback<PointerDownEvent>(e => { DeviceInput.TouchAction = true; actionBtn.CapturePointer(e.pointerId); });
            actionBtn.RegisterCallback<PointerUpEvent>(e => { DeviceInput.TouchAction = false; actionBtn.ReleasePointer(e.pointerId); });
            actionBtn.RegisterCallback<PointerCancelEvent>(e => DeviceInput.TouchAction = false);

            interactBtn = TouchButton(110, 64 + 186, 96, null);
            interactLabel = L("Use", "t-big", interactBtn);
            interactBtn.RegisterCallback<PointerDownEvent>(e => DeviceInput.TouchInteract = true);

            eatBtn = TouchButton(96, 64 + 20, 64 + 190, null);
            Icon("berry", "icon-m", eatBtn);
            eatCount = L("", "slot-count", eatBtn);
            eatBtn.RegisterCallback<PointerDownEvent>(e => DeviceInput.TouchEat = true);

            dashBtn = TouchButton(90, 64 + 200, 64 + 168, null);
            L("Dash", "t-small", dashBtn);
            dashBtn.RegisterCallback<PointerDownEvent>(e => DeviceInput.TouchDash = true);
        }

        VisualElement TouchButton(float size, float bottom, float right, string text)
        {
            var b = E("touch-btn", touchLayer, true);
            b.style.width = size; b.style.height = size; b.style.bottom = bottom; b.style.right = right;
            return b;
        }

        void MoveJoyBase(Vector2 local, VisualElement zone)
        {
            // re-center the joystick under the finger for comfort
            joyBase.style.left = local.x - 100;
            joyBase.style.bottom = zone.resolvedStyle.height - local.y - 100;
            joyCenter = Vector2.zero;
        }

        void UpdateJoy(Vector2 panelPos)
        {
            var c = joyBase.worldBound.center;
            Vector2 d = panelPos - c;
            float max = 80f;
            Vector2 cl = Vector2.ClampMagnitude(d, max);
            joyKnob.style.left = 55 + cl.x; joyKnob.style.top = 55 + cl.y;
            Vector2 v = cl / max;
            DeviceInput.TouchMove = new Vector2(v.x, -v.y);
        }

        string lastToolIcon;
        void UpdateTouch()
        {
            var g = Game.I;
            string ti = Db.Tool(g.player.toolTier).id;
            if (ti != lastToolIcon) { lastToolIcon = ti; actionIcon.style.backgroundImage = new StyleBackground(Art.Icon(ti)); }
            dashBtn.style.display = g.prog.Has("sky_dash") ? DisplayStyle.Flex : DisplayStyle.None;
            var f = g.BestFood();
            eatBtn.style.display = f != null ? DisplayStyle.Flex : DisplayStyle.None;
            if (f != null) { eatBtn[0].style.backgroundImage = new StyleBackground(Art.Icon(f)); eatCount.text = g.inv.Get(f).ToString(); }
            actionBtn.style.scale = new Scale(Vector3.one * (g.player.target != null ? 1.06f + Mathf.Sin(Time.unscaledTime * 8f) * 0.03f : 1f));
        }
    }
}

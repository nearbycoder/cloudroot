using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;

namespace Cloudroot
{
    /// <summary>All UI, built in code with UI Toolkit. HUD lives here; panels in UIPanels.cs; world labels in UIWorld.cs.</summary>
    [DefaultExecutionOrder(-10)] // Route menu presses before Player reads this frame.
    public partial class UIRoot : MonoBehaviour
    {
        UIDocument doc;
        PanelSettings ps;
        public VisualElement root;
        VisualElement hud, modalLayer, worldLayer, titleLayer, touchLayer, bannerBox, toastBox, feedBox, damageOverlay;
        VisualElement heartsRow, energyFill, xpFill, objectiveCard, menuRow;
        Label skillBadge;
        Label lvLabel, glimLabel, clockLabel, objText, objHint, objProg, xpLabel;
        VisualElement glimPill;
        public bool touchMode;
        int shownGlims = -1;
        float glimPop;
        Texture2D heartFull, heartHalf, heartEmpty, bolt;

        public bool PanelOpen => openPanel != null;
        int menuInputFrame = -1;
        public bool BlocksGameplay => PanelOpen || Game.I.state != GameState.Playing || menuInputFrame == Time.frameCount;

        // ---------------- element helpers ----------------
        public static VisualElement E(string cls = null, VisualElement parent = null, bool pick = false)
        {
            var e = new VisualElement();
            if (!string.IsNullOrEmpty(cls)) foreach (var c in cls.Split(' ')) if (c.Length > 0) e.AddToClassList(c);
            e.pickingMode = pick ? PickingMode.Position : PickingMode.Ignore;
            parent?.Add(e);
            return e;
        }

        public static Label L(string text, string cls = null, VisualElement parent = null)
        {
            var l = new Label(text);
            if (!string.IsNullOrEmpty(cls)) foreach (var c in cls.Split(' ')) if (c.Length > 0) l.AddToClassList(c);
            l.pickingMode = PickingMode.Ignore;
            parent?.Add(l);
            return l;
        }

        public static Button B(string text, string cls, Action onClick, VisualElement parent = null)
        {
            var b = new Button { text = text };
            BindChoice(b, () => { Sfx.Play("ui_click", null, 0.05f, 0.7f); onClick?.Invoke(); });
            b.AddToClassList("btn");
            if (!string.IsNullOrEmpty(cls)) foreach (var c in cls.Split(' ')) if (c.Length > 0) b.AddToClassList(c);
            parent?.Add(b);
            return b;
        }

        public static VisualElement Icon(string id, string size = "icon-m", VisualElement parent = null)
        {
            var e = E("icon " + size, parent);
            var t = Art.Icon(id);
            if (t != null) e.style.backgroundImage = new StyleBackground(t);
            return e;
        }

        public static VisualElement IconTex(Texture2D t, string size, VisualElement parent)
        {
            var e = E("icon " + size, parent);
            if (t != null) e.style.backgroundImage = new StyleBackground(t);
            return e;
        }

        // ---------------- setup ----------------
        public static UIRoot Create(Transform parent, bool touch)
        {
            var go = new GameObject("UI");
            go.transform.SetParent(parent, false);
            var ui = go.AddComponent<UIRoot>();
            ui.Init(touch);
            return ui;
        }

        void Init(bool touch)
        {
            touchMode = wantTouch = touch;
            ps = ScriptableObject.CreateInstance<PanelSettings>();
            ps.scaleMode = PanelScaleMode.ScaleWithScreenSize;
            FitWindow();
            ps.screenMatchMode = PanelScreenMatchMode.MatchWidthOrHeight;
            ps.match = 1f;
            ps.sortingOrder = 10;
            ps.clearColor = false;
            doc = gameObject.AddComponent<UIDocument>();
            doc.panelSettings = ps;
            root = doc.rootVisualElement;
            root.pickingMode = PickingMode.Ignore;
            var ss = Resources.Load<StyleSheet>("UI/Cloudroot");
            if (ss != null) root.styleSheets.Add(ss);
            root.AddToClassList("root");
            var font = Art.Lib.font != null ? Art.Lib.font : Resources.Load<Font>("Fonts/Fredoka-SemiBold");
            if (font != null) root.style.unityFontDefinition = new StyleFontDefinition(FontDefinition.FromFont(font));

            heartFull = Art.IconOrNull("ui_heart") ?? Glyphs.Heart(1f);
            heartHalf = Art.IconOrNull("ui_heart_half") ?? Glyphs.Heart(0.5f);
            heartEmpty = Art.IconOrNull("ui_heart_empty") ?? Glyphs.Heart(0f);
            bolt = Art.IconOrNull("ui_bolt") ?? Glyphs.Bolt();

            worldLayer = E("fill", root);
            damageOverlay = E("fill damage", root);
            hud = E("fill", root);
            touchLayer = E("fill", root);
            titleLayer = E("fill", root);
            modalLayer = E("fill", root);
            InitGamepad();
            BuildHud();
            if (touchMode) BuildTouch();
            BuildWorldLayer();
            BuildTitle();
        }

        // A phone's browser keeps its bars on screen, which leaves the page about 300 points high: make the buttons bigger there.
        bool Short => Web.Active && touchMode && Screen.width > Screen.height * 1.7f;

        // The UI scales with the window's height. In a window narrower than 4:3 it shrinks to keep the panels on screen.
        void FitWindow()
        {
            var size = Short ? new Vector2Int(1600, 720) : touchMode ? new Vector2Int(1600, 900) : new Vector2Int(1920, 1080);
            size.y = Mathf.Max(size.y, Mathf.CeilToInt(1200f * Screen.height / Mathf.Max(1, Screen.width)));
            if (ps.referenceResolution != size) ps.referenceResolution = size;
        }

        // A browser can't say whether someone will play with a mouse or a finger, and some laptops have both.
        // So on the web the layout follows whichever was used last.
        bool wantTouch;
        int inputFrame;
        void FollowInput()
        {
            var mouse = Mouse.current;
            bool touching = Touchscreen.current?.primaryTouch.press.isPressed == true;
            bool clicking = mouse != null && (mouse.leftButton.isPressed || mouse.rightButton.isPressed);
            if (touching) wantTouch = true;
            else if (clicking || Keyboard.current?.anyKey.wasPressedThisFrame == true) wantTouch = false;
            if (touching || clicking) inputFrame = Time.frameCount;
            // let the tap that caused this finish first, and don't take a menu away
            if (wantTouch == touchMode || Time.frameCount < inputFrame + 5 || PanelOpen || IsPlacing || confirmingNewGame) return;
            DeviceInput.TouchMove = Vector2.zero;
            DeviceInput.TouchAction = false;
            var next = Create(transform.parent, wantTouch);
            next.connectedPad = connectedPad;
            Game.I.ui = next;
            next.ShowTitle(Game.I.state == GameState.Title);
            root.style.display = DisplayStyle.None;
            Destroy(gameObject);
        }

        void BuildHud()
        {
            // top-left: hearts + energy
            var tl = E("col", hud);
            tl.style.position = Position.Absolute; tl.style.left = 22; tl.style.top = 18;
            heartsRow = E("row", tl);
            var er = E("row", tl); er.style.marginTop = 6;
            IconTex(bolt, "icon-s", er).style.marginRight = 4;
            var eb = E("bar", er); eb.style.width = 210;
            energyFill = E("bar-fill", eb); energyFill.style.backgroundColor = new Color(1f, 0.8f, 0.25f);
            var eatHint = L(touchMode ? "" : "F", "t-tiny t-white keyboard-hint", er); eatHint.style.marginLeft = 6;

            // top-center: level + xp + objective
            var tc = E("col", hud);
            tc.style.position = Position.Absolute; tc.style.left = new Length(50, LengthUnit.Percent); tc.style.top = 14;
            tc.style.translate = new Translate(new Length(-50, LengthUnit.Percent), 0);
            tc.style.alignItems = Align.Center;
            var xr = E("row", tc);
            var badge = E("lv-badge", xr);
            lvLabel = L("1", null, badge);
            var xpCol = E("col", xr); xpCol.style.marginLeft = -10;
            var xb = E("bar", xpCol); xb.style.width = 380; xb.style.height = 22; xb.style.borderTopLeftRadius = 0; xb.style.borderBottomLeftRadius = 0;
            xpFill = E("bar-fill", xb); xpFill.style.backgroundColor = new Color(0.45f, 0.82f, 1f);
            xpLabel = L("", "t-tiny t-white", xb); xpLabel.style.position = Position.Absolute; xpLabel.style.right = 8; xpLabel.style.top = -1;
            objectiveCard = E("objective col", tc);
            var orow = E("row", objectiveCard);
            objText = L("", "t-white", orow); objText.style.fontSize = 21;
            objProg = L("", "t-small", orow); objProg.style.marginLeft = 10; objProg.style.color = new Color(1f, 0.85f, 0.4f);
            objHint = L("", "t-tiny", objectiveCard); objHint.style.color = new Color(0.85f, 0.82f, 0.95f);

            // top-right: glims, clock, pause
            var tr = E("row", hud);
            tr.style.position = Position.Absolute; tr.style.right = 20; tr.style.top = 18;
            glimPill = E("pill", tr);
            Icon("glim", "icon-m", glimPill).style.marginRight = 6;
            glimLabel = L("0", "t-big", glimPill); glimLabel.style.color = new Color(1f, 0.92f, 0.5f);
            var clock = E("pill", tr); clock.style.marginLeft = 8;
            clockLabel = L("Day 1", "t-small", clock);
            var pause = B("II", "small plum", () => OpenPause(), tr);
            pause.style.marginLeft = 8; pause.style.width = 52; pause.style.height = 48;

            // left: pickup feed
            feedBox = E("col", hud);
            feedBox.style.position = Position.Absolute; feedBox.style.left = 22; feedBox.style.top = 120;

            // toasts
            toastBox = E("col", hud);
            toastBox.style.position = Position.Absolute; toastBox.style.left = new Length(50, LengthUnit.Percent);
            toastBox.style.bottom = touchMode ? 250 : 140;
            toastBox.style.translate = new Translate(new Length(-50, LengthUnit.Percent), 0);
            toastBox.style.alignItems = Align.Center;
            toastBox.style.flexDirection = FlexDirection.ColumnReverse;

            // banner
            bannerBox = E("banner", hud);
            bannerBox.style.position = Position.Absolute; bannerBox.style.left = 0; bannerBox.style.right = 0; bannerBox.style.top = new Length(22, LengthUnit.Percent);
            bannerBox.style.opacity = 0;

            // menu buttons
            menuRow = E(touchMode ? "col" : "row", hud);
            menuRow.style.position = Position.Absolute;
            if (touchMode) { menuRow.style.right = 14; menuRow.style.top = 96; }
            else { menuRow.style.right = 16; menuRow.style.bottom = 16; }
            MenuButton(Art.HasSprite("ui_hammer") ? "ui_hammer" : "struct_workbench", "Build", "B", () => OpenBuild());
            var sk = MenuButton(Art.HasSprite("ui_star") ? "ui_star" : "star_shard", "Skills", "K", () => OpenSkills());
            skillBadge = L("", "badge", sk); skillBadge.style.display = DisplayStyle.None;
            MenuButton("item_bag", "Bag", "I", () => OpenBag());
            MenuButton(Art.HasSprite("ui_map") ? "ui_map" : "island_meadow", "Map", "M", () => OpenMap());
        }

        VisualElement MenuButton(string icon, string label, string key, Action a)
        {
            var b = new Button(() => { Sfx.Play("ui_open", null, 0.05f, 0.8f); a(); });
            b.AddToClassList("menu-btn");
            if (touchMode) { b.style.width = 76; b.style.height = 76; }
            var tex = Art.IconOrNull(icon) ?? Art.Icon(icon == "item_bag" ? "fiber" : icon);
            IconTex(tex, "icon-m", b);
            L(label, "menu-label", b);
            if (!touchMode) L(key, "menu-key keyboard-hint", b);
            menuRow.Add(b);
            return b;
        }

        // ---------------- update ----------------
        void Update()
        {
            var g = Game.I;
            if (g == null || root == null || g.ui != this) return;
            FitWindow();
            HandleHotkeys();
            UpdatePlacement();
            UpdatePadHints();
            UpdateWorldLabels();
            if (Web.Active) FollowInput();
            if (g.state == GameState.Title) return;
            var p = g.player;
            // hearts
            int hearts = p.maxHp / 2;
            while (heartsRow.childCount < hearts) IconTex(heartFull, "icon-m", heartsRow).style.marginRight = 2;
            while (heartsRow.childCount > hearts) heartsRow.RemoveAt(heartsRow.childCount - 1);
            for (int i = 0; i < hearts; i++)
            {
                int hpi = p.hp - i * 2;
                var tex = hpi >= 2 ? heartFull : hpi == 1 ? heartHalf : heartEmpty;
                heartsRow[i].style.backgroundImage = new StyleBackground(tex);
            }
            energyFill.style.width = new Length(Mathf.Clamp01(p.energy / p.MaxEnergy) * 100f, LengthUnit.Percent);
            energyFill.style.backgroundColor = p.energy <= 0.01f ? new Color(0.9f, 0.35f, 0.35f) : p.energy < p.MaxEnergy * 0.25f ? new Color(1f, 0.6f, 0.25f) : new Color(1f, 0.82f, 0.25f);
            if (p.energy < p.MaxEnergy * 0.2f && g.state == GameState.Playing) g.ShowTip("lowenergy", "Low energy! Eat food to refill your energy. Bushes give berries.");
            lvLabel.text = g.prog.level.ToString();
            xpFill.style.width = new Length(g.prog.XpFrac * 100f, LengthUnit.Percent);
            xpLabel.text = $"{g.prog.xp}/{g.prog.XpToNext}";
            // glims with count-up
            int glims = g.inv.Get("glim");
            if (shownGlims < 0) shownGlims = glims;
            if (shownGlims != glims)
            {
                int diff = glims - shownGlims;
                int step = Mathf.Max(1, Mathf.Abs(diff) / 8);
                shownGlims += Mathf.Clamp(diff, -step, step);
                glimPop = 1f;
            }
            glimLabel.text = shownGlims.ToString("N0");
            glimPop = Mathf.Max(0, glimPop - Time.unscaledDeltaTime * 4f);
            glimPill.style.scale = new Scale(Vector3.one * (1f + glimPop * 0.08f));
            clockLabel.text = $"Day {g.dayNight.DisplayDay} · {g.dayNight.ClockLabel}";
            // skill badge
            // no badge once the whole tree is learned: leftover points have nothing to buy
            bool anyLeft = g.prog.skillPoints > 0 && Db.SkillList.Exists(sk => !g.prog.Has(sk.id));
            skillBadge.style.display = anyLeft ? DisplayStyle.Flex : DisplayStyle.None;
            skillBadge.text = g.prog.skillPoints.ToString();
            // objective
            var o = g.objectives.Current;
            if (o != null)
            {
                objectiveCard.style.display = DisplayStyle.Flex;
                objText.text = o.text;
                int pr = Mathf.Min(o.progress(), o.target);
                objProg.text = o.target > 1 ? $"{pr}/{o.target}" : "";
                objHint.text = UsingGamepad && o.id == "chop" ? "Walk up to a tree and hold the harvest button" : o.hint;
            }
            else objectiveCard.style.display = DisplayStyle.None;
            if (touchMode && !UsingGamepad) UpdateTouch();
            UpdateFeed();
            UpdateToasts();
            UpdateBanner();
            if (openPanel != null) refreshT -= Time.unscaledDeltaTime;
            if (openPanel != null && refreshT <= 0) { refreshT = 0.25f; RefreshPanel(); }
        }
        float refreshT;

        void HandleHotkeys()
        {
            var kb = Keyboard.current;
            var pad = Gamepad.current;
            var g = Game.I;
            UpdateInputMode(pad);
            bool menu = PanelOpen || g.state == GameState.Title;
            if (menu) menuInputFrame = Time.frameCount;
            bool back = pad != null && new PadButtons(pad).back.wasPressedThisFrame;
            if (kb?.escapeKey.wasPressedThisFrame == true || pad?.startButton.wasPressedThisFrame == true ||
                (back && (menu || IsPlacing)))
            {
                if (IsPlacing) { menuInputFrame = Time.frameCount; CancelPlacement(); }
                else if (PanelOpen) BackFromPanel();
                else if (confirmingNewGame) BuildTitleButtons(titleButtons);
                else if (g.state == GameState.Playing) OpenPause();
                return;
            }
            if (IsPlacing) return;
            if (pad != null && g.state == GameState.Playing && pad.selectButton.wasPressedThisFrame)
            {
                Toggle("map", OpenMap);
                return;
            }
            if (menu && UsingGamepad) NavigateMenu(pad);
            else if (!menu && pad != null && g.state == GameState.Playing)
            {
                if (pad.dpad.left.wasPressedThisFrame) OpenBuild();
                else if (pad.dpad.up.wasPressedThisFrame) OpenSkills();
                else if (pad.dpad.down.wasPressedThisFrame) OpenBag();
                else if (pad.dpad.right.wasPressedThisFrame) OpenMap();
            }
            if (kb == null || g.state != GameState.Playing || IsPlacing) return;
            if (kb.bKey.wasPressedThisFrame) Toggle("build", OpenBuild);
            if (kb.kKey.wasPressedThisFrame) Toggle("skills", OpenSkills);
            if (kb.iKey.wasPressedThisFrame || kb.tabKey.wasPressedThisFrame) Toggle("bag", OpenBag);
            if (kb.mKey.wasPressedThisFrame) Toggle("map", OpenMap);
        }

        void Toggle(string id, Action open) { if (openPanelId == id) ClosePanel(); else open(); }

        public bool IsPointerOverUI(Vector2 screen)
        {
            if (root?.panel == null) return false;
            var p = RuntimePanelUtils.ScreenToPanel(root.panel, new Vector2(screen.x, Screen.height - screen.y));
            var picked = root.panel.Pick(p);
            return picked != null;
        }

        public void Refresh() { shownGlims = -1; if (openPanel != null) RefreshPanel(); }

        // ---------------- feed / toasts / banners ----------------
        class FeedEntry { public string item; public int count; public float t; public VisualElement el; public Label label; }
        readonly List<FeedEntry> feed = new List<FeedEntry>();

        public void PickupFeed(string item, int count)
        {
            if (Game.I.state == GameState.Title) return;
            var e = feed.Find(f => f.item == item);
            if (e == null)
            {
                e = new FeedEntry { item = item };
                e.el = E("feed-item", feedBox);
                Icon(item, "icon-m", e.el).style.marginRight = 6;
                e.label = L("", null, e.el);
                feed.Add(e);
                if (feed.Count > 6) { feed[0].el.RemoveFromHierarchy(); feed.RemoveAt(0); }
            }
            e.count += count; e.t = 2.6f;
            e.label.text = $"+{e.count} {Db.ItemName(item)}  <color=#B8AFC8>({Game.I.inv.Get(item)})</color>";
            e.el.style.scale = new Scale(new Vector3(1.12f, 1.12f, 1));
            e.el.style.opacity = 1;
        }

        void UpdateFeed()
        {
            float dt = Time.unscaledDeltaTime;
            for (int i = feed.Count - 1; i >= 0; i--)
            {
                var e = feed[i];
                e.t -= dt;
                e.el.style.scale = new Scale(Vector3.Lerp(e.el.resolvedStyle.scale.value, Vector3.one, dt * 12f));
                if (e.t < 0.4f) e.el.style.opacity = Mathf.Max(0, e.t / 0.4f);
                if (e.t <= 0) { e.el.RemoveFromHierarchy(); feed.RemoveAt(i); }
            }
        }

        class ToastEntry { public VisualElement el; public float t; }
        readonly List<ToastEntry> toasts = new List<ToastEntry>();
        public void Toast(string msg, Color c, float dur = 4f)
        {
            if (Game.I.state == GameState.Title) return;
            var l = L(msg, "toast");
            l.style.color = c;
            toastBox.Add(l);
            toasts.Add(new ToastEntry { el = l, t = dur });
            if (toasts.Count > 3) { toasts[0].el.RemoveFromHierarchy(); toasts.RemoveAt(0); }
        }

        void UpdateToasts()
        {
            for (int i = toasts.Count - 1; i >= 0; i--)
            {
                var t = toasts[i];
                t.t -= Time.unscaledDeltaTime;
                if (t.t < 0.5f) t.el.style.opacity = Mathf.Max(0, t.t / 0.5f);
                if (t.t <= 0) { t.el.RemoveFromHierarchy(); toasts.RemoveAt(i); }
            }
        }

        readonly Queue<(string, string, Color)> bannerQueue = new Queue<(string, string, Color)>();
        float bannerT;
        public void Banner(string title, string sub, Color c)
        {
            if (Game.I.state == GameState.Title) return;
            bannerQueue.Enqueue((title, sub, c));
        }

        void UpdateBanner()
        {
            if (bannerT > 0)
            {
                bannerT -= Time.unscaledDeltaTime;
                if (bannerT < 0.4f) { bannerBox.style.opacity = 0; bannerBox.style.scale = new Scale(new Vector3(0.9f, 0.9f, 1)); }
                return;
            }
            if (bannerQueue.Count == 0) return;
            var (title, sub, c) = bannerQueue.Dequeue();
            bannerBox.Clear();
            var t = L(title, "banner-title", bannerBox); t.style.color = c;
            if (!string.IsNullOrEmpty(sub)) L(sub, "banner-sub", bannerBox);
            bannerBox.style.scale = new Scale(new Vector3(0.6f, 0.6f, 1));
            bannerBox.style.opacity = 1;
            bannerBox.schedule.Execute(() => bannerBox.style.scale = new Scale(Vector3.one)).StartingIn(16);
            bannerT = 2.6f;
        }

        public void ObjectiveDone(Objectives.Goal g)
        {
            objectiveCard.AddToClassList("done");
            objText.text = "Done! " + g.text;
            objectiveCard.schedule.Execute(() => objectiveCard.RemoveFromClassList("done")).StartingIn(1400);
            Toast($"Goal complete: {g.text}" + (g.glims > 0 ? $"  +{g.glims} Glims" : ""), new Color(0.7f, 1f, 0.6f));
        }

        public void FeatUnlocked(Feats.Feat f) => Toast($"Feat unlocked: {f.name} — {f.desc}  (+{f.reward} Glims)", new Color(1f, 0.85f, 0.4f), 5f);

        public void FlashDamage()
        {
            damageOverlay.AddToClassList("on");
            damageOverlay.schedule.Execute(() => damageOverlay.RemoveFromClassList("on")).StartingIn(90);
        }

        public void OnInventoryChanged(string id, int delta) { }
    }

    /// <summary>Procedural UI glyph textures (hearts, bolt).</summary>
    public static class Glyphs
    {
        public static Texture2D Heart(float fill)
        {
            const int S = 64;
            var t = new Texture2D(S, S, TextureFormat.RGBA32, false);
            for (int y = 0; y < S; y++)
                for (int x = 0; x < S; x++)
                {
                    float u = (x + 0.5f) / S * 2.4f - 1.2f, v = (y + 0.5f) / S * 2.4f - 1.1f;
                    // classic implicit heart
                    float a = u * u + v * v - 1f;
                    float f = a * a * a - u * u * v * v * v;
                    float d = f; // inside < 0
                    float aa = Mathf.Clamp01(-d * 18f);
                    float edge = Mathf.Clamp01(-d * 18f) - Mathf.Clamp01((-d - 0.06f) * 18f);
                    Color col;
                    bool filled = (x + 0.5f) / S <= fill + 0.001f;
                    col = filled ? new Color(1f, 0.33f, 0.42f) : new Color(0.32f, 0.26f, 0.38f);
                    float shine = Mathf.Clamp01(1f - ((u + 0.45f) * (u + 0.45f) + (v - 0.35f) * (v - 0.35f)) * 9f);
                    if (filled) col = Color.Lerp(col, Color.white, shine * 0.6f);
                    col = Color.Lerp(col, new Color(0.17f, 0.12f, 0.22f), Mathf.Clamp01(edge * 1.2f));
                    col.a = aa;
                    t.SetPixel(x, y, col);
                }
            t.Apply();
            return t;
        }

        public static Texture2D Bolt()
        {
            const int S = 64;
            var t = new Texture2D(S, S, TextureFormat.RGBA32, false);
            Vector2[] poly = { new Vector2(0.58f, 0.97f), new Vector2(0.18f, 0.45f), new Vector2(0.46f, 0.45f), new Vector2(0.36f, 0.03f), new Vector2(0.84f, 0.58f), new Vector2(0.55f, 0.58f) };
            for (int y = 0; y < S; y++)
                for (int x = 0; x < S; x++)
                {
                    var p = new Vector2((x + 0.5f) / S, (y + 0.5f) / S);
                    bool inside = Inside(poly, p);
                    float dEdge = 1f;
                    for (int i = 0; i < poly.Length; i++) dEdge = Mathf.Min(dEdge, SegDist(p, poly[i], poly[(i + 1) % poly.Length]));
                    Color c = new Color(1f, 0.84f, 0.25f);
                    if (dEdge < 0.05f) c = new Color(0.17f, 0.12f, 0.22f);
                    float a = inside ? 1f : Mathf.Clamp01(1f - (dEdge - 0.0f) * 20f) * (dEdge < 0.05f ? 1 : 0);
                    c.a = a;
                    t.SetPixel(x, y, c);
                }
            t.Apply();
            return t;
        }

        static bool Inside(Vector2[] poly, Vector2 p)
        {
            bool c = false;
            for (int i = 0, j = poly.Length - 1; i < poly.Length; j = i++)
                if (((poly[i].y > p.y) != (poly[j].y > p.y)) && (p.x < (poly[j].x - poly[i].x) * (p.y - poly[i].y) / (poly[j].y - poly[i].y) + poly[i].x)) c = !c;
            return c;
        }

        static float SegDist(Vector2 p, Vector2 a, Vector2 b)
        {
            var ab = b - a; float t = Mathf.Clamp01(Vector2.Dot(p - a, ab) / ab.sqrMagnitude);
            return Vector2.Distance(p, a + ab * t);
        }
    }
}

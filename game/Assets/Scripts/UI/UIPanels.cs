using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;

namespace Cloudroot
{
    public partial class UIRoot
    {
        VisualElement openPanel, panelContent;
        string openPanelId;
        Action rebuildPanel;
        readonly List<Action> panelUpdaters = new List<Action>();
        Structure openStructure;

        static Color Plum => new Color(0.23f, 0.18f, 0.29f);

        // ---------------- panel framework ----------------
        VisualElement OpenPanel(string id, string title, string sub, Action<VisualElement> build, float width, float height = -1)
        {
            ClosePanel(false);
            openPanelId = id;
            var bg = E("fill modal-bg center", modalLayer, true);
            bg.style.flexDirection = FlexDirection.Column;
            bg.RegisterCallback<PointerDownEvent>(e => { if (e.target == bg) BackFromPanel(); });
            var panel = E("panel", bg, true);
            panel.style.width = width;
            if (height > 0) panel.style.height = height;
            bool shrink = Short;   // the tallest panels don't fit a short window, so they get smaller instead of being cut off
            panel.style.maxHeight = shrink ? 846 : new Length(94, LengthUnit.Percent);
            if (shrink) panel.style.flexShrink = 0;
            Scale Fit() => new Scale(Vector3.one * (shrink ? Mathf.Min(1f, 0.94f * bg.layout.height / panel.layout.height) : 1f));
            var head = E("row panel-head", panel);
            var tl = L(title, "panel-title", head);
            if (!string.IsNullOrEmpty(sub)) { var s = L(sub, "panel-sub", panel); s.style.marginTop = -6; }
            var close = new Button { text = "x" };
            BindChoice(close, BackFromPanel);
            close.AddToClassList("close-btn");
            panel.Add(close);
            panelContent = E("col grow", panel);
            rebuildPanel = () =>
            {
                panelUpdaters.Clear();
                panelContent.Clear();
                build(panelContent);
                RunUpdaters();
                SetChoices(panelContent, close);
            };
            rebuildPanel();
            openPanel = bg;
            panel.style.scale = new Scale(new Vector3(0.85f, 0.85f, 1));
            panel.style.transitionProperty = new List<StylePropertyName> { new StylePropertyName("scale") };
            panel.style.transitionDuration = new List<TimeValue> { new TimeValue(0.18f, TimeUnit.Second) };
            panel.style.transitionTimingFunction = new List<EasingFunction> { new EasingFunction(EasingMode.EaseOutBack) };
            panel.schedule.Execute(() =>
            {
                panel.style.scale = Fit();
                if (shrink) panel.RegisterCallback<GeometryChangedEvent>(_ => panel.style.scale = Fit());
            }).StartingIn(10);
            return panel;
        }

        void RunUpdaters() { foreach (var u in panelUpdaters) u(); }
        void RefreshPanel() => RunUpdaters();
        void Rebuild() => rebuildPanel?.Invoke();

        void BackFromPanel()
        {
            Sfx.Play("ui_close", null, 0.05f, 0.7f);
            bool settings = openPanelId == "settings";
            bool paused = Game.I.state == GameState.Paused;
            bool victory = openPanelId == "victory";
            ClosePanel();
            if (victory) Game.I.ContinueAfterVictory();
            if (settings && paused) OpenPause();
            if (settings) SelectChoice(choices.FindIndex(e => e is Button b && b.text == "Settings"));
        }

        public void ClosePanel(bool sound = false)
        {
            if (openPanel != null)
            {
                openPanel.RemoveFromHierarchy();
                SetChoices(Game.I.state == GameState.Title ? titleButtons : null);
            }
            openPanel = panelContent = null; openPanelId = null; rebuildPanel = null; openStructure = null;
            panelUpdaters.Clear();
            if (Game.I.state == GameState.Paused) Game.I.Pause(false);
        }

        static VisualElement CostRow(IList<Amount> cost, VisualElement parent, List<Action> updaters, int mult = 1)
        {
            var row = E("row", parent);
            row.style.flexWrap = Wrap.Wrap;
            foreach (var a in cost)
            {
                var c = E("cost", row);
                Icon(a.id, "icon-s", c);
                var n = L("", "cost-n", c);
                var amt = a;
                Action up = () =>
                {
                    int have = Game.I.inv.Get(amt.id);
                    n.text = $"{have}/{amt.n * mult}";
                    n.style.color = have >= amt.n * mult ? new Color(0.24f, 0.55f, 0.2f) : new Color(0.85f, 0.28f, 0.35f);
                };
                updaters?.Add(up);
                up();
            }
            return row;
        }

        // ---------------- title ----------------
        VisualElement titleBox, titleButtons;
        bool confirmingNewGame;
        void BuildTitle()
        {
            // soft plum vignette so the logo and buttons read over the busy island backdrop
            var scrim = E("fill", titleLayer, false);
            scrim.pickingMode = PickingMode.Ignore;
            scrim.style.backgroundImage = new StyleBackground(ScrimTexture());
            scrim.style.unityBackgroundScaleMode = ScaleMode.StretchToFill;
            titleBox = E("fill center col", titleLayer, false);
            var logoWrap = E("col center", titleBox);
            L("Cloudroot", "logo", logoWrap);
            L("raise the sky isles · gather · craft · bloom", "tagline", logoWrap);
            titleButtons = E("col center title-actions", titleBox, false);
            BuildTitleButtons(titleButtons);
            var foot = L($"v{Application.version}  ·  made with Unity + Blender  ·  sound by ElevenLabs  ·  github.com/nearbycoder/cloudroot", "t-tiny t-white", titleBox);
            foot.style.position = Position.Absolute; foot.style.bottom = 14;
        }

        static Texture2D ScrimTexture()
        {
            const int W = 128, H = 72;
            var t = new Texture2D(W, H, TextureFormat.RGBA32, false) { wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Bilinear };
            var px = new Color32[W * H];
            for (int y = 0; y < H; y++)
                for (int x = 0; x < W; x++)
                {
                    float u = (x + 0.5f) / W * 2f - 1f, v = (y + 0.5f) / H * 2f - 1f;
                    float centre = Mathf.Clamp01(1f - Mathf.Sqrt(u * u * 1.6f + (v - 0.05f) * (v - 0.05f) * 2.2f));   // soft ellipse behind the menu
                    float edge = Mathf.Clamp01((Mathf.Sqrt(u * u + v * v) - 0.7f) / 0.7f);                         // corner vignette
                    float a = Mathf.Max(Mathf.SmoothStep(0f, 1f, Mathf.Clamp01(centre * 1.6f)) * 0.58f, edge * 0.45f);
                    px[y * W + x] = new Color32(40, 28, 62, (byte)(a * 255));
                }
            t.SetPixels32(px); t.Apply();
            return t;
        }

        void BuildTitleButtons(VisualElement btns)
        {
            confirmingNewGame = false;
            btns.Clear();
            if (SaveSystem.Exists())
            {
                var c = B("Continue", "title-btn gold", () => { Game.I.ContinueGame(); }, btns);
            }
            B("New Game", "title-btn", () =>
            {
                if (SaveSystem.Exists()) ConfirmNewGame(btns);
                else Game.I.NewGame();
            }, btns);
            B("Settings", "title-btn blue", () => OpenSettings(), btns);
            if (!Application.isMobilePlatform && Application.platform != RuntimePlatform.WebGLPlayer)
                B("Quit", "title-btn grey", () => Application.Quit(), btns);
            SetChoices(btns);
            SelectChoice(0);
        }

        void ConfirmNewGame(VisualElement btns)
        {
            confirmingNewGame = true;
            btns.Clear();
            L("Start over? Your current sky will be lost.", "t-white", btns).style.marginBottom = 10;
            B("Yes, new game", "title-btn red", () => { SaveSystem.Delete(); Game.I.NewGame(); }, btns);
            B("Cancel", "title-btn grey", () => BuildTitleButtons(btns), btns);
            SetChoices(btns);
            SelectChoice(1); // Default to keeping the save, even if confirm is pressed again.
        }

        public void ShowTitle(bool on)
        {
            titleLayer.style.display = on ? DisplayStyle.Flex : DisplayStyle.None;
            hud.style.display = on ? DisplayStyle.None : DisplayStyle.Flex;
            touchLayer.style.display = on || UsingGamepad ? DisplayStyle.None : DisplayStyle.Flex;
            worldLayer.style.display = on ? DisplayStyle.None : DisplayStyle.Flex;
            confirmingNewGame = false;
            if (on) { ClosePanel(); CancelPlacement(); BuildTitleButtons(titleButtons); }
            else SetChoices(null);
        }

        // ---------------- pause & settings ----------------
        public void OpenPause()
        {
            if (Game.I.state != GameState.Playing) return;
            OpenPanel("pause", "Paused", "Your progress saves automatically.", c =>
            {
                var col = E("col center", c);
                B("Resume", "title-btn", () => ClosePanel(), col);
                B("Settings", "title-btn blue", () => OpenSettings(), col);
                B("Save & Quit to Title", "title-btn plum", () => { ClosePanel(); Game.I.QuitToTitle(); }, col).style.fontSize = 25;
            }, 540);
            Game.I.Pause(true);
        }

        void OpenSettings()
        {
            bool fromTitle = Game.I.state == GameState.Title;
            OpenPanel("settings", "Settings", null, c =>
            {
                Stepper(c, "Master volume", () => Prefs.Master, v => Prefs.Master = v);
                Stepper(c, "Music", () => Prefs.Music, v => Prefs.Music = v);
                Stepper(c, "Sound effects", () => Prefs.Sfx, v => Prefs.Sfx = v);
                var r = E("row", c); r.style.marginTop = 8;
                L("Screen shake", null, r).style.width = 260;
                B(Prefs.Shake ? "On" : "Off", Prefs.Shake ? "small" : "small grey", () => { Prefs.Shake = !Prefs.Shake; Rebuild(); }, r);
                var q = E("row", c); q.style.marginTop = 4;
                L("Graphics", null, q).style.width = 260;
                string[] names = { "Low", "Medium", "High" };
                for (int i = 0; i < 3; i++) { int k = i; B(names[i], Prefs.Quality == i ? "small" : "small grey", () => { Prefs.Quality = k; Settings.ApplyQuality(k); Rebuild(); }, q); }
                if (Web.Active ? Web.CanFullscreen : !Application.isMobilePlatform)
                {
                    bool full = Web.Active ? Web.Fullscreen : Screen.fullScreen;
                    var f = E("row", c); f.style.marginTop = 4;
                    L("Fullscreen", null, f).style.width = 260;
                    B(full ? "On" : "Off", full ? "small" : "small grey", () => { if (Web.Active) Web.Fullscreen = !full; else Screen.fullScreen = !full; c.schedule.Execute(Rebuild).StartingIn(100); }, f);
                }
                var hint = L(touchMode ? "Joystick to move · hold the hand to harvest · pinch to zoom" : "WASD move · hold SPACE / left-click harvest · E use · F eat · B build · K skills · I bag · M map · Shift dash · scroll zoom", "t-small t-dim", c);
                hint.style.whiteSpace = WhiteSpace.Normal; hint.style.marginTop = 14;
                hint.AddToClassList("keyboard-hint");
                if (!fromTitle) B("Back", "grey", BackFromPanel, c).style.alignSelf = Align.Center;
            }, 640);
            if (!fromTitle) Game.I.state = GameState.Paused;
        }

        void Stepper(VisualElement parent, string label, Func<float> get, Action<float> set)
        {
            var r = E("row", parent); r.style.marginTop = 4;
            L(label, null, r).style.width = 260;
            var val = L("", null);
            B("-", "small grey", () => { set(Mathf.Clamp01(Mathf.Round((get() - 0.1f) * 10) / 10f)); val.text = Mathf.RoundToInt(get() * 100) + "%"; Sfx.Play("pickup"); }, r);
            r.Add(val); val.style.width = 80; val.style.unityTextAlign = TextAnchor.MiddleCenter;
            val.text = Mathf.RoundToInt(get() * 100) + "%";
            B("+", "small grey", () => { set(Mathf.Clamp01(Mathf.Round((get() + 0.1f) * 10) / 10f)); val.text = Mathf.RoundToInt(get() * 100) + "%"; Sfx.Play("pickup"); }, r);
        }

        // ---------------- build ----------------
        void OpenBuild()
        {
            if (Game.I.state != GameState.Playing) return;
            int columns = Short && root.layout.width > 1420 ? 5 : 4;
            OpenPanel("build", "Build", "Choose a structure, then pick a spot on any of your islands.", c =>
            {
                var grid = E("row", c);
                grid.style.flexWrap = Wrap.Wrap;
                grid.style.width = columns * 248 + 12; grid.style.alignSelf = Align.Center;   // left-aligned rows, centred block
                foreach (var d in Db.StructureList)
                {
                    bool unlocked = d.reqSkill == null || Game.I.prog.Has(d.reqSkill);
                    if (!unlocked && d.id == "beacon" && !Game.I.prog.Has("starcaller")) continue;
                    var card = E("card col", grid, true);
                    card.style.width = 236; card.style.height = 208;
                    if (!unlocked) card.AddToClassList("locked");
                    var top = E("row", card);
                    var ic = Icon("struct_" + d.id, "icon-l", top);
                    if (!unlocked) ic.style.unityBackgroundImageTintColor = new Color(0.4f, 0.4f, 0.45f, 0.6f);
                    var nm = E("col grow", top); nm.style.marginLeft = 6;
                    L(d.name, null, nm).style.fontSize = 22;
                    int count = Game.I.CountStructures(d.id);
                    L(count > 0 ? $"Built: {count}" + (d.max < 99 ? $"/{d.max}" : "") : "", "t-tiny t-dim", nm);
                    var desc = L(d.desc, "t-tiny t-dim", card); desc.style.whiteSpace = WhiteSpace.Normal; desc.style.height = 38;
                    if (unlocked) CostRow(d.cost, card, panelUpdaters);
                    else L("Learn " + Db.Skills[d.reqSkill].name + " (" + Db.Skills[d.reqSkill].branch + ")", "t-small t-red", card);
                    var def = d;
                    BindChoice(card, () =>
                    {
                        if (!Game.I.CanBuild(def)) { Sfx.Play("error"); Toast(unlocked ? "You can't build more of those." : $"Requires the {Db.Skills[def.reqSkill].name} skill.", new Color(1f, 0.75f, 0.6f)); return; }
                        if (!Game.I.inv.Has(def.cost)) { Sfx.Play("error"); Toast("Not enough materials yet.", new Color(1f, 0.75f, 0.6f)); return; }
                        Sfx.Play("ui_click");
                        BeginPlacement(def);
                    });
                }
            }, columns * 248 + 128);
        }

        // ---------------- placement mode ----------------
        StructureDef placing;
        GameObject placeGhost;
        Vector2Int placeTile;
        bool placeValid;
        VisualElement placeBar;
        Renderer[] ghostRends;
        SpriteRenderer ghostSprite;

        public bool IsPlacing => placing != null;

        void BeginPlacement(StructureDef d)
        {
            ClosePanel();
            CancelPlacement();
            placing = d;
            placeGhost = new GameObject("PlaceGhost");
            ghostSprite = Art.MakeSprite(d.model, placeGhost.transform, new Color(0.8f, 0.55f, 0.4f));
            if (!Art.HasSprite(d.model)) ghostSprite.transform.localScale = Vector3.one * d.size * 1.2f;
            ghostSprite.transform.localPosition = new Vector3(0, 0, -d.size * 0.5f + (d.size > 1 ? 0.3f : 0f));
            ghostSprite.sortingOrder = Depth.Top - 5;
            // footprint marker on the ground
            var foot = Art.MakeFlat(Art.Ellipse, placeGhost.transform, Art.SpriteMat, Depth.Shadow + 5);
            foot.name = "Footprint";
            foot.transform.localScale = new Vector3(d.size * 1.25f, d.size * 1.25f, 1f);
            ghostRends = new Renderer[] { ghostSprite, foot };
            placeBar = E(touchMode ? "row hud-card place-bar touch" : "row hud-card place-bar", hud, true);
            Icon("struct_" + d.id, "icon-m", placeBar);
            L(d.name, "t-white", placeBar).style.marginLeft = 8;
            var controls = E("row keyboard-hint", placeBar);
            L(touchMode ? "Walk to a spot" : "Click a spot (Esc cancels)", "t-white", controls).style.marginLeft = 12;
            B("Place", "small", TryPlace, controls).style.marginLeft = 12;
            B("Cancel", "small grey", CancelPlacement, controls);
            Game.I.ShowTip("place", "Structures go on green squares — not on the paths.");
        }

        void CancelPlacement()
        {
            placing = null;
            if (placeGhost != null) Destroy(placeGhost);
            placeGhost = null;
            placeBar?.RemoveFromHierarchy(); placeBar = null;
        }

        void UpdatePlacement()
        {
            if (placing == null) return;
            var g = Game.I;
            if (g.state != GameState.Playing) { CancelPlacement(); return; }
            int s = placing.size;
            Vector3 center;
            var mouse = Mouse.current;
            bool useMouse = !UsingGamepad && !touchMode && mouse != null && !IsPointerOverUI(mouse.position.ReadValue());
            if (useMouse) center = g.cam.ScreenToGround(mouse.position.ReadValue());
            else center = g.player.transform.position + g.player.facing * (1.0f + s * 0.6f);
            var t = World.ToTile(center - new Vector3((s - 1) * 0.5f, 0, (s - 1) * 0.5f));
            placeTile = t;
            placeValid = g.world.CanPlace(t.x, t.y, s, out _) && g.inv.Has(placing.cost);
            var pos = World.TileCenter(t) + new Vector3((s - 1) * 0.5f, 0, (s - 1) * 0.5f);
            placeGhost.transform.position = Vector3.Lerp(placeGhost.transform.position, pos, 0.5f);
            var tint = placeValid ? new Color(0.55f, 1f, 0.55f) : new Color(1f, 0.45f, 0.45f);
            ghostSprite.color = new Color(1, 1, 1, 0.75f);
            SpriteFx.Fill(new Renderer[] { ghostSprite }, tint, 0.45f);
            var foot = (SpriteRenderer)ghostRends[1];
            foot.color = new Color(tint.r, tint.g, tint.b, 0.45f);
            float bob = 0.1f + Mathf.Sin(Time.unscaledTime * 6f) * 0.06f;
            placeGhost.transform.position = new Vector3(placeGhost.transform.position.x, bob, placeGhost.transform.position.z);
            if (useMouse && mouse.leftButton.wasPressedThisFrame) TryPlace();
            if (useMouse && mouse.rightButton.wasPressedThisFrame) CancelPlacement();
            var kb = Keyboard.current;
            if (kb != null && kb.enterKey.wasPressedThisFrame) TryPlace();
            if (UsingGamepad && menuInputFrame != Time.frameCount && new PadButtons(Gamepad.current).confirm.wasPressedThisFrame)
            {
                menuInputFrame = Time.frameCount;
                TryPlace();
            }
        }

        void TryPlace()
        {
            if (placing == null) return;
            if (!placeValid) { Sfx.Play("error"); return; }
            var d = placing;
            var s = Game.I.PlaceStructure(d, placeTile);
            if (s == null) return;
            if (d.id == "lantern" && Game.I.inv.Has(d.cost)) return; // keep placing lanterns
            CancelPlacement();
            if (d.id != "lantern" && d.id != "beacon") OpenStructure(s);
        }

        // ---------------- structure (crafting) ----------------
        public void OpenStructure(Structure s)
        {
            if (Game.I.state != GameState.Playing || s == null) return;
            Sfx.Play("ui_open", null, 0.05f, 0.8f);
            var d = s.def;
            OpenPanel("struct", d.name, d.desc, c =>
            {
                var head = E("row", c);
                Icon("struct_" + d.id, "icon-xl", head);
                var info = E("col grow", head); info.style.marginLeft = 12;
                if (d.id == "market") { BuildMarket(c, info); return; }
                if (d.id == "vault")
                {
                    var l = L("", "t-big", info);
                    panelUpdaters.Add(() =>
                    {
                        int held = Game.I.inv.Get("glim");
                        int perMin = Mathf.Min(Balance.VaultCapPerMin, Balance.VaultBasePerMin + Mathf.RoundToInt(held * Balance.VaultInterestPerMin));
                        l.text = $"Earning ~{perMin} Glims / minute";
                    });
                    L($"Vaults pay {Balance.VaultBasePerMin}/min plus {Balance.VaultInterestPerMin * 100:0.#}% of the Glims you hold (max {Balance.VaultCapPerMin}/min each).", "t-small t-dim", info).style.whiteSpace = WhiteSpace.Normal;
                    return;
                }
                if (d.id == "lantern") { L("Lanterns glow at night. Gloomlings won't come near the light.", "t-small", info).style.whiteSpace = WhiteSpace.Normal; return; }
                if (d.id == "drone_hut") { L("Its drone harvests nearby resources and sends the loot straight to your bag.", "t-small", info).style.whiteSpace = WhiteSpace.Normal; return; }
                if (d.id == "beacon") { L("The Skyheart Beacon shines across the whole sky. You did it!", "t-small", info).style.whiteSpace = WhiteSpace.Normal; return; }

                // queue status
                var qrow = E("row", info);
                var qicon = E("icon icon-m", qrow);
                var qcol = E("col grow", qrow); qcol.style.marginLeft = 8;
                var qlabel = L("", "t-small", qcol);
                var pb = E("pbar", qcol); pb.style.width = 300;
                var pf = E("pbar-fill", pb);
                var cancel = B("Cancel all", "small red", () => { s.CancelAll(); Rebuild(); }, qrow);
                panelUpdaters.Add(() =>
                {
                    var cur = s.Current;
                    if (cur == null) { qlabel.text = "Idle — queue something below"; pf.style.width = 0; qicon.style.backgroundImage = null; cancel.style.display = DisplayStyle.None; return; }
                    qicon.style.backgroundImage = new StyleBackground(Art.Icon(cur.output));
                    qlabel.text = $"Making {Db.ItemName(cur.output)}…  ({s.queue.Count} queued)";
                    pf.style.width = new Length(s.CurrentFrac * 100f, LengthUnit.Percent);
                    cancel.style.display = DisplayStyle.Flex;
                });
                var dv = E("divider", c);
                foreach (var r in Db.RecipesFor(d.id))
                {
                    if (r.isTool) { var t = Db.ToolById(r.output); if (t == null || t.tier <= Game.I.player.toolTier) continue; }
                    var row = E("card row", c);
                    row.style.paddingTop = 6; row.style.paddingBottom = 6;
                    Icon(r.output, "icon-l", row);
                    var mid = E("col grow", row); mid.style.marginLeft = 8;
                    string outName = Db.ItemName(r.output) + (r.outCount > 1 ? $" x{r.outCount}" : "");
                    if (r.output == "glim" && Game.I.prog.Has("glimsmith")) outName = $"Glims x{Mathf.RoundToInt(r.outCount * 1.5f)}";
                    L(outName, null, mid).style.fontSize = 21;
                    CostRow(r.inputs, mid, panelUpdaters);
                    var time = L($"{s.RecipeTime(r):0.#}s", "t-small t-dim", row); time.style.width = 56;
                    var rec = r;
                    var qn = L("", "t-small", row); qn.style.width = 46;
                    panelUpdaters.Add(() => { int q = s.QueuedOf(rec); qn.text = q > 0 ? "x" + q : ""; });
                    if (r.isTool)
                    {
                        B("Craft", "small gold", () => { Game.I.QueueRecipe(s, rec, 1); Rebuild(); }, row);
                    }
                    else
                    {
                        B("+1", "small", () => { Game.I.QueueRecipe(s, rec, 1); RunUpdaters(); }, row);
                        B("+5", "small", () => { Game.I.QueueRecipe(s, rec, 5); RunUpdaters(); }, row);
                        B("Max", "small gold", () => { Game.I.QueueRecipe(s, rec, Mathf.Min(99, Game.I.inv.MaxTimes(rec.inputs))); RunUpdaters(); }, row);
                    }
                }
            }, 860);
            openStructure = s;
        }

        void BuildMarket(VisualElement c, VisualElement info)
        {
            var hint = L("Choose how many to sell. Prices shown per item.", "t-small t-dim", info);
            hint.style.whiteSpace = WhiteSpace.Normal; info.style.justifyContent = Justify.Center;
            var sv = new ScrollView(ScrollViewMode.Vertical);
            sv.AddToClassList("scroll");
            sv.horizontalScrollerVisibility = ScrollerVisibility.Hidden;
            c.Add(sv);
            var grid = E("row", sv.contentContainer);
            grid.style.flexWrap = Wrap.Wrap;
            foreach (var id in Db.ItemOrder)
            {
                if (id == "glim") continue;
                int have = Game.I.inv.Get(id);
                if (have <= 0) continue;
                var slot = E("card col", grid, true);
                slot.style.width = 142; slot.style.alignItems = Align.Center;
                Icon(id, "icon-l", slot);
                var nm = L(Db.ItemName(id), "t-small", slot);
                var cnt = L("", "t-tiny t-dim", slot);
                var pr = E("row", slot); Icon("glim", "icon-s", pr); L(Game.I.SellPrice(id).ToString(), "t-small", pr);
                var br = E("row", slot);
                var iid = id;
                panelUpdaters.Add(() => cnt.text = "have " + Game.I.inv.Get(iid));
                B("1", "small gold", () => { Game.I.Sell(iid, 1); if (Game.I.inv.Get(iid) <= 0) Rebuild(); else RunUpdaters(); }, br);
                B("All", "small gold", () => { Game.I.Sell(iid, Game.I.inv.Get(iid)); Rebuild(); }, br);
            }
            if (grid.childCount == 0) L("Your bag is empty.", "t-dim", c);
        }

        // ---------------- skills ----------------
        string selectedSkill;
        void OpenSkills()
        {
            if (Game.I.state != GameState.Playing) return;
            OpenPanel("skills", "Skills", null, c =>
            {
                var g = Game.I;
                var pts = L($"Skill points: {g.prog.skillPoints}", "t-big", c);
                pts.style.color = g.prog.skillPoints > 0 ? new Color(0.85f, 0.55f, 0.05f) : new Color(0.48f, 0.43f, 0.53f);
                var cols = E("row", c); cols.style.justifyContent = Justify.Center; cols.style.marginTop = 6;
                Color[] bc = { new Color(0.36f, 0.73f, 0.3f), new Color(0.95f, 0.55f, 0.2f), new Color(0.9f, 0.68f, 0.1f), new Color(0.55f, 0.42f, 0.8f) };
                foreach (SkillBranch b in Enum.GetValues(typeof(SkillBranch)))
                {
                    var col = E("branch col", cols);
                    var t = L(b.ToString(), "branch-title", col); t.style.backgroundColor = bc[(int)b];
                    var list = Db.SkillList.FindAll(s => s.branch == b);
                    list.Sort((x, y) => x.tier.CompareTo(y.tier));
                    for (int i = 0; i < list.Count; i++)
                    {
                        var s = list[i];
                        if (i > 0) { var link = E("skill-link", col); if (g.prog.Has(s.id)) link.AddToClassList("on"); }
                        var node = E("skill", col, true);
                        if (g.prog.Has(s.id)) { node.AddToClassList("learned"); node.style.backgroundColor = bc[(int)b]; }
                        else if (g.prog.CanLearn(s)) node.AddToClassList("available");
                        if (selectedSkill == s.id) node.AddToClassList("selected");
                        var ic = Icon(s.icon, "icon-m", node);
                        if (!g.prog.Has(s.id) && !g.prog.PrereqMet(s)) ic.style.unityBackgroundImageTintColor = new Color(0.5f, 0.5f, 0.55f, 0.5f);
                        var sid = s.id;
                        BindChoice(node, () =>
                        {
                            selectedSkill = sid;
                            Sfx.Play("ui_click");
                            Rebuild();
                            if (UsingGamepad && g.prog.CanLearn(s)) SelectChoice(choices.Count - 1);
                        });
                    }
                }
                var detail = E("card row", c); detail.style.marginTop = 10; detail.style.minHeight = 96;
                if (selectedSkill != null && Db.Skills.TryGetValue(selectedSkill, out var sel))
                {
                    Icon(sel.icon, "icon-l", detail);
                    var dc = E("col grow", detail); dc.style.marginLeft = 10;
                    L($"{sel.name}  <size=16><color=#7A6E86>{sel.branch} · tier {sel.tier}</color></size>", null, dc).style.fontSize = 24;
                    var dl = L(sel.desc, "t-small", dc); dl.style.whiteSpace = WhiteSpace.Normal;
                    if (g.prog.Has(sel.id)) L("Learned", "t-green", detail);
                    else if (g.prog.CanLearn(sel)) B("Learn", "gold", () =>
                    {
                        if (!g.LearnSkill(sel.id)) return;
                        Fx.Sparkle(g.player.transform.position + Vector3.up, new Color(1f, 0.9f, 0.5f), 30);
                        Rebuild();
                        SelectChoice(choices.FindIndex(e => e.ClassListContains("selected")));
                    }, detail);
                    else L(!g.prog.PrereqMet(sel) ? "Learn the previous skill first" : "Need a skill point", "t-small t-red", detail);
                }
                else L("Select a skill to see what it does. Level up to earn skill points!", "t-dim", detail);
            }, 1000);
        }

        // ---------------- bag ----------------
        string bagTab = "items", selectedItem;
        void OpenBag()
        {
            if (Game.I.state != GameState.Playing) return;
            OpenPanel("bag", "Bag", null, c =>
            {
                var g = Game.I;
                var tabs = E("row", c);
                foreach (var (id, name) in new[] { ("items", "Items"), ("feats", "Feats"), ("stats", "Journal") })
                {
                    var t = new Button { text = name };
                    BindChoice(t, () => { bagTab = id; Rebuild(); });
                    t.AddToClassList("tab"); if (bagTab == id) t.AddToClassList("active");
                    tabs.Add(t);
                }
                E("divider", c);
                if (bagTab == "items")
                {
                    var grid = E("row", c); grid.style.flexWrap = Wrap.Wrap;
                    int shown = 0;
                    foreach (var id in Db.ItemOrder)
                    {
                        int n = g.inv.Get(id);
                        if (n <= 0) continue;
                        shown++;
                        var slot = E("slot", grid, true);
                        if (selectedItem == id) slot.AddToClassList("selected");
                        Icon(id, "icon-l", slot);
                        L(n.ToString("N0"), "slot-count", slot);
                        var iid = id;
                        BindChoice(slot, () => { selectedItem = iid; Sfx.Play("ui_click"); Rebuild(); });
                    }
                    if (shown == 0) L("Nothing yet — go harvest something!", "t-dim", c);
                    if (selectedItem != null && g.inv.Get(selectedItem) > 0)
                    {
                        var d = Db.Item(selectedItem);
                        var det = E("card row", c);
                        Icon(selectedItem, "icon-l", det);
                        var dc = E("col grow", det); dc.style.marginLeft = 10;
                        L($"{d.name}  <size=16><color=#7A6E86>x{g.inv.Get(selectedItem)}</color></size>", null, dc).style.fontSize = 24;
                        var dl = L(d.desc + (d.IsFood ? $"  (+{d.energy} energy)" : ""), "t-small", dc); dl.style.whiteSpace = WhiteSpace.Normal;
                        var sid = selectedItem;
                        if (d.IsFood) B("Eat", "gold", () => { g.Eat(sid); Rebuild(); }, det);
                        if (g.HasMarket && sid != "glim") B($"Sell all ({g.SellPrice(sid) * g.inv.Get(sid)})", "small gold", () => { g.Sell(sid, g.inv.Get(sid)); Rebuild(); }, det);
                    }
                }
                else if (bagTab == "feats")
                {
                    var grid = E("row", c); grid.style.flexWrap = Wrap.Wrap;
                    foreach (var f in Feats.All)
                    {
                        bool done = g.feats.Contains(f.id);
                        var card = E("card col", grid); card.style.width = 290;
                        if (!done) card.AddToClassList("locked");
                        L((done ? "<color=#3E9A35>[x]</color> " : "[ ] ") + f.name, null, card).style.fontSize = 20;
                        L(f.desc + $" · {f.reward} Glims", "t-tiny t-dim", card);
                    }
                }
                else
                {
                    var s = g.stats;
                    var lines = new[]
                    {
                        $"Time in the sky: {Mathf.FloorToInt(g.playTime / 3600)}h {Mathf.FloorToInt(g.playTime / 60) % 60}m",
                        $"Level {g.prog.level} · {g.prog.learned.Count}/{Db.SkillList.Count} skills",
                        $"Islands raised: {g.islandsBought}/24 · Biomes: {g.biomesReached.Count}/5",
                        $"Resources harvested: {s.nodesHarvested:N0}",
                        $"Items crafted: {s.itemsCrafted:N0} · Structures: {s.structuresBuilt}",
                        $"Glims earned: {s.glimsEarned:N0}",
                        $"Wishes granted: {s.wishesGranted} · Chests: {s.chestsOpened}",
                        $"Gloomlings defeated: {s.enemiesDefeated} · Faints: {s.deaths}",
                        $"Pick: {Db.Tool(g.player.toolTier).name} ({g.player.Damage} dmg)",
                    };
                    foreach (var l in lines) L(l, null, c).style.marginBottom = 4;
                }
            }, 900);
        }

        // ---------------- map ----------------
        void OpenMap()
        {
            if (Game.I.state != GameState.Playing) return;
            OpenPanel("map", "Sky Map", "Raise islands next to the ones you own. Each biome holds new treasures.", c =>
            {
                var g = Game.I;
                var grid = E("col center", c);
                var here = g.world.NearestIslandSlot(g.player.transform.position);
                for (int iz = World.N - 1; iz >= 0; iz--)
                {
                    var row = E("row", grid);
                    for (int ix = 0; ix < World.N; ix++)
                    {
                        var isl = g.world.islands[ix, iz];
                        var cell = E("card col center", row, true);
                        cell.style.width = 128; cell.style.height = 112; cell.style.marginLeft = cell.style.marginRight = cell.style.marginTop = cell.style.marginBottom = 4; cell.style.paddingTop = 2;
                        string biomeIcon = "island_" + isl.biome.ToString().ToLower();
                        if (isl.owned)
                        {
                            Icon(biomeIcon, "icon-l", cell);
                            string stars = new string('*', isl.bloomLevel);
                            L(Db.BiomeName(isl.biome).Split(' ')[0] + (isl.bloomLevel > 0 ? " " + stars : ""), "t-tiny", cell);
                            cell.style.backgroundColor = isl == here ? new Color(0.9f, 0.97f, 0.85f) : new Color(0.96f, 0.92f, 0.83f);
                            if (isl == here) cell.style.borderTopColor = cell.style.borderBottomColor = cell.style.borderLeftColor = cell.style.borderRightColor = new Color(0.48f, 0.78f, 0.3f);
                        }
                        else if (g.world.IsPurchasable(isl))
                        {
                            var ic = Icon(biomeIcon, "icon-m", cell);
                            ic.style.unityBackgroundImageTintColor = new Color(0.85f, 0.9f, 1f, 0.55f);
                            int cost = g.IslandCost(isl);
                            bool can = g.inv.Get("glim") >= cost;
                            var isl2 = isl;
                            var b = B("", can ? "small gold" : "small grey", () => { if (g.BuyIsland(isl2)) ClosePanel(); }, cell);
                            Icon("glim", "icon-s", b);
                            L(cost.ToString("N0"), null, b);
                        }
                        else
                        {
                            cell.AddToClassList("locked");
                            L("?", "t-big t-dim", cell);
                        }
                    }
                }
            }, 760);
        }

        // ---------------- victory ----------------
        public void ShowVictory()
        {
            OpenPanel("victory", "You relit the sky!", "The Skyheart Beacon blazes across the archipelago.", c =>
            {
                var g = Game.I;
                L($"Time: {Mathf.FloorToInt(g.playTime / 3600)}h {Mathf.FloorToInt(g.playTime / 60) % 60}m · Level {g.prog.level} · {g.islandsBought + 1} islands", null, c);
                L($"Resources harvested: {g.stats.nodesHarvested:N0} · Glims earned: {g.stats.glimsEarned:N0}", "t-small", c);
                L("Thank you for playing Cloudroot! Keep exploring — there are feats to finish and islands to bloom.", "t-small t-dim", c).style.whiteSpace = WhiteSpace.Normal;
                B("Keep playing", "gold", () => { ClosePanel(); g.ContinueAfterVictory(); }, c).style.alignSelf = Align.Center;
            }, 760);
        }
    }
}

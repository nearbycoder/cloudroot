using UnityEngine;
using UnityEngine.UIElements;

namespace Cloudroot
{
    public partial class UIRoot
    {
        VisualElement hintHost, padHints, useIcon;
        bool showDash, showBack;

        void RefreshPadIcons()
        {
            padHints?.RemoveFromHierarchy();
            hintHost = null;
            useIcon?.RemoveFromHierarchy();
            foreach (var button in menuRow.Children()) button.Q(className: "pad-shortcut")?.RemoveFromHierarchy();
            if (!UsingGamepad) return;

            useIcon = PadIcon(new PadButtons(connectedPad).confirm.shortDisplayName);
            promptEl.Insert(0, useIcon);
            string[] directions = { "Left", "Up", "Down", "Right" };
            for (int i = 0; i < directions.Length; i++)
            {
                var icon = PadIcon(directions[i]);
                icon.AddToClassList("pad-shortcut");
                menuRow[i].Add(icon);
            }
        }

        void UpdatePadHints()
        {
            if (!UsingGamepad) return;
            var host = openPanel ?? (Game.I.state == GameState.Title ? titleBox : placeBar ?? hud);
            bool dash = Game.I.prog.Has("sky_dash");
            bool back = PanelOpen || confirmingNewGame;
            if (host == hintHost && showDash == dash && showBack == back) return;
            hintHost = host;
            showDash = dash;
            showBack = back;
            padHints?.RemoveFromHierarchy();
            var buttons = new PadButtons(connectedPad);
            if (PanelOpen)
            {
                padHints = E("row panel-hints", openPanel.Q(className: "panel-head"));
                if (choices.Count > 1) Hint("Dpad", "Move");
                if (choices.Count > 0 && !choices[0].ClassListContains("close-btn"))
                    Hint(buttons.confirm.shortDisplayName, "Select");
                Hint(buttons.back.shortDisplayName, "Back");
            }
            else if (host == titleBox)
            {
                padHints = E("row hud-card title-hints", host);
                Hint("LS", null);
                Hint("Dpad", "Move");
                Hint(buttons.confirm.shortDisplayName, "Select");
                if (back) Hint(buttons.back.shortDisplayName, "Back");
            }
            else if (IsPlacing)
            {
                padHints = E("row", host);
                Hint("LS", "Walk to aim");
                Hint(buttons.confirm.shortDisplayName, "Place");
                Hint(buttons.back.shortDisplayName, "Cancel");
            }
            else
            {
                padHints = E("row hud-card play-hints", hud);
                Hint("LS", "Move");
                Hint(buttons.action.shortDisplayName, "Hold to harvest / attack");
                Hint(buttons.confirm.shortDisplayName, "Use");
                Hint(buttons.eat.shortDisplayName, "Eat");
                if (dash) Hint(buttons.back.shortDisplayName, "Dash");
                Hint("Start", "Pause");
            }
        }

        void Hint(string key, string label)
        {
            padHints.Add(PadIcon(key));
            if (label != null) L(label, "t-small pad-caption", padHints);
        }

        // Draw symbols directly so they work even when the UI font has no controller glyphs.
        static VisualElement PadIcon(string key)
        {
            var icon = E("pad-icon");
            icon.name = "pad-" + key;
            switch (key)
            {
                case "A": case "B": case "X": case "Y": case "LS":
                    L(key, "pad-letter pad-" + key, icon);
                    break;
                case "Start":
                    for (int i = -1; i <= 1; i++) Stroke(0, i * 5, 15, 3);
                    break;
                case "Cross":
                    Stroke(0, 0, 19, 3, 45); Stroke(0, 0, 19, 3, -45);
                    break;
                case "Circle": case "Square":
                    E("pad-shape pad-" + key, icon);
                    break;
                case "Triangle":
                    Stroke(0, 6, 18, 3); Stroke(-4, -1, 18, 3, -60); Stroke(4, -1, 18, 3, 60);
                    break;
                default:
                    Stroke(0, 0, 22, 8); Stroke(0, 0, 8, 22);
                    if (key != "Dpad")
                    {
                        float x = key == "Left" ? -8 : key == "Right" ? 8 : 0;
                        float y = key == "Up" ? -8 : key == "Down" ? 8 : 0;
                        Stroke(x, y, 10, 10).AddToClassList("pad-direction");
                    }
                    break;
            }
            return icon;

            VisualElement Stroke(float x, float y, float w, float h, float angle = 0)
            {
                var line = E("pad-stroke", icon);
                line.style.width = w; line.style.height = h;
                line.style.left = 15 + x - w / 2; line.style.top = 15 + y - h / 2;
                if (angle != 0) line.style.rotate = new Rotate(new Angle(angle));
                return line;
            }
        }
    }
}

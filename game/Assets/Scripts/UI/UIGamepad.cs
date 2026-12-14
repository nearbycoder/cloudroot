using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;

namespace Cloudroot
{
    public partial class UIRoot
    {
        Gamepad connectedPad;
        public bool UsingGamepad { get; private set; }

        void InitGamepad()
        {
            // Unity also sends navigation events to the last clicked Button (even on the HUD).
            // The game routes pad input itself, so don't let those events trigger a second action.
            root.RegisterCallback<NavigationMoveEvent>(StopPadNavigation, TrickleDown.TrickleDown);
            root.RegisterCallback<NavigationSubmitEvent>(StopPadNavigation, TrickleDown.TrickleDown);
            root.RegisterCallback<NavigationCancelEvent>(StopPadNavigation, TrickleDown.TrickleDown);
        }

        void StopPadNavigation(EventBase evt)
        {
            if (UsingGamepad) evt.StopImmediatePropagation();
        }

        void UpdateInputMode(Gamepad pad)
        {
            bool usePad = pad != null && (UsingGamepad || pad != connectedPad);
            var mouse = Mouse.current;
            if (Keyboard.current?.anyKey.wasPressedThisFrame == true ||
                Touchscreen.current?.primaryTouch.press.wasPressedThisFrame == true ||
                (mouse != null && (mouse.leftButton.wasPressedThisFrame || mouse.rightButton.wasPressedThisFrame ||
                                   mouse.delta.ReadValue().sqrMagnitude > 4 || mouse.scroll.ReadValue() != Vector2.zero)))
                usePad = false;
            if (pad != null && (pad.leftStick.ReadValue().sqrMagnitude > 0.09f || pad.dpad.ReadValue() != Vector2.zero ||
                pad.buttonSouth.isPressed || pad.buttonEast.isPressed || pad.buttonWest.isPressed ||
                pad.buttonNorth.isPressed || pad.startButton.isPressed || pad.selectButton.isPressed))
                usePad = true;

            if (connectedPad == pad && UsingGamepad == usePad) return;
            connectedPad = pad;
            UsingGamepad = usePad;
            root.EnableInClassList("gamepad", usePad);
            touchLayer.style.display = usePad || Game.I.state == GameState.Title ? DisplayStyle.None : DisplayStyle.Flex;
            toastBox.style.bottom = touchMode && !usePad ? 250 : 140;
            if (usePad)
            {
                DeviceInput.TouchMove = Vector2.zero;
                DeviceInput.TouchAction = false;
            }
            RefreshPadIcons();
            SelectChoice(choiceIndex);
        }

        // Buttons and cards share one action between pointer input and gamepad confirmation.
        static void BindChoice(VisualElement element, Action activate)
        {
            element.AddToClassList("choice");
            element.userData = activate;
            if (element is Button button) button.clicked += activate;
            else element.RegisterCallback<ClickEvent>(_ => activate());
        }

        readonly List<VisualElement> choices = new List<VisualElement>();
        VisualElement choiceScope, focusedChoice;
        int choiceIndex;
        Vector2 lastDirection;
        float repeatAt;

        void SetChoices(VisualElement scope, Button close = null)
        {
            bool rebuilding = scope == choiceScope;
            choiceScope = scope;
            hintHost = null;
            choices.Clear();
            if (scope != null) scope.Query(className: "choice").ToList(choices);
            if (choices.Count == 0 && close != null) choices.Add(close); // read-only buildings
            int first = choices.FindIndex(Available);
            if (!rebuilding && first >= 0 && choices[first].ClassListContains("red") && choices.Count > 1)
                first++; // never start on Cancel all
            SelectChoice(rebuilding ? choiceIndex : first);
            if (!rebuilding)
            {
                // A held shortcut or movement stick must not move the new menu selection.
                lastDirection = UsingGamepad ? MenuDirection(connectedPad) : Vector2.zero;
                repeatAt = float.PositiveInfinity;
            }
        }

        static bool Available(VisualElement e) => e.enabledInHierarchy && e.style.display.value != DisplayStyle.None;

        void SelectChoice(int index)
        {
            if (focusedChoice != null)
            {
                focusedChoice.RemoveFromClassList("pad-focus");
                focusedChoice.generateVisualContent -= DrawFocus;
                focusedChoice.MarkDirtyRepaint();
                focusedChoice = null;
            }
            if (choices.Count == 0) { choiceIndex = 0; return; }
            choiceIndex = Mathf.Clamp(index, 0, choices.Count - 1);
            if (!Available(choices[choiceIndex])) choiceIndex = choices.FindIndex(Available);
            if (!UsingGamepad || choiceIndex < 0) return;
            var element = choices[choiceIndex];
            focusedChoice = element;
            element.AddToClassList("pad-focus");
            element.generateVisualContent += DrawFocus;
            element.MarkDirtyRepaint();
            var scroll = element.GetFirstAncestorOfType<ScrollView>();
            if (scroll != null)
            {
                // Wait for layout after a sale rebuilds the market. Keep the item and price visible too.
                element.schedule.Execute(() =>
                {
                    if (focusedChoice != element) return;
                    var card = element;
                    while (card.parent != scroll.contentContainer && !card.ClassListContains("card")) card = card.parent;
                    scroll.ScrollTo(card);
                });
            }
        }

        // A child element disables text measurement on auto-sized UI Toolkit buttons.
        // Paint the highlight outside the control without changing its layout.
        static void DrawFocus(MeshGenerationContext context)
        {
            var e = context.visualElement;
            var p = context.painter2D;
            p.strokeColor = e.parent.ClassListContains("title-actions") ? new Color32(255, 244, 172, 255) : new Color32(63, 40, 107, 255);
            p.lineWidth = 4;
            float w = e.layout.width + 3, h = e.layout.height + 3;
            float r = Mathf.Min(e.resolvedStyle.borderTopLeftRadius + 3, Mathf.Min(w, h) / 2);
            p.BeginPath();
            p.MoveTo(new Vector2(w / 2, -3));
            p.ArcTo(new Vector2(w, -3), new Vector2(w, h), r);
            p.ArcTo(new Vector2(w, h), new Vector2(-3, h), r);
            p.ArcTo(new Vector2(-3, h), new Vector2(-3, -3), r);
            p.ArcTo(new Vector2(-3, -3), new Vector2(w, -3), r);
            p.ClosePath();
            p.Stroke();
        }

        static Vector2 MenuDirection(Gamepad pad)
        {
            var dir = pad.dpad.ReadValue();
            if (dir == Vector2.zero) dir = pad.leftStick.ReadValue();
            if (dir.sqrMagnitude < 0.25f) return Vector2.zero;
            // UI coordinates grow downwards.
            return Mathf.Abs(dir.x) > Mathf.Abs(dir.y) ? new Vector2(Mathf.Sign(dir.x), 0) : new Vector2(0, -Mathf.Sign(dir.y));
        }

        void NavigateMenu(Gamepad pad)
        {
            if (choices.Count == 0) return;
            if (choiceIndex < 0 || !Available(choices[choiceIndex])) SelectChoice(0);
            if (choiceIndex < 0) return;
            if (new PadButtons(pad).confirm.wasPressedThisFrame)
            {
                ((Action)choices[choiceIndex].userData)();
                return;
            }

            var dir = MenuDirection(pad);
            bool changed = dir != lastDirection;
            lastDirection = dir;
            if (dir == Vector2.zero || (!changed && Time.unscaledTime < repeatAt)) return;
            repeatAt = Time.unscaledTime + (changed ? 0.38f : 0.13f);

            // Use the actual layout so wrapped grids, offset rows, tabs and sparse maps all work.
            Vector2 origin = choices[choiceIndex].worldBound.center;
            float best = float.PositiveInfinity;
            int next = choiceIndex;
            for (int i = 0; i < choices.Count; i++)
            {
                if (!Available(choices[i])) continue;
                Vector2 delta = choices[i].worldBound.center - origin;
                float ahead = Vector2.Dot(delta, dir);
                if (ahead < 6f) continue;
                float sideways = Mathf.Abs(Vector2.Dot(delta, Vector2.Perpendicular(dir)));
                float score = ahead + 2f * sideways;
                if (score < best) { best = score; next = i; }
            }
            if (next != choiceIndex) SelectChoice(next);
        }
    }
}

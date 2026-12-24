using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.Controls;

namespace Cloudroot
{
    public struct InputFrame
    {
        public Vector2 move;
        public bool action;          // held
        public bool actionPressed;   // this frame
        public bool interact;        // pressed
        public bool dash;            // pressed
        public bool eat;             // pressed
        public bool hasAim;
        public Vector3 aim;          // world point under cursor
    }

    public interface IInputSource { InputFrame Read(); }

    // Keep the letter bindings on pads with a Nintendo layout. Prompts use these same controls.
    public readonly struct PadButtons
    {
        public readonly ButtonControl action, confirm, back, eat;

        public PadButtons(Gamepad pad)
        {
            bool swapped = pad.buttonSouth.shortDisplayName == "B" && pad.buttonEast.shortDisplayName == "A";
            action = swapped ? pad.buttonNorth : pad.buttonWest;
            confirm = swapped ? pad.buttonEast : pad.buttonSouth;
            back = swapped ? pad.buttonSouth : pad.buttonEast;
            eat = swapped ? pad.buttonWest : pad.buttonNorth;
        }
    }

    /// <summary>Keyboard + mouse + gamepad + on-screen touch controls.</summary>
    public class DeviceInput : IInputSource
    {
        // written by the on-screen touch controls
        public static Vector2 TouchMove;
        public static bool TouchAction, TouchInteract, TouchDash, TouchEat;
        bool lastAction;

        public InputFrame Read()
        {
            var f = new InputFrame();
            var kb = Keyboard.current;
            var mouse = Mouse.current;
            var pad = Gamepad.current;
            Vector2 m = Vector2.zero;
            var ui = Game.I != null ? Game.I.ui : null;
            bool uiOpen = ui != null && ui.BlocksGameplay;
            if (kb != null && !uiOpen)
            {
                if (kb.wKey.isPressed || kb.upArrowKey.isPressed) m.y += 1;
                if (kb.sKey.isPressed || kb.downArrowKey.isPressed) m.y -= 1;
                if (kb.dKey.isPressed || kb.rightArrowKey.isPressed) m.x += 1;
                if (kb.aKey.isPressed || kb.leftArrowKey.isPressed) m.x -= 1;
                f.action |= kb.spaceKey.isPressed;
                f.interact |= kb.eKey.wasPressedThisFrame;
                f.dash |= kb.leftShiftKey.wasPressedThisFrame || kb.rightShiftKey.wasPressedThisFrame;
                f.eat |= kb.fKey.wasPressedThisFrame || kb.qKey.wasPressedThisFrame;
            }
            if (pad != null && !uiOpen)
            {
                var s = pad.leftStick.ReadValue();
                if (s.magnitude > 0.2f) m += s;
                if (ui == null || !ui.IsPlacing)
                {
                    var buttons = new PadButtons(pad);
                    f.action |= buttons.action.isPressed || buttons.action.wasPressedThisFrame;
                    f.interact |= buttons.confirm.wasPressedThisFrame;
                    f.dash |= buttons.back.wasPressedThisFrame;
                    f.eat |= buttons.eat.wasPressedThisFrame;
                }
            }
            if (mouse != null && !uiOpen && (ui == null || !ui.UsingGamepad) && Game.I != null && Game.I.cam != null)
            {
                Vector2 sp = mouse.position.ReadValue();
                bool overUi = Game.I.ui != null && Game.I.ui.IsPointerOverUI(sp);
                if (!overUi && !(Web.Active ? ui.touchMode : Application.isMobilePlatform))
                {
                    f.hasAim = true;
                    f.aim = Game.I.cam.ScreenToGround(sp);
                    f.action |= mouse.leftButton.isPressed;
                    if (mouse.leftButton.wasPressedThisFrame || mouse.rightButton.wasPressedThisFrame) f.interact |= mouse.rightButton.wasPressedThisFrame;
                }
            }
            if (!uiOpen)
            {
                if (TouchMove.sqrMagnitude > 0.001f) m = TouchMove;
                f.action |= TouchAction;
                f.interact |= TouchInteract;
                f.dash |= TouchDash;
                f.eat |= TouchEat;
            }
            TouchInteract = TouchDash = TouchEat = false;
            f.move = Vector2.ClampMagnitude(m, 1f);
            f.actionPressed = f.action && !lastAction;
            lastAction = f.action;
            return f;
        }
    }
}

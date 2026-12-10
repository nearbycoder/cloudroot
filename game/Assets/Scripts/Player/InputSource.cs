using UnityEngine;
using UnityEngine.InputSystem;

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
            bool uiOpen = Game.I != null && Game.I.ui != null && Game.I.ui.BlocksGameplay;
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
                f.action |= pad.buttonSouth.isPressed || pad.rightTrigger.isPressed;
                f.interact |= pad.buttonWest.wasPressedThisFrame;
                f.dash |= pad.buttonEast.wasPressedThisFrame;
                f.eat |= pad.buttonNorth.wasPressedThisFrame;
            }
            if (mouse != null && !uiOpen && Game.I != null && Game.I.cam != null)
            {
                Vector2 sp = mouse.position.ReadValue();
                bool overUi = Game.I.ui != null && Game.I.ui.IsPointerOverUI(sp);
                if (!overUi && !Application.isMobilePlatform)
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

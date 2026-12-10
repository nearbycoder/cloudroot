using UnityEngine;
using UnityEngine.InputSystem;

namespace Cloudroot
{
    /// <summary>
    /// 2D camera: an orthographic view straight down onto the ground plane with an oblique shear so
    /// world height (y) maps to screen-up. Ground tiles stay perfectly square while upright sprites
    /// (vertical quads) show at full size — the classic top-down 2D look.
    /// Screen x = world x, screen y = world z + K * world y.
    /// </summary>
    public class CameraRig : MonoBehaviour
    {
        public const float K = 1f;          // how much height shows as screen-up
        const float Height = 40f;           // camera altitude (only affects depth range)

        public Camera cam;
        public Transform target;
        public float size = 6.4f;           // orthographic half-height in world units
        public float minSize = 4.2f, maxSize = 11f;
        public bool orbit;                  // title screen mode (slow drift)
        public Vector3 orbitCenter;
        Vector3 focus, focusVel, kick, shakeOff;
        float shake, orbitAngle, zoomTarget;
        float lastPinch;
        int lastW, lastH; float lastSize;

        /// <summary>The ground point currently at the centre of the screen (including shake).</summary>
        public Vector3 Focus { get; private set; }

        public void Init()
        {
            cam = gameObject.AddComponent<Camera>();
            cam.orthographic = true;
            cam.orthographicSize = size;
            cam.nearClipPlane = 1f;
            cam.farClipPlane = 120f;
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = new Color(0.66f, 0.84f, 1f);
            cam.allowHDR = true;
            cam.allowMSAA = true;
            gameObject.AddComponent<AudioListener>();
            zoomTarget = size;
            tag = "MainCamera";
        }

        public void Snap()
        {
            if (orbit) focus = orbitCenter;
            else if (target != null) focus = new Vector3(target.position.x, 0, target.position.z);
            focusVel = Vector3.zero;
            Apply(0);
        }

        public void Kick(Vector3 dir) { if (Prefs.Shake) kick += new Vector3(dir.x, 0, dir.z); }
        public void AddShake(float s) { if (Prefs.Shake) shake = Mathf.Min(0.8f, shake + s); }

        void LateUpdate()
        {
            float dt = Time.unscaledDeltaTime;
            if (orbit)
            {
                orbitAngle += dt * 0.12f;
                Vector3 goal = orbitCenter + new Vector3(Mathf.Cos(orbitAngle) * 2.5f, 0, Mathf.Sin(orbitAngle * 0.8f) * 1.6f);
                focus = Vector3.Lerp(focus, goal, 1f - Mathf.Exp(-dt * 1.5f));
            }
            else if (target != null)
            {
                Vector3 look = Vector3.zero;
                var p = target.GetComponent<Player>();
                if (p != null) look = new Vector3(p.velocity.x, 0, p.velocity.z) * 0.3f;
                Vector3 goal = new Vector3(target.position.x, 0, target.position.z) + look;
                focus = Vector3.SmoothDamp(focus, goal, ref focusVel, 0.2f, 100f, dt);
            }
            // zoom input
            var mouse = Mouse.current;
            if (mouse != null && !orbit && (Game.I == null || Game.I.ui == null || !Game.I.ui.IsPointerOverUI(mouse.position.ReadValue())))
            {
                float s = mouse.scroll.ReadValue().y;
                if (Mathf.Abs(s) > 0.01f) zoomTarget = Mathf.Clamp(zoomTarget * (s > 0 ? 0.88f : 1.14f), minSize, maxSize);
            }
            var ts = Touchscreen.current;
            if (ts != null && !orbit)
            {
                int active = 0; Vector2 a = default, b = default;
                foreach (var t in ts.touches)
                {
                    if (!t.press.isPressed) continue;
                    if (active == 0) a = t.position.ReadValue(); else if (active == 1) b = t.position.ReadValue();
                    active++;
                }
                if (active >= 2)
                {
                    float d = Vector2.Distance(a, b);
                    if (lastPinch > 0) zoomTarget = Mathf.Clamp(zoomTarget * (1f - (d - lastPinch) * 0.004f), minSize, maxSize);
                    lastPinch = d;
                }
                else lastPinch = 0;
            }
            size = Mathf.Lerp(size, orbit ? 7.2f : zoomTarget, 1f - Mathf.Exp(-dt * 8f));
            Apply(dt);
        }

        void Apply(float dt)
        {
            kick = Vector3.Lerp(kick, Vector3.zero, 1f - Mathf.Exp(-dt * 18f));
            shakeOff = Vector3.zero;
            if (shake > 0)
            {
                shake = Mathf.Max(0, shake - dt * 2.2f);
                float s = shake * shake;
                float t = Time.unscaledTime * 40f;
                shakeOff = new Vector3(Mathf.PerlinNoise(t, 0) - 0.5f, 0, Mathf.PerlinNoise(0, t) - 0.5f) * s * 1.4f;
            }
            Focus = focus + kick + shakeOff;
            transform.SetPositionAndRotation(new Vector3(Focus.x, Height, Focus.z - K * Height), Quaternion.Euler(90f, 0, 0));
            UpdateProjection();
            Shader.SetGlobalVector("_CR_Focus", Focus);
        }

        void UpdateProjection()
        {
            if (cam == null) return;
            int w = cam.pixelWidth, h = cam.pixelHeight;
            if (w == lastW && h == lastH && Mathf.Abs(size - lastSize) < 1e-4f) return;
            lastW = w; lastH = h; lastSize = size;
            cam.orthographicSize = size;
            float aspect = h > 0 ? w / (float)h : 16f / 9f;
            var ortho = Matrix4x4.Ortho(-size * aspect, size * aspect, -size, size, cam.nearClipPlane, cam.farClipPlane);
            var shear = Matrix4x4.identity;
            shear.m12 = K; // view-space y += K * view-space z  (view z = height - camera height)
            cam.projectionMatrix = ortho * shear;
        }

        // ---------------- explicit conversions (independent of Unity's ray helpers) ----------------
        public float Aspect => cam != null && cam.pixelHeight > 0 ? cam.pixelWidth / (float)cam.pixelHeight : 16f / 9f;

        public Vector3 WorldToScreen(Vector3 p)
        {
            var r = cam.pixelRect;
            float vx = (p.x - Focus.x) / (2f * size * Aspect) + 0.5f;
            float vy = (p.z + K * p.y - Focus.z) / (2f * size) + 0.5f;
            return new Vector3(r.x + vx * r.width, r.y + vy * r.height, 1f);
        }

        /// <summary>Ground-plane (y = 0) point under a screen position.</summary>
        public Vector3 ScreenToGround(Vector2 sp)
        {
            var r = cam.pixelRect;
            float vx = (sp.x - r.x) / Mathf.Max(1f, r.width) - 0.5f;
            float vy = (sp.y - r.y) / Mathf.Max(1f, r.height) - 0.5f;
            return new Vector3(Focus.x + vx * 2f * size * Aspect, 0, Focus.z + vy * 2f * size);
        }

        /// <summary>Visible ground rectangle (min x, min z, max x, max z) with a margin.</summary>
        public Vector4 VisibleGround(float margin = 0f)
        {
            float hw = size * Aspect + margin, hh = size + margin;
            return new Vector4(Focus.x - hw, Focus.z - hh, Focus.x + hw, Focus.z + hh);
        }
    }
}

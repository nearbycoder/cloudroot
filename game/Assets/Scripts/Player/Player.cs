using UnityEngine;

namespace Cloudroot
{
    /// <summary>Sprig: movement, harvesting, energy, hearts, procedural animation.</summary>
    public class Player : MonoBehaviour
    {
        public IInputSource input;
        public int hp, maxHp;
        public float energy;
        public int toolTier;
        public bool dead;
        public Vector3 facing = Vector3.back;
        public Vector3 velocity;
        public object target;          // ResourceNode or Gloomling
        public object preferTarget;    // hint from bot / mouse
        public const float Radius = 0.28f;

        Transform rig, flip, body, leaf, footL, footR, toolPivot, tool;
        SpriteRenderer bodySr, shadow;
        Sprite bodySprite, blinkSprite, happySprite, effortSprite, hurtSprite;
        float happyT, hurtFaceT, hopT, hopDur;
        SpriteRenderer[] parts;
        float blinkT = 2f, faceSign = 1f, hurtFlash;
        float swingT, swingDur, walkPhase, stepT, invuln, deadT, dashT, dashCd, regenT, idleT;
        bool hitApplied;
        Vector3 dashDir;
        float leafVel, leafAngle;
        public InputFrame last;
        int lastToolTier = -1;

        public float MaxEnergy => Balance.BaseEnergy * (Game.I.prog.Has("vitality") ? 1.5f : 1f);
        public int MaxHpCalc => (Balance.BaseHearts + (Game.I.prog.Has("mending") ? 1 : 0)) * 2;
        public float PickupRadius => Balance.BasePickupRadius * (Game.I.prog.Has("magnet_paws") ? 2f : 1f);
        public int Damage => Db.Tool(toolTier).damage + (Game.I.prog.Has("sturdy_swing") ? 1 : 0);
        public float Speed => Balance.MoveSpeed * (Game.I.prog.Has("sky_dash") ? 1.15f : 1f);
        public bool Swinging => swingT > 0;

        public void Init()
        {
            if (rig != null) Destroy(rig.gameObject);
            if (shadow != null) Destroy(shadow.gameObject);
            rig = new GameObject("Rig").transform;
            rig.SetParent(transform, false);
            rig.localScale = Vector3.one * 1.15f;
            flip = new GameObject("Flip").transform;
            flip.SetParent(rig, false);
            // feet in front of the body's base, body raised a touch so the feet peek out
            footL = Art.MakeSprite("sprig_foot", flip, new Color(0.95f, 0.86f, 0.72f), 1).transform;
            footR = Art.MakeSprite("sprig_foot", flip, new Color(0.95f, 0.86f, 0.72f), 1).transform;
            footL.localPosition = new Vector3(-0.13f, 0.03f, 0); footR.localPosition = new Vector3(0.13f, 0.03f, 0);
            if (!Art.HasSprite("sprig_foot")) { footL.localScale = footR.localScale = Vector3.one * 0.2f; }
            bodySr = Art.MakeSprite("sprig_body", flip, new Color(1f, 0.96f, 0.86f), 0);
            body = bodySr.transform;
            body.localPosition = new Vector3(0, 0.05f, 0);
            if (!Art.HasSprite("sprig_body")) body.localScale = Vector3.one * 0.7f;
            bodySprite = bodySr.sprite;
            blinkSprite = Art.Sprite("sprig_body_blink");
            happySprite = Art.Sprite("sprig_body_happy");
            effortSprite = Art.Sprite("sprig_body_effort");
            hurtSprite = Art.Sprite("sprig_body_hurt");
            float bodyH = bodySr.sprite.bounds.size.y * body.localScale.y;
            leaf = Art.MakeSprite("sprig_leaf", body, new Color(0.42f, 0.83f, 0.35f), 2).transform;
            leaf.localPosition = new Vector3(0.0f, bodyH * 0.9f / Mathf.Max(0.01f, body.localScale.y), 0);
            if (!Art.HasSprite("sprig_leaf")) leaf.localScale = Vector3.one * 0.35f;
            toolPivot = new GameObject("ToolPivot").transform;
            toolPivot.SetParent(flip, false);
            toolPivot.localPosition = new Vector3(0.24f, 0.26f, 0);
            shadow = Art.Shadow(transform, 0.62f);
            RefreshTool();
            if (GetComponent<YSort>() == null) gameObject.AddComponent<YSort>();
            maxHp = MaxHpCalc;
            if (hp <= 0) hp = maxHp;
        }

        public void RefreshTool()
        {
            if (tool != null) Destroy(tool.gameObject);
            var def = Db.Tool(toolTier);
            var sr = Art.MakeSprite(def.id, toolPivot, new Color(0.6f, 0.45f, 0.3f), 3);
            tool = sr.transform;
            tool.localPosition = new Vector3(0, -0.12f, 0);
            if (!Art.HasSprite(def.id)) tool.localScale = new Vector3(0.12f, 0.5f, 1f);
            lastToolTier = toolTier;
            parts = rig.GetComponentsInChildren<SpriteRenderer>(true);
            GetComponent<YSort>()?.Collect();
        }

        void Update()
        {
            var g = Game.I;
            if (g == null) return;
            float dt = Time.deltaTime;
            if (lastToolTier != toolTier) RefreshTool();
            maxHp = MaxHpCalc;
            if (g.state != GameState.Playing) { Animate(dt, Vector3.zero); return; }
            if (dead)
            {
                deadT -= dt;
                if (deadT <= 0) Respawn();
                return;
            }
            var f = input != null ? input.Read() : default;
            last = f;

            // ---- movement ----
            Vector3 wish = new Vector3(f.move.x, 0, f.move.y);
            if (Swinging) wish *= 0.35f;
            Vector3 targetVel = wish * Speed;
            velocity = Vector3.Lerp(velocity, targetVel, 1f - Mathf.Exp(-dt * 14f));
            if (dashT > 0) { dashT -= dt; velocity = dashDir * 13f; if (Random.value < 0.6f) Fx.Puff(transform.position, 1, new Color(1, 1, 1, 0.6f)); }
            dashCd -= dt;
            if (f.dash && g.prog.Has("sky_dash") && dashCd <= 0)
            {
                dashDir = wish.sqrMagnitude > 0.01f ? wish.normalized : facing;
                dashT = 0.16f; dashCd = 0.7f;
                Sfx.Play("dash", transform.position, 0.1f);
            }
            Vector3 before = transform.position;
            transform.position = g.world.Move(transform.position, velocity * dt, Radius);
            Vector3 moved = transform.position - before;
            if (wish.sqrMagnitude > 0.01f && !Swinging) facing = Vector3.Slerp(facing, wish.normalized, 1f - Mathf.Exp(-dt * 16f));

            // footsteps
            float spd = moved.magnitude / Mathf.Max(dt, 1e-5f);
            if (spd > 0.5f)
            {
                stepT -= dt * spd / Balance.MoveSpeed;
                if (stepT <= 0) { stepT = 0.3f; Fx.Puff(transform.position + Vector3.up * 0.03f, 1, new Color(1f, 1f, 1f, 0.45f)); Sfx.Play("step", transform.position, 0.2f, 0.35f); }
            }

            // ---- targeting ----
            if (f.hasAim) preferTarget = g.ObjectAt(f.aim);
            else if (input is DeviceInput) preferTarget = null;
            target = g.FindTarget(transform.position, facing, preferTarget);

            // ---- swinging ----
            if (Swinging)
            {
                swingT -= dt;
                float k = 1f - swingT / swingDur;
                if (!hitApplied && k >= 0.45f)
                {
                    hitApplied = true;
                    ApplyHit();
                }
            }
            else if (f.action && target != null)
            {
                StartSwing();
            }
            else if (f.actionPressed && target == null)
            {
                // whiff — still feels responsive
                swingDur = swingT = Balance.SwingTime * 0.8f; hitApplied = true;
                Sfx.Play("swing", transform.position, 0.15f, 0.5f);
            }

            if (f.interact) g.Interact(transform.position, f.hasAim ? f.aim : (Vector3?)null);
            if (f.eat) g.EatBest();

            // ---- energy & health regen ----
            if (!Swinging && energy < MaxEnergy * Balance.PassiveEnergyRegenCap) energy = Mathf.Min(MaxEnergy * Balance.PassiveEnergyRegenCap, energy + Balance.PassiveEnergyRegen * dt);
            if (invuln > 0) invuln -= dt;
            if (g.prog.Has("mending") && hp < maxHp)
            {
                regenT += dt;
                if (regenT > 18f) { regenT = 0; hp++; }
            }
            Animate(dt, moved / Mathf.Max(dt, 1e-5f));
        }

        void StartSwing()
        {
            float slow = energy <= 0 ? 2.0f : 1f;
            swingDur = swingT = Balance.SwingTime * slow;
            hitApplied = false;
            Vector3 tp = TargetPos(target);
            Vector3 d = tp - transform.position; d.y = 0;
            if (d.sqrMagnitude > 0.001f) facing = d.normalized;
            energy = Mathf.Max(0, energy - Balance.SwingCost);
            Sfx.Play("swing", transform.position, 0.15f, 0.35f);
        }

        void ApplyHit()
        {
            var g = Game.I;
            if (target is ResourceNode n && !n.dead)
            {
                if ((n.Pos - transform.position).magnitude <= Balance.Reach + n.BlockRadius + 0.5f) n.Hit(Damage, transform.position);
            }
            else if (target is Gloomling e && e != null)
            {
                if ((e.Pos - transform.position).magnitude <= Balance.Reach + 0.6f) e.Hit(Damage, transform.position);
            }
        }

        public static Vector3 TargetPos(object t)
        {
            if (t is ResourceNode n) return n.Pos;
            if (t is Gloomling e) return e.Pos;
            if (t is Component c) return c.transform.position;
            return Vector3.zero;
        }

        public void Hurt(int n, Vector3 from)
        {
            if (dead || invuln > 0) return;
            hp -= n; invuln = 1.0f;
            Vector3 k = transform.position - from; k.y = 0;
            velocity = k.normalized * 7f;
            Fx.Shake(0.25f);
            hurtFlash = 0.12f; hurtFaceT = 0.6f;
            Fx.Burst(transform.position + Vector3.up * 0.5f, new Color(1f, 0.4f, 0.5f), 10, 3f);
            Sfx.Play("hurt", transform.position, 0.1f);
            Game.I.ui?.FlashDamage();
            if (hp <= 0) Die();
        }

        void Die()
        {
            dead = true; deadT = 2.5f;
            Game.I.stats.deaths++;
            Fx.Burst(transform.position + Vector3.up * 0.5f, new Color(1f, 0.95f, 0.85f), 30, 5f);
            Sfx.Play("faint", transform.position);
            rig.gameObject.SetActive(false);
            if (shadow) shadow.enabled = false;
            Game.I.ui?.Toast("You fainted! Waking up at home…", new Color(1f, 0.6f, 0.6f));
            Game.I.Log("death");
        }

        void Respawn()
        {
            dead = false;
            hp = maxHp;
            energy = Mathf.Max(energy, MaxEnergy * 0.5f);
            transform.position = Game.I.HomeSpawn;
            rig.gameObject.SetActive(true);
            if (shadow) shadow.enabled = true;
            invuln = 2f;
            Fx.Sparkle(transform.position + Vector3.up * 0.5f, new Color(0.7f, 1f, 0.7f), 20);
            StartCoroutine(Fx.PopIn(rig, 0.4f, 0f));
        }

        /// <summary>Happy face (and optionally a little celebratory hop).</summary>
        public void Cheer(float dur, bool hop = false)
        {
            happyT = Mathf.Max(happyT, dur);
            if (hop && hopT <= 0) { hopDur = hopT = 0.42f; }
        }

        public void Teleport(Vector3 p) { transform.position = p; velocity = Vector3.zero; }

        // ---------------- procedural 2D animation ----------------
        void Animate(float dt, Vector3 vel)
        {
            if (rig == null) return;
            float spd = new Vector3(vel.x, 0, vel.z).magnitude;
            float moving = Mathf.Clamp01(spd / Balance.MoveSpeed);
            walkPhase += dt * (7f + spd * 2.4f) * (moving > 0.05f ? 1 : 0);
            idleT += dt;
            // face left/right by mirroring (keep the last horizontal direction)
            if (Mathf.Abs(facing.x) > 0.2f) faceSign = Mathf.Sign(facing.x);
            var fs = flip.localScale;
            fs.x = Mathf.MoveTowards(fs.x, faceSign, dt * 14f);
            if (Mathf.Abs(fs.x) < 0.2f) fs.x = 0.2f * Mathf.Sign(faceSign);
            flip.localScale = fs;

            float hop = Mathf.Abs(Mathf.Sin(walkPhase)) * 0.09f * moving;
            float breathe = Mathf.Sin(idleT * 2.4f) * 0.03f * (1 - moving);
            float swingK = Swinging ? 1f - swingT / Mathf.Max(0.01f, swingDur) : 0f;
            // anticipation squash while winding up, stretch on the strike, settle after
            float squash = 0f;
            if (Swinging) squash = swingK < 0.4f ? Mathf.Sin(swingK / 0.4f * Mathf.PI * 0.5f) * 0.16f : -Mathf.Sin((swingK - 0.4f) / 0.6f * Mathf.PI) * 0.14f;
            float land = moving > 0.05f ? Mathf.Max(0, Mathf.Cos(walkPhase * 2f)) * 0.07f * moving : 0f;
            // celebratory hop
            float jump = 0f, jumpSquash = 0f;
            if (hopT > 0)
            {
                hopT -= dt;
                float k = 1f - hopT / Mathf.Max(0.01f, hopDur);
                jump = Mathf.Sin(k * Mathf.PI) * 0.45f;
                jumpSquash = k < 0.15f ? Mathf.Sin(k / 0.15f * Mathf.PI) * 0.18f : -Mathf.Sin((k - 0.15f) / 0.85f * Mathf.PI) * 0.12f;
            }
            float sq = squash + jumpSquash + land;
            if (body != null)
            {
                body.localPosition = new Vector3(0, 0.05f + hop + jump, 0);
                body.localScale = new Vector3(1 + sq + breathe, 1 - sq * 1.15f - breathe + hop * 0.8f, 1);
                body.localRotation = Quaternion.Euler(0, 0, -moving * 7f - (Swinging && swingK > 0.4f ? Mathf.Sin((swingK - 0.4f) / 0.6f * Mathf.PI) * 12f : 0f) + (Swinging && swingK <= 0.4f ? swingK / 0.4f * 6f : 0f) + Mathf.Sin(walkPhase) * 4f * moving);
            }
            if (shadow != null) shadow.transform.localScale = new Vector3(0.62f, 0.26f, 1f) * (1f - jump * 0.6f);
            float sw = Mathf.Sin(walkPhase);
            if (footL != null) footL.localPosition = new Vector3(-0.13f + sw * 0.06f * moving, 0.03f + Mathf.Max(0, sw) * 0.07f * moving, 0);
            if (footR != null) footR.localPosition = new Vector3(0.13f - sw * 0.06f * moving, 0.03f + Mathf.Max(0, -sw) * 0.07f * moving, 0);
            // leaf spring (rotates around its stem base)
            float accel = moving * 34f + (Swinging ? 55f * Mathf.Sin(swingK * Mathf.PI) : 0f) + (hopT > 0 ? -60f : 0f);
            // sub-stepped spring so high timescales stay stable
            int sub = Mathf.Clamp(Mathf.CeilToInt(dt / 0.012f), 1, 30);
            float h = dt / sub;
            for (int i = 0; i < sub; i++)
            {
                leafVel += (-leafAngle * 70f - leafVel * 7f + accel) * h;
                leafAngle += leafVel * h;
            }
            if (float.IsNaN(leafAngle) || float.IsNaN(leafVel)) { leafAngle = 0; leafVel = 0; }
            leafAngle = Mathf.Clamp(leafAngle, -45f, 45f);
            if (leaf != null) leaf.localRotation = Quaternion.Euler(0, 0, leafAngle + Mathf.Sin(idleT * 1.7f) * 5f);
            // tool: raised back over the head -> strike down in front
            if (toolPivot != null)
            {
                float a;
                if (Swinging) a = swingK < 0.4f ? Mathf.Lerp(-20f, 75f, Ease.OutCubic(swingK / 0.4f)) : Mathf.Lerp(75f, -100f, Ease.OutCubic((swingK - 0.4f) / 0.6f));
                else a = -20f + Mathf.Sin(walkPhase) * 12f * moving + Mathf.Sin(idleT * 2.4f) * 3f;
                toolPivot.localRotation = Quaternion.Euler(0, 0, a);
                toolPivot.localPosition = new Vector3(0.24f, 0.26f + hop + jump, 0);
            }
            // face: hurt > effort > happy > blink > neutral
            blinkT -= dt;
            if (happyT > 0) happyT -= dt;
            if (hurtFaceT > 0) hurtFaceT -= dt;
            if (blinkT < -0.12f) blinkT = Random.Range(2.2f, 5f);
            if (bodySr != null)
            {
                Sprite face = bodySprite;
                if (hurtFaceT > 0 && hurtSprite != null) face = hurtSprite;
                else if (Swinging && effortSprite != null) face = effortSprite;
                else if (happyT > 0 && happySprite != null) face = happySprite;
                else if (blinkT <= 0 && blinkSprite != null) face = blinkSprite;
                if (face != null) bodySr.sprite = face;
            }
            // hit flash + invulnerability flicker
            if (hurtFlash > 0) { hurtFlash -= dt; SpriteFx.Flash(parts, hurtFlash > 0 ? 0.9f : 0f); }
            if (invuln > 0 && !dead) rig.gameObject.SetActive(Mathf.Repeat(invuln * 12f, 1f) > 0.3f || invuln > 1.5f);
            else if (!dead && !rig.gameObject.activeSelf) rig.gameObject.SetActive(true);
        }
    }
}

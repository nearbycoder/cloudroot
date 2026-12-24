using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Networking;

namespace Cloudroot
{
    /// <summary>Pooled SFX with pitch variation & rate limiting, plus crossfading music and ambience.</summary>
    public class Sfx : MonoBehaviour
    {
        static Sfx I;
        public static bool Muted;
        readonly List<AudioSource> pool = new List<AudioSource>();
        readonly Dictionary<string, float> lastPlayed = new Dictionary<string, float>();
        readonly Dictionary<string, AudioClip[]> variants = new Dictionary<string, AudioClip[]>();
        AudioSource musicA, musicB, ambience;
        bool aActive;
        string currentMusic;
        float musicVol = 1f;
        int next;
        float pickupChain; float pickupT;

        public static void Create(Transform parent)
        {
            var go = new GameObject("Audio");
            go.transform.SetParent(parent, false);
            I = go.AddComponent<Sfx>();
            for (int i = 0; i < 24; i++)
            {
                var s = go.AddComponent<AudioSource>();
                s.playOnAwake = false; s.spatialBlend = 0f;
                I.pool.Add(s);
            }
            I.musicA = go.AddComponent<AudioSource>(); I.musicA.loop = true; I.musicA.playOnAwake = false;
            I.musicB = go.AddComponent<AudioSource>(); I.musicB.loop = true; I.musicB.playOnAwake = false;
            I.ambience = go.AddComponent<AudioSource>(); I.ambience.loop = true; I.ambience.playOnAwake = false;
        }

        AudioClip[] Variants(string name)
        {
            if (variants.TryGetValue(name, out var v)) return v;
            var list = new List<AudioClip>();
            var c = Art.Clip(name); if (c != null) list.Add(c);
            for (int i = 1; i <= 6; i++) { var cv = Art.Clip(name + "_" + i); if (cv != null) list.Add(cv); }
            v = list.ToArray();
            variants[name] = v;
            return v;
        }

        public static void Play(string name, Vector3? pos = null, float pitchVar = 0.08f, float vol = 1f, float pitch = 1f)
        {
            if (I == null || Muted) return;
            var vs = I.Variants(name);
            if (vs.Length == 0) return;
            float now = Time.unscaledTime;
            if (I.lastPlayed.TryGetValue(name, out float lp) && now - lp < 0.045f) return;
            I.lastPlayed[name] = now;
            float att = 1f;
            float pan = 0f;
            if (pos.HasValue && Game.I != null && Game.I.player != null && Game.I.cam != null)
            {
                float d = Vector3.Distance(pos.Value, Game.I.player.transform.position);
                att = Mathf.Clamp01(1.25f - d / 18f);
                if (att <= 0.02f) return;
                var sp = Game.I.cam.WorldToScreen(pos.Value);
                pan = Mathf.Clamp((sp.x / Mathf.Max(1f, Screen.width) - 0.5f) * 0.7f, -0.6f, 0.6f);
            }
            var s = I.pool[I.next]; I.next = (I.next + 1) % I.pool.Count;
            s.clip = vs[Random.Range(0, vs.Length)];
            s.pitch = pitch * (1f + Random.Range(-pitchVar, pitchVar));
            s.volume = vol * att * Prefs.Sfx * Prefs.Master;
            s.panStereo = pan;
            s.Play();
        }

        /// <summary>Pickup sound that rises in pitch when collecting many items quickly.</summary>
        public static void Pickup(bool glim)
        {
            if (I == null) return;
            float now = Time.unscaledTime;
            if (now - I.pickupT > 0.6f) I.pickupChain = 0;
            I.pickupT = now;
            I.pickupChain = Mathf.Min(I.pickupChain + 1, 12);
            Play(glim ? "pickup_glim" : "pickup", null, 0.02f, 0.7f, 1f + I.pickupChain * 0.045f);
        }

        public static void Music(string name, float fade = 2f)
        {
            if (I == null || I.currentMusic == name) return;
            I.currentMusic = name;
            var clip = Art.Clip(name);
            I.StopAllCoroutines();
            I.fading = false;
            I.StartCoroutine(clip == null && Web.Active ? I.Fetch(name, fade) : I.Crossfade(clip, fade));
        }

        /// <summary>The web build leaves the music out, so the game can start sooner. It joins in once it has arrived.</summary>
        System.Collections.IEnumerator Fetch(string name, float fade)
        {
            using var get = UnityWebRequestMultimedia.GetAudioClip(Application.streamingAssetsPath + "/" + name + ".mp3", AudioType.MPEG);
            yield return get.SendWebRequest();
            if (get.result != UnityWebRequest.Result.Success) { currentMusic = null; yield break; }
            var clip = Art.AddClip(name, DownloadHandlerAudioClip.GetContent(get));
            while (clip.loadState == AudioDataLoadState.Loading) yield return null;   // the browser is still decoding it
            yield return Crossfade(clip, fade);
        }
        bool fading;

        System.Collections.IEnumerator Crossfade(AudioClip clip, float fade)
        {
            fading = true;
            var from = aActive ? musicA : musicB;
            var to = aActive ? musicB : musicA;
            aActive = !aActive;
            to.clip = clip;
            to.volume = 0;
            if (clip != null) to.Play();
            float fromStart = from.volume;
            for (float t = 0; t < fade; t += Time.unscaledDeltaTime)
            {
                float k = t / fade;
                from.volume = fromStart * (1 - k);
                to.volume = TargetMusicVol * k;
                yield return null;
            }
            from.Stop();
            to.volume = TargetMusicVol;
            fading = false;
        }

        static float TargetMusicVol => Muted ? 0 : Prefs.Music * Prefs.Master * 0.55f * (I != null ? I.musicVol : 1f);

        public static void Ambience(string name, float vol)
        {
            if (I == null) return;
            var c = Art.Clip(name);
            if (c == null) return;
            if (I.ambience.clip != c) { I.ambience.clip = c; I.ambience.Play(); }
            I.ambience.volume = Muted ? 0 : vol * Prefs.Sfx * Prefs.Master;
        }

        public static void Duck(float v) { if (I != null) I.musicVol = v; }

        void Update()
        {
            var active = aActive ? musicA : musicB;
            if (active == null || !active.isPlaying || fading) return;
            active.volume = Mathf.MoveTowards(active.volume, TargetMusicVol, Time.unscaledDeltaTime * 0.5f);
            // generated tracks aren't seamless loops: crossfade back to the start before the end
            var c = active.clip;
            if (c != null && c.length > 12f && active.time > c.length - 3.5f) StartCoroutine(Crossfade(c, 3f));
        }
    }
}

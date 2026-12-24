using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEngine;

namespace Cloudroot
{
    /// <summary>Records bot run metrics, events, problems, errors and screenshots; writes a report on exit.</summary>
    public class BotMetrics : MonoBehaviour
    {
        string dir;
        readonly StringBuilder events = new StringBuilder();
        readonly StringBuilder samples = new StringBuilder();
        readonly List<string> problems = new List<string>();
        readonly List<string> errors = new List<string>();
        readonly Dictionary<string, float> firsts = new Dictionary<string, float>();
        float sampleT, shotT, shotInterval, fpsAccum; int fpsFrames;
        int shotIndex;
        Game g;
        float realStart;
        int levelShots;

        public void Init(BotBrain b)
        {
            g = Game.I;
            dir = Args.Str("-botOut", Path.Combine(Application.persistentDataPath, "botrun-" + DateTime.Now.ToString("yyyyMMdd-HHmmss")));
            Directory.CreateDirectory(dir);
            shotInterval = Args.Float("-botShots", 120f);
            shotT = 8f;
            realStart = Time.realtimeSinceStartup;
            g.Event += OnEvent;
            Application.logMessageReceived += OnLog;
            samples.AppendLine("t,level,xp,glims,islands,structures,nodes,energy,hp,tool,skills,fps,drops,gloomlings");
            OnEvent("bot start");
        }

        void OnDestroy() { Application.logMessageReceived -= OnLog; }

        void OnLog(string msg, string stack, LogType type)
        {
            if (type == LogType.Error || type == LogType.Exception || type == LogType.Assert)
            {
                string line = $"[{g.playTime:F0}s] {type}: {msg}\n{stack}";
                if (errors.Count < 200) errors.Add(line);
            }
        }

        void OnEvent(string e)
        {
            events.AppendLine($"{g.playTime,8:F1}  {e}");
            string key = e.Split(' ')[0];
            if (e.StartsWith("level ")) key = e;
            if (e.StartsWith("buy island")) key = "island#" + g.islandsBought;
            if (e.StartsWith("objective ")) key = e;
            if (e.StartsWith("skill ")) key = e;
            if (e.StartsWith("build ")) key = e;
            if (!firsts.ContainsKey(key)) firsts[key] = g.playTime;
            if (e.StartsWith("buy island") && g.islandsBought <= 4) StartCoroutine(DelayedShot("island" + g.islandsBought, 2.5f));
            if (e.StartsWith("level ") && (++levelShots % 4 == 1)) StartCoroutine(DelayedShot(e.Replace(' ', '_'), 0.4f));
            if (e == "night") StartCoroutine(DelayedShot("night", 6f));
        }

        IEnumerator DelayedShot(string tag, float delayGame)
        {
            yield return new WaitForSeconds(delayGame);
            Shot(tag);
        }

        public void Problem(string p)
        {
            OnEvent("PROBLEM " + p);
            if (problems.Count < 300) problems.Add($"[{g.playTime:F0}s] {p}");
        }

        public void Shot(string tag, Action after = null)
        {
            string file = Path.Combine(dir, $"shot_{shotIndex++:000}_{tag}_{g.playTime:0}s.png");
            ScreenCapture.CaptureScreenshot(file);
            if (after != null) StartCoroutine(AfterFrames(after));
        }

        IEnumerator AfterFrames(Action a) { yield return new WaitForEndOfFrame(); yield return null; yield return null; a(); }

        void Update()
        {
            fpsAccum += Time.unscaledDeltaTime; fpsFrames++;
            if (g.state != GameState.Playing) return;
            sampleT -= Time.deltaTime;
            if (sampleT <= 0)
            {
                sampleT = 15f;
                float fps = fpsFrames / Mathf.Max(0.001f, fpsAccum); fpsAccum = 0; fpsFrames = 0;
                var p = g.player;
                samples.AppendLine($"{g.playTime:F0},{g.prog.level},{g.prog.xp},{g.inv.Get("glim")},{g.islandsBought},{Structure.All.Count},{g.world.nodes.Count},{p.energy:F0},{p.hp},{p.toolTier},{g.prog.learned.Count},{fps:F0},{Drop.All.Count},{Gloomling.All.Count}");
            }
            shotT -= Time.deltaTime;
            if (shotT <= 0) { shotT = shotInterval; Shot("periodic"); }
        }

        public void Finish(string why)
        {
            OnEvent("bot end: " + why);
            Shot("final");
            StartCoroutine(FinishRoutine(why));
        }

        IEnumerator FinishRoutine(string why)
        {
            yield return new WaitForEndOfFrame();
            yield return null;
            var sb = new StringBuilder();
            sb.AppendLine("# Cloudroot bot report");
            sb.AppendLine($"end: {why}");
            sb.AppendLine($"game time: {g.playTime:F0}s ({g.playTime / 60f:F1} min) · real time: {Time.realtimeSinceStartup - realStart:F0}s · timescale {Time.timeScale}");
            sb.AppendLine($"level {g.prog.level} · islands {g.islandsBought}/24 · biomes {g.biomesReached.Count}/5 · skills {g.prog.learned.Count}/24 · tool tier {g.player.toolTier} · beacon {g.beaconBuilt}");
            sb.AppendLine($"glims now {g.inv.Get("glim")} · earned {g.stats.glimsEarned} · harvested {g.stats.nodesHarvested} · crafted {g.stats.itemsCrafted} · structures {g.stats.structuresBuilt} · wishes {g.stats.wishesGranted} · deaths {g.stats.deaths} · kills {g.stats.enemiesDefeated}");
            sb.AppendLine($"objective index: {g.objectives.index}/{g.objectives.goals.Count} (current: {g.objectives.Current?.text ?? "all done"})");
            sb.AppendLine($"feats: {g.feats.Count}/{Feats.All.Count}");
            sb.AppendLine($"problems: {problems.Count} · errors: {errors.Count}");
            sb.AppendLine();
            sb.AppendLine("## Milestones (first occurrence, game seconds)");
            var keys = new List<string>(firsts.Keys);
            keys.Sort((a, b) => firsts[a].CompareTo(firsts[b]));
            foreach (var k in keys) sb.AppendLine($"{firsts[k],8:F0}s  {k}");
            sb.AppendLine();
            sb.AppendLine("## Inventory");
            foreach (var kv in g.inv.All()) sb.Append($"{kv.Key}:{kv.Value}  ");
            sb.AppendLine();
            sb.AppendLine();
            sb.AppendLine("## Problems");
            foreach (var p in problems) sb.AppendLine(p);
            sb.AppendLine();
            sb.AppendLine("## Errors");
            foreach (var e in errors) sb.AppendLine(e);
            File.WriteAllText(Path.Combine(dir, "report.md"), sb.ToString());
            File.WriteAllText(Path.Combine(dir, "events.log"), events.ToString());
            File.WriteAllText(Path.Combine(dir, "samples.csv"), samples.ToString());
            Debug.Log("BOT REPORT WRITTEN: " + dir);
            if (Web.Active) Debug.Log(sb.ToString());   // the console is the only way out of a browser
            yield return new WaitForSecondsRealtime(0.5f);
            if (!Args.Has("-botStay")) Application.Quit();
        }
    }
}

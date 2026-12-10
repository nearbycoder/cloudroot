using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace Cloudroot
{
    [Serializable] public class IslandSave { public int ix, iz; public int bloom; public int bloomLevel; }
    [Serializable] public class NodeSave { public string id; public int gx, gz, hp; }
    [Serializable] public class StructSave { public string id; public int gx, gz; public List<string> queue = new List<string>(); public float progress; public float timer; }
    [Serializable] public class WishSave { public int ix, iz; public string item; public int count; public int reward; }

    [Serializable]
    public class Stats
    {
        public int nodesHarvested, itemsCrafted, structuresBuilt, enemiesDefeated, wishesGranted, chestsOpened, deaths, glimsEarned, foodEaten;
    }

    [Serializable]
    public class SaveData
    {
        public int version = 1;
        public int seed;
        public float playTime;
        public float dayTime;
        public Vector3 playerPos;
        public float energy;
        public int hp;
        public int toolTier;
        public List<KV> items = new List<KV>();
        public int level = 1, xp, skillPoints;
        public List<string> skills = new List<string>();
        public List<IslandSave> islands = new List<IslandSave>();
        public List<NodeSave> nodes = new List<NodeSave>();
        public List<StructSave> structures = new List<StructSave>();
        public List<WishSave> wishes = new List<WishSave>();
        public int islandsBought;
        public bool beaconBuilt;
        public List<string> feats = new List<string>();
        public List<string> seenTips = new List<string>();
        public List<KV> counters = new List<KV>();
        public Stats stats = new Stats();
    }

    public static class SaveSystem
    {
        public static string Slot = "save0";
        public static string PathFor(string slot) => Path.Combine(Application.persistentDataPath, slot + ".json");
        public static bool Exists() => File.Exists(PathFor(Slot));

        public static void Write(SaveData d)
        {
            try
            {
                var json = JsonUtility.ToJson(d);
                var p = PathFor(Slot);
                var tmp = p + ".tmp";
                File.WriteAllText(tmp, json);
                if (File.Exists(p)) File.Delete(p);
                File.Move(tmp, p);
            }
            catch (Exception e) { Debug.LogWarning("Save failed: " + e.Message); }
        }

        public static SaveData Read()
        {
            try
            {
                var p = PathFor(Slot);
                if (!File.Exists(p)) return null;
                return JsonUtility.FromJson<SaveData>(File.ReadAllText(p));
            }
            catch (Exception e) { Debug.LogWarning("Load failed: " + e.Message); return null; }
        }

        public static void Delete() { try { File.Delete(PathFor(Slot)); } catch { } }
    }

    /// <summary>Player preferences (volume etc.) stored in PlayerPrefs.</summary>
    public static class Prefs
    {
        public static float Master { get => PlayerPrefs.GetFloat("vol_master", 0.9f); set => PlayerPrefs.SetFloat("vol_master", value); }
        public static float Music { get => PlayerPrefs.GetFloat("vol_music", 0.6f); set => PlayerPrefs.SetFloat("vol_music", value); }
        public static float Sfx { get => PlayerPrefs.GetFloat("vol_sfx", 0.85f); set => PlayerPrefs.SetFloat("vol_sfx", value); }
        public static bool Shake { get => PlayerPrefs.GetInt("shake", 1) == 1; set => PlayerPrefs.SetInt("shake", value ? 1 : 0); }
        public static int Quality { get => PlayerPrefs.GetInt("quality", Application.isMobilePlatform ? 1 : 2); set => PlayerPrefs.SetInt("quality", value); }
    }
}

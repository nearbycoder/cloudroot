using UnityEngine;

namespace Cloudroot
{
    /// <summary>All tunable numbers in one place (tuned with the bot — see docs/ITERATIONS.md).</summary>
    public static class Balance
    {
        // Leveling
        public static int XpToNext(int level) => Mathf.RoundToInt(16 + 9 * level + 3.2f * Mathf.Pow(level, 1.65f));

        // Islands
        // polynomial growth: 15, 50, 110, 180, 270, 375 … ~4.5k for the last island (×1.2 per ring beyond the first)
        public const float IslandBaseCost = 15f;
        public const float IslandCostPower = 1.7f;
        public static int IslandCost(int bought, bool haggler, int ring)
        {
            float c = IslandBaseCost * Mathf.Pow(1f + bought, IslandCostPower) * (1f + 0.2f * Mathf.Max(0, ring - 1));
            if (haggler) c *= 0.85f;
            return Mathf.Max(5, Mathf.RoundToInt(c / 5f) * 5);
        }
        public static int IslandXp(int bought) => 10 + bought * 4;

        // Player
        public const float MoveSpeed = 4.2f;
        public const float SwingTime = 0.30f;
        public const float SwingCost = 0.5f;
        public const float BaseEnergy = 50f;
        public const float PassiveEnergyRegenCap = 0.3f; // regen only up to 30%
        public const float PassiveEnergyRegen = 0.8f;    // per second when not swinging
        public const int BaseHearts = 3;                  // hearts (2 hp each)
        public const float Reach = 1.45f;
        public const float BasePickupRadius = 1.6f;

        // World
        public const float SpawnInterval = 3.6f;          // seconds per island between spawns
        public const int BaseNodeCap = 11;
        public const int StartNodes = 9;
        public const float DayLength = 360f;              // full cycle seconds
        public const float NightStart = 0.70f, NightEnd = 0.96f;

        // Economy
        public const float VaultInterestPerMin = 0.012f;  // of held glims
        public const int VaultBasePerMin = 6;
        public const int VaultCapPerMin = 250;
        public const int StarOfferingCost = 600;          // Glims per star shard at the Star Shrine (late-game sink)
        public const float DroneHitInterval = 0.9f;
        public const int DroneDamage = 1;

        // Bloom thresholds (points) — harvest = 1, build = 6
        public static readonly int[] BloomThresholds = { 40, 130, 320 };

        // Enemies
        public const int MaxGloomlings = 7;
        public const float GloomSpawnInterval = 9f;
    }
}

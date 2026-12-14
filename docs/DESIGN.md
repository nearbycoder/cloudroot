# Cloudroot — Design Doc

> A cozy, juicy gather–craft–expand game about restoring a sky archipelago.
> Inspired by the *loop* of Forager (harvest → craft → buy land → level up → unlock),
> but with its own world, art direction, systems and identity.

## Pitch
You are **Sprig**, a tiny sprout-spirit who wakes on the last floating island above an endless
sea of clouds. Tap trees, rocks and crystals to gather, fire up a **Kiln**, press **Glims** at the
**Mint**, and spend them to *call new islands up out of the clouds*. Every island you raise is
connected by rope bridges, has its own biome, its own resources, and slowly **Blooms** as you
work it. Reach all five biomes, build the **Skyheart Beacon**, and relight the sky.

## Art direction ("cut-paper sky-garden", fully 2D)
- **Cut-paper collage.** Every object is a stack of flat paper pieces with scissor-cut, slightly
  faceted edges — no ink outlines. Each layer casts a small soft shadow down-right onto the layer
  below, upper-left cut edges catch a sliver of light, and every sheet has its own tint. A tileable
  paper-fibre grain (`Art/Textures/paper_grain.png`) is multiplied over sprites, ground and sky in the
  shaders so the grain stays crisp at any zoom.
- **Shape language:** the world is angular and varied (bouquet trees of pointed leaves, stacked
  triangle pines, faceted rocks, sharp crystals, stepped buildings, zigzag grass); the characters stay
  round and friendly, so they pop against it. Chosen by the user from three Blender style boards
  (ink/woodcut, cut paper, risograph) — see `blender/style_explore/`.
- All sprites are generated procedurally in Blender (`blender/sprites`) and rendered to transparent
  PNGs (160 px per tile) with their drop shadows baked in.
- Classic 3/4 top-down view: the ground is a square tile grid and objects show their front face.
  Unity renders it with an *oblique orthographic* camera (screen y = world z + height), so tiles
  stay square while upright sprites show at full size. Sorting is painter's order by ground z.
- Islands are paper slabs drawn by one shader: an octagonal top sheet with torn lighter scraps and
  pebbled paper paths, a pinking-shear grass hem over two-tone clay strata, and a stepped plum keel
  underneath; each island casts a soft drop shadow onto the sky sheet below. Purchasable islands are
  translucent sheets with a dashed "cut here" line.
- Below: layered torn-paper sky strips with parallax, scalloped paper cloud banks and paper stars.
- Day/night is a 2D tint (ambient colour) with soft glowing light pools from lanterns, kilns and wisps.
- Everything reacts: squash/stretch, anticipation and hops, face swaps (blink, effort, happy, hurt),
  hit flashes, paper confetti and leaves, coin-flipping glims, floating "+1" text and light shake.

## Core loop
1. **Harvest** nodes on owned islands (hold action). Each hit costs a little energy.
2. **Collect** drops (magnet pickup), gain **XP** for everything.
3. **Build** structures (Kiln, Mint, ...) and **craft** (smelt ores, press Glims, cook food).
4. **Buy islands** with Glims (escalating price) → new biomes → new resources.
5. **Level up** → skill points → **skill tree** (4 branches) unlocks buildings & perks.
6. **Bloom** islands, fulfil **Wisp** wishes, find **chests** and **Star Shards**.
7. Endgame: build the **Skyheart Beacon** (needs items from every biome).

## World
- 5×5 grid of islands, each **11×11 tiles** (1 tile = 1 unit), 3-tile gaps, pitch 14.
- Start island = center (2,2). Only islands 4-adjacent to an owned island can be bought.
- Center row & column of every island is a reserved **path** (never blocked) → bridges always
  connect, pathing always works. Corner tiles are trimmed (rounded island shape).
- Biomes: center 3×3 = **Meadow**; outer ring by direction: N = **Frostpeak**, E = **Sunscorch
  Dunes**, S = **Glowshroom Mire**, W = **Emberfall** (corners split by angle).

## Resources by biome
| Biome | Nodes |
|---|---|
| Meadow | Oak tree (wood), Boulder (stone, coal%), Berry bush (berry, fiber), Flowers (petal, fiber), Coal rock, Iron rock, Gold rock |
| Frostpeak | Frost pine (wood), Ice rock (stone, frost crystal%), Frost crystal (frost crystal), Iron rock |
| Dunes | Cactus (fiber, sunfruit%), Sandstone (sand, gold ore%), Sunbloom (sunfruit), Gold rock |
| Mire | Giant mushroom (mushroom), Clay mound (clay), Glowshroom (glowcap), Reeds (fiber) |
| Emberfall | Charred tree (coal, wood), Obsidian rock (obsidian, iron%), Ember vent (ember core) |
| Any (rare) | Glim crystal (glims), Treasure chest (glims + loot) |

## Items
Raw: wood, stone, coal, iron_ore, gold_ore, fiber, berry, petal, sand, sunfruit, frost_crystal,
mushroom, clay, glowcap, obsidian, ember_core, gloom, star_shard, glim (currency).
Made: brick, iron_ingot, gold_ingot, glass, thread, steel, gear, jam, stew.

## Structures
Kiln, Mint, Workbench, Cookpot, Loom, Market, Lantern, Drone Hut, Vault, Star Shrine, Skyheart Beacon.

## Skills (4 branches × 6, linear within branch)
- **Gathering**: Sturdy Swing, Hearthcraft, Green Thumb, Magnet Paws, Lucky Harvest, Wild Bounty
- **Industry**: Smithing, Weaving, Quick Fire, Automation, Efficient Fuel, Master Crafter
- **Commerce**: Trading, Haggler, Glimsmith, Treasure Sense, Banking, Tycoon
- **Arcana**: Lantern Lore, Vitality, Mending, Starcaller, Sky Dash, Skyheart Lore

## Other systems
- Energy (food restores; at 0 energy you swing slowly — never a hard block).
- Hearts; **Gloomlings** roam outer islands at night (lanterns repel them). Death = respawn home.
- Day/night (6 min), Bloom levels per island, Wisp wishes, Feats, autosave.

## Platforms & controls
- Desktop: WASD/arrows move, hold Space / LMB to harvest, E interact, B build, K skills, I bag,
  M map, Shift dash.
- Gamepad: left stick to move, X to harvest or attack (hold to repeat), A to interact, B to dash,
  Y to eat and Start to pause. D-pad left/up/down/right opens Build/Skills/Bag/Map.
  In menus, use the D-pad or left stick to navigate, A to select and B to go back.
- Mobile: virtual joystick + action button + menu buttons.

## Bot
`-bot` launches an autopilot that plays the real game through the same input/command layer,
logging progression metrics, stuck/death/error events and periodic screenshots. Used for QA and
balancing (see `docs/ITERATIONS.md`).

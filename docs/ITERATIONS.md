# Iteration log

Each iteration: change → rebuild (macOS dev build) → bot playthrough (`tools/bot.sh`) → read report,
events and screenshots → next change. Bot runs live in `botruns/` (git-ignored).

| # | Focus | Change | Result |
|---|-------|--------|--------|
| 1 | Pipeline | First playable 3D build; bot autopilot, metrics, screenshots. | Plays end-to-end, 0 errors. Trees lying sideways (FBX axis), ghost islands as white walls, economy snowball (13 islands in 4 min). |
| 2 | Look + economy | Baked FBX rotations, toon shader, slower early economy (chests 35 %, smaller rewards). | 6 islands in 5 min; visuals upright. User feedback: "looks very polygon". |
| 3 | **2D pivot** | User: "The original game is 2D … we want all 2D." Rebuilt the renderer: oblique orthographic camera, flat sprite shader with 2D day/night lights, procedural 2D island slabs (turf, paths, cliffs, roots), rope bridges from plank sprites, cartoon cloud-sea background with parallax clouds, painter's-order depth sorting, 2D particles. All assets redrawn as flat cartoon sprites in Blender. | Renders correctly at first try after fixing sprite colour (URP passes SpriteRenderer colour via `unity_SpriteColor`). |
| 4 | Characters | User: "Make the characters more cartoonish." Chibi redesigns + expression frames (blink/effort/happy/hurt); anticipation squash, strike stretch, celebratory hops on level-up and island raise. | — |
| 5 | Economy | Island cost changed from exponential (1.33^k, too cheap early → 7 islands in 160 s via a stockpiled mint burst) to polynomial 15·(1+k)^1.8 × ring. | (running) |

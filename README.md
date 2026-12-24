<p align="center"><img src="game/Assets/Art/AppIcon.png" width="128" height="128" alt="Cloudroot icon"></p>

<h1 align="center">Cloudroot</h1>

<p align="center"><i>A cozy gather–craft–expand game about raising a sky archipelago out of the clouds.</i></p>

<p align="center"><b><a href="https://nearbycoder.github.io/cloudroot/play/">Play in your browser</a> · <a href="https://nearbycoder.github.io/cloudroot/">Website</a> · <a href="https://github.com/nearbycoder/cloudroot/releases/latest">Download</a></b></p>

You are **Sprig**, a tiny sprout-spirit who wakes on the last floating island above an endless sea of
clouds. Chop trees, crack rocks and crystals, fire up a Kiln, press **Glims** at the Mint, and spend
them to call new islands up out of the clouds. Every island you raise has its own biome and its own
resources, and you reach it by rope bridge. Reach all five biomes, fill out the skill tree, and build
the **Skyheart Beacon** to relight the sky.

Cloudroot is an original game inspired by the *loop* of Forager (harvest → craft → buy land →
level up → unlock). The world, characters, art, audio and code are all its own.

## Screenshots

<table>
  <tr>
    <td colspan="2"><img src="docs/screens/title.jpg" alt="Cloudroot title screen over the home islands"><br><sub>The title screen, floating over the home islands.</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/screens/home-day.jpg" alt="Sprig mining coal on the meadow home island by day"><br><sub>Day 2 on the meadow home island: a Kiln, Loom, Cookpot and Market, with the next island waiting to be raised.</sub></td>
    <td width="50%"><img src="docs/screens/ember.jpg" alt="Sprig harvesting on an Emberfall island with lava cracks and charred trees"><br><sub>Emberfall: obsidian, charred trees and ember vents.</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/screens/frost.jpg" alt="Frostpeak island linked to the meadow by a rope bridge"><br><sub>Frostpeak, reached by rope bridge.</sub></td>
    <td width="50%"><img src="docs/screens/sky-map.jpg" alt="Sky Map panel showing raised islands and island prices"><br><sub>The Sky Map: every biome you've raised, and what the next islands cost.</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/screens/late-day.jpg" alt="A busy late-game home island full of buildings and glim crystals"><br><sub>Late game: the home island packed with buildings, drones and glim crystals.</sub></td>
    <td width="50%"><img src="docs/screens/late-night.jpg" alt="The same home island at night lit by lanterns and glowing crystals"><br><sub>The same island at night, lit by lanterns and glowing crystals.</sub></td>
  </tr>
</table>

## Play in your browser

The whole game runs at **[nearbycoder.github.io/cloudroot/play](https://nearbycoder.github.io/cloudroot/play/)** in
current versions of Chrome, Edge, Firefox and Safari, on computers, phones and tablets. The save stays in that browser.

## Download

Grab the latest build for **macOS, Windows, Linux or Android (APK)** from the
[website](https://nearbycoder.github.io/cloudroot/#download) or [Releases](../../releases). The builds are unsigned:

- **macOS**: right-click `Cloudroot.app` → *Open* the first time.
- **Windows**: SmartScreen → *More info* → *Run anyway*.
- **Linux**: `chmod +x Cloudroot.x86_64`.
- **Android**: allow installs from unknown sources.

## How to play

| | Keyboard / mouse | Gamepad | Touch |
|---|---|---|---|
| Move | WASD / arrows | Left stick | Left joystick |
| Harvest / attack (hold to repeat) | Space / left mouse | X / Square | Action button |
| Use structure / talk to wisp | E / right mouse | A / Cross | Tap it |
| Dash | Shift | B / Circle | Dash button |
| Eat | F / Q | Y / Triangle | Eat button |
| Build · Skills · Bag · Map | B · K · I · M | D-pad left · up · down · right | HUD buttons |
| Navigate menus | Mouse | D-pad or left stick | Tap |
| Select / back | Click / Esc | A / B (Cross / Circle) | Tap / close |
| Place a building | Click / Enter | Walk to aim, A / Cross to place | Walk and tap Place |
| Pause | Esc | Start | ⏸ |

Select also opens the Sky Map. While placing a building, press B / Circle or Esc to cancel.

**The loop:**
1. Harvest nodes. Every swing costs a little energy, so eat berries and jam.
2. Build a Kiln (bricks, ingots, glass), then a Mint (gold ingots → Glims).
3. Buy the islands next to yours. Each ring out costs more and holds rarer biomes:
   Frostpeak, Sunscorch Dunes, Glowshroom Mire and Emberfall.
4. Level up, spend skill points across four branches (Gathering, Industry, Commerce, Arcana)
   to unlock new buildings and perks.
5. Grant wisps their wishes, open chests, collect Star Shards and finish feats.
6. Gather materials from every biome and build the Skyheart Beacon.

There is a day/night cycle. At night, gloomlings creep out on unlit islands, so build lanterns.

## Building from source

| Tool | Version | Used for |
|---|---|---|
| Unity | 6000.3.29f1 (URP 17.3) | the game (`game/`) |
| Blender | 5.x | every sprite (`blender/sprites/`) |
| Python 3 | 3.10+ | audio generation (`tools/gen_audio.py`) |

```bash
# 1. (optional) re-render all sprites + contact sheet from Blender
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P blender/sprites/build_sprites.py

# 2. one-time project setup: materials, URP settings, sprite + audio import
tools/unity.sh Cloudroot.EditorTools.ProjectSetup.SetupAll

# 3. build (BuildMac / BuildWindows / BuildLinux / BuildAndroid, add -devBuild for a dev build)
tools/unity.sh Cloudroot.EditorTools.BuildScript.BuildMac

# or: build all four platforms and package the release zips + APK into Builds/release/
tools/release.sh 1.1.0              # add --publish to also create the GitHub release v1.1.0

# Build the browser version. --publish also puts it on the website
tools/web.sh
```

Or open `game/` in the Unity Hub and press Play in `Assets/Scenes/Main.unity`.

### Audio

All sound effects, ambience and music were generated with the
[ElevenLabs](https://elevenlabs.io) sound-effects and music APIs by `tools/gen_audio.py`.
To regenerate them, put `ELEVENLABS_API_KEY=...` in a git-ignored `.env` file and run
`python3 tools/gen_audio.py` (existing files are skipped; add `--force` or names to redo them).

## The playtest bot

Cloudroot ships with an autopilot that plays the real game end to end: it harvests, builds, crafts,
buys islands, fights, eats and learns skills. It writes a report, an event log, a CSV of samples
and screenshots. It was used to verify every iteration and to tune the economy (see
[docs/ITERATIONS.md](docs/ITERATIONS.md)).

```bash
tools/bot.sh <run-name> <game-seconds> <timescale> [-botShots 60] [-botUiTour] [-seed 7]
# e.g. a 2-hour playthrough at 8x speed:
tools/bot.sh long 7200 8
cat botruns/long/report.md
```

## Project layout

```
game/                 Unity project
  Assets/Scripts/     Core (game state, economy, saves) · World · Player · UI (UI Toolkit)
                      Visual (2D camera, lighting, sky) · Audio · Bot · Editor (setup/build)
  Assets/Art/Shaders  2D sprite, ground/cliff, sky-sea and particle shaders
  Assets/Resources/   sprites (generated), audio (generated), fonts
blender/sprites/      procedural 2D sprite library (Python, Blender)
tools/                unity.sh · bot.sh · gen_audio.py · release.sh · web.sh · site_assets.sh
site/                 the website (GitHub Pages, published by .github/workflows/site.yml)
docs/                 DESIGN.md · ITERATIONS.md · art/
```

## The website

[nearbycoder.github.io/cloudroot](https://nearbycoder.github.io/cloudroot/) is the plain HTML, CSS and
JavaScript in `site/`, and it is published to GitHub Pages whenever `site/` changes on `main`. Its
sprites, screenshots, fonts, music and sound effects are copied from the game by `tools/site_assets.sh`,
which also runs `tools/site_paper.mjs` to cut the paper islands, sky strips and torn edges. The download
buttons point at `releases/latest/download/…`, so a new release needs no website change.

## License

- Code, sprites and generated audio: [MIT](LICENSE) © 2026 Cloudroot contributors.
- Font: [Fredoka](https://fonts.google.com/specimen/Fredoka), SIL Open Font License 1.1
  (`game/Assets/Resources/Fonts/OFL-Fredoka.txt`).

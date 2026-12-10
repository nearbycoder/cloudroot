#!/usr/bin/env python3
"""Generate Cloudroot's sound effects and music with the ElevenLabs API.

    python3 tools/gen_audio.py              # generate everything that is missing
    python3 tools/gen_audio.py hit_wood bloom   # (re)generate specific sounds
    python3 tools/gen_audio.py --force      # regenerate everything

Reads ELEVENLABS_API_KEY from the environment or the repo's .env (never committed).
Outputs MP3s to game/Assets/Audio/<name>.mp3 (variants as <name>_1.mp3 … for random pick at runtime).
"""
import json
import os
import sys
import time
import urllib.request
import urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "game", "Assets", "Audio")
STYLE = "cute cozy cartoon video game sound effect, clean, no music, no voice"

# name: (prompt, seconds, variants)
SFX = {
    "hit_wood":      ("small cartoon axe chop into a tree trunk, short wooden thunk", 0.6, 3),
    "hit_stone":     ("small pickaxe hitting a rock, short bright stony clink", 0.6, 3),
    "hit_plant":     ("quick leafy rustle swish hitting a bush", 0.6, 3),
    "hit_crystal":   ("magical crystal tink, glassy chime hit with sparkle", 0.7, 3),
    "break_wood":    ("small tree breaking apart with a wooden crack and a soft poof", 1.0, 2),
    "break_stone":   ("rock crumbling into rubble with a satisfying crunchy pop", 1.0, 2),
    "break_plant":   ("bush popping in a burst of leaves, soft pop", 0.8, 2),
    "break_crystal": ("crystal shattering into tinkling magical sparkles", 1.2, 2),
    "chest_open":    ("wooden treasure chest creaking open followed by a sparkly jingle", 1.6, 1),
    "pickup":        ("tiny soft bubbly pop, item pickup", 0.3, 3),
    "pickup_glim":   ("bright little coin ding with a sparkle, pickup", 0.5, 2),
    "levelup":       ("joyful short level up jingle, bright marimba and bells", 2.5, 1),
    "island_rise":   ("deep magical rumble of a floating island rising out of clouds, swelling into a bright shimmering whoosh", 3.5, 1),
    "build":         ("wooden hammer knocks followed by a cheerful pop, building finished", 1.3, 1),
    "craft_done":    ("cheerful small bell chime, crafting complete", 0.8, 2),
    "coin_press":    ("mechanical coin press stamp clunk followed by coins jingling", 0.9, 1),
    "ui_click":      ("soft bubbly button click", 0.2, 2),
    "ui_open":       ("soft whoosh pop, menu opening", 0.4, 1),
    "ui_close":      ("soft reverse whoosh pop, menu closing", 0.4, 1),
    "buy":           ("cheerful purchase cha-ching with coins and sparkle", 1.0, 1),
    "eat":           ("cartoon munching crunch and happy gulp", 0.8, 1),
    "step":          ("very soft tiny footstep on grass", 0.2, 4),
    "swing":         ("quick light whoosh of a small tool swing", 0.3, 3),
    "enemy_spawn":   ("cute spooky shadow blob appearing with a dark bubbly poof", 1.0, 1),
    "enemy_hit":     ("squishy cartoon boing hit on a goo creature", 0.5, 2),
    "enemy_die":     ("cute shadow creature dissolving in a poof with a tiny squeak", 0.9, 1),
    "hurt":          ("small cartoon bonk, cute character gets hurt", 0.5, 1),
    "faint":         ("descending slide whistle and a soft thud, cartoon faint", 1.5, 1),
    "wish_complete": ("magical wish granted, sparkling harp glissando and chimes", 2.0, 1),
    "wisp_appear":   ("gentle airy magical shimmer, a spirit appears", 1.2, 1),
    "wisp_talk":     ("playful tiny high pitched chirpy gibberish babble, cute creature", 0.8, 2),
    "skill":         ("magical rising chime with sparkles, power unlocked", 1.2, 1),
    "dash":          ("quick airy dash whoosh", 0.4, 1),
    "error":         ("soft gentle negative buzz blip", 0.3, 1),
    "day_start":     ("morning songbirds chirping with a gentle sunrise chime", 2.5, 1),
    "bloom":         ("flowers blooming, magical sparkling swell with soft chimes", 2.0, 1),
    "objective":     ("short cheerful quest complete jingle", 1.5, 1),
    "feat":          ("bright celebratory achievement unlocked jingle, short", 1.8, 1),
    "victory":       ("triumphant magical fanfare with orchestral bells and a choir swell", 6.0, 1),
}
AMBIENCE = {
    "amb_wind": ("gentle high altitude wind, soft airy breeze, calm seamless ambience", 20.0),
}
MUSIC = {
    "music_title": "Cozy whimsical instrumental theme for a cute 2D island crafting game title screen. Gentle marimba, pizzicato strings, soft flute and light glockenspiel, warm and hopeful, 92 bpm, loopable, no vocals.",
    "music_day": "Relaxed cheerful instrumental background music for exploring floating sky islands in a cozy 2D crafting game. Acoustic guitar, marimba, soft woodwinds and light percussion, sunny and calm, 100 bpm, loopable, no vocals.",
    "music_night": "Calm dreamy instrumental night music for a cozy 2D sky island game. Soft music box, warm pads, gentle celesta and slow harp arpeggios, peaceful and starry, 72 bpm, loopable, no vocals.",
}


def api_key():
    k = os.environ.get("ELEVENLABS_API_KEY")
    if k:
        return k.strip()
    env = os.path.join(ROOT, ".env")
    if os.path.exists(env):
        for line in open(env):
            if line.startswith("ELEVENLABS_API_KEY="):
                return line.split("=", 1)[1].strip().strip('"')
    sys.exit("ELEVENLABS_API_KEY not set (env or .env)")


def post(url, body, key, timeout=180):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"xi-api-key": key, "Content-Type": "application/json", "Accept": "audio/mpeg"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            msg = e.read()[:300].decode(errors="replace")
            if e.code in (429, 500, 502, 503) and attempt < 3:
                time.sleep(4 * (attempt + 1)); continue
            raise RuntimeError(f"HTTP {e.code}: {msg}")
        except urllib.error.URLError:
            if attempt < 3:
                time.sleep(4); continue
            raise


def sfx(name, prompt, secs, key):
    body = {"text": f"{prompt}. {STYLE}", "duration_seconds": max(0.5, secs), "prompt_influence": 0.6}
    return post("https://api.elevenlabs.io/v1/sound-generation?output_format=mp3_44100_128", body, key)


def music(prompt, ms, key):
    body = {"prompt": prompt, "music_length_ms": ms}
    return post("https://api.elevenlabs.io/v1/music?output_format=mp3_44100_128", body, key, timeout=600)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    force = "--force" in sys.argv
    key = api_key()
    os.makedirs(OUT, exist_ok=True)
    jobs = []
    for n, (p, s, v) in SFX.items():
        names = [n] if v == 1 else [f"{n}_{i}" for i in range(1, v + 1)]
        for out in names:
            jobs.append(("sfx", n, out, p, s))
    for n, (p, s) in AMBIENCE.items():
        jobs.append(("sfx", n, n, p, s))
    for n, p in MUSIC.items():
        jobs.append(("music", n, n, p, 0))
    ok = fail = skip = 0
    for kind, base, out, prompt, secs in jobs:
        if args and base not in args and out not in args:
            continue
        path = os.path.join(OUT, out + ".mp3")
        if os.path.exists(path) and not force and not args:
            skip += 1; continue
        try:
            data = sfx(base, prompt, secs, key) if kind == "sfx" else music(prompt, 75000, key)
            with open(path, "wb") as f:
                f.write(data)
            ok += 1
            print(f"  ok   {out} ({len(data) // 1024} KB)")
        except Exception as e:  # keep going; report at the end
            fail += 1
            print(f"  FAIL {out}: {e}")
    print(f"done: {ok} generated, {skip} skipped, {fail} failed")


if __name__ == "__main__":
    main()

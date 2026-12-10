#!/bin/bash
# Rebuilds the website's images, fonts, music and sound effects (site/img, site/fonts, site/media) from the game's own
# assets, so the site always shows the real sprites, screenshots and soundtrack.
#
#   tools/site_assets.sh
#
# Needs macOS (sips), cwebp (brew install webp), node (the paper islands) and a python3 with fonttools
# and brotli for the fonts (pip install fonttools brotli; point PYTHON at it if it isn't the default).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SITE="$ROOT/site"
SPR="$ROOT/game/Assets/Resources/Sprites"
SHOTS="$ROOT/docs/screens"
PY="${PYTHON:-python3}"
TMP="$(mktemp -d "${TMPDIR:-/tmp}/cloudroot-site.XXXXXX")"
trap 'rm -rf "$TMP"' EXIT
for tool in sips cwebp node; do command -v "$tool" >/dev/null || { echo "site_assets: $tool not found" >&2; exit 1; }; done
mkdir -p "$SITE/img/s" "$SITE/img/shots" "$SITE/img/biomes" "$SITE/fonts" "$SITE/media"

# 1. Sprites, at their native size (they already carry their cut-paper drop shadows).
for f in "$SPR"/*.png; do
  n="$(basename "$f" .png)"
  case "$n" in roots_*|deco_*|pebble*|sprig_body_*|sprig_foot|bridge_post|fx_chip|fx_ring) continue ;; esac
  cwebp -quiet -q 90 -alpha_q 100 -m 6 "$f" -o "$SITE/img/s/$n.webp"
done

# 2. Screenshots: full size for the lightbox, 800 px wide for the page.
for f in "$SHOTS"/*.jpg; do
  n="$(basename "$f" .jpg)"
  cwebp -quiet -q 80 -m 6 "$f" -o "$SITE/img/shots/$n.webp"
  cwebp -quiet -q 78 -m 6 -resize 800 0 "$f" -o "$SITE/img/shots/$n-small.webp"
done

# 3. Biome photos: 2:1 crops of the island in each shot, framed to keep the HUD and toasts out.
crop() { cwebp -quiet -q 82 -m 6 -crop "$2" "$3" 760 380 -resize 720 360 "$SHOTS/$1.jpg" -o "$SITE/img/biomes/$4.webp"; }
crop home-day 206 260 meadow
crop frost    420 115 frost
crop dunes    380 200 dunes
crop mire     440 450 mire
crop ember    200 230 ember

# 4. Social card (1200×630) and icon.
sips -c 840 1600 "$SHOTS/title.jpg" --out "$TMP/card.jpg" >/dev/null
sips -z 630 1200 -s format jpeg -s formatOptions 82 "$TMP/card.jpg" --out "$SITE/img/card.jpg" >/dev/null
sips -z 256 256 "$ROOT/game/Assets/Art/AppIcon.png" --out "$SITE/img/icon.png" >/dev/null

# 5. Paper grain: the same tile the game lays over its UI panels.
sips -c 256 256 "$ROOT/game/Assets/Resources/UI/paper_overlay.png" --out "$TMP/grain.png" >/dev/null
cwebp -quiet -lossless "$TMP/grain.png" -o "$SITE/img/grain.webp"

# 6. Fonts: Fredoka (the game's UI font) subset to Latin, plus the OFL licence.
for w in Bold SemiBold; do
  "$PY" -m fontTools.subset "$ROOT/game/Assets/Resources/Fonts/Fredoka-$w.ttf" \
    --unicodes="U+0020-007E,U+00A0-00FF,U+2013-2014,U+2018-201D,U+2022,U+2026,U+2190-2193,U+2605,U+00D7" \
    --layout-features='*' --flavor=woff2 --output-file="$SITE/fonts/Fredoka-$w.woff2"
done
cp "$ROOT/game/Assets/Resources/Fonts/OFL-Fredoka.txt" "$SITE/fonts/OFL-Fredoka.txt"

# 7. The soundtrack.
for t in title day night; do cp "$ROOT/game/Assets/Audio/music_$t.mp3" "$SITE/media/music-$t.mp3"; done
# a few sound effects for the clickable hero island and the skill tree
mkdir -p "$SITE/media/sfx"
for f in hit_wood_1 hit_stone_1 hit_plant_1 break_wood_1 break_stone_1 break_plant_1 pickup_1 feat skill error island_rise; do
  cp "$ROOT/game/Assets/Audio/$f.mp3" "$SITE/media/sfx/$f.mp3"
done

# 8. Paper islands, sky strips and the torn edge.
node "$ROOT/tools/site_paper.mjs" "$SITE/img"
du -sh "$SITE/img" "$SITE/fonts" "$SITE/media"

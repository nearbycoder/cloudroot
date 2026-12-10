#!/bin/bash
# Run the bot against the macOS build. Usage: tools/bot.sh <name> [gameSeconds] [timeScale] [extra player args]
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
NAME="${1:-run}"; SECS="${2:-600}"; TS="${3:-6}"; shift 3 2>/dev/null || shift $#
OUT="$ROOT/botruns/$NAME"
rm -rf "$OUT"; mkdir -p "$OUT"
APP="$ROOT/Builds/mac/Cloudroot.app/Contents/MacOS/Cloudroot"
"$APP" -bot -nosave -botTime "$SECS" -timeScale "$TS" -botOut "$OUT" -screen-fullscreen 0 -screen-width 1600 -screen-height 900 -logFile "$OUT/player.log" "$@"
echo "exit=$? out=$OUT"
head -12 "$OUT/report.md" 2>/dev/null

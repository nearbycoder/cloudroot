#!/bin/bash
# Run a Unity batchmode method on the game project. Usage: tools/unity.sh <Method> [extra args]
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
UNITY="${UNITY:-/Applications/Unity/Hub/Editor/6000.3.29f1/Unity.app/Contents/MacOS/Unity}"
METHOD="$1"; shift || true
LOG="$ROOT/botruns/unity-$(echo "$METHOD" | tr '.' '-')-$(date +%H%M%S).log"
mkdir -p "$ROOT/botruns"
"$UNITY" -batchmode -quit -projectPath "$ROOT/game" -executeMethod "$METHOD" -logFile "$LOG" "$@" > /dev/null 2>&1 && STATUS=0 || STATUS=$?
grep -E "error CS|\[Build\]|\[Setup\]|BuildFailedException|Error building" "$LOG" | sort -u | head -40
echo "exit=$STATUS log=$LOG"
exit $STATUS

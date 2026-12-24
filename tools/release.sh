#!/bin/bash
# Build and package a Cloudroot release for macOS, Windows, Linux and Android.
#
#   tools/release.sh <version> [--publish]      e.g. tools/release.sh 1.0.0
#
# 1. Builds non-dev players with tools/unity.sh (Mac, Windows, Linux, Android) and stops on the
#    first failure. Each platform's previous build output under Builds/<platform>/ is removed first,
#    so nothing stale ends up in a release.
# 2. Packages into Builds/release/:
#      Cloudroot-Mac.zip        (ditto, so the .app bundle survives)
#      Cloudroot-Windows.zip
#      Cloudroot-Linux.zip
#      Cloudroot-Android.apk
#      Cloudroot-SHA256SUMS.txt
#    The names carry no version, so https://github.com/<repo>/releases/latest/download/<name>
#    always points at the newest build (the website's download buttons rely on this).
#    *_BurstDebugInformation_DoNotShip and *_BackUpThisFolder_ButDontShipItWithYourGame folders
#    are left out of the zips.
# 3. Prints each artifact's size and sha256.
# 4. With --publish: creates GitHub release v<version> (title "Cloudroot v<version>") on the repo
#    behind the git remote, tagged at the current HEAD commit, with docs/release-notes.md as notes.
#    Then updates the browser version on the website (tools/web.sh --publish).
#
# macOS only (uses ditto). Needs the Unity editor that tools/unity.sh points at, plus gh for --publish.
set -euo pipefail

usage() { echo "usage: tools/release.sh <version> [--publish]   (e.g. tools/release.sh 1.0.0)" >&2; exit 2; }
die() { echo "release: $*" >&2; exit 1; }

VERSION=""; PUBLISH=0
for arg in "$@"; do
  case "$arg" in
    --publish) PUBLISH=1 ;;
    -h|--help) usage ;;
    -*) echo "release: unknown option $arg" >&2; usage ;;
    *) [ -z "$VERSION" ] || usage; VERSION="${arg#v}" ;;
  esac
done
[ -n "$VERSION" ] || usage
[[ "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+([-+][0-9A-Za-z.-]+)?$ ]] || die "version must look like 1.2.3 (got '$VERSION')"

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BUILDS="$ROOT/Builds"
OUT="$BUILDS/release"
NOTES="$ROOT/docs/release-notes.md"
TAG="v$VERSION"
NAME="Cloudroot"
DO_NOT_SHIP=('*_BurstDebugInformation_DoNotShip' '*_BackUpThisFolder_ButDontShipItWithYourGame')

for tool in ditto zip zipinfo shasum; do command -v "$tool" >/dev/null || die "$tool not found (this script runs on macOS)"; done

# --- Pre-flight for --publish, before spending time on builds ---------------------------------
if [ "$PUBLISH" = 1 ]; then
  command -v gh >/dev/null || die "gh not found"
  gh auth status >/dev/null 2>&1 || die "gh is not logged in"
  [ -f "$NOTES" ] || die "missing $NOTES"
  REPO="$(cd "$ROOT" && gh repo view --json nameWithOwner -q .nameWithOwner)" || die "no GitHub repo for this checkout (add a remote)"
  COMMIT="$(git -C "$ROOT" rev-parse HEAD)"
  gh api "repos/$REPO/commits/$COMMIT" --silent >/dev/null 2>&1 || die "HEAD $COMMIT is not on $REPO yet; push it first"
  if gh release view "$TAG" --repo "$REPO" >/dev/null 2>&1; then die "release $TAG already exists on $REPO"; fi
  if [ -n "$(git -C "$ROOT" status --porcelain --untracked-files=no)" ]; then
    echo "release: warning: working tree has uncommitted changes; the builds include them but tag $TAG will point at $COMMIT" >&2
  fi
fi

# --- 1. Build ---------------------------------------------------------------------------------
# build <label> <BuildScript method> <expected output> <paths to clear first...>
build() {
  local label="$1" method="$2" expect="$3"; shift 3
  echo "==> Building $label ($method)"
  rm -rf "$@"
  local t0=$SECONDS
  "$ROOT/tools/unity.sh" "Cloudroot.EditorTools.BuildScript.$method" || die "$label build failed (see the log above)"
  [ -e "$expect" ] || die "$label build reported success but $expect is missing"
  echo "    $label done in $((SECONDS - t0))s"
}

build macOS   BuildMac     "$BUILDS/mac/Cloudroot.app/Contents/MacOS/Cloudroot" \
  "$BUILDS/mac/Cloudroot.app" "$BUILDS/mac/Cloudroot_BurstDebugInformation_DoNotShip"
build Windows BuildWindows "$BUILDS/windows/Cloudroot.exe"   "$BUILDS/windows"
build Linux   BuildLinux   "$BUILDS/linux/Cloudroot.x86_64"  "$BUILDS/linux"
build Android BuildAndroid "$BUILDS/android/Cloudroot.apk" \
  "$BUILDS/android/Cloudroot.apk" "$BUILDS/android/Cloudroot_BurstDebugInformation_DoNotShip"

# --- 2. Package -------------------------------------------------------------------------------
echo "==> Packaging into ${OUT#"$ROOT"/}"
mkdir -p "$OUT"
rm -f "$OUT/$NAME"-*  # this and earlier releases' artifacts
STAGE="$(mktemp -d "${TMPDIR:-/tmp}/cloudroot-release.XXXXXX")"
trap 'rm -rf "$STAGE"' EXIT

strip_do_not_ship() {
  local pat
  for pat in "${DO_NOT_SHIP[@]}" '.DS_Store'; do find "$1" -name "$pat" -prune -exec rm -rf {} +; done
}

# Copy a build into a staging folder as <top>, drop the do-not-ship folders, zip it.
package_zip() {   # package_zip <build dir> <top-level name inside the zip> <zip path> [ditto]
  local src="$1" top="$2" zipfile="$3" mode="${4:-}"
  local dir
  dir="$STAGE/$(basename "$zipfile" .zip)"
  mkdir -p "$dir"
  ditto "$src" "$dir/$top"
  strip_do_not_ship "$dir"
  if [ "$mode" = ditto ]; then
    # macOS app: ditto keeps the bundle's symlinks, permissions and code signature intact.
    ditto -c -k --sequesterRsrc --keepParent "$dir/$top" "$zipfile"
  else
    (cd "$dir" && zip -qry -X "$zipfile" "$top")
  fi
  if grep -qE '_DoNotShip|_ButDontShipItWithYourGame' < <(zipinfo -1 "$zipfile"); then die "$zipfile still contains do-not-ship files"; fi
}

package_zip "$BUILDS/mac/Cloudroot.app" Cloudroot.app "$OUT/$NAME-Mac.zip" ditto
# Windows and Linux unzip into their own folder, e.g. Cloudroot-Windows/Cloudroot.exe.
package_zip "$BUILDS/windows" "$NAME-Windows" "$OUT/$NAME-Windows.zip"
package_zip "$BUILDS/linux"   "$NAME-Linux"   "$OUT/$NAME-Linux.zip"
cp "$BUILDS/android/Cloudroot.apk" "$OUT/$NAME-Android.apk"

ARTIFACTS=("$OUT/$NAME-Mac.zip" "$OUT/$NAME-Windows.zip" "$OUT/$NAME-Linux.zip" "$OUT/$NAME-Android.apk")
SUMS="$OUT/$NAME-SHA256SUMS.txt"
(cd "$OUT" && shasum -a 256 "$NAME-Mac.zip" "$NAME-Windows.zip" "$NAME-Linux.zip" "$NAME-Android.apk") > "$SUMS"

# --- 3. Report --------------------------------------------------------------------------------
echo
printf '%-34s %10s  %s\n' "artifact" "size" "sha256"
for f in "${ARTIFACTS[@]}"; do
  mb=$(awk -v b="$(stat -f %z "$f")" 'BEGIN { printf "%.1f", b / 1048576 }')
  printf '%-34s %7s MB  %s\n' "$(basename "$f")" "$mb" "$(shasum -a 256 "$f" | cut -d' ' -f1)"
done
echo "checksums: ${SUMS#"$ROOT"/}"

# --- 4. Publish -------------------------------------------------------------------------------
if [ "$PUBLISH" = 1 ]; then
  echo "==> Publishing $TAG to $REPO"
  gh release create "$TAG" "${ARTIFACTS[@]}" "$SUMS" \
    --repo "$REPO" --target "$COMMIT" --title "Cloudroot $TAG" --notes-file "$NOTES"
  "$ROOT/tools/web.sh" --publish
else
  echo "(not published; re-run with --publish to create GitHub release $TAG)"
fi

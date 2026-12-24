#!/bin/bash
# Build the browser version of Cloudroot, and put it on the website.
#
#   tools/web.sh              build into Builds/web and zip it
#   tools/web.sh --publish    also upload the zip and redeploy https://nearbycoder.github.io/cloudroot/play/
#
# The zip lives in a GitHub pre-release tagged "web", so its big files stay out of git history and
# releases/latest still points at the newest version. .github/workflows/site.yml unpacks it into
# site/play every time the website is deployed.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ZIP="$ROOT/Builds/Cloudroot-Web.zip"
case "${1:-}" in ""|--publish) ;; *) echo "usage: tools/web.sh [--publish]" >&2; exit 2 ;; esac

"$ROOT/tools/unity.sh" Cloudroot.EditorTools.BuildScript.BuildWeb
rm -f "$ZIP"
(cd "$ROOT/Builds/web" && zip -qr -X "$ZIP" . -x '.DS_Store')
echo "$ZIP ($(($(stat -f %z "$ZIP") / 1048576)) MB)"
[ "${1:-}" = --publish ] || exit 0

cd "$ROOT"
COMMIT="$(git rev-parse --short HEAD)"
NOTES="The browser version that the website serves at https://nearbycoder.github.io/cloudroot/play/. It is replaced in place by tools/web.sh. Built from $COMMIT. For the desktop and Android downloads, see the latest version release."
if gh release view web >/dev/null 2>&1; then gh release edit web --notes "$NOTES" >/dev/null
else gh release create web --prerelease --title "Browser version" --notes "$NOTES"; fi
gh release upload web "$ZIP" --clobber
gh workflow run site.yml --ref main
echo "Uploaded. The website is redeploying: gh run list --workflow site.yml"

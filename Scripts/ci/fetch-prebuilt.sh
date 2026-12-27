#!/bin/bash
# Fills Runtime/ with the native libraries, Java runtimes and patched jars from the
# official release, so CI only compiles the launcher itself.
# How each piece is built from source: the other scripts in Scripts/, and
# https://github.com/FlameLaunchers/FlameLauncher-SDL3
#
# Usage: Scripts/ci/fetch-prebuilt.sh <where to keep the downloaded IPA>
set -euo pipefail

VERSION="v2.0.0"
SHA256="b5849830b9b5a9466c27f8b23a4b7106a84a02ed12ccbe9c2be26863a026806e"
URL="https://github.com/FlameLaunchers/FlameLauncher-iOS/releases/download/$VERSION/FlameLauncher.ipa"

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
IPA="$1"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

[ -f "$IPA" ] || curl -sSL --fail --retry 3 -o "$IPA" "$URL"
echo "$SHA256  $IPA" | shasum -a 256 -c -

unzip -q "$IPA" -d "$TMP"
APP="$TMP/Payload/FlameLauncher.app"

# Xcode builds these two from this repo's sources; keeping copies would clash.
rm "$APP/Frameworks/libawt_xawt.dylib" "$APP/Frameworks/libtinygl4angle.dylib"

mkdir -p "$ROOT/Runtime/Frameworks341"
mv "$APP/Frameworks/lwjgl341"/* "$ROOT/Runtime/Frameworks341/"
rmdir "$APP/Frameworks/lwjgl341"
mv "$APP/Frameworks"/* "$ROOT/Runtime/Frameworks/"
for d in libs libs341 libs_caciocavallo libs_caciocavallo17 java_runtimes; do
  mv "$APP/$d"/* "$ROOT/Runtime/$d/"
done

# Secrets.plist (the original author's CurseForge key) is deliberately not taken.
du -sh "$ROOT/Runtime"/*

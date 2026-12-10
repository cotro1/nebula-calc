#!/bin/bash
# Assemble the macOS .dmg that ships in GitHub Releases.
#
#   ./packaging/macos/build_dmg.sh            # expects dist/NEBULA_CALC-macos-*
#
# The program is a terminal UI, so the disk image holds the two frozen binaries
# plus a .command launcher for each language.  No .app bundle: bundling a TUI
# only adds a window shell and a second copy of the binary.
#
# Run this on macOS (hdiutil).  The CI build job calls it on both macos-15
# (arm64) and macos-15-intel (x86_64).

set -euo pipefail

root="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$root"

arch="$(uname -m)"
case "$arch" in
    arm64 | x86_64) ;;
    *) echo "unsupported host architecture: $arch" >&2; exit 1 ;;
esac

zh="dist/NEBULA_CALC-macos-$arch"
en="dist/NEBULA_CALC_EN-macos-$arch"
for f in "$zh" "$en"; do
    [ -f "$f" ] || { echo "missing $f — run build_exe.py first" >&2; exit 1; }
done

version="$(sed -n 's/^version *= *//p' buildozer.spec | tr -d '\r')"
out="dist/NEBULA_CALC-$version-macos-$arch.dmg"

stage="$(mktemp -d)/Nebula Calc"
mkdir -p "$stage"

cp "$zh" "$stage/"
cp "$en" "$stage/"
cp "packaging/macos/Run Nebula Calc.command" "$stage/"
cp "packaging/macos/Run Nebula Calc (EN).command" "$stage/"
cp "packaging/macos/How to open.txt" "$stage/"
cp "assets/icon_512.png" "$stage/Nebula Calc.png"

chmod +x "$stage"/*.command
chmod +x "$stage"/NEBULA_CALC*

# APFS keeps the image writable-free and readable on macOS 10.13+; UDZO is the
# compressed read-only format every macOS ships with.
hdiutil create \
    -volname "Nebula Calc" \
    -srcfolder "$stage" \
    -fs APFS \
    -format UDZO \
    -imagekey zlib-level=9 \
    -ov \
    "$out" > /dev/null

# Verify the image really mounts and carries what we think it does.
mount="$(mktemp -d)"
hdiutil attach -nobrowse -readonly -mountpoint "$mount" "$out" > /dev/null
trap 'hdiutil detach "$mount" > /dev/null 2>&1; rm -rf "$stage" "$mount"' EXIT

found="$(ls "$mount")"
echo "--- $out"
echo "$found"
for want in "Run Nebula Calc.command" "Run Nebula Calc (EN).command" \
            "NEBULA_CALC-macos-$arch" "NEBULA_CALC_EN-macos-$arch"; do
    echo "$found" | grep -qxF "$want" || { echo "missing in dmg: $want" >&2; exit 1; }
done
test -x "$mount/Run Nebula Calc.command"
ls -lh "$out"

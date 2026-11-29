#!/bin/sh
# Downloads Qt's PySide6 and shiboken6 6.12.0 iOS wheels for one target (simulator: ios_arm64_simulator, for the
# iOS Simulator on Apple silicon; device: ios_arm64) into DIR, from Qt's own download site (PyPI has no iOS wheels
# of PySide6), checks each against the .sha256 file published beside it when there is one, and prints
# WHEEL_PYSIDE6=… and WHEEL_SHIBOKEN6=… lines (the CI adds them to its environment).
#
#   sh packaging/ios/fetch-wheels.sh simulator|device DIR
set -eu
TARGET=$1
DIR=$2
VERSION=6.12.0
case "$TARGET" in
  simulator) TAG=ios_arm64_simulator ;;
  device) TAG=ios_arm64 ;;
  *) echo "fetch-wheels.sh: say simulator or device" >&2; exit 2 ;;
esac
mkdir -p "$DIR"
for pkg in pyside6 shiboken6; do
  base="https://download.qt.io/official_releases/QtForPython/$pkg/"
  page=$(curl -fsSL "$base")
  name=$(printf '%s' "$page" | grep -oiE "href=\"[^\"]*$VERSION[^\"]*-$TAG\.whl\"" | head -1 | sed 's/^href="//; s/"$//')
  if [ -z "$name" ]; then
    echo "::error::No $VERSION iOS $TAG wheel for $pkg at $base. iOS wheels there:" >&2
    printf '%s' "$page" | grep -oiE "href=\"[^\"]*ios[^\"]*\"" | head -40 >&2
    exit 1
  fi
  case "$name" in http*) url="$name" ;; *) url="$base$name" ;; esac
  echo "$pkg: $url" >&2
  file="$DIR/$(basename "$name")"
  curl -fsSL -o "$file" "$url"
  if curl -fsSL -o "$file.sha256" "$url.sha256" 2>/dev/null; then
    want=$(awk '{print $1}' "$file.sha256")
    got=$(shasum -a 256 "$file" | awk '{print $1}')
    [ "$want" = "$got" ] || { echo "::error::$file: SHA-256 $got, but Qt publishes $want" >&2; exit 1; }
    echo "$pkg: SHA-256 matches Qt's" >&2
  fi
  echo "WHEEL_$(echo "$pkg" | tr a-z A-Z)=$(cd "$DIR" && pwd)/$(basename "$name")"
done

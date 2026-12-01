#!/bin/sh
# Builds Inkline's Debian / Ubuntu package into ../../dist: inkline_<version>-1_<arch>.deb
#
#   sh packaging/debian/build-deb.sh            for this machine (amd64, or arm64 on ARM)
#   sh packaging/debian/build-deb.sh arm64      for the other one (the package holds no code built here)
#
# Debian 12 and Ubuntu 22.04/24.04 don't package PySide6 (or not a new enough one), so the package carries
# PySide6's own build (the same wheels the Flatpak uses, which work with any Python 3.10 or newer) in
# /usr/lib/inkline/vendor, and uses the system's Python and numpy. Needs dpkg-deb, python3 and curl;
# downloads the two PySide6 wheels the first time, checked against their sha256.
#
# With INKLINE_FAST_WHEEL set to a wheel of the optional Rust module for this ARCH (packaging/build_fast.py makes
# one), it goes in the vendor folder too and photos convert faster; without it Inkline uses its Python code.
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
SRC=$(cd "$HERE/../.." && pwd)
VERSION=$(cat "$SRC/VERSION")
REL=1
ARCH=${1:-$(dpkg --print-architecture 2>/dev/null || echo amd64)}
DIST="$SRC/dist"
CACHE="${XDG_CACHE_HOME:-$HOME/.cache}/inkline-build"

# PySide6's Essentials (QtCore, QtGui, QtWidgets, QtPrintSupport: all Inkline uses), as in the Flatpak. Its ARM64
# build needs glibc 2.39 (Ubuntu 24.04, Debian 13 and Raspberry Pi OS 13 or newer)
case "$ARCH" in
  amd64) GLIBC=2.34 WHEELS="
https://files.pythonhosted.org/packages/7b/3c/7597d8dcb36aa8315427635ec6ec9d850ffbad4ce78b9118ac854889f2d3/pyside6_essentials-6.12.0-cp310-abi3-manylinux_2_34_x86_64.whl 16f4b5e41daf49235ae048458243da9efe5f3d8040f9cc5aa454ce69893d3bd9
https://files.pythonhosted.org/packages/49/c2/a04fa003b4360e99d8e3fc2829abacf37396ace63ea1cd616402209ec7c6/shiboken6-6.12.0-cp310-abi3-manylinux_2_34_x86_64.whl 3bde565bb0890044b5c7f63808adddede5abc241e9395a2bfed61919884d6240
" ;;
  arm64) GLIBC=2.39 WHEELS="
https://files.pythonhosted.org/packages/5e/4e/f4fd4c016719be832ec49d3c87940459e87fd666179a0a199a3998d07916/pyside6_essentials-6.12.0-cp310-abi3-manylinux_2_39_aarch64.whl 08c5841063fc1df69b7fa1ee405f539e66576a83fc48004be3e2c5e35ccbfa69
https://files.pythonhosted.org/packages/97/ca/a4415e6218e0dff764fe2b2d30db2fc8f499a08ace07634232ade3f73adc/shiboken6-6.12.0-cp310-abi3-manylinux_2_39_aarch64.whl ff72a72b3277b418902d562b987b33a6f6818bed9fe40a49d634d09bc67f620e
" ;;
  *) echo "build-deb.sh: no PySide6 for '$ARCH' (amd64 or arm64)"; exit 1 ;;
esac

command -v dpkg-deb >/dev/null || { echo "build-deb.sh: dpkg-deb is needed (Debian/Ubuntu: sudo apt install dpkg)"; exit 1; }
FAST=${INKLINE_FAST_WHEEL:-}
if [ -n "$FAST" ]; then
  [ -f "$FAST" ] || { echo "build-deb.sh: INKLINE_FAST_WHEEL=$FAST isn't a file"; exit 1; }
  case "$ARCH:$(basename "$FAST")" in
    amd64:*-abi3-*x86_64.whl|arm64:*-abi3-*aarch64.whl) ;;
    *) echo "build-deb.sh: $FAST isn't an abi3 wheel for $ARCH"; exit 1 ;;
  esac
fi
mkdir -p "$CACHE" "$DIST"
echo "$WHEELS" | while read -r url sum; do
  [ -n "$url" ] || continue
  f="$CACHE/$(basename "$url")"
  [ -f "$f" ] || curl -fsSL -o "$f" "$url"
  echo "$sum  $f" | sha256sum -c --quiet - || { rm -f "$f"; echo "build-deb.sh: $f didn't match its sha256"; exit 1; }
done

B=$(mktemp -d)
trap 'rm -rf "$B"' EXIT
R="$B/root"
APP="$R/usr/share/inkline"
mkdir -p "$APP" "$R/usr/lib/inkline/vendor" "$R/usr/bin" "$R/DEBIAN"

# the app, as the Arch package installs it
(cd "$SRC" && cp -r inkengine inkapp "$APP/" && cp inkline.py inkline.svg VERSION CHANGELOG.md "$APP/")
echo deb > "$APP/install-kind"   # Help → Check for updates: how to install a newer one
find "$APP" -name __pycache__ -prune -exec rm -rf {} +
install -Dm644 "$SRC/inkline.desktop" "$R/usr/share/applications/inkline.desktop"
install -Dm644 "$SRC/inkline-mime.xml" "$R/usr/share/mime/packages/inkline.xml"
install -Dm644 "$SRC/inkline.svg" "$R/usr/share/icons/hicolor/scalable/apps/inkline.svg"
install -Dm644 "$SRC/icons/hicolor/scalable/mimetypes/application-x-inkline-project.svg" \
  "$R/usr/share/icons/hicolor/scalable/mimetypes/application-x-inkline-project.svg"
install -Dm644 "$SRC/icons/hicolor/scalable/mimetypes/application-x-inkline-template.svg" \
  "$R/usr/share/icons/hicolor/scalable/mimetypes/application-x-inkline-template.svg"
install -Dm644 "$SRC/icons/hicolor/scalable/mimetypes/application-x-inkline-words.svg" \
  "$R/usr/share/icons/hicolor/scalable/mimetypes/application-x-inkline-words.svg"
for png in "$SRC"/icons/hicolor/*/apps/inkline.png; do
  size=$(basename "$(dirname "$(dirname "$png")")")
  install -Dm644 "$png" "$R/usr/share/icons/hicolor/$size/apps/inkline.png"
done
install -Dm644 "$SRC/packaging/flatpak/io.github.gshoe2006.Inkline.metainfo.xml" \
  "$R/usr/share/metainfo/inkline.metainfo.xml"
sed -i 's|<launchable type="desktop-id">io.github.gshoe2006.Inkline.desktop</launchable>|<launchable type="desktop-id">inkline.desktop</launchable>|' \
  "$R/usr/share/metainfo/inkline.metainfo.xml"
install -Dm644 "$SRC/LICENSE" "$R/usr/share/doc/inkline/LICENSE"
cat > "$R/usr/share/doc/inkline/copyright" <<COPY
Format: https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/
Upstream-Name: Inkline
Source: https://github.com/Gshoe2006/inkline

Files: *
License: GPL-3.0-or-later
 The full text is in /usr/share/doc/inkline/LICENSE and /usr/share/common-licenses/GPL-3.

Files: usr/lib/inkline/vendor/*
License: LGPL-3.0-only or GPL-2.0-only or GPL-3.0-only
 PySide6 and Shiboken6 (Qt for Python), from their official wheels.

Files: usr/lib/inkline/vendor/inkline_fast*
License: GPL-3.0-or-later
 Inkline's own optional Rust module (rust/inkline_fast in Inkline's source), with the Rust crates PyO3 and
 ndarray (MIT or Apache-2.0) and rust-numpy (BSD-2-Clause) built into it.
COPY

# PySide6, unpacked where only Inkline finds it
# (wheels are zip files, and these two hold only their packages: unpacking them is installing them, with no
# pip needed, which some systems keep away from their own Python)
for w in $(echo "$WHEELS" | while read -r url _sum; do [ -n "$url" ] && echo "$CACHE/$(basename "$url")"; done); do
  python3 -m zipfile -e "$w" "$R/usr/lib/inkline/vendor"
done
if [ -n "$FAST" ]; then   # the optional Rust module, the same way (an abi3 wheel: any Python 3.9 or newer)
  python3 -m zipfile -e "$FAST" "$R/usr/lib/inkline/vendor"
  echo "build-deb.sh: with inkline_fast ($(basename "$FAST"))"
else
  echo "build-deb.sh: without inkline_fast (set INKLINE_FAST_WHEEL to include it)"
fi
find "$R/usr/lib/inkline/vendor" -type d -exec chmod 755 {} +
find "$R/usr/lib/inkline/vendor" -type f -exec chmod 644 {} +

cat > "$R/usr/bin/inkline" <<'RUN'
#!/bin/sh
# Inkline, with the PySide6 it was built with (ahead of any other on the system)
PYTHONPATH="/usr/lib/inkline/vendor${PYTHONPATH:+:$PYTHONPATH}" exec python3 /usr/share/inkline/inkline.py "$@"
RUN
chmod 755 "$R/usr/bin/inkline"

# Python writes compiled caches beside the code the first time it runs: remove them with the package
cat > "$R/DEBIAN/prerm" <<'PRERM'
#!/bin/sh
set -e
find /usr/share/inkline /usr/lib/inkline -name __pycache__ -type d -prune -exec rm -rf {} + 2>/dev/null || true
PRERM
chmod 755 "$R/DEBIAN/prerm"

# after installing, upgrading or removing: the menu and taskbar show the icon installed now. GTK's icon cache is
# rebuilt, and the icon theme folder's time changed, which KDE's own icon cache checks (a file replaced deeper
# down doesn't change it)
cat > "$R/DEBIAN/postinst" <<'ICONS'
#!/bin/sh
set -e
touch /usr/share/icons/hicolor 2>/dev/null || true
command -v gtk-update-icon-cache >/dev/null 2>&1 && gtk-update-icon-cache -q -t -f /usr/share/icons/hicolor 2>/dev/null || true
command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database -q /usr/share/applications 2>/dev/null || true
ICONS
cp "$R/DEBIAN/postinst" "$R/DEBIAN/postrm"
# after installing, an Inkline left in someone's ~/.local is pointed out (their menu would show it first)
{ cat "$HERE/../leftover-note.sh"; echo inkline_leftover_note; } >> "$R/DEBIAN/postinst"
chmod 755 "$R/DEBIAN/postinst" "$R/DEBIAN/postrm"

SIZE=$(du -sk "$R" | cut -f1)
cat > "$R/DEBIAN/control" <<CTRL
Package: inkline
Version: $VERSION-$REL
Architecture: $ARCH
Maintainer: Inkline <Gshoe2006@users.noreply.github.com>
Installed-Size: $SIZE
Depends: python3 (>= 3.10), python3-numpy, libc6 (>= $GLIBC), libegl1, libgl1, libfontconfig1, libfreetype6, libxkbcommon0, libxkbcommon-x11-0, libdbus-1-3, libxcb-cursor0, libxcb-icccm4, libxcb-keysyms1, libxcb-shape0, libxcb-xkb1, libwayland-client0, libwayland-cursor0, libwayland-egl1, libx11-6, libx11-xcb1, libxcb1, libxcb-image0, libxcb-randr0, libxcb-render0, libxcb-render-util0, libxcb-shm0, libxcb-sync1, libxcb-util1, libxcb-xfixes0, libdrm2, libglib2.0-0t64 | libglib2.0-0, libstdc++6, zlib1g, libzstd1
Recommends: cups, libcups2t64 | libcups2
Suggests: fonts-noto-cjk
Section: graphics
Priority: optional
Homepage: https://github.com/Gshoe2006/inkline
Description: black & white images for printing
 Inkline makes colouring pages, puzzles and black and white photo prints,
 ready to print at true paper size: mandalas, mazes, dot-to-dots, sudoku,
 kakuro, nonograms, spot the difference, word search and name pages;
 dithered, halftone, engraved and stippled photos; booklets, photo books
 and posters. Print, or save as PDF, PNG or SVG.
CTRL

OUT="$DIST/inkline_${VERSION}-${REL}_${ARCH}.deb"
dpkg-deb --root-owner-group -Zxz --build "$R" "$OUT" >/dev/null
echo "built $OUT"

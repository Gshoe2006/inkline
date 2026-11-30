#!/usr/bin/env python3
"""Generates Inkline's app icon (inkline.svg), the PNG sizes desktops use (icons/hicolor/NxN/apps), and the icon
file managers show for a project file (icons/hicolor/scalable/mimetypes/application-x-inkline-project.svg), for a
template (application-x-inkline-template.svg) and for a word list (application-x-inkline-words.svg).

With --ios OUTDIR it draws the iPhone and iPad app icon instead: OUTDIR/AppIcon.appiconset (every size Xcode's asset
catalog has a slot for, and its Contents.json), for packaging/ios/build.py. iOS rounds the corners itself and
refuses transparency, so that icon is the tile's gradient over the whole square (IOS_SVG), drawn opaque with Qt.

The mark: a pen nib drawing one continuous ink line, on a rounded-square (squircle) tile in Inkline's accent cyan,
shaded from the dark theme's accent at the top to the light theme's at the bottom. One depth cue only: the nib's
two halves in two inks and a soft shadow under it. Sizes 32 px and below use a simplified drawing (SMALL: no slit,
a bigger breather hole, a thicker, simpler line) so it stays legible.

Run from anywhere: python3 packaging/make_icon.py   (PNG export needs rsvg-convert, from librsvg)
                   python3 packaging/make_icon.py --ios OUTDIR   (needs PySide6)
"""
import json
import math
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INK, INK_LIT, PAPER, FOLD, EDGE = "#16181d", "#2c313a", "#ffffff", "#dfe4ea", "#9aa3ad"
ACCENT_TOP, ACCENT = "#4dc2e6", "#0b7ea6"   # inkapp/theme.py's DARK and LIGHT accents (a test keeps them matched)
SHADOW = "#00334a"                          # the nib's shadow: the accent, much darker
SIZES = (16, 22, 24, 32, 48, 64, 128, 256, 512)
SMALL_MAX = 32                              # this size and below draw SMALL


def squircle(x0, y0, size, n=5.0, points=96):
    """A superellipse |x|^n + |y|^n = 1 in the square at (x0, y0): the continuous-corner tile of current app icons."""
    a = size / 2
    out = []
    for i in range(points):
        t = 2 * math.pi * i / points
        c, s = math.cos(t), math.sin(t)
        out.append(f"{x0 + a + a * math.copysign(abs(c) ** (2 / n), c):.1f},"
                   f"{y0 + a + a * math.copysign(abs(s) ** (2 / n), s):.1f}")
    return "M" + " L".join(out) + " Z"


TILE = squircle(16, 16, 224)
# The nib, pointing down with its tip at (0, 0); turned 45° it points down-left.
NIB = ("M0,0 C-10,-16 -40,-46 -40,-72 L-40,-104 a8,8 0 0 1 8,-8 L32,-112 a8,8 0 0 1 8,8 L40,-72 "
       "C40,-46 10,-16 0,0 Z")


def _hole(r, cy):
    return f"M{-r},{cy} a{r},{r} 0 1 0 {2 * r},0 a{r},{r} 0 1 0 {-2 * r},0 Z"


SLIT = "M-3.5,-14 L3.5,-14 L3.5,-60 L-3.5,-60 Z"
LINE = "M44,190 C58,152 80,146 92,170 C104,194 114,180 120,144"   # the ink line, ending at the nib's tip
LINE_SMALL = "M44,192 C52,158 72,152 82,174 C92,196 110,186 118,148"   # one wave, wider apart
TIP = (120, 144)


def _defs(prefix=""):
    """The tile's gradient and the nib's two inks (split down its slit), with ids prefixed for embedding."""
    return (f'<linearGradient id="{prefix}fill" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="{ACCENT_TOP}"/><stop offset="1" stop-color="{ACCENT}"/></linearGradient>\n'
            f'    <linearGradient id="{prefix}nib" x1="0" y1="0" x2="1" y2="0">'
            f'<stop offset="0" stop-color="{INK_LIT}"/><stop offset=".5" stop-color="{INK_LIT}"/>'
            f'<stop offset=".5" stop-color="{INK}"/><stop offset="1" stop-color="{INK}"/></linearGradient>')


def mark(small=False, prefix="", line=PAPER, dash=""):
    """The ink line and the nib (no tile), in the 256-unit square."""
    nib = NIB + " " + (_hole(14, -64) if small else _hole(10, -68) + " " + SLIT)
    d = LINE_SMALL if small else LINE
    w = 26 if small else 18
    extra = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<path d="{d}" fill="none" stroke="{line}" stroke-width="{w}" stroke-linecap="round" '
            f'stroke-linejoin="round"{extra}/>\n'
            f'  <g transform="translate({TIP[0]} {TIP[1]}) rotate(45)">\n'
            f'    <path d="{NIB}" fill="{SHADOW}" opacity=".22" transform="translate(-5 3)"/>\n'
            f'    <path d="{nib}" fill="url(#{prefix}nib)" fill-rule="evenodd"/>\n'
            f'  </g>')


def app_svg(small=False):
    title = "" if small else "\n  <title>Inkline</title>"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256">{title}
  <defs>
    {_defs()}
  </defs>
  <g id="tile">
    <path d="{TILE}" fill="url(#fill)"/>
    <path d="{TILE}" fill="none" stroke="#ffffff" stroke-opacity=".18" stroke-width="2"/>
  </g>
  {mark(small)}
</svg>
'''


SVG = app_svg()
SMALL = app_svg(small=True)

PAGE = "M60,20 H170 L210,60 V226 a10,10 0 0 1 -10,10 H60 a10,10 0 0 1 -10,-10 V30 a10,10 0 0 1 10,-10 Z"
CORNER = "M170,20 V50 a10,10 0 0 0 10,10 H210 Z"
BADGE = squircle(66, 82, 128)   # the app's tile, smaller, on the page
BADGE_MARK = "translate(66 82) scale(.5)"   # the mark's 256 units onto the badge's 128

# A project file: a sheet of paper with the app's tile on it (no app tile behind: file managers show documents as
# pages).
PROJECT = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256">
  <title>Inkline project</title>
  <defs>
    {_defs("p")}
  </defs>
  <path d="{PAGE}" fill="#000" opacity=".18" transform="translate(2 4)"/>
  <path d="{PAGE}" fill="{PAPER}" stroke="{EDGE}" stroke-width="4"/>
  <path d="{CORNER}" fill="{FOLD}" stroke="{EDGE}" stroke-width="4" stroke-linejoin="round"/>
  <path d="{BADGE}" fill="url(#pfill)"/>
  <g transform="{BADGE_MARK}">
  {mark(True, "p")}
  </g>
</svg>
'''


# A template: the project's sheet drawn to fill in (a dashed edge, the tile as a dashed outline, the line dashed), so
# it reads as a starting point rather than finished work.
TEMPLATE = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256">
  <title>Inkline template</title>
  <defs>
    {_defs("t")}
  </defs>
  <path d="{PAGE}" fill="#000" opacity=".12" transform="translate(2 4)"/>
  <path d="{PAGE}" fill="{PAPER}" stroke="{EDGE}" stroke-width="4" stroke-dasharray="14 8"/>
  <path d="{CORNER}" fill="{FOLD}" stroke="{EDGE}" stroke-width="4" stroke-linejoin="round"/>
  <path d="{BADGE}" fill="#e4f6fc" stroke="{ACCENT}" stroke-width="6" stroke-dasharray="14 9"/>
  <g transform="{BADGE_MARK}">
  {mark(True, "t", line=ACCENT, dash="30 22")}
  </g>
</svg>
'''


def ios_svg(small=False):
    """The iOS icon: the tile's gradient filling the square (iOS masks it to its own rounded shape) with the mark,
    cropped to the tile's 224 units so the mark keeps the size it has on the tile."""
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="16 16 224 224" width="224" height="224">
  <defs>
    {_defs("i")}
  </defs>
  <rect x="16" y="16" width="224" height="224" fill="url(#ifill)"/>
  {mark(small, "i")}
</svg>
'''


# A word list: the project's sheet with the app's tile small at the top and lines of words under it, in ink, so it
# reads as a list of words to share.
WORDS_BADGE = squircle(70, 44, 64)
WORDS = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256">
  <title>Inkline word list</title>
  <defs>
    {_defs("w")}
  </defs>
  <path d="{PAGE}" fill="#000" opacity=".18" transform="translate(2 4)"/>
  <path d="{PAGE}" fill="{PAPER}" stroke="{EDGE}" stroke-width="4"/>
  <path d="{CORNER}" fill="{FOLD}" stroke="{EDGE}" stroke-width="4" stroke-linejoin="round"/>
  <path d="{WORDS_BADGE}" fill="url(#wfill)"/>
  <g transform="translate(70 44) scale(.25)">
  {mark(True, "w")}
  </g>
  <g fill="{INK}">
    <rect x="72" y="134" width="104" height="14" rx="7"/>
    <rect x="72" y="164" width="78" height="14" rx="7"/>
    <rect x="72" y="194" width="116" height="14" rx="7"/>
  </g>
</svg>
'''


IOS_SVG = ios_svg()
IOS_SMALL = ios_svg(small=True)
# Xcode's AppIcon slots: (idiom, size in points, scale). 1024 px is the App Store's (ios-marketing).
IOS_ICONS = [("iphone", 20, 2), ("iphone", 20, 3), ("iphone", 29, 2), ("iphone", 29, 3), ("iphone", 40, 2),
             ("iphone", 40, 3), ("iphone", 60, 2), ("iphone", 60, 3),
             ("ipad", 20, 1), ("ipad", 20, 2), ("ipad", 29, 1), ("ipad", 29, 2), ("ipad", 40, 1), ("ipad", 40, 2),
             ("ipad", 76, 1), ("ipad", 76, 2), ("ipad", 83.5, 2),
             ("ios-marketing", 1024, 1)]


def ios_pixels(points, scale):
    return round(points * scale)


def ios_icon_name(idiom, points, scale):
    return f"icon-{idiom}-{points:g}@{scale}x.png"


def ios_contents():
    """The appiconset's Contents.json."""
    return {"images": [{"idiom": idiom, "size": f"{pt:g}x{pt:g}", "scale": f"{sc}x",
                        "filename": ios_icon_name(idiom, pt, sc)} for idiom, pt, sc in IOS_ICONS],
            "info": {"version": 1, "author": "xcode"}}


def ios_render(svg, px):
    """An opaque px × px QImage of svg (the App Store refuses an icon with an alpha channel)."""
    from PySide6.QtCore import QByteArray, QRectF, Qt
    from PySide6.QtGui import QGuiApplication, QImage, QPainter
    from PySide6.QtSvg import QSvgRenderer
    if QGuiApplication.instance() is None:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        ios_render.app = QGuiApplication(sys.argv[:1])   # kept: Qt needs it while drawing
    img = QImage(px, px, QImage.Format.Format_RGB32)
    img.fill(Qt.GlobalColor.white)
    r = QSvgRenderer(QByteArray(svg.encode("utf-8")))
    if not r.isValid():
        raise ValueError("make_icon: the iOS icon's SVG didn't load")
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    r.render(p, QRectF(0, 0, px, px))
    p.end()
    return img


def ios_icons(out):
    """OUTDIR/AppIcon.appiconset: each slot's PNG (SMALL_MAX px and below from the simplified drawing) and its
    Contents.json, with the catalog's own Contents.json in OUTDIR. Returns the set's folder."""
    folder = os.path.join(out, "AppIcon.appiconset")
    os.makedirs(folder, exist_ok=True)
    drawn = {}
    for idiom, pt, sc in IOS_ICONS:
        px = ios_pixels(pt, sc)
        if px not in drawn:
            drawn[px] = ios_render(IOS_SMALL if px <= SMALL_MAX else IOS_SVG, px)
        path = os.path.join(folder, ios_icon_name(idiom, pt, sc))
        if not drawn[px].save(path, "PNG"):
            raise OSError(f"make_icon: couldn't write {path}")
    with open(os.path.join(folder, "Contents.json"), "w", encoding="utf-8") as f:
        json.dump(ios_contents(), f, indent=2)
    with open(os.path.join(out, "Contents.json"), "w", encoding="utf-8") as f:   # the catalog's own
        json.dump({"info": {"version": 1, "author": "xcode"}}, f, indent=2)
    print("wrote", folder)
    return folder


def png_path(n):
    return os.path.join(ROOT, "icons", "hicolor", f"{n}x{n}", "apps", "inkline.png")


def _write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print("wrote", path)


def main():
    svg_path = os.path.join(ROOT, "inkline.svg")
    _write(svg_path, SVG)
    mime = os.path.join(ROOT, "icons", "hicolor", "scalable", "mimetypes")
    _write(os.path.join(mime, "application-x-inkline-project.svg"), PROJECT)
    _write(os.path.join(mime, "application-x-inkline-template.svg"), TEMPLATE)
    _write(os.path.join(mime, "application-x-inkline-words.svg"), WORDS)
    small_path = os.path.join(ROOT, "icons", "inkline-small.svg")   # simplified drawing, legible at 16-32 px
    _write(small_path, SMALL)
    if not shutil.which("rsvg-convert"):
        print("rsvg-convert not found, skipped PNG sizes")
        return
    for n in SIZES:
        os.makedirs(os.path.dirname(png_path(n)), exist_ok=True)
        src = small_path if n <= SMALL_MAX else svg_path
        subprocess.run(["rsvg-convert", "-w", str(n), "-h", str(n), "-o", png_path(n), src], check=True)
    print("wrote PNG sizes to icons/hicolor")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--ios"] and len(sys.argv) == 3:
        ios_icons(sys.argv[2])
    else:
        main()

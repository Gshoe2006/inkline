#!/usr/bin/env python3
"""Generates Inkline's app icon (inkline.svg), the PNG sizes desktops use (icons/hicolor/NxN/apps), and the icon
file managers show for a project file (icons/hicolor/scalable/mimetypes/application-x-inkline-project.svg) and for a
template (application-x-inkline-template.svg).

The mark: a pen nib drawing one continuous ink line, on a rounded-square (squircle) tile in Inkline's accent cyan,
shaded from the dark theme's accent at the top to the light theme's at the bottom. One depth cue only: the nib's
two halves in two inks and a soft shadow under it. Sizes 32 px and below use a simplified drawing (SMALL: no slit,
a bigger breather hole, a thicker, simpler line) so it stays legible.

Run from anywhere: python3 packaging/make_icon.py   (PNG export needs rsvg-convert, from librsvg)
"""
import math
import os
import shutil
import subprocess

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
    main()

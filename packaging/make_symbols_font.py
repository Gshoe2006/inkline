"""Build inkengine/fonts/InklineSymbols-Regular.ttf: the symbols Inkline's buttons and pages use that its other fonts
lack, cut from DejaVu Sans and renamed "Inkline Symbols" (the Bitstream Vera licence, which DejaVu Sans is under,
lets a changed copy be shared only under a name without "Bitstream" or "Vera"; COPYING-DejaVu.txt is that licence).

Android's fonts have most of these only in a symbol font Qt doesn't fall back to, so the phone showed boxes for the
menu's ▾, the rows' Remove ✕ and others (7.1.0). With this font among the families every text is drawn with, they're
the same on every system. tests/test_symbols_font.py checks every symbol in the app's texts is drawable.

    python3 packaging/make_symbols_font.py [path/to/DejaVuSans.ttf]
"""

import os
import sys

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "inkengine", "fonts", "InklineSymbols-Regular.ttf")
SOURCE = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FAMILY = "Inkline Symbols"
# arrows (Alt+↑ in tips, ↺ ↻ to rotate, ↔ ↕ to flip), ⌘ (macOS shortcuts), ▾ (menu buttons), ✕ (Remove), ❐ (Duplicate);
# on pages, ✓ (Look, Say, Cover, Write, Check) and the rouble, hryvnia and won (money sums)
SYMBOLS = "←↑→↓↔↕↺↻⌘▾✕❐✓₽₴₩"


def build(source=SOURCE, out=OUT):
    font = TTFont(source)
    options = subset.Options()
    options.name_IDs = ["*"]
    options.notdef_outline = True
    options.layout_features = []
    sub = subset.Subsetter(options)
    sub.populate(unicodes=[ord(c) for c in SYMBOLS])
    sub.subset(font)
    names = font["name"]
    for rec in list(names.names):
        if rec.nameID in (1, 16):
            names.setName(FAMILY, rec.nameID, rec.platformID, rec.platEncID, rec.langID)
        elif rec.nameID in (4, 18):
            names.setName(f"{FAMILY} Regular" if rec.nameID == 4 else FAMILY, rec.nameID, rec.platformID,
                          rec.platEncID, rec.langID)
        elif rec.nameID == 6:
            names.setName("InklineSymbols-Regular", rec.nameID, rec.platformID, rec.platEncID, rec.langID)
        elif rec.nameID == 3:
            names.setName(f"{FAMILY}: subset of DejaVu Sans", rec.nameID, rec.platformID, rec.platEncID, rec.langID)
    font.save(out)
    return out


if __name__ == "__main__":
    print(build(*(sys.argv[1:2] or [SOURCE])))

"""Every symbol in Inkline's texts can be drawn by a font Inkline brings, or is one every system's main font has.
Android's fonts have the others only in a symbol font Qt doesn't fall back to: a phone showed boxes for the menu's ▾,
the rows' Remove ✕ and Duplicate ⧉ (7.1.0). Inkline Symbols (packaging/make_symbols_font.py) has them."""

import ast
import glob
import os
import unicodedata

from PySide6.QtGui import QRawFont

from inkengine import qt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = os.path.join(ROOT, "inkengine", "fonts")
# in Latin-1 and General Punctuation: every system's main font has them (Roboto, Segoe UI, San Francisco, DejaVu Sans)
EVERYWHERE = set("°±·×–—‘’“”…‹›−")


def symbols_in_texts():
    found = {}
    for folder in ("inkapp", "inkengine"):
        for path in glob.glob(os.path.join(ROOT, folder, "**", "*.py"), recursive=True):
            if path.endswith("linebreak.py"):   # (Unicode ranges' limits, never shown)
                continue
            for node in ast.walk(ast.parse(open(path, encoding="utf-8").read())):
                if isinstance(node, ast.Constant) and isinstance(node.value, str):
                    for ch in node.value:
                        if ord(ch) > 127 and unicodedata.category(ch)[0] == "S" and ch not in EVERYWHERE:
                            found.setdefault(ch, os.path.relpath(path, ROOT))
    return found


def raw_fonts():
    qt.ensure_app()   # (Qt's own reader: the test machines have no fontTools)
    return [QRawFont(f, 12) for f in glob.glob(os.path.join(FONTS, "*.ttf"))]


def test_every_symbol_has_a_font_of_inklines():
    fonts = raw_fonts()
    missing = {ch: where for ch, where in symbols_in_texts().items()
               if not any(f.supportsCharacter(ord(ch)) for f in fonts)}
    assert missing == {}, "add them to SYMBOLS in packaging/make_symbols_font.py and run it: " + repr(missing)


def test_inkline_symbols_is_renamed_and_has_its_licence():
    qt.ensure_app()
    font = QRawFont(os.path.join(FONTS, "InklineSymbols-Regular.ttf"), 12)
    assert font.isValid() and font.familyName() == "Inkline Symbols"   # no "Vera" or "Bitstream": the licence's condition
    assert all(font.supportsCharacter(ord(c)) for c in "▾✕❐✓₽₴₩↺↻")
    licence = open(os.path.join(FONTS, "COPYING-DejaVu.txt"), encoding="utf-8").read()
    assert "Bitstream" in licence and "renamed" in licence


def test_it_is_among_the_families_text_is_drawn_with():
    from inkapp import theme
    qt.ensure_app()
    assert qt.register_symbols() == qt.SYMBOLS_FAMILY
    fams = qt.font_families("en")
    assert qt.SYMBOLS_FAMILY in fams and fams.index(qt.SYMBOLS_FAMILY) > fams.index("DejaVu Sans")   # Latin text unchanged
    assert qt.SYMBOLS_FAMILY in theme._families(theme.FONT_UI)

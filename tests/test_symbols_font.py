"""Every symbol in Inkline's texts can be drawn by a font Inkline brings, or is one every system's main font has.
Android's fonts have the others only in a symbol font Qt doesn't fall back to: a phone showed boxes for the menu's ▾,
the rows' Remove ✕ and Duplicate ⧉ (7.1.0). Inkline Symbols (packaging/make_symbols_font.py) has them."""

import ast
import glob
import os
import unicodedata

from fontTools.ttLib import TTFont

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


def test_every_symbol_has_a_font_of_inklines():
    covered = set()
    for f in glob.glob(os.path.join(FONTS, "*.ttf")):
        covered |= set(TTFont(f).getBestCmap())
    missing = {ch: where for ch, where in symbols_in_texts().items() if ord(ch) not in covered}
    assert missing == {}, "add them to SYMBOLS in packaging/make_symbols_font.py and run it: " + repr(missing)


def test_inkline_symbols_is_renamed_and_has_its_licence():
    font = TTFont(os.path.join(FONTS, "InklineSymbols-Regular.ttf"))
    names = {r.nameID: r.toUnicode() for r in font["name"].names if r.platformID == 3}
    assert names[1] == "Inkline Symbols"
    assert not any(w in names[n] for n in (1, 4, 6) for w in ("Vera", "Bitstream"))   # the licence's condition
    licence = open(os.path.join(FONTS, "COPYING-DejaVu.txt"), encoding="utf-8").read()
    assert "Bitstream" in licence and "renamed" in licence


def test_it_is_among_the_families_text_is_drawn_with():
    from inkapp import theme
    from inkengine import qt
    qt.ensure_app()
    assert qt.register_symbols() == qt.SYMBOLS_FAMILY
    fams = qt.font_families("en")
    assert qt.SYMBOLS_FAMILY in fams and fams.index(qt.SYMBOLS_FAMILY) > fams.index("DejaVu Sans")   # Latin text unchanged
    assert qt.SYMBOLS_FAMILY in theme._families(theme.FONT_UI)

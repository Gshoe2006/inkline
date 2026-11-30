"""The one Qt application object the engine needs for fonts and painting.

Text measuring and painting need a QGuiApplication. The desktop app makes its own; command-line use
and tests get one here, on the offscreen platform when there is no display.
"""

import os
import sys

from PySide6.QtCore import QHashSeed
from PySide6.QtGui import QFont, QGuiApplication

# The same fonts index.html asks for, in the same order. Windows has none of them, so it gets its own UI
# font and Arial before the generic fallback (Linux's list, and so its output, stays as it was); macOS and Android
# name the font their generic fallback was, so the Japanese fonts after them don't take over Latin text there.
LATIN_FAMILIES = ["Cantarell", "Noto Sans", "Inter", "DejaVu Sans"] + \
    (["Segoe UI", "Arial"] if os.name == "nt" else []) + \
    (["Helvetica"] if sys.platform in ("darwin", "ios") else []) + (["Roboto"] if hasattr(sys, "getandroidapilevel") else [])
# Japanese text (and anything else the Latin fonts lack): Noto Sans CJK JP where it's installed, else the Noto Sans
# JP Inkline ships (the same design, kana and the 2,965 commonest kanji), so pages look the same everywhere; then
# each system's own Japanese fonts for any rarer kanji. Japanese ones by name, so kanji get Japanese shapes rather
# than a Chinese font's.
CJK_FAMILIES = ["Noto Sans CJK JP", "Noto Sans JP", "Source Han Sans JP", "Source Han Sans", "Hiragino Sans",
                "Hiragino Kaku Gothic ProN", "Yu Gothic", "Yu Gothic UI", "Meiryo", "IPAexGothic", "IPAGothic",
                "TakaoGothic", "VL Gothic", "MS Gothic", "Droid Sans Fallback"]
FONT_FAMILIES = LATIN_FAMILIES + CJK_FAMILIES + ["sans-serif"]

# Same drawing, same PDF bytes. Qt's PDF engine keeps the fonts a document uses in a QHash and writes
# them out in hash order, which decides each font's object number and subset tag (QTAAAA+Inter-Bold...).
# Qt seeds QHash randomly per process, so a PDF with several weights came out with its fonts shuffled
# from run to run (the text still used the right weights). A fixed seed makes that order repeatable.
# A QHash takes the seed when it first allocates, so this only has to happen before any PDF is
# painted; it's done once, at import, because changing the seed isn't thread-safe and print jobs
# paint on a worker thread. Inkline never hashes untrusted keys, so randomized hashing buys nothing.
QHashSeed.setDeterministicGlobalSeed()


def ensure_app():
    app = QGuiApplication.instance()
    if app is None:
        if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
            os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        app = QGuiApplication([])
    return app


# Joined-up handwriting fonts shipped with Inkline (inkengine/fonts, SIL Open Font License): Playwrite, made for
# teaching children to write, in fifteen countries' school styles. Registered with Qt the first time one is asked for.
FONTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
HAND_FONTS = {"gb": "PlaywriteGBJ-Regular.ttf", "us-trad": "PlaywriteUSTrad-Regular.ttf",
              "us-modern": "PlaywriteUSModern-Regular.ttf", "au": "PlaywriteAUNSW-Regular.ttf", "nz": "PlaywriteNZ-Regular.ttf",
              "ie": "PlaywriteIE-Regular.ttf", "ca": "PlaywriteCA-Regular.ttf", "es": "PlaywriteES-Regular.ttf",
              "mx": "PlaywriteMX-Regular.ttf", "fr": "PlaywriteFRTrad-Regular.ttf", "br": "PlaywriteBR-Regular.ttf",
              "pt": "PlaywritePT-Regular.ttf", "de": "PlaywriteDEVA-Regular.ttf", "it": "PlaywriteITModerna-Regular.ttf",
              "nl": "PlaywriteNL-Regular.ttf", "pl": "PlaywritePL-Regular.ttf"}
# "auto": the school style of Inkline's language (Playwrite has no Swedish style, so Swedish gets England's)
LANGUAGE_HANDS = {"en": "gb", "es": "es", "fr": "fr", "pt": "br", "de": "de", "it": "it", "nl": "nl", "pl": "pl"}
_registered = {}


def joined_family(lang, hand="auto"):
    """The family name of a joined-up handwriting font, registered with Qt: the style chosen, or for "auto" the
    language's (England's for a language without one); "" if it couldn't be loaded (the sheet is then in print)."""
    from PySide6.QtGui import QFontDatabase
    ensure_app()
    file = HAND_FONTS.get(hand) or HAND_FONTS[LANGUAGE_HANDS.get(lang, "gb")]
    if file not in _registered:
        fid = QFontDatabase.addApplicationFont(os.path.join(FONTS_DIR, file))
        families = QFontDatabase.applicationFontFamilies(fid) if fid >= 0 else []
        _registered[file] = families[0] if families else ""
    return _registered[file]


EASY_FILES = ("AtkinsonHyperlegible-Regular.ttf", "AtkinsonHyperlegible-Bold.ttf")
EASY_LETTERS = 106   # % of the usual letter spacing, for "Easier to read"
EASY_WORDS = 0.16    # extra space between words, in font sizes


def easy_family():
    """Atkinson Hyperlegible (made for readers with low vision, and recommended for dyslexia), registered with Qt;
    "" if it couldn't be loaded."""
    from PySide6.QtGui import QFontDatabase
    ensure_app()
    if "easy" not in _registered:
        name = ""
        for file in EASY_FILES:
            fid = QFontDatabase.addApplicationFont(os.path.join(FONTS_DIR, file))
            families = QFontDatabase.applicationFontFamilies(fid) if fid >= 0 else []
            name = name or (families[0] if families else "")
        _registered["easy"] = name
    return _registered["easy"]


def easy_covers(lang=None):
    """Whether the clearer font has the letters of a language (the current one if not given): Atkinson Hyperlegible
    has no Cyrillic, so Ukrainian and Russian pages keep the usual font (with the wider spacing) rather than mixing
    two fonts in one word."""
    from PySide6.QtGui import QRawFont
    from . import i18n
    lang = lang or i18n.LANG
    if ("easy-covers", lang) not in _registered:
        family = easy_family()
        # a whole script missing (Cyrillic), not a few accented letters: Latin languages keep it (kana come from the
        # Japanese font)
        sample = i18n.ALPHABETS[lang] if lang in i18n.CYRILLIC else "ABC"
        raw = QRawFont.fromFont(QFont(family)) if family else None
        _registered[("easy-covers", lang)] = bool(raw and raw.isValid() and raw.familyName() == family and
                                                  all(raw.supportsCharacter(ord(ch)) for ch in sample))
    return _registered[("easy-covers", lang)]


JAPANESE_FILES = ("NotoSansJP-Regular.ttf", "NotoSansJP-Bold.ttf")
JAPANESE_HAND = "KleeOne-Regular.ttf"   # kana in a pen-written school style, for handwriting sheets


def _register(key, files):
    """Inkline's own fonts, registered with Qt once: the family name, "" if none could be loaded."""
    from PySide6.QtGui import QFontDatabase
    if key not in _registered:
        name = ""
        for file in files:
            fid = QFontDatabase.addApplicationFont(os.path.join(FONTS_DIR, file))
            families = QFontDatabase.applicationFontFamilies(fid) if fid >= 0 else []
            name = name or (families[0] if families else "")
        _registered[key] = name
    return _registered[key]


def japanese_hand_family():
    """Klee One (kana as Japanese schools teach them to be written), registered; "" if it couldn't be loaded."""
    ensure_app()
    return _register("ja-hand", (JAPANESE_HAND,))


def japanese_family():
    """The font Japanese text will be drawn in: the first of CJK_FAMILIES that this computer has (Inkline's own
    Noto Sans JP among them, registered here), or "" if there's none (the window says so when Japanese is chosen)."""
    from PySide6.QtGui import QFontDatabase
    ensure_app()
    _register("ja", JAPANESE_FILES)
    from PySide6.QtGui import QRawFont
    have = set(QFontDatabase.families())   # (by what each has: Qt's own Japanese list leaves out subset fonts)
    for f in CJK_FAMILIES:
        if f in have:
            raw = QRawFont.fromFont(QFont(f))
            if all(raw.supportsCharacter(ord(ch)) for ch in "あア日本"):
                return f
    return ""


def make_font(size, weight=400, family="", easy=False):
    """A QFont at a pixel size and CSS weight (400 regular, 700 bold, 900 black); family first if given. easy: the
    clearer font with wider letter and word spacing (Page text → Easier to read), unless a family is asked for
    (joined-up handwriting keeps its own)."""
    ensure_app()
    if "ja" not in _registered:   # Inkline's Japanese font, for any Japanese text on the page
        _register("ja", JAPANESE_FILES)
    font = QFont()
    first = [family] if family else ([easy_family()] if easy and easy_family() and easy_covers() else [])
    font.setFamilies(first + FONT_FAMILIES)
    font.setPixelSize(max(1, round(size)))
    font.setWeight(QFont.Weight(max(100, min(900, int(weight)))))
    if easy and not family:
        font.setLetterSpacing(QFont.SpacingType.PercentageSpacing, EASY_LETTERS)
        font.setWordSpacing(size * EASY_WORDS)
    return font

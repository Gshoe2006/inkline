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
# Simplified Chinese: the same Source Han design with Chinese shapes (Noto Sans SC, Inkline's subset of it among
# them), then each system's own. Inkline's Noto Sans SC leaves out the hanzi its Noto Sans JP draws exactly alike, so
# Chinese text has the Japanese list after this one (docs/cjk-notes.md)
SC_FAMILIES = ["Noto Sans CJK SC", "Noto Sans SC", "Source Han Sans SC", "Source Han Sans CN", "PingFang SC",
               "Hiragino Sans GB", "Microsoft YaHei", "Microsoft YaHei UI", "WenQuanYi Micro Hei", "WenQuanYi Zen Hei",
               "SimHei", "Heiti SC"]
# Korean: hangul in Noto Sans KR (Inkline's subset: the 2,350 syllables of KS X 1001 and the jamo), then each system's
KR_FAMILIES = ["Noto Sans CJK KR", "Noto Sans KR", "Source Han Sans KR", "Source Han Sans K", "Apple SD Gothic Neo",
               "Malgun Gothic", "NanumGothic", "Nanum Gothic", "NanumBarunGothic", "UnDotum", "Baekmuk Gulim"]

# Arabic and Hebrew: Inkline's own Noto Naskh Arabic (the Naskh style children learn to read in) and Noto Sans Hebrew,
# subset to their scripts' blocks, so they have no Latin letters and can't change how Latin text looks. After the Latin
# fonts here; in Arabic and Hebrew make_font() puts them before DejaVu Sans, whose own Arabic and Hebrew would otherwise
# win on Linux.
RTL_FAMILIES = ["Noto Naskh Arabic", "Noto Sans Hebrew"]
# Symbols the other fonts lack (▾ ✕ ❐ ↺ ↻ ↔ ↕ ⌘, arrows; on pages ✓ ₽ ₴ ₩): Inkline Symbols, a subset of DejaVu Sans
# (packaging/make_symbols_font.py). After the Latin fonts, which it can't change (it has no letters); Android's fonts
# have these only in a symbol font Qt doesn't fall back to, so they were boxes on a phone.
SYMBOLS_FAMILY = "Inkline Symbols"
SYMBOLS_FILES = ("InklineSymbols-Regular.ttf",)


def cjk_families(lang="ja"):
    """The East Asian fonts in the order a language wants them: its own first (Chinese text gets Chinese shapes,
    Korean its hangul), then the others, so every language can show the others' words (View → Language lists
    日本語, 简体中文 and 한국어 whatever the language), and Droid Sans Fallback last."""
    order = {"zh": (SC_FAMILIES, CJK_FAMILIES, KR_FAMILIES), "ko": (KR_FAMILIES, CJK_FAMILIES, SC_FAMILIES)}
    own, *others = order.get(lang, (CJK_FAMILIES, SC_FAMILIES, KR_FAMILIES))
    if lang == "zh":   # the hanzi Inkline's Noto Sans SC leaves to Noto Sans JP come from it, before any system font
        own = own[:4] + ["Noto Sans CJK JP", "Noto Sans JP"] + own[4:]
    rest = [f for group in others for f in group]
    # the others' Noto fonts before their systems' (a Chinese system font with hangul shouldn't draw Korean)
    out = own + sorted(rest, key=lambda f: not f.startswith("Noto"))
    return [f for f in out if f != "Droid Sans Fallback"] + ["Droid Sans Fallback"]


def families(lang="ja"):
    """Every family a page's text is drawn with, in order: the Latin fonts, Inkline's Arabic and Hebrew ones, then the
    East Asian ones as the language wants them, then the generic fallback."""
    return LATIN_FAMILIES + [SYMBOLS_FAMILY] + RTL_FAMILIES + cjk_families(lang) + ["sans-serif"]


FONT_FAMILIES = families()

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


# Atkinson Hyperlegible Next (2025): Latin and extended Latin (Polish, Czech...), unlike its first version's Latin-1
EASY_FILES = ("AtkinsonHyperlegibleNext-Regular.ttf", "AtkinsonHyperlegibleNext-Bold.ttf")
EASY_FAMILY = "Atkinson Hyperlegible Next"   # its family name (the SVG output and tests name it)
EASY_LETTERS = 106   # % of the usual letter spacing, for "Easier to read"
EASY_WORDS = 0.16    # extra space between words, in font sizes


def easy_family():
    """Atkinson Hyperlegible Next (made for readers with low vision, and recommended for dyslexia), registered with Qt;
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
    Next has every Latin language's letters (Polish's Ą Ł Ż among them) but no Cyrillic, so Ukrainian and Russian
    pages keep the usual font (with the wider spacing) rather than mixing two fonts in one word."""
    from PySide6.QtGui import QRawFont
    from . import i18n
    lang = lang or i18n.LANG
    if ("easy-covers", lang) not in _registered:
        family = easy_family()
        # the language's whole alphabet (Polish, Swedish, Spanish, Cyrillic); not Japanese, Chinese, Korean, Arabic or
        # Hebrew, whose own letters come from their own fonts beside it
        sample = "ABC" if lang in ("ja", "zh", "ko", "ar", "he") else i18n.ALPHABETS.get(lang, "ABC")
        raw = QRawFont.fromFont(QFont(family)) if family else None
        _registered[("easy-covers", lang)] = bool(raw and raw.isValid() and raw.familyName() == family and
                                                  all(raw.supportsCharacter(ord(ch)) for ch in sample))
    return _registered[("easy-covers", lang)]


JAPANESE_FILES = ("NotoSansJP-Regular.ttf", "NotoSansJP-Bold.ttf")
JAPANESE_HAND = "KleeOne-Regular.ttf"   # kana in a pen-written school style, for handwriting sheets
CHINESE_FILES = ("NotoSansSC-Regular.ttf", "NotoSansSC-Bold.ttf")
CHINESE_HAND = "InklineKai-Regular.ttf"   # LXGW WenKai (霞鹜文楷), renamed: a pen-written kai style, for 田字格 sheets
KOREAN_FILES = ("NotoSansKR-Regular.ttf", "NotoSansKR-Bold.ttf")
# what each language's text needs a font to have, to count as that language's font
SAMPLES = {"ja": "あア日本", "zh": "汉语这们", "ko": "한국어"}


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


def register_symbols():
    """Inkline Symbols, registered with Qt (once): its family name, or "" if it couldn't be loaded."""
    ensure_app()
    return _register("symbols", SYMBOLS_FILES)


def register_cjk():
    """Inkline's Japanese, Chinese and Korean fonts, registered with Qt (once)."""
    for key, files in (("ja", JAPANESE_FILES), ("zh", CHINESE_FILES), ("ko", KOREAN_FILES)):
        _register(key, files)


def japanese_hand_family():
    """Klee One (kana as Japanese schools teach them to be written), registered; "" if it couldn't be loaded."""
    ensure_app()
    return _register("ja-hand", (JAPANESE_HAND,))


def hand_family(lang):
    """The font a language's handwriting squares are written in: Klee One for Japanese, Inkline Kai for Chinese
    (both pen-written school styles), "" for Korean (its hangul in Inkline's usual Noto Sans KR) and the rest."""
    ensure_app()
    if lang == "ja":
        return japanese_hand_family()
    if lang == "zh":
        return _register("zh-hand", (CHINESE_HAND,))
    return ""


def cjk_family(lang):
    """The font a language's text will be drawn in: the first of its families (CJK_FAMILIES for Japanese, SC_FAMILIES
    for Chinese, KR_FAMILIES for Korean) that this computer has, Inkline's own among them (registered here), or ""
    if there's none (the window says so when the language is chosen). Languages without one of their own: "x"."""
    from PySide6.QtGui import QFontDatabase, QRawFont
    lists = {"ja": "CJK_FAMILIES", "zh": "SC_FAMILIES", "ko": "KR_FAMILIES"}
    if lang not in lists:
        return "x"
    ensure_app()
    register_cjk()
    have = set(QFontDatabase.families())   # (by what each has: Qt's own lists by script leave out subset fonts)
    for f in globals()[lists[lang]]:
        if f in have:
            raw = QRawFont.fromFont(QFont(f))
            if all(raw.supportsCharacter(ord(ch)) for ch in SAMPLES[lang]):
                return f
    return ""


def japanese_family():
    """The font Japanese text will be drawn in (cjk_family), or "" if there's none."""
    return cjk_family("ja")


_FAMILIES = {}   # Chinese's and Korean's lists of families (families()), once made


RTL_FILES = ("NotoNaskhArabic-Regular.ttf", "NotoNaskhArabic-Bold.ttf", "NotoSansHebrew-Regular.ttf",
             "NotoSansHebrew-Bold.ttf")
# handwriting for tracing: Playpen Sans (TypeTogether, made for teaching children), in Arabic a rounded hand-written
# Naskh, in Hebrew the cursive script Israeli children learn to write
RTL_HANDS = {"ar": "PlaypenSansArabic-Regular.ttf", "he": "PlaypenSansHebrew-Regular.ttf"}


def rtl_hand_family(lang):
    """The handwriting font for tracing in Arabic or Hebrew, registered; "" for other languages or if it couldn't be
    loaded (the sheet is then in print)."""
    ensure_app()
    return _register(f"{lang}-hand", (RTL_HANDS[lang],)) if lang in RTL_HANDS else ""


def font_families(lang=None):
    """The families a language's page text is drawn with: FONT_FAMILIES, except that Chinese and Korean put their own
    East Asian fonts first (families()), and Arabic and Hebrew put Inkline's Arabic and Hebrew fonts before DejaVu Sans
    (which has Arabic and Hebrew letters of its own). The Latin fonts come first, in the same order, in every one."""
    from . import i18n
    lang = lang or i18n.LANG
    if lang in ("zh", "ko"):
        if lang not in _FAMILIES:
            _FAMILIES[lang] = families(lang)
        return _FAMILIES[lang]
    fams = FONT_FAMILIES
    if lang in i18n.RTL and "DejaVu Sans" in fams:
        rest = [f for f in fams if f not in RTL_FAMILIES]
        k = rest.index("DejaVu Sans")
        fams = rest[:k] + [f for f in RTL_FAMILIES if f in fams] + rest[k:]
    return fams


def make_font(size, weight=400, family="", easy=False):
    """A QFont at a pixel size and CSS weight (400 regular, 700 bold, 900 black); family first if given. easy: the
    clearer font with wider letter and word spacing (Page text → Easier to read), unless a family is asked for
    (joined-up handwriting keeps its own)."""
    ensure_app()
    if "ko" not in _registered:   # Inkline's East Asian fonts, for any Japanese, Chinese or Korean text on the page
        register_cjk()
    if "rtl" not in _registered:   # and its Arabic and Hebrew ones
        _register("rtl", RTL_FILES)
    if "symbols" not in _registered:   # and its symbols
        register_symbols()
    from . import i18n
    first = [family] if family else ([easy_family()] if easy and easy_family() and easy_covers() else [])
    key = (size, weight, tuple(first), bool(easy and not family), i18n.LANG)
    font = _FONTS.get(key)
    if font is None:   # (pages ask for the same few fonts thousands of times)
        font = QFont()
        font.setFamilies(first + _present(font_families()))   # (in the order the language wants them)
        font.setPixelSize(max(1, round(size)))
        font.setWeight(QFont.Weight(max(100, min(900, int(weight)))))
        if easy and not family:
            font.setLetterSpacing(QFont.SpacingType.PercentageSpacing, EASY_LETTERS)
            font.setWordSpacing(size * EASY_WORDS)
        _FONTS[key] = font
    return QFont(font)   # (a copy: callers change theirs)


_FONTS = {}   # by size, weight, first family and language: FONT_FAMILIES is fixed for the process (a test that
              # changes it empties this too, as tests/test_more_things.py's _page_font does)
_PRESENT = {}


def _present(fams):
    """The families this computer has, in the same order, on macOS and iOS; every one elsewhere. Core Text looks up each
    missing name again whenever text is laid out, and with 7.0's longer lists (Chinese, Korean, Arabic, Hebrew) that
    made drawing a page on a Mac about 90 times slower. Linux and Windows skip a missing name at no cost, and their
    output stays exactly as it was. Called after Inkline's own fonts are registered, so they're among the ones kept."""
    if sys.platform not in ("darwin", "ios"):
        return fams
    key = tuple(fams)
    if key not in _PRESENT:
        from PySide6.QtGui import QFontDatabase
        have = set(QFontDatabase.families())
        _PRESENT[key] = [f for f in fams if f in have] or fams
    return _PRESENT[key]

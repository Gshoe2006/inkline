"""Languages: Inkline's words in the language chosen, for the window and for what's printed on pages.

tr(text) gives text in the current language: the English text is the key, looked up in locale/<code>.json, and
comes back unchanged when there's no translation (English, or a string not translated yet). Text with numbers
in it is translated with its placeholders and filled in after: tr("{n} copies").format(n=3).

The language is chosen once at start (View → Language, else the system's), before any window is built: the
engine and the window both read it. Each string looked up and not found is noted in MISSING, so a test can say
what still needs translating.
"""

import json
import os
import re
import unicodedata

LANGUAGES = {"en": "English", "es": "Español", "fr": "Français", "pt": "Português", "de": "Deutsch", "it": "Italiano",
             "nl": "Nederlands", "pl": "Polski", "sv": "Svenska", "ja": "日本語", "uk": "Українська", "ru": "Русский",
             "zh": "简体中文", "ko": "한국어", "ar": "العربية", "he": "עברית"}
# letters a language's word puzzles keep as they are (others lose their accents: É → E); its alphabet for tracing
# (Polish and Swedish letters with marks are letters of their own, with their own place in the alphabet)
KEEP_LETTERS = {"es": "Ñ", "pl": "ĄĆĘŁŃÓŚŹŻ", "sv": "ÅÄÖ",
                # Ukrainian and Russian: the whole Cyrillic alphabet (Latin letters are left out of their puzzles)
                "uk": "АБВГҐДЕЄЖЗИІЇЙКЛМНОПРСТУФХЦЧШЩЬЮЯ", "ru": "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ"}
# languages written in Cyrillic: their puzzles keep only their own letters
CYRILLIC = ("uk", "ru")
# letters a language's word puzzles write differently: German grids write Ä as AE (as German crosswords do), Russian
# ones Ё as Е (as Russian crosswords and word searches do)
SPELL_OUT = {"de": {"Ä": "AE", "Ö": "OE", "Ü": "UE"}, "ru": {"Ё": "Е"}}
ALPHABETS = {"es": "ABCDEFGHIJKLMNÑOPQRSTUVWXYZ", "pl": "AĄBCĆDEĘFGHIJKLŁMNŃOÓPRSŚTUWYZŹŻ",   # Polish: no Q, V, X
             "sv": "ABCDEFGHIJKLMNOPQRSTUVWXYZÅÄÖ",
             # Ukrainian: 33 letters (the apostrophe of м'ясо isn't a letter: grids leave it out, word lists keep it)
             "uk": "АБВГҐДЕЄЖЗИІЇЙКЛМНОПРСТУФХЦЧШЩЬЮЯ",
             # Russian: 33 letters, Ё among them for tracing (puzzles write it Е: grid_alphabet())
             "ru": "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ",
             # Japanese: the hiragana in gojūon order (あいうえお...), then those with dakuten and handakuten
             "ja": "あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもやゆよらりるれろわをん"
                   "がぎぐげござじずぜぞだぢづでどばびぶべぼぱぴぷぺぽ",
             # Arabic: the 28 letters in the order children learn them (alif, ba, ta, tha...)
             "ar": "ابتثجحخدذرزسشصضطظعغفقكلمنهوي",
             # Hebrew: the 22 letters, alef to tav (the five final forms are the same letters)
             "he": "אבגדהוזחטיכלמנסעפצקרשת"}
# Arabic puzzles write one letter a square, unjoined (as Arabic word searches and crosswords do), without the short
# vowel marks or the stretching tatweel; the hamza and alif forms, ta marbuta and alif maqsura stay as written.
# Hebrew puzzles write each letter in its usual form, the final forms too (ך ם ן ף ץ as כ מ נ פ צ, as Hebrew
# crosswords do, a square being the end of one word and the middle of another), without vowel points.
_ARABIC_LETTERS = "ءآأؤإئابةتثجحخدذرزسشصضطظعغفقكلمنهوىي"
_HEBREW_FINALS = str.maketrans("ךםןףץ", "כמנפצ")
# Japanese puzzles write every word in full-size hiragana, one kana a square (as Japanese crosswords do): katakana
# become hiragana (パンダ → ぱんだ), small kana full size (きって → きつて), the long-vowel mark is left out
_SMALL_KANA = str.maketrans("ぁぃぅぇぉっゃゅょゎゕゖ", "あいうえおつやゆよわかけ")
# languages a native speaker has checked throughout (packaging/translations/review.json says so; a test keeps
# this in step with it): Help → Help translate Inkline names the others
CHECKED = ()
# languages written from right to left: the window is mirrored, and so are pages made of lines of text
RTL = ("ar", "he")
HERE = os.path.dirname(os.path.abspath(__file__))


def join_list(items):
    """Items one after another as the language lists them: "a, b, c", in Japanese and Chinese "a、b、c", in Arabic
    "a، b، c"."""
    return {"ja": "、", "zh": "、", "ar": "، "}.get(LANG, ", ").join(items)

LANG = "en"
MISSING = set()
_catalog = {}


def catalog(code):
    """The translations for a language: {English: translation}; {} for English or a missing file."""
    if code == "en":
        return {}
    try:
        with open(os.path.join(HERE, "locale", f"{code}.json"), encoding="utf-8") as f:
            data = json.load(f)
        return {k: v for k, v in data.items() if isinstance(k, str) and isinstance(v, str) and v}
    except (OSError, ValueError):
        return {}


def is_rtl(code=None):
    """Whether a language (the current one if none is given) is written from right to left."""
    return (LANG if code is None else code) in RTL


def ltr(text):
    """Text that reads left to right whatever is around it (a point (5, 10), a sum 3 + 4 = 7): in Arabic and Hebrew
    wrapped in a left-to-right isolate, so a right-to-left line doesn't turn it round into (10 ,5); else as it is."""
    return f"\u2066{text}\u2069" if is_rtl() and text else text


def rtl_start():
    """A right-to-left mark in Arabic and Hebrew, "" otherwise: put before a line with no Arabic or Hebrew letters in
    it (a list's indented second line) so it's still laid out from the right, as the line before it."""
    return "\u200f" if is_rtl() else ""


def needs_review():
    """The translations no native speaker has checked throughout yet, as language codes."""
    return [c for c in LANGUAGES if c != "en" and c not in CHECKED]


def set_language(code):
    """Use a language from now on (an unknown one means English)."""
    global LANG, _catalog
    LANG = code if code in LANGUAGES else "en"
    _catalog = catalog(LANG)
    MISSING.clear()


# Chinese written in Traditional characters (Taiwan, Hong Kong, Macau): Inkline's Chinese is Simplified, which those
# readers can choose under View → Language but shouldn't be given unasked (docs/cjk-notes.md)
TRADITIONAL = ("tw", "hk", "mo", "hant")


def system_language(name):
    """The language for a locale name such as "es_ES" or "en-GB": one Inkline has, else English. Chinese is
    Simplified Chinese for China, Singapore and Malaysia (zh_CN, zh_SG, zh_Hans...), English for Traditional
    Chinese (zh_TW, zh_HK, zh_MO, zh_Hant...)."""
    parts = (name or "").replace("-", "_").split(".")[0].lower().split("_")
    code = parts[0]
    if code == "zh" and any(p in TRADITIONAL for p in parts[1:]) and "hans" not in parts[1:]:
        return "en"
    return code if code in LANGUAGES else "en"


def tr(text):
    if LANG == "en" or not text:
        return text
    out = _catalog.get(text)
    if out is None:
        MISSING.add(text)
        return text
    return out


def kana(text):
    """Text as full-size hiragana: katakana turned into hiragana, small kana made full size, anything that isn't
    kana left out (Japanese puzzles' letters)."""
    out = "".join(chr(ord(ch) - 0x60) if "ァ" <= ch <= "ヶ" else ch for ch in unicodedata.normalize("NFKC", text or ""))
    return re.sub("[^ぁ-ゖ]", "", out.translate(_SMALL_KANA)).replace("ゔ", "う")


# Chinese puzzles put one hanzi in a square, Korean ones one hangul syllable (as their crosswords do)
HANZI = re.compile("[㐀-䶿一-鿿]")
HANGUL = re.compile("[가-힣]")
SQUARE_LETTERS = {"zh": HANZI, "ko": HANGUL}


def grid_letters(word):
    """A word as puzzle letters in the current language: capitals A-Z, accents off (café → CAFE, œuf → OEUF),
    the language's own letters kept (Spanish NIÑO), anything else left out. In Japanese, full-size hiragana
    (kana()); in Chinese its hanzi, in Korean its hangul syllables; Arabic and Hebrew, their letters one by one
    (without vowel marks; Hebrew final letters in their usual form); or the capitals of a word in Latin letters."""
    if LANG == "ja" and kana(word):
        return kana(word)
    if LANG in SQUARE_LETTERS and SQUARE_LETTERS[LANG].search(word or ""):
        return "".join(SQUARE_LETTERS[LANG].findall(word))
    if LANG == "ar" and re.search(f"[{_ARABIC_LETTERS}]", word or ""):
        return re.sub(f"[^{_ARABIC_LETTERS}]", "", unicodedata.normalize("NFC", word))
    if LANG == "he" and re.search("[א-ת]", word or ""):
        return re.sub("[^א-ת]", "", unicodedata.normalize("NFC", word)).translate(_HEBREW_FINALS)
    keep = KEEP_LETTERS.get(LANG, "")
    w = unicodedata.normalize("NFC", (word or "").upper()).replace("Œ", "OE").replace("Æ", "AE").replace("ß", "SS")
    for letter, two in SPELL_OUT.get(LANG, {}).items():
        w = w.replace(letter, two)
    if LANG in CYRILLIC:   # their own letters only: Ukrainian м'ясо → МЯСО, Russian ёжик → ЕЖИК
        return "".join(ch for ch in w if ch in keep)
    out = "".join(ch if ch in keep else unicodedata.normalize("NFKD", ch).encode("ascii", "ignore").decode("ascii")
                  for ch in w)
    return re.sub(f"[^A-Z{keep}]", "", out)


def alphabet():
    """The capital letters of the current language's alphabet, in order."""
    return ALPHABETS.get(LANG, "ABCDEFGHIJKLMNOPQRSTUVWXYZ")


def grid_alphabet():
    """The letters puzzle grids and codes are made of: the alphabet without those its puzzles write as others
    (Russian Ё, written Е)."""
    return "".join(ch for ch in alphabet() if ch not in SPELL_OUT.get(LANG, {}))

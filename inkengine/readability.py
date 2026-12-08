"""Reading level: how hard a teacher's own text is to read, in Inkline's ages (4–6, 7–9, 10+), and which of its words
may be hard for the age chosen.

The level comes from Inkline's own reading passages (inkengine/reading/<language>.json), which are written at three
levels, one for each age: a straight line fitted, for each language, from how long the passages' sentences are and
how long (and for Chinese, how unfamiliar) their words are, to the level they were written at. Measured on the
passages each left out of its own fit, it gives a passage's level to within half a level for about four in five of
them, and for most two-sentence pieces of them; so the level is said as "about ages 7–9", never more exactly, and
only for text long enough to judge (a couple of sentences).

A word may be hard for an age when it's long for that age and Inkline doesn't know it as one children of that age
read: it isn't in the passages up to that level, the sight words up to that stage, or the word search's themes
(a word with an ending added, "jumped" for "jump", counts as known).
"""

import json
import os
import re
from functools import lru_cache

from . import i18n

LEVEL_AGE = {1: "4-6", 2: "7-9", 3: "10+"}   # the passages' levels, as ages.AGES (reading's complexity for each age)
AGE_LEVEL = {v: k for k, v in LEVEL_AGE.items()}
MIN_WORDS = 10           # running text shorter than this isn't judged (a word list, a short label)
MIN_CHARS = 20           # in Chinese and Japanese, which have no spaces
HARD_LENGTH = {1: 6, 2: 8, 3: 10}   # letters from which an unknown word may be hard, for each level
HARD_LENGTH_KO = {1: 3, 2: 4, 3: 5}  # Korean: syllables
CJK = ("ja", "zh")

_CJK_CHAR = re.compile(r"[぀-ヿ㐀-鿿豈-﫿]")
_HAN = re.compile(r"[㐀-鿿豈-﫿]")
_WORD = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*")
_SENTENCE_END = re.compile(r"(?<=[.!?。！？؟…])\s*|\s*[;\n]+\s*")
_AR_PREFIXES = ("وال", "بال", "فال", "كال", "لل", "ال", "و", "ب", "ل", "ف")
_HE_PREFIXES = tuple("הובלמשכ")


def sentences(text):
    return [s for s in _SENTENCE_END.split(text or "") if s and s.strip()]


def words(text):
    return _WORD.findall(text or "")


def _cjk_chars(text):
    return [c for c in text or "" if _CJK_CHAR.match(c)]


def _passages(lang):
    from .patterns.reading import passages
    return passages(lang)


# --- the level ------------------------------------------------------------------------------------------------------
def _features(text, lang, easy_chars=frozenset()):
    """What the level is read from: words in a sentence, how long the words are, how many are long (Chinese and
    Japanese: characters in a sentence, and how many are kanji, or for Chinese, unfamiliar characters)."""
    ss = max(1, len(sentences(text)))
    if lang in CJK:
        chars = _cjk_chars(text)
        n = max(1, len(chars))
        second = (sum(1 for c in chars if _HAN.match(c)) / n if lang == "ja" else
                  sum(1 for c in chars if c not in easy_chars) / n)
        return [len(chars) / ss / 2, second, 0.0]
    ws = words(text)
    lengths = [len(w) for w in ws] or [0]
    return [len(ws) / ss, sum(lengths) / len(lengths), sum(1 for n in lengths if n >= 7) / len(lengths)]


@lru_cache(maxsize=None)
def _model(lang):
    """(the fitted line's coefficients, the familiar characters for Chinese) for a language, or None (no passages)."""
    import numpy as np
    ps = _passages(lang)
    if len(ps) < 6:
        return None
    easy = frozenset(c for p in ps if p["level"] == 1 for c in _cjk_chars(p["text"])) if lang == "zh" else frozenset()
    x = np.array([_features(p["text"], lang, easy) + [1.0] for p in ps])
    y = np.array([float(p["level"]) for p in ps])
    coef, *_ = np.linalg.lstsq(x, y, rcond=None)
    return tuple(float(c) for c in coef), easy


def long_enough(text, lang=None):
    lang = lang or i18n.LANG
    return len(_cjk_chars(text)) >= MIN_CHARS if lang in CJK else len(words(text)) >= MIN_WORDS


def level(text, lang=None):
    """The text's reading level on the passages' scale (about 1 for ages 4–6, 2 for 7–9, 3 for 10+), or None when
    there's too little text to judge or no passages to judge it by."""
    lang = lang or i18n.LANG
    model = _model(lang)
    if model is None or not long_enough(text, lang):
        return None
    coef, easy = model
    f = _features(text, lang, easy) + [1.0]
    return sum(a * b for a, b in zip(coef, f))


def age_for(lvl):
    """The age (ages.AGES key) whose level is nearest."""
    return LEVEL_AGE[min(3, max(1, int(lvl + 0.5)))]


# --- hard words -----------------------------------------------------------------------------------------------------
@lru_cache(maxsize=None)
def _known(lang, lvl):
    """(the words, and their beginnings) children at a level read in this language: the passages up to that level, the
    sight words up to that stage, and the word search's themes."""
    from .patterns import words as wordlists
    themes = wordlists.THEMES_BY_LANGUAGE.get(lang, wordlists.THEMES) if lang != "en" else wordlists.THEMES
    text = [p["text"] for p in _passages(lang) if p["level"] <= lvl]
    text += [p.get("title", "") for p in _passages(lang) if p["level"] <= lvl]
    for name, listed in themes.items():
        if name.startswith("sight") and int(name[5:] or 1) > lvl:
            continue
        text.append(listed.replace(":", " ").replace(";", " "))
    if lang in CJK:
        return frozenset(c for t in text for c in _cjk_chars(t)), frozenset()
    known = {_bare(w.lower(), lang) for t in text for w in words(t)}
    stems = {w[:n] for w in known for n in range(4, len(w) + 1)}
    return frozenset(known), frozenset(stems)


def _bare(word, lang):
    """A word without the prefixes Arabic and Hebrew write joined to it ("the", "and", "in")."""
    if lang == "ar":
        for p in _AR_PREFIXES:
            if word.startswith(p) and len(word) - len(p) >= 3:
                return word[len(p):]
    if lang == "he" and len(word) > 3 and word[0] in _HE_PREFIXES:
        return word[1:]
    return word


def _is_known(word, lang, lvl):
    known, stems = _known(lang, lvl)
    w = _bare(word.lower(), lang)
    return w in known or w[:max(4, len(w) - 3)] in stems


def hard_words(text, age, lang=None, most=None):
    """The words of the text that may be hard for an age (ages.AGES key), each once, in order: long for the age and
    not known as one children of that age read. Names (a capital inside a sentence, but not in German, which writes
    every noun so) are left out."""
    lang = lang or i18n.LANG
    lvl = AGE_LEVEL.get(age)
    if lvl is None or not _passages(lang):
        return []
    out = []
    if lang in CJK:
        known, _ = _known(lang, lvl)
        for run in re.findall(r"[㐀-鿿豈-﫿]+", text or ""):
            if any(c not in known for c in run) and run not in out:
                out.append(run)
    else:
        long_from = (HARD_LENGTH_KO if lang == "ko" else HARD_LENGTH)[lvl]
        seen = set()
        for s in sentences(text):
            for i, w in enumerate(words(s)):
                lw = w.lower()
                if lw in seen:
                    continue
                if i > 0 and w[:1].isupper() and lang != "de":   # a name: Sam, Grandma, Paris
                    continue
                if len(w) >= long_from and not _is_known(w, lang, lvl):
                    seen.add(lw)
                    out.append(w if lang == "de" or i else lw)   # as written; a sentence's first word without its capital
    return out[:most] if most else out


def check(text, age="any", lang=None):
    """(the age the text reads at, or None when it's too short to judge; the words that may be hard for age)."""
    lvl = level(text, lang)
    return (age_for(lvl) if lvl is not None else None), hard_words(text, age, lang)

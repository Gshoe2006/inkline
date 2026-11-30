"""Breaking text into lines that fit a width: the one wrapping rule every page's sentences use.

Text in languages written with spaces breaks at spaces, as it always has: a word wider than the line keeps a line
to itself. Japanese and Chinese have no spaces between words, so they may break between any two characters, except
where the line-breaking rules (kinsoku) say not to: a line never starts with a closing bracket, a full stop or comma,
a small kana or the long-vowel mark (」。、ゃ ー...), and never ends with an opening bracket (「（...). A run of
Latin letters or digits inside Japanese text (a name, "3D", 100) stays whole.

Korean is written with spaces between its words (eojeol), so it breaks at spaces like Latin text; only a word too
long for a line of its own breaks, between its hangul syllables (the end of this file).

tokens() gives the pieces a line can break between, each with what joins it to the piece before (a space, or
nothing inside Japanese text); wrap() fills lines with them, measuring with the function given: the page's own
ctx.measure_text, so lines are measured in the font they're drawn in. Text with no Japanese in it gives exactly
the lines the old space-only wrappers gave.
"""

import re

# characters that are laid out one by one, any of them a place to break: CJK punctuation, kana, kanji, full-width forms
_CJK = re.compile("[⺀-⿟　-〿぀-ヿ㇀-ㇿ㈀-㋿㐀-䶿一-鿿"
                  "豈-﫿︰-﹏＀-￯]")
# never at the start of a line (they belong to what's before them)
NO_START = set("、。，．・：；？！ー～…‥゛゜ヽヾゝゞ々〻〜」』）］｝〕〉》】〙〗〟’”｠»"
               "ぁぃぅぇぉっゃゅょゎゕゖァィゥェォッャュョヮヵヶㇰㇱㇲㇳㇴㇵㇶㇷㇸㇹㇺㇻㇼㇽㇾㇿ"
               ")]},.!?:;%")
# never at the end of a line (they belong to what comes after them)
NO_END = set("「『（［｛〔〈《【〘〖〝‘“｟«([{")


# letters of the scripts written from right to left (Hebrew, Arabic, Syriac, Thaana, N'Ko and their presentation forms)
# (and the right-to-left marks; not the Eastern Arabic digits and separators, which keep a sum left to right)
_RTL = re.compile("[\u0590-\u065f\u066d-\u08ff\ufb1d-\ufdff\ufe70-\ufefc\u200f\u061c]")


_ISOLATED = re.compile("\u2066[^\u2069]*\u2069")   # a left-to-right isolate (i18n.ltr): its letters don't count


def has_rtl(text):
    """Whether text has any Hebrew or Arabic letter in it (laid out right to left or not)."""
    return bool(_RTL.search(text or ""))


def is_rtl(text):
    """Whether a line is laid out from right to left: it has Hebrew or Arabic letters in it, outside any left-to-right
    isolate. (A line with none, such as "3 + 4 = 7", an English word or a sum of riyals each isolated by i18n.ltr(),
    keeps left to right, and numbers and Latin words inside a right-to-left line keep their own order: Qt's bidi
    algorithm does that once the line's direction is known.)"""
    return bool(_RTL.search(_ISOLATED.sub("", text or "")))


def has_cjk(text):
    """Whether text has any character that's laid out one by one (Japanese, Chinese)."""
    return bool(_CJK.search(text or ""))


def _pieces(chunk):
    """A run of text without spaces, as the pieces a line may break between."""
    if not _CJK.search(chunk):
        return _hangul_pieces(chunk) if _HANGUL.search(chunk) else [chunk]
    units, latin = [], ""
    for ch in chunk:
        if _CJK.match(ch):
            if latin:
                units.append(latin)
                latin = ""
            units.append(ch)
        else:
            latin += ch
    if latin:
        units.append(latin)
    out = []
    for u in units:
        if out and (u[0] in NO_START or out[-1][-1] in NO_END):
            out[-1] += u
        else:
            out.append(u)
    return out


def tokens(text):
    """[(joiner, piece)]: the pieces a line can break between; joiner is " " between words, "" inside Japanese
    text (and "" for the first piece)."""
    out = []
    for chunk in (text or "").split():
        for k, piece in enumerate(_pieces(chunk)):
            out.append(("" if k or not out else " ", piece))
    return out


def join(toks):
    """Tokens back into text (the first one's joiner left off)."""
    return "".join((j if i else "") + p for i, (j, p) in enumerate(toks))


def wrap(measure, text, width, indent=""):
    """text in lines no wider than width, as measure(text) measures them; a piece wider than that keeps a line to
    itself. A run without spaces that fits on a line of its own isn't broken (Japanese written with spaces between
    its phrases, as children's books are, breaks only at the spaces); a longer one breaks between its pieces. indent
    starts each line after the first (it isn't measured: the crossword's clues have always done so)."""
    lines, line = [], ""
    for chunk in (text or "").split():
        whole = f"{line} {chunk}" if line else chunk
        if not line or measure(whole) <= width:
            if measure(whole) <= width or len(_pieces(chunk)) == 1:
                line = whole
                continue
        elif measure(chunk) <= width or len(_pieces(chunk)) == 1:
            lines.append(line)
            line = chunk
            continue
        for k, piece in enumerate(_pieces(chunk)):   # too long for any line: broken where Japanese allows
            joiner = "" if k else " "
            trial = f"{line}{joiner}{piece}" if line else piece
            if line and measure(trial) > width:
                lines.append(line)
                line = piece
            else:
                line = trial
    lines += [line] if line else []
    return lines[:1] + [indent + ln for ln in lines[1:]]


# --- Korean ----------------------------------------------------------------------------------------------------------
# Korean breaks at its spaces, as above. A word (eojeol) wider than a whole line breaks between hangul syllables, as
# Korean typesetting allows: punctuation stays with the syllable before it (NO_START), opening brackets with the one
# after (NO_END), and a run of Latin letters or digits stays whole.
_HANGUL = re.compile("[가-힣ᄀ-ᇿㄱ-ㆎꥠ-꥿ힰ-퟿]")


def _hangul_pieces(chunk):
    """A Korean word as the pieces it may break between: its syllables."""
    units, other = [], ""
    for ch in chunk:
        if _HANGUL.match(ch):
            if other:
                units.append(other)
                other = ""
            units.append(ch)
        else:
            other += ch
    if other:
        units.append(other)
    out = []
    for u in units:
        if out and (u[0] in NO_START or out[-1][-1] in NO_END or not (_HANGUL.match(u[0]) or _HANGUL.match(out[-1][-1]))):
            out[-1] += u
        else:
            out.append(u)
    return out


def has_east_asian(text):
    """Whether text has Japanese, Chinese or Korean in it (an SVG writes such text as outlines)."""
    return has_cjk(text) or bool(_HANGUL.search(text or ""))

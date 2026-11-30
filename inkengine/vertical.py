"""Vertical writing (縦書き) for Japanese and Chinese: text in columns, top to bottom, the columns going right to left.

Qt lays text out across only, so a column is laid out here one character at a time, each in a square cell one
font size high, with the rules vertical Japanese and Chinese print by:

- most characters (kana, kanji, hanzi, hangul) stand upright, centred on the column;
- brackets, the long-vowel mark, dashes, the wave dash and ellipses are turned a quarter turn clockwise (「 becomes ﹁,
  ー becomes a vertical bar, … three dots down); so are runs of Latin letters and numbers longer than two, read with
  the head tilted (a single letter or a number of one or two digits stands upright in one cell: 縦中横);
- the comma and full stop (、。，．) go to the top right of their cell, small kana a little up and right, as vertical
  type sets them; ！ and ？ are centred by their ink (Chinese fonts set them at the left of the cell);
- curly quotes become corner brackets (“ ” → 「 」, ‘ ’ → 『 』), as vertical text writes them.

Columns break where linebreak allows (at spaces; between characters with kinsoku: no column starts with 、。」ー or
a small kana, none ends with 「（). wrap() gives the columns, draw_column() draws one and says where each character
went (for tests); draw_char() draws one character in a cell (the handwriting squares use it).
"""

from . import linebreak

LANGS = ("ja", "zh")   # the languages Inkline offers vertical writing in
DIRECTIONS = {"across": "Across", "down": "Down"}   # Writing direction (reading and handwriting, in LANGS only)


def is_down(settings, key):
    """Whether a page is written down in columns: the setting is "down" and the language writes that way."""
    from . import i18n
    return i18n.LANG in LANGS and getattr(settings, key, "across") == "down"
ROTATE = set("ー－—―‐～〜…‥「」『』（）［］｛｝【】〔〕〈〉《》〘〙〖〗()[]{}<>-~=＝：；:;｜|")
QUOTES = str.maketrans({"“": "「", "”": "」", "‘": "『", "’": "』", "\"": "「"})
CORNER = set("、。，．,.")
SMALL = set("ぁぃぅぇぉっゃゅょゎゕゖァィゥェォッャュョヮヵヶㇰㇱㇲㇳㇴㇵㇶㇷㇸㇹㇺㇻㇼㇽㇾㇿ")
INK_CENTRE = set("！？!?‼⁇⁈⁉")
INDENT = ""   # a paragraph's first cell left empty (字下げ); not whitespace, so linebreak keeps it
EM_BOX = 0.88       # an East Asian font's em box: its top is this far above the baseline, its foot 0.12 below
LATIN_MIDDLE = 0.32  # a turned Latin run's baseline, so its letters sit on the column's middle


def _is_wide(ch):
    return linebreak.has_east_asian(ch) or ch in ROTATE or ch in CORNER or ch in INK_CENTRE or ch == INDENT


def units(text):
    """The text as [(text, kind)] cells and runs: "up" (upright in a cell), "turn" (a quarter turn, one cell or a
    Latin run's length), "tcy" (one or two digits or a letter, upright across in one cell), "corner", "small",
    "centre", "space" (half a cell) and "indent" (an empty cell)."""
    out, run = [], ""

    def flush():
        nonlocal run
        if run:
            out.append((run, "tcy" if len(run) <= 2 and (run.isdigit() or len(run) == 1) else "turn"))
            run = ""
    for ch in (text or "").translate(QUOTES):
        if ch in " 　":
            flush()
            out.append((ch, "space"))
        elif _is_wide(ch):
            flush()
            kind = ("indent" if ch == INDENT else "turn" if ch in ROTATE else "corner" if ch in CORNER
                    else "small" if ch in SMALL else "centre" if ch in INK_CENTRE else "up")
            out.append((ch, kind))
        else:
            run += ch
    flush()
    return out


def advance(ctx, unit, em):
    """How far down the column a unit takes, at font size em."""
    text, kind = unit
    if kind == "space":
        return em * 0.5
    if kind == "turn" and len(text) > 1:
        return ctx.measure_text(text)
    return em


def measure(ctx, text, em):
    """The length of text down a column (the font set on ctx at size em)."""
    return sum(advance(ctx, u, em) for u in units(text))


def wrap(ctx, text, height, em, indent=0):
    """text in columns no longer than height (the font set on ctx at size em), each paragraph's first column starting
    indent cells down."""
    return linebreak.wrap(lambda t: measure(ctx, t, em), INDENT * indent + (text or ""), height)


def _ink_middle(ctx, ch):
    """How far right of the advance's middle a character's ink is centred, in page pixels."""
    from PySide6.QtGui import QFontMetricsF
    from .qt import make_font
    s = ctx.st
    fm = QFontMetricsF(make_font(s.font_size, s.font_weight, s.font_family))
    r = fm.tightBoundingRect(ch)
    return (r.left() + r.right()) / 2 - fm.horizontalAdvance(ch) / 2


def draw_char(ctx, ch, kind, cx, top, em, length=None):
    """One unit drawn in its cell: centred on the column at x = cx, the cell starting at top (length: a turned run's)."""
    ctx.save()
    ctx.text_align, ctx.text_baseline = "center", "alphabetic"
    base = top + em * EM_BOX
    if kind in ("up", "small", "corner", "centre"):
        dx = dy = 0.0
        if kind == "corner":
            dx, dy = em * 0.56, -em * 0.6
        elif kind == "small":
            dx, dy = em * 0.1, -em * 0.1
        elif kind == "centre":
            dx = -_ink_middle(ctx, ch)
        ctx.fill_text(ch, cx + dx, base + dy)
    elif kind == "tcy":
        ctx.fill_text(ch, cx, top + em * 0.5 + em * 0.36, em * 0.95)
    elif kind == "turn":
        length = length if length is not None else em
        ctx.translate(cx, top)
        ctx.transform(0, 1, -1, 0, 0, 0)   # a quarter turn clockwise: across becomes down the column
        middle = (EM_BOX - 0.5) if linebreak.has_east_asian(ch) or len(ch) == 1 and ch in ROTATE else LATIN_MIDDLE
        ctx.text_align = "left" if len(ch) > 1 else "center"
        ctx.fill_text(ch, 0 if len(ch) > 1 else length / 2, em * middle)
    ctx.restore()


def draw_column(ctx, text, cx, top, em):
    """A column of text down from top, centred at x = cx, in the font set on ctx (size em): [(text, kind, top)] for
    each unit drawn."""
    out, y = [], top
    for unit in units(text):
        step = advance(ctx, unit, em)
        if unit[1] not in ("space", "indent"):
            draw_char(ctx, unit[0], unit[1], cx, y, em, step)
        out.append((unit[0], unit[1], y))
        y += step
    return out

"""Stroke order for the kanji and hanzi practice sheets: each character's strokes in the order they're written, and
where each stroke's number goes.

The data is in inkengine/fonts (written by packaging/make_stroke_data.py):

- kanji-strokes.json.gz: the 240 kanji of Japanese school years 1 and 2, from KanjiVG (CC BY-SA 3.0, Ulrich Apel;
  COPYING-KanjiVG.txt). Each stroke is its centre line, drawn with a round pen, and KanjiVG places its number.
- hanzi-strokes.json.gz: about 300 hanzi of Chinese first-year handwriting, from Make Me a Hanzi (Arphic Public
  License; COPYING-ArphicPL.txt). Each stroke is its outline, filled, and its number goes where it starts.

Paths use absolute M, L, Q, C and Z only, in a square box of the file's "size" (109 or 1024), y down. A file that's
missing (a package that left it out) means no stroke order: the sheet falls back to plain characters.
"""

import gzip
import json
import os
import re

from .qt import FONTS_DIR

FILES = {"ja": "kanji-strokes.json.gz", "zh": "hanzi-strokes.json.gz"}
# printed small at the foot of a stroke-order sheet, as the licences ask (English: names and licences)
CREDITS = {"ja": "Stroke order: KanjiVG (CC BY-SA 3.0)", "zh": "Stroke order: Make Me a Hanzi (Arphic Public License)"}
_cache = {}
_TOKEN = re.compile(r"[MLQCZ]|-?\d+(?:\.\d+)?")


def data(lang):
    """{"size", "kind" ("line" or "fill"), "strokes": {character: [[path, number x, number y], ...]}}, or None."""
    if lang not in FILES:
        return None
    if lang not in _cache:
        try:
            with gzip.open(os.path.join(FONTS_DIR, FILES[lang]), "rt", encoding="utf-8") as f:
                _cache[lang] = json.load(f)
        except (OSError, ValueError):
            _cache[lang] = None
    return _cache[lang]


def has(lang, ch):
    d = data(lang)
    return bool(d) and ch in d["strokes"]


def count(lang, ch):
    """How many strokes a character has (0 if Inkline has no stroke order for it)."""
    d = data(lang)
    return len(d["strokes"].get(ch, ())) if d else 0


def parse(path):
    """A path as [("M", x, y), ("L", x, y), ("Q", cx, cy, x, y), ("C", ...), ("Z",)]."""
    out, cmd, nums = [], None, []
    sizes = {"M": 2, "L": 2, "Q": 4, "C": 6, "Z": 0}
    for tok in _TOKEN.findall(path) + ["Z?"]:
        if tok in sizes or tok == "Z?":
            if cmd is not None:
                n = sizes[cmd]
                if n == 0:
                    out.append(("Z",))
                for k in range(0, len(nums) - n + 1, n) if n else ():
                    out.append((cmd,) + tuple(nums[k:k + n]))
            cmd, nums = (tok if tok != "Z?" else None), []
        else:
            nums.append(float(tok))
    return out


def draw(ctx, lang, ch, x, y, size, upto=None, ink="#000", before="#000", numbers=False, number_ink="#c00",
         width=None):
    """Draw character ch's strokes in the square (x, y, size): the first upto of them (all when None), the last of
    those in ink and the ones before it in before (a stroke-by-stroke strip greys what's already written); with
    numbers, each stroke's number where it starts. Returns False when there's no stroke order for ch."""
    d = data(lang)
    strokes = d["strokes"].get(ch) if d else None
    if not strokes:
        return False
    n = len(strokes) if upto is None else max(0, min(upto, len(strokes)))
    k = size / d["size"]
    ctx.save()
    if d["kind"] == "line":
        ctx.line_width = width or size * 0.055
        ctx.line_cap, ctx.line_join = "round", "round"
    for i, (path, _nx, _ny) in enumerate(strokes[:n]):
        colour = ink if i == n - 1 else before
        ctx.begin_path()
        for cmd in parse(path):
            pts = [(x + cmd[j] * k, y + cmd[j + 1] * k) for j in range(1, len(cmd), 2)]
            if cmd[0] == "M":
                ctx.move_to(*pts[0])
            elif cmd[0] == "L":
                ctx.line_to(*pts[0])
            elif cmd[0] == "Q":
                ctx.quadratic_curve_to(*pts[0], *pts[1])
            elif cmd[0] == "C":
                ctx.bezier_curve_to(*pts[0], *pts[1], *pts[2])
            else:
                ctx.close_path()
        if d["kind"] == "line":
            ctx.stroke_style = colour
            ctx.stroke()
        else:
            ctx.fill_style = colour
            ctx.fill()
    if numbers:
        _numbers(ctx, d, strokes[:n], x, y, size, number_ink)
    ctx.restore()
    return True


def number_places(lang, ch, size=1.0):
    """[(x, y)]: where each stroke's number is centred, in a square of the size given (tests check these)."""
    d = data(lang)
    strokes = d["strokes"].get(ch, []) if d else []
    return [_place(d, nx, ny, size) for _p, nx, ny in strokes]


def _place(d, nx, ny, size):
    k = size / d["size"]
    if d["kind"] == "line":   # KanjiVG's number: the left end of its baseline, in an 8-unit font
        return (nx + 2.2) * k, (ny - 3.0) * k
    # Make Me a Hanzi: the stroke's first median point; the number goes just up and left of it, off the ink
    return (nx - 40) * k, (ny - 40) * k


def _numbers(ctx, d, strokes, x, y, size, ink):
    fs = size * (0.12 if len(strokes) <= 10 else 0.1)
    ctx.set_font(fs, 700)
    ctx.text_align, ctx.text_baseline = "center", "middle"
    for i, (_path, nx, ny) in enumerate(strokes):
        px, py = _place(d, nx, ny, size)
        px = min(max(px, fs * 0.6), size - fs * 0.6)
        py = min(max(py, fs * 0.6), size - fs * 0.6)
        ctx.line_width, ctx.stroke_style = fs * 0.28, "#fff"   # a white edge, so a number on a stroke still reads
        ctx.line_join = "round"
        ctx.stroke_text(str(i + 1), x + px, y + py)
        ctx.fill_style = ink
        ctx.fill_text(str(i + 1), x + px, y + py)

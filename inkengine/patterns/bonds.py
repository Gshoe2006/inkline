"""Number bonds (part-whole): a whole and its two parts, one of the three left empty to fill in.

Drawn as circles (the whole in the top circle, a line down to each part) or as a bar model (the whole as a long bar,
the two parts as bars under it, as long as their share of it). Up to 10, 20 or 100: chosen, or by complexity (up to
10 at 1-3, 20 at 4-6, 100 at 7-10; up to 100 the numbers are tens below complexity 8). Which number is missing: the
whole, a part, or mixed. 6, 8, 12 or 16 on a page, no bond twice in a row. The answer page writes the missing
numbers in, in grey.
"""

import math

from ..rng import pick

RANGES = {"auto": "Automatic", "10": "Up to 10", "20": "Up to 20", "100": "Up to 100"}
MISSING = {"mixed": "Mixed", "whole": "The whole", "part": "A part"}
DRAWN = {"circles": "Circles", "bar": "Bar model"}
COUNTS = [(6, "6"), (8, "8"), (12, "12"), (16, "16")]


def top(c, rng="auto"):
    """The largest whole: the one chosen, else complexity's."""
    if rng in ("10", "20", "100"):
        return int(rng)
    return 10 if c <= 3 else 20 if c <= 6 else 100


def make_bonds(rnd, c, settings=None):
    """The sheet: [(whole, part, part, blank)], blank 0 the whole, 1 the left part, 2 the right; none twice running."""
    rng = getattr(settings, "bonds_to", "auto")
    missing = getattr(settings, "bonds_missing", "mixed")
    n = getattr(settings, "bonds_count", 8)
    n = n if n in dict(COUNTS) else 8
    hi = top(c, rng)
    tens = hi == 100 and c < 8
    out, last = [], None
    for _ in range(n):
        while True:
            if tens:
                whole = 10 * (2 + pick(rnd, 9))           # 20, 30 ... 100
                a = 10 * (1 + pick(rnd, whole // 10 - 1))
            else:
                lo = 3 if hi <= 20 else 11
                whole = lo + pick(rnd, hi - lo + 1)
                a = 1 + pick(rnd, whole - 1)
            if (whole, a) != last:
                break
        last = (whole, a)
        blank = 0 if missing == "whole" else 1 + pick(rnd, 2) if missing == "part" else pick(rnd, 3)
        out.append((whole, a, whole - a, blank))
    return out


def grid_for(n, style, landscape):
    """(columns, rows) for n bonds."""
    if style == "bar" and not landscape:
        cols = 1 if n <= 6 else 2
    elif landscape:
        cols = {6: 3, 8: 4, 12: 4, 16: 4}.get(n, 4)
    else:
        cols = {6: 2, 8: 2, 12: 3, 16: 4}.get(n, 3)
    return cols, math.ceil(n / cols)


def _number(ctx, text, cx, cy, size, room, grey=False):
    ctx.set_font(size, 600)
    w = ctx.measure_text(text)
    if w > room:
        ctx.set_font(size * room / w, 600)
    ctx.fill_style = "#666" if grey else "#000"
    ctx.text_align, ctx.text_baseline = "center", "middle"
    ctx.fill_text(text, cx, cy)
    ctx.fill_style = "#000"


def _circles(ctx, x, y, w, h, bond, lw, solve):
    whole, a, b, blank = bond
    r = min(w * 0.19, h * 0.2)
    spots = [(x + w / 2, y + r + h * 0.04), (x + w / 2 - min(w * 0.3, r * 2.2), y + h - r - h * 0.04),
             (x + w / 2 + min(w * 0.3, r * 2.2), y + h - r - h * 0.04)]
    ctx.line_width = max(1.0, lw * 0.9)
    for sx, sy in spots[1:]:
        ctx.begin_path()
        ctx.move_to(*spots[0])
        ctx.line_to(sx, sy)
        ctx.stroke()
    for i, ((sx, sy), v) in enumerate(zip(spots, (whole, a, b))):
        ctx.fill_style = "#fff"
        ctx.begin_path()
        ctx.arc(sx, sy, r, 0, 2 * math.pi)
        ctx.fill()
        ctx.fill_style = "#000"
        ctx.line_width = max(1.0, lw * (1.3 if i == 0 else 0.9))
        ctx.stroke()
        if i != blank or solve:
            _number(ctx, str(v), sx, sy, r * 0.9, r * 1.6, grey=i == blank)


def _bar(ctx, x, y, w, h, bond, lw, solve):
    whole, a, b, blank = bond
    bh = min(h * 0.36, w * 0.22)
    gap = bh * 0.25
    y0 = y + (h - 2 * bh - gap) / 2
    share = min(0.75, max(0.25, a / whole))   # each part wide enough to write in
    rects = [(x, y0, w, bh), (x, y0 + bh + gap, w * share, bh), (x + w * share, y0 + bh + gap, w * (1 - share), bh)]
    for i, ((rx, ry, rw, rh), v) in enumerate(zip(rects, (whole, a, b))):
        ctx.line_width = max(1.0, lw * (1.3 if i == 0 else 0.9))
        ctx.stroke_rect(rx, ry, rw, rh)
        if i != blank or solve:
            _number(ctx, str(v), rx + rw / 2, ry + rh / 2, rh * 0.55, rw * 0.8, grey=i == blank)


def draw(ctx, box, rnd, c, settings=None, lw=1.0, dpi=300, solve=False, **_opts):
    style = getattr(settings, "bonds_style", "circles")
    style = style if style in DRAWN else "circles"
    bonds = make_bonds(rnd, c, settings)
    cols, rows = grid_for(len(bonds), style, box.w > box.h)
    cw, ch = box.w / cols, box.h / rows
    ctx.save()
    ctx.fill_style = ctx.stroke_style = "#000"
    for k, bond in enumerate(bonds):
        x0, y0 = box.x + (k % cols) * cw, box.y + (k // cols) * ch
        pad = min(cw, ch) * 0.08
        x, y, w, h = x0 + pad, y0 + pad, cw - 2 * pad, ch - 2 * pad
        fs = min(w, h) * 0.1
        ctx.set_font(fs, 400)
        ctx.fill_style = "#666"
        ctx.text_align, ctx.text_baseline = "left", "top"
        ctx.fill_text(f"{k + 1}.", x, y)
        ctx.fill_style = "#000"
        if style == "bar":
            _bar(ctx, x + fs * 1.8, y, w - fs * 1.8, h, bond, lw, solve)
        else:
            _circles(ctx, x, y, w, h, bond, lw, solve)
    ctx.restore()
    return {"style": style, "bonds": bonds, "answers": [bd[bd[3]] for bd in bonds]}

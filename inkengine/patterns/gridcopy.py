"""Copy the grid: a picture drawn on a grid of squares, and an empty grid beside or below it to copy the picture into,
one square at a time. The answer page shows the copy drawn in.

The pictures are the coordinate grid's (inkengine/pictures.py): straight lines between whole-number points on a
10 x 10 grid, so every line starts and ends where grid lines cross and can be copied square by square.

Complexity sets the picture and the help:
- 1-3: the simplest pictures (few lines), big squares.
- 4-6: any picture, with the rows and columns numbered on both grids, so a square can be found by its numbers.
- 7-10: as 4-6, and the empty grid is half as big again: the picture is copied larger (an enlargement).
"""

from .. import pictures
from ..rng import pick

SQUARES = 10        # the pictures live on a 10 x 10 grid
ENLARGE = 1.5       # how much bigger the empty grid is from complexity 7


def choose(rnd, c):
    """The picture's name for complexity c."""
    names = list(pictures.SIMPLE) if c <= 3 else list(pictures.PICTURES)
    return names[pick(rnd, len(names))]


def layout(box, c):
    """(source, copy, side_by_side): the two grids as (x, y, size) squares in box, the empty one ENLARGE times bigger
    from complexity 7. Side by side on a wide box, else one above the other. Each grid has room above and to its left
    for its numbers (from complexity 4): a block of size * (1 + pad) each way, the grid in its bottom right."""
    big = ENLARGE if c >= 7 else 1.0
    pad = 0.08 if c >= 4 else 0.0
    side = box.w > box.h * 1.15
    gap_k = 0.12                    # between the two blocks, as a share of the small grid
    along = (1 + pad) * (1 + big) + gap_k     # the blocks' length, the way they're set out, in small grids
    across = (1 + pad) * big                   # the bigger block the other way
    unit = min(box.w / along, box.h / across) if side else min(box.h / along, box.w / across)
    a, b = unit, unit * big
    total = (a + b) * (1 + pad) + unit * gap_k
    if side:
        x0 = box.x + (box.w - total) / 2
        src = (x0 + a * pad, box.y + (box.h - a * (1 + pad)) / 2 + a * pad, a)
        bx = x0 + a * (1 + pad) + unit * gap_k
        dst = (bx + b * pad, box.y + (box.h - b * (1 + pad)) / 2 + b * pad, b)
    else:
        y0 = box.y + (box.h - total) / 2
        src = (box.x + (box.w - a * (1 + pad)) / 2 + a * pad, y0 + a * pad, a)
        by = y0 + a * (1 + pad) + unit * gap_k
        dst = (box.x + (box.w - b * (1 + pad)) / 2 + b * pad, by + b * pad, b)
    return src, dst, side


def _grid(ctx, x, y, size, lw, labels):
    cell = size / SQUARES
    ctx.save()
    ctx.stroke_style, ctx.line_width = "#999", max(1.0, lw * 0.4)
    for i in range(SQUARES + 1):
        ctx.begin_path()
        ctx.move_to(x + i * cell, y)
        ctx.line_to(x + i * cell, y + size)
        ctx.stroke()
        ctx.begin_path()
        ctx.move_to(x, y + i * cell)
        ctx.line_to(x + size, y + i * cell)
        ctx.stroke()
    ctx.stroke_style, ctx.line_width = "#000", max(1.0, lw * 0.9)
    ctx.stroke_rect(x, y, size, size)
    if labels:   # each column numbered above it, each row to its left
        ctx.fill_style = "#555"
        ctx.set_font(cell * 0.38, 500)
        ctx.text_align, ctx.text_baseline = "center", "middle"
        for i in range(SQUARES):
            ctx.fill_text(str(i + 1), x + (i + 0.5) * cell, y - cell * 0.42)
            ctx.fill_text(str(i + 1), x - cell * 0.42, y + (i + 0.5) * cell)
    ctx.restore()


def draw(ctx, box, rnd, c, settings=None, lw=1.0, dpi=300, solve=False, **_opts):
    name = choose(rnd, c)
    src, dst, side = layout(box, c)
    labels = c >= 4
    for x, y, size in (src, dst):
        _grid(ctx, x, y, size, lw, labels)
    pen = max(1.5, lw * 1.4)
    pictures.draw(ctx, name, *src, pen, extras=False)
    if solve:   # the answer: the picture copied into the empty grid
        pictures.draw(ctx, name, *dst, pen * dst[2] / src[2], extras=False)
    return {"picture": name, "enlarged": c >= 7, "labels": labels, "side_by_side": side,
            "source": [round(v, 2) for v in src], "copy": [round(v, 2) for v in dst]}

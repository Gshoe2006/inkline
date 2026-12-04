"""Charts and data: counting things and reading what a chart says. Chart (chart_kind) chooses:

- Tally chart: pictures scattered over the top of the page to count, and a table to tally them in and write each
  total.
- Pictogram: a row of pictures for each thing, with a key saying how many each picture stands for (1 up to
  complexity 3, then 2, then 5 or 10); half a picture is half as many.
- Bar chart: bars to read off a scale (counting in ones, twos, fives or tens as complexity rises); from complexity 6 a
  table instead, and empty axes to draw the bars on.

Each has questions under it: how many of one thing, which has the most and the fewest, how many altogether, and the
difference between two. The answer page fills in the tallies, totals, bars and answers. The things are the coordinate
grid's pictures (inkengine/pictures.py), named in every language.
"""

from .. import i18n, pictures
from ..i18n import tr
from ..rng import pick

KINDS = {"tally": "Tally chart", "picto": "Pictogram", "bar": "Bar chart"}


def kind_of(settings):
    k = getattr(settings, "chart_kind", "tally")
    return k if k in KINDS else "tally"


def _shuffle(rnd, items):
    items = list(items)
    for i in range(len(items) - 1, 0, -1):
        j = pick(rnd, i + 1)
        items[i], items[j] = items[j], items[i]
    return items


def how_many_things(c):
    return 3 if c <= 3 else 4 if c <= 6 else 5


def scale_for(kind, c):
    """How many one picture (pictogram) or one step of the scale (bar chart) stands for."""
    if kind == "picto":
        return 1 if c <= 3 else 2 if c <= 6 else (5, 10)[c >= 9]   # half pictures only for 2 and 10
    if kind == "bar":
        return 1 if c <= 3 else 2 if c <= 6 else (5, 10)[c >= 9]
    return 1


def make_data(rnd, kind, c):
    """[(picture, count)]: different counts, so the most and the fewest are clear."""
    names = _shuffle(rnd, pictures.SIMPLE if c <= 3 else pictures.PICTURES)[:how_many_things(c)]
    unit = scale_for(kind, c)
    if kind == "tally":
        lo, hi = (2, 6) if c <= 3 else (3, 9) if c <= 6 else (4, 12)
        step = 1
    elif kind == "picto":
        step = unit // 2 if c >= 5 and unit % 2 == 0 else unit   # half pictures from 5, when half is whole
        lo, hi = unit, unit * 8
    else:
        step = unit if c < 8 else max(1, unit // 5)
        lo, hi = unit, unit * 10
    choices = list(range(lo, hi + 1, step))
    counts = _shuffle(rnd, choices)[:len(names)]
    return list(zip(names, counts))


def questions(rnd, data, c):
    """[(question, answer)] for the data."""
    word = lambda n: pictures.word(n, i18n.LANG)
    names = [n for n, _v in data]
    count = dict(data)
    qs = []
    one = names[pick(rnd, len(names))]
    qs.append((tr("{thing}: how many?").format(thing=word(one)), str(count[one])))
    qs.append((tr("Which has the most?"), word(max(data, key=lambda d: d[1])[0])))
    if c >= 4:
        qs.append((tr("Which has the fewest?"), word(min(data, key=lambda d: d[1])[0])))
    if c >= 3:
        qs.append((tr("How many altogether?"), str(sum(v for _n, v in data))))
    if c >= 6:
        a, b = _shuffle(rnd, names)[:2]
        qs.append((tr("{a} and {b}: what is the difference?").format(a=word(a), b=word(b)), str(abs(count[a] - count[b]))))
    return qs


def _text(ctx, text, x, y, size, align="left", colour="#000", weight=400, baseline="middle", max_width=None):
    ctx.save()
    ctx.fill_style = colour
    ctx.set_font(size, weight)
    ctx.text_align, ctx.text_baseline = align, baseline
    ctx.fill_text(text, x, y, max_width)
    ctx.restore()


def _tally(ctx, n, x, y, h, lw):
    """n tally marks from (x, y), h tall: gates of five (four upright, one across)."""
    gap = h * 0.22
    ctx.save()
    ctx.stroke_style, ctx.line_width, ctx.line_cap = "#555", max(1.5, lw * 1.1), "round"
    ctx.begin_path()
    i = 0
    while n > 0:
        group = min(5, n)
        for k in range(min(4, group)):
            ctx.move_to(x + k * gap, y)
            ctx.line_to(x + k * gap, y + h)
        if group == 5:
            ctx.move_to(x - gap * 0.4, y + h * 0.8)
            ctx.line_to(x + gap * 3.4, y + h * 0.2)
        x += gap * 5.2
        n -= group
        i += 1
    ctx.stroke()
    ctx.restore()


def _tally_chart(ctx, box, rnd, data, c, lw, dpi, solve):
    top_h = box.h * 0.42
    items = [n for n, v in data for _ in range(v)]
    items = _shuffle(rnd, items)
    cols = 8 if len(items) > 32 else 7 if len(items) > 21 else 6
    rows = -(-len(items) // cols)
    cell = min(box.w / cols, top_h / rows)
    size = cell * 0.7
    spots = _shuffle(rnd, range(cols * rows))[:len(items)]
    for name, spot in zip(items, spots):
        r, k = divmod(spot, cols)
        jx, jy = (rnd() - 0.5) * (cell - size) * 0.8, (rnd() - 0.5) * (cell - size) * 0.8
        pictures.draw(ctx, name, box.x + (box.w - cols * cell) / 2 + k * cell + (cell - size) / 2 + jx,
                      box.y + r * cell + (cell - size) / 2 + jy, size, max(1.0, lw * 0.8), extras=True)
    y = box.y + top_h + dpi * 0.15   # the table: picture and name | tally | total
    row_h = min(dpi * 0.55, (box.h * 0.32) / (len(data) + 1))
    widths = (box.w * 0.34, box.w * 0.44, box.w * 0.22)
    xs = (box.x, box.x + widths[0], box.x + widths[0] + widths[1], box.x + box.w)
    fs = row_h * 0.42
    _text(ctx, tr("Tally"), (xs[1] + xs[2]) / 2, y + row_h / 2, fs, "center", weight=700)
    _text(ctx, tr("Total"), (xs[2] + xs[3]) / 2, y + row_h / 2, fs, "center", weight=700)
    ctx.save()
    ctx.stroke_style, ctx.line_width = "#000", max(1.0, lw * 0.8)
    for j in range(len(data) + 2):
        ctx.begin_path()
        ctx.move_to(box.x, y + j * row_h)
        ctx.line_to(box.x + box.w, y + j * row_h)
        ctx.stroke()
    for x in xs:
        ctx.begin_path()
        ctx.move_to(x, y)
        ctx.line_to(x, y + (len(data) + 1) * row_h)
        ctx.stroke()
    ctx.restore()
    for j, (name, v) in enumerate(data):
        ry = y + (j + 1) * row_h
        icon = row_h * 0.7
        pictures.draw(ctx, name, xs[0] + row_h * 0.15, ry + row_h * 0.15, icon, max(1.0, lw * 0.7))
        _text(ctx, pictures.word(name, i18n.LANG), xs[0] + row_h * 1.0, ry + row_h / 2, fs, max_width=widths[0] - row_h * 1.1)
        if solve:
            _tally(ctx, v, xs[1] + row_h * 0.3, ry + row_h * 0.2, row_h * 0.6, lw)
            _text(ctx, str(v), (xs[2] + xs[3]) / 2, ry + row_h / 2, fs, "center", "#666")
    return y + (len(data) + 1) * row_h


def _pictogram(ctx, box, data, c, lw, dpi, solve):
    unit = scale_for("picto", c)
    most = max(v for _n, v in data)
    slots = -(-most // unit)
    row_h = min(dpi * 0.6, box.h * 0.5 / (len(data) + 1.5))
    label_w = box.w * 0.3
    icon = min(row_h * 0.8, (box.w - label_w) / max(slots, 6) * 0.9)
    y = box.y
    for j, (name, v) in enumerate(data):
        ry = y + j * row_h
        _text(ctx, pictures.word(name, i18n.LANG), box.x, ry + row_h / 2, row_h * 0.38, max_width=label_w * 0.95)
        whole, half = divmod(v, unit)
        for k in range(whole):
            pictures.draw(ctx, name, box.x + label_w + k * icon / 0.9, ry + (row_h - icon) / 2, icon, max(1.0, lw * 0.7))
        if half:   # half a picture: its left half, clipped
            ctx.save()
            hx = box.x + label_w + whole * icon / 0.9
            ctx.begin_path()
            ctx.rect(hx - 1, ry, icon / 2 + 1, row_h)
            ctx.clip()
            pictures.draw(ctx, name, hx, ry + (row_h - icon) / 2, icon, max(1.0, lw * 0.7))
            ctx.restore()
        ctx.save()
        ctx.stroke_style, ctx.line_width = "#bbb", max(1.0, lw * 0.4)
        ctx.begin_path()
        ctx.move_to(box.x, ry + row_h)
        ctx.line_to(box.x + box.w, ry + row_h)
        ctx.stroke()
        ctx.restore()
    ky = y + len(data) * row_h + row_h * 0.3   # the key: one picture = unit
    _text(ctx, tr("Picture key"), box.x, ky + row_h / 2, row_h * 0.36, weight=700)
    kx = box.x + label_w
    pictures.draw(ctx, data[0][0], kx, ky + (row_h - icon) / 2, icon, max(1.0, lw * 0.7))
    _text(ctx, f"= {unit}", kx + icon * 1.2, ky + row_h / 2, row_h * 0.38)
    return ky + row_h * 1.2


def _bar_chart(ctx, box, data, c, lw, dpi, solve):
    unit = scale_for("bar", c)
    draw_it = c >= 6   # a table, and empty axes to draw the bars on
    most = max(v for _n, v in data)
    steps = -(-most // unit) + 1
    top = steps * unit
    y0 = box.y
    table_h = 0
    if draw_it:   # the table: each thing and its count
        row_h = min(dpi * 0.42, box.h * 0.2 / len(data))
        for j, (name, v) in enumerate(data):
            ry = y0 + j * row_h
            _text(ctx, pictures.word(name, i18n.LANG), box.x + box.w * 0.2, ry + row_h / 2, row_h * 0.5)
            _text(ctx, str(v), box.x + box.w * 0.6, ry + row_h / 2, row_h * 0.5, "right", weight=700)
        table_h = len(data) * row_h + dpi * 0.2
    chart_h = box.h * 0.5 - table_h * 0.4
    left = box.x + box.w * 0.12
    bottom = y0 + table_h + chart_h
    right = box.x + box.w
    plot_h = chart_h - dpi * 0.1
    step_h = plot_h / steps
    ctx.save()
    ctx.stroke_style, ctx.line_width = "#ccc", max(1.0, lw * 0.35)
    for s in range(1, steps + 1):   # the scale's lines and numbers
        ctx.begin_path()
        ctx.move_to(left, bottom - s * step_h)
        ctx.line_to(right, bottom - s * step_h)
        ctx.stroke()
    ctx.restore()
    for s in range(0, steps + 1, 1 if steps <= 12 else 2):
        _text(ctx, str(s * unit), left - dpi * 0.06, bottom - s * step_h, min(dpi * 0.12, step_h * 0.8), "right")
    ctx.save()
    ctx.stroke_style, ctx.line_width = "#000", max(1.5, lw * 1.2)
    ctx.begin_path()
    ctx.move_to(left, bottom - plot_h - dpi * 0.05)
    ctx.line_to(left, bottom)
    ctx.line_to(right, bottom)
    ctx.stroke()
    ctx.restore()
    slot = (right - left) / len(data)
    for j, (name, v) in enumerate(data):
        bx = left + j * slot + slot * 0.2
        bw = slot * 0.6
        if not draw_it or solve:
            ctx.save()
            ctx.fill_style = "#bbb" if solve and draw_it else "#999"
            ctx.fill_rect(bx, bottom - v / unit * step_h, bw, v / unit * step_h)
            ctx.stroke_style, ctx.line_width = "#000", max(1.0, lw * 0.8)
            ctx.stroke_rect(bx, bottom - v / unit * step_h, bw, v / unit * step_h)
            ctx.restore()
        _text(ctx, pictures.word(name, i18n.LANG), bx + bw / 2, bottom + dpi * 0.12, min(dpi * 0.12, slot * 0.18),
              "center", max_width=slot * 0.95)
    return bottom + dpi * 0.3


def _questions(ctx, qs, x, y, w, bottom, dpi, solve):
    """The questions, each with a line for its answer, between y and bottom."""
    if not qs:
        return
    gap = min(dpi * 0.55, (bottom - y) / len(qs))
    fs = min(dpi * 0.14, gap * 0.36)
    for i, (q, a) in enumerate(qs):
        qy = y + i * gap + gap * 0.5
        _text(ctx, f"{i + 1}. {q}", x, qy, fs, max_width=w * 0.62)
        ctx.save()
        ctx.stroke_style, ctx.line_width = "#777", 1.5
        ctx.begin_path()
        ctx.move_to(x + w * 0.66, qy + fs * 0.5)
        ctx.line_to(x + w, qy + fs * 0.5)
        ctx.stroke()
        ctx.restore()
        if solve:
            _text(ctx, a, x + w * 0.83, qy, fs, "center", "#666")


def draw(ctx, box, rnd, c, settings=None, lw=1.0, dpi=300, solve=False, **_opts):
    kind = kind_of(settings)
    data = make_data(rnd, kind, c)
    qs = questions(rnd, data, c)
    if kind == "tally":
        end = _tally_chart(ctx, box, rnd, data, c, lw, dpi, solve)
    elif kind == "picto":
        end = _pictogram(ctx, box, data, c, lw, dpi, solve)
    else:
        end = _bar_chart(ctx, box, data, c, lw, dpi, solve)
    _questions(ctx, qs, box.x, end + dpi * 0.2, box.w, box.y + box.h, dpi, solve)
    return {"kind": kind, "data": data, "questions": qs, "scale": scale_for(kind, c)}

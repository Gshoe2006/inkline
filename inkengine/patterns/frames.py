"""Comic strips and story frames: pages to plan and write a story on. Nothing to solve, so no answer page.

- Comic strip: panels to draw in, each with lines under it for a caption; from complexity 5, empty speech bubbles.
  Complexity sets the panels: 2 at 1, 3 at 2-3, 4 at 4-5, 6 at 6-9 (from 8 in rows of 1, 2 and 3) and 8 at 10.
- Story map: boxes for the parts of a story, each with a heading and lines. Up to complexity 6: Beginning, Middle
  and End, each with a box to draw in beside its lines; from 7: Characters, Setting, Problem, What happens and How
  it ends, lines only.
- Writing frame: a box to draw in and lines to write on under it; the higher the complexity, the smaller the box and
  the more lines.

The lines get closer as complexity rises (about half an inch apart at 1, a third of an inch at 10), with a dashed
middle line up to 3 for the youngest. A title line goes at the top unless the page has a title of its own. In
Arabic and Hebrew the page is laid out from the right (patterns.RTL_MIRRORED): panels and boxes read right to left.
"""

from ..i18n import tr

KINDS = {"comic": "Comic strip", "story": "Story map", "writing": "Writing frame"}
STORY_SHORT = ("Beginning", "Middle", "End")
STORY_LONG = ("Characters", "Setting", "Problem", "What happens", "How it ends")
KAPPA = 0.5523   # a quarter circle as a cubic curve


def kind_of(settings):
    k = getattr(settings, "frame_kind", "comic")
    return k if k in KINDS else "comic"


def gap_for(c, dpi):
    """The distance between writing lines at complexity c: 0.5 in at 1, down to about a third of an inch at 10."""
    return (0.5 - (c - 1) * 0.018) * dpi


def panel_rows(c):
    """How many panels each row of a comic strip has, top to bottom."""
    if c <= 1:
        return [1, 1]
    if c <= 3:
        return [1, 1, 1]
    if c <= 5:
        return [2, 2]
    if c <= 7:
        return [2, 2, 2]
    if c <= 9:
        return [1, 2, 3]
    return [2, 3, 3]


def _lines(ctx, x, y, w, h, gap, lw, dashed_middle=False):
    """Writing lines across (x, y, w, h), the first one gap below its top; how many fitted."""
    n = int(h // gap)
    ctx.save()
    for i in range(1, n + 1):
        ly = y + i * gap
        if dashed_middle:
            ctx.stroke_style, ctx.line_width = "#aaa", max(1.0, lw * 0.4)
            ctx.line_dash = (gap * 0.08, gap * 0.08)
            ctx.begin_path()
            ctx.move_to(x, ly - gap * 0.5)
            ctx.line_to(x + w, ly - gap * 0.5)
            ctx.stroke()
            ctx.line_dash = ()
        ctx.stroke_style, ctx.line_width = "#777", max(1.0, lw * 0.6)
        ctx.begin_path()
        ctx.move_to(x, ly)
        ctx.line_to(x + w, ly)
        ctx.stroke()
    ctx.restore()
    return n


def _heading(ctx, text, x, y, size):
    ctx.save()
    ctx.fill_style = "#000"
    ctx.set_font(size, 700)
    ctx.text_align, ctx.text_baseline = "left", "top"
    ctx.fill_text(text, x, y)
    ctx.restore()


def _title_line(ctx, x, y, w, dpi, lw):
    """'Title' and a line to write it on; its height."""
    size = dpi * 0.15
    ctx.save()
    ctx.fill_style = "#000"
    ctx.set_font(size, 700)
    ctx.text_align, ctx.text_baseline = "left", "alphabetic"
    label = tr("Title")
    ctx.fill_text(label, x, y + size)
    start = x + ctx.measure_text(label) + size * 0.5
    ctx.stroke_style, ctx.line_width = "#777", max(1.0, lw * 0.6)
    ctx.begin_path()
    ctx.move_to(start, y + size * 1.15)
    ctx.line_to(x + w, y + size * 1.15)
    ctx.stroke()
    ctx.restore()
    return size * 2.0


def _ellipse(ctx, cx, cy, rx, ry):
    k = KAPPA
    ctx.move_to(cx + rx, cy)
    ctx.bezier_curve_to(cx + rx, cy + ry * k, cx + rx * k, cy + ry, cx, cy + ry)
    ctx.bezier_curve_to(cx - rx * k, cy + ry, cx - rx, cy + ry * k, cx - rx, cy)
    ctx.bezier_curve_to(cx - rx, cy - ry * k, cx - rx * k, cy - ry, cx, cy - ry)
    ctx.bezier_curve_to(cx + rx * k, cy - ry, cx + rx, cy - ry * k, cx + rx, cy)
    ctx.close_path()


def _bubble(ctx, x, y, w, h, left, lw):
    """An empty speech bubble in the top part of a panel (x, y, w, h), its tail pointing down and in."""
    rx, ry = w * 0.2, min(h * 0.14, w * 0.11)
    cx = x + w * (0.28 if left else 0.72)
    cy = y + ry + h * 0.06
    tip = (cx + (rx * 0.5 if left else -rx * 0.5), cy + ry * 2.1)
    ctx.save()
    ctx.stroke_style, ctx.line_width = "#000", max(1.0, lw * 0.8)
    ctx.line_join = "round"
    ctx.begin_path()   # the tail first: the bubble's white then covers its base
    ctx.move_to(cx - rx * 0.3, cy + ry * 0.6)
    ctx.line_to(*tip)
    ctx.line_to(cx + rx * 0.15, cy + ry * 0.8)
    ctx.stroke()
    ctx.fill_style = "#fff"
    ctx.begin_path()
    _ellipse(ctx, cx, cy, rx, ry)
    ctx.fill()
    ctx.stroke()
    ctx.restore()


def _comic(ctx, box, c, lw, dpi, top):
    rows = panel_rows(c)
    gutter = dpi * 0.15
    caption = gap_for(c, dpi) * (0.8 if c >= 6 else 1.0)
    captions = 1 if c <= 5 else 2
    row_h = (box.y + box.h - top - gutter * (len(rows) - 1)) / len(rows)
    panels, bubbles, y = 0, 0, top
    for r, n in enumerate(rows):
        w = (box.w - gutter * (n - 1)) / n
        for k in range(n):
            x = box.x + k * (w + gutter)
            art_h = row_h - caption * captions - gutter * 0.3
            ctx.save()
            ctx.stroke_style, ctx.line_width = "#000", max(1.5, lw * 1.2)
            ctx.stroke_rect(x, y, w, art_h)
            ctx.restore()
            if c >= 5 and (panels % 2 == 0 or n == 1):
                _bubble(ctx, x, y, w, art_h, left=(panels // 2) % 2 == 0, lw=lw)
                bubbles += 1
            _lines(ctx, x, y + art_h, w, caption * captions + 1, caption, lw)
            panels += 1
        y += row_h + gutter
    return {"panels": panels, "rows": rows, "bubbles": bubbles}


def _story(ctx, box, c, lw, dpi, top):
    parts = STORY_SHORT if c <= 6 else STORY_LONG
    gap = gap_for(c, dpi)
    space = dpi * 0.14
    head = dpi * 0.17
    h = (box.y + box.h - top - space * (len(parts) - 1)) / len(parts)
    counts, y = [], top
    for name in parts:
        ctx.save()
        ctx.stroke_style, ctx.line_width = "#000", max(1.5, lw * 1.2)
        ctx.stroke_rect(box.x, y, box.w, h)
        ctx.restore()
        pad = dpi * 0.1
        _heading(ctx, tr(name), box.x + pad, y + pad, head)
        inner_y = y + pad + head * 1.3
        inner_h = y + h - pad - inner_y
        x, w = box.x + pad, box.w - 2 * pad
        if c <= 6:   # a box to draw in, then the lines beside it
            pic = w * 0.42
            ctx.save()
            ctx.stroke_style, ctx.line_width = "#555", max(1.0, lw * 0.7)
            ctx.stroke_rect(x, inner_y, pic, inner_h)
            ctx.restore()
            x, w = x + pic + pad, w - pic - pad
        counts.append(_lines(ctx, x, inner_y - gap * 0.35, w, inner_h + gap * 0.35, gap, lw, dashed_middle=c <= 3))
        y += h + space
    return {"parts": list(parts), "lines": counts}


def _writing(ctx, box, c, lw, dpi, top):
    gap = gap_for(c, dpi)
    share = 0.55 if c <= 3 else 0.4 if c <= 6 else 0.25
    avail = box.y + box.h - top
    pic_h = avail * share
    ctx.save()
    ctx.stroke_style, ctx.line_width = "#000", max(1.5, lw * 1.2)
    ctx.stroke_rect(box.x, top, box.w, pic_h)
    ctx.restore()
    y = top + pic_h + dpi * 0.1
    n = _lines(ctx, box.x, y, box.w, box.y + box.h - y, gap, lw, dashed_middle=c <= 3)
    return {"picture_share": share, "lines": n}


def draw(ctx, box, rnd, c, settings=None, lw=1.0, dpi=300, **_opts):
    kind = kind_of(settings)
    top = box.y
    titled = bool((getattr(settings, "title", "") or "").strip())
    if not titled:   # the page's own title says what the story is called; else a line to write it on
        top += _title_line(ctx, box.x, box.y, box.w, dpi, lw)
    out = {"comic": _comic, "story": _story, "writing": _writing}[kind](ctx, box, c, lw, dpi, top)
    out.update(kind=kind, title_line=not titled)
    return out


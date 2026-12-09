"""One drawing API for every output.

Patterns draw on a Canvas with the same calls index.html made on an HTML canvas (move_to, line_to,
arc, stroke, fill_text...), so porting a generator is mostly a matter of renaming. The same drawing
then goes to:

- QtCanvas   a QPainter: the on-screen preview, PNG (QImage), vector PDF (QPdfWriter) and printing
- SvgCanvas  a standalone SVG document at true paper size, for Inkscape, cutting machines and lasers

Coordinates are page pixels at the page's dpi, y down, angles in radians clockwise, as on a canvas.
"""

import math
import re
from dataclasses import dataclass, replace

from PySide6.QtCore import QLineF, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFontMetricsF, QPainter, QPainterPath, QPaintEngine, QPen, QTransform

from .linebreak import has_east_asian, has_rtl, is_rtl
from .qt import font_families, make_font

TAU = 2 * math.pi
_EASTERN = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")
_DECIMAL = re.compile(r"(?<=\d)\.(?=\d)")


@dataclass
class State:
    """What save() and restore() keep, as on an HTML canvas."""
    line_width: float = 1.0
    stroke_style: str = "#000"
    fill_style: str = "#000"
    line_cap: str = "butt"         # butt | round | square
    line_join: str = "miter"       # miter | round | bevel
    font_size: float = 10.0
    font_weight: int = 400
    font_family: str = ""          # a family to use first ("" for Inkline's usual sans-serif)
    text_align: str = "start"      # start | left | center | right | end
    text_baseline: str = "alphabetic"   # alphabetic | middle | top
    line_dash: tuple = ()          # dash and gap lengths in page pixels; () is a solid line
    mirrored: bool = False         # drawing through mirror(): text is put back the right way round


class Canvas:
    """The shared part: state stack and the current path. Back ends draw finished paths."""

    easy_read = False   # Page text → Easier to read: the clearer font, spaced wider (draw_page sets it)
    text_scale = 1.0    # Page text → Large print: the page's title, Name line and page number bigger (draw_page sets it)
    eastern_digits = False   # Arabic with Page text → Digits on eastern: 0-9 printed as ٠-٩ (draw_page sets it)
    min_font = 0.0   # Page text → Large print: no design text smaller than this (draw_design sets it, in canvas units)
    raster = False   # drawing into pixels (the preview, a PNG), where many small shapes fill faster than a few big ones

    def __init__(self, width, height):
        self.width, self.height = width, height
        self.st = State()
        self._stack = []
        self.path = []          # ("M", x, y) ("L", x, y) ("Q", cx, cy, x, y) ("C", ...6) ("A", cx, cy, r, a0, sweep) ("Z",)
        self._cur = None
        self._start = None

    # --- state ----------------------------------------------------------------------------------
    # ctx.line_width etc. read and set the current state: properties made for State's fields below the class
    # (not __getattr__ and __setattr__, which ran Python for every attribute the canvas sets itself: a quarter of
    # a million times for one engraving)

    def set_font(self, size, weight=400, family=""):
        self.st.font_size, self.st.font_weight, self.st.font_family = max(size, self.min_font), weight, family

    def save(self):
        self._stack.append(self.st)
        self.st = replace(self.st)
        self._on_save()

    def restore(self):
        if self._stack:
            self._on_restore()
            self.st = self._stack.pop()

    # --- path -----------------------------------------------------------------------------------
    def begin_path(self):
        self.path, self._cur, self._start = [], None, None

    # The public calls are what a pattern asks for; _move and _line are the moves and lines the canvas
    # rules add by themselves (e.g. arc's line to its start), which a RecordingCanvas doesn't log.
    def _move(self, x, y):
        self.path.append(("M", x, y))
        self._cur = self._start = (x, y)

    def _line(self, x, y):
        if self._cur is None:
            return self._move(x, y)
        self.path.append(("L", x, y))
        self._cur = (x, y)

    def move_to(self, x, y):
        self._move(x, y)

    def line_to(self, x, y):
        self._line(x, y)

    def lines_to(self, xs, ys):
        """line_to each (x, y) of xs and ys in turn: the same path, without a Python call per point (an engraving's
        outlines are a quarter of a million points)."""
        if self._cur is None:
            for x, y in zip(xs, ys):   # the first is a move, as line_to would make it
                self._line(x, y)
                break
            xs, ys = xs[1:], ys[1:]
        if not len(xs):
            return
        self.path.extend([("L", x, y) for x, y in zip(xs, ys)])
        self._cur = (xs[-1], ys[-1])

    def quadratic_curve_to(self, cx, cy, x, y):
        if self._cur is None:
            self._move(cx, cy)
        self.path.append(("Q", cx, cy, x, y))
        self._cur = (x, y)

    def bezier_curve_to(self, c1x, c1y, c2x, c2y, x, y):
        if self._cur is None:
            self._move(c1x, c1y)
        self.path.append(("C", c1x, c1y, c2x, c2y, x, y))
        self._cur = (x, y)

    def close_path(self):
        self.path.append(("Z",))
        if self._start is not None:
            self._cur = self._start

    def rect(self, x, y, w, h):
        self._move(x, y)
        self._line(x + w, y)
        self._line(x + w, y + h)
        self._line(x, y + h)
        self.path.append(("Z",))
        self._cur = (x, y)

    def arc(self, cx, cy, r, a0, a1, ccw=False):
        """Canvas arc rules: a line from the current point to the start, and a turn of at least
        one full circle draws the whole circle."""
        sx, sy = cx + r * math.cos(a0), cy + r * math.sin(a0)
        if self._cur is None:
            self._move(sx, sy)
        elif abs(self._cur[0] - sx) > 0.005 or abs(self._cur[1] - sy) > 0.005:
            self._line(sx, sy)
        delta = a0 - a1 if ccw else a1 - a0
        if delta >= TAU - 1e-9:
            sweep = TAU
        else:
            sweep = delta % TAU
        if ccw:
            sweep = -sweep
        self.path.append(("A", cx, cy, r, a0, sweep))
        if sweep == TAU or sweep == -TAU:   # a whole circle (dots) ends where it started
            self._cur = (sx, sy)
            return
        end = a0 + sweep
        self._cur = (cx + r * math.cos(end), cy + r * math.sin(end))

    def translate(self, x, y):
        """Move the origin (undone by restore())."""
        raise NotImplementedError

    def draw_image(self, image, x, y, w, h, smooth=False):
        """A QImage stretched over the rectangle: pixels kept sharp (a dithered photo), or smoothed."""
        raise NotImplementedError

    def transform(self, a, b, c, d, e, f):
        """Multiply the current transform, as a canvas's transform() (undone by restore())."""
        raise NotImplementedError

    def mirror(self, axis):
        """Draw everything after this mirrored left to right about the vertical line x = axis (undone by restore()):
        a page of lines of text laid out for a language written from right to left. Text isn't mirrored: each piece
        is drawn the right way round over the place it would have taken, so text that started at a column's left
        edge now ends at its right edge."""
        self.transform(-1, 0, 0, 1, 2 * axis, 0)
        self.st.mirrored = not self.st.mirrored

    def pixel_edge(self, x):
        """Drawing into pixels without rotation: the first x at or right of x that falls on a boundary between two
        device pixels (two shapes that meet there share no pixel). None elsewhere (a PDF, an SVG, a rotated page)."""
        return None

    def circle(self, x, y, r):
        """Stroke a whole circle in a fresh path (index.html's circle() helper)."""
        self.begin_path()
        self.arc(x, y, r, 0, TAU)
        self.stroke()

    # --- drawing (back ends) ----------------------------------------------------------------------
    def stroke(self):
        raise NotImplementedError

    def fill(self):
        raise NotImplementedError

    def fill_rect(self, x, y, w, h):
        raise NotImplementedError

    def stroke_rect(self, x, y, w, h):
        raise NotImplementedError

    def fill_text(self, text, x, y, max_width=None):
        raise NotImplementedError

    def stroke_text(self, text, x, y, max_width=None):
        """Outline text with the current pen (name pages' bubble letters)."""
        raise NotImplementedError

    def clip(self):
        raise NotImplementedError

    def shown(self, text):
        """Text as it's printed: with eastern_digits, 0-9 as Eastern Arabic digits and a decimal point between
        digits as the Arabic decimal separator (12.50 → ١٢٫٥٠); else as it is."""
        if not self.eastern_digits or not text:
            return text
        return _DECIMAL.sub("\u066b", text).translate(_EASTERN)

    def measure_text(self, text):
        """Width of text in the current font, in page pixels."""
        text = self.shown(text)
        return QFontMetricsF(make_font(self.st.font_size, self.st.font_weight, self.st.font_family, self.easy_read)).horizontalAdvance(text)

    def _on_save(self):
        pass

    def _on_restore(self):
        pass

    # shared by the back ends: where text starts once alignment and baseline are applied
    def _text_origin(self, text, x, y, max_width):
        width = self.measure_text(text)
        scale = max_width / width if max_width and width > max_width else 1.0
        drawn = width * scale
        align = self.st.text_align
        if align == "center":
            x -= drawn / 2
        elif align in ("right", "end"):
            x -= drawn
        fm = QFontMetricsF(make_font(self.st.font_size, self.st.font_weight, self.st.font_family, self.easy_read))
        if self.st.text_baseline == "middle":
            y += (fm.ascent() - fm.descent()) / 2
        elif self.st.text_baseline == "top":
            y += fm.ascent()
        return x, y, scale

    def _origin(self, text, x, y, max_width):
        """Where text's glyphs start and their horizontal scale: _text_origin(), or through mirror() the other end
        of the same place with a negative scale (so the glyphs come out the right way round)."""
        x, y, scale = self._text_origin(text, x, y, max_width)
        if self.st.mirrored:
            return x + self.measure_text(text) * scale, y, -scale
        return x, y, scale


def _state_property(name):
    return property(lambda self: getattr(self.st, name), lambda self, value: setattr(self.st, name, value),
                    doc=f"The current state's {name} (kept by save() and restore()).")


for _name in State.__dataclass_fields__:
    setattr(Canvas, _name, _state_property(_name))
del _name


def text_path(text, font):
    """Text's outlines from (0, 0) on its baseline. Text with Arabic or Hebrew in it is laid out in its direction
    (linebreak.is_rtl) with each run's own font, as drawText lays it out: addText takes its direction from the
    application, and with fallback fonts it can pair one font's glyph numbers with another's outlines."""
    path = QPainterPath()
    if not has_rtl(text):
        path.addText(QPointF(0, 0), font, text)
        return path
    from PySide6.QtGui import QTextLayout, QTextOption
    layout = QTextLayout(text, font)
    opt = QTextOption()
    opt.setTextDirection(Qt.LayoutDirection.RightToLeft if is_rtl(text) else Qt.LayoutDirection.LeftToRight)
    opt.setWrapMode(QTextOption.WrapMode.NoWrap)
    layout.setTextOption(opt)
    layout.beginLayout()
    line = layout.createLine()
    layout.endLayout()
    base = line.ascent()
    for run in layout.glyphRuns():
        raw = run.rawFont()
        for g, pos in zip(run.glyphIndexes(), run.positions()):
            path.addPath(raw.pathForGlyph(g).translated(pos.x(), pos.y() - base))
    return path


# --- QPainter ----------------------------------------------------------------------------------------

_CAPS = {"butt": Qt.PenCapStyle.FlatCap, "round": Qt.PenCapStyle.RoundCap, "square": Qt.PenCapStyle.SquareCap}
_JOINS = {"miter": Qt.PenJoinStyle.MiterJoin, "round": Qt.PenJoinStyle.RoundJoin, "bevel": Qt.PenJoinStyle.BevelJoin}


def to_qpath(cmds):
    """The recorded path as a QPainterPath (nonzero fill, like a canvas)."""
    p = QPainterPath()
    p.setFillRule(Qt.FillRule.WindingFill)
    for c in cmds:
        k = c[0]
        if k == "M":
            p.moveTo(c[1], c[2])
        elif k == "L":
            p.lineTo(c[1], c[2])
        elif k == "Q":
            p.quadTo(c[1], c[2], c[3], c[4])
        elif k == "C":
            p.cubicTo(c[1], c[2], c[3], c[4], c[5], c[6])
        elif k == "A":
            _, cx, cy, r, a0, sweep = c
            # Qt measures angles in degrees counter-clockwise; the canvas measures them clockwise.
            p.arcTo(QRectF(cx - r, cy - r, 2 * r, 2 * r), -math.degrees(a0), -math.degrees(sweep))
        elif k == "Z":
            p.closeSubpath()
    return p


def _as_lines(cmds):
    """The path as a list of QLineF when every piece of it is a single segment (contours, maze walls),
    else None. With no joins to draw, line by line gives the same lines; only the antialiased edge
    pixels where two segments' ends overlap come out a shade darker. Polylines (flow lines, routes)
    keep drawPath: line by line isn't faster for them and would shade every join."""
    lines, cur, run = [], None, 0
    for c in cmds:
        k = c[0]
        if k == "M":
            cur, run = (c[1], c[2]), 0
        elif k == "L" and cur is not None:
            run += 1
            if run > 1:
                return None
            lines.append(QLineF(cur[0], cur[1], c[1], c[2]))
            cur = (c[1], c[2])
        else:
            return None
    return lines


_MIN_DOTS = 16
_AXIS_ALIGNED = (QTransform.TransformationType.TxNone, QTransform.TransformationType.TxTranslate,
                 QTransform.TransformationType.TxScale)


def _dot_groups(cmds, painter):
    """A path made only of whole circles (a row of stipple dots: move, arc, move, arc...) split into groups
    that share no pixel column, or None for any other path or painter. Qt's raster painter fills one long path
    of many circles about 10x slower than the same circles a few at a time, and groups that touch no common
    pixel come out exactly the same filled one by one (nonzero fill: circles only interact where they overlap).
    Only for the raster painter (PNG, preview) with no rotation; PDFs keep the one path."""
    if painter.paintEngine() is None or painter.paintEngine().type() != QPaintEngine.Type.Raster:
        return None
    t = painter.combinedTransform()
    if t.type() not in _AXIS_ALIGNED:
        return None
    m11, dx = t.m11(), t.dx()
    spans = []
    for k in range(0, len(cmds) - 1, 2):
        mv, a = cmds[k], cmds[k + 1]
        if mv[0] != "M" or a[0] != "A" or abs(a[5]) < TAU - 1e-9:
            return None
        cx, r = a[1], a[3]
        x0, x1 = (cx - r) * m11 + dx, (cx + r) * m11 + dx
        if x0 > x1:
            x0, x1 = x1, x0
        spans.append((min(x0, mv[1] * m11 + dx), max(x1, mv[1] * m11 + dx), k))
    if len(cmds) % 2:
        return None
    spans.sort()
    groups, cur, right = [], [], -math.inf
    for x0, x1, k in spans:
        if cur and math.floor(x0) > math.ceil(right):   # at least one whole pixel column between them
            groups.append(cur)
            cur, right = [], -math.inf
        cur.append(k)
        right = max(right, x1)
    groups.append(cur)
    if len(groups) < 2:
        return None
    return [[c for k in sorted(g) for c in cmds[k:k + 2]] for g in groups]


_PIECE_CMDS = 8   # path commands per drawPath when a stroke is drawn in pieces (see _stroke_pieces)


def _stroke_pieces(cmds, painter, colour):
    """A stroked path of several separate pieces (each starting with a move: truchet's arcs, a mandala's rings, flow
    lines) split into smaller paths of whole pieces, or None to draw it as one. Qt's raster painter strokes one big
    antialiased path many times slower than the same pieces a few at a time (truchet: 0.4 s instead of 0.03 s). A
    piece keeps its own joins; only antialiased edge pixels where two pieces cross can come out a shade darker, so
    only for the raster painter (PNG, preview: PDFs and SVGs keep the one path) and an opaque colour."""
    if colour.alpha() != 255 or painter.paintEngine() is None or \
            painter.paintEngine().type() != QPaintEngine.Type.Raster:
        return None
    pieces, cur = [], []
    for c in cmds:
        if c[0] == "M" and len(cur) >= _PIECE_CMDS:
            pieces.append(cur)
            cur = []
        cur.append(c)
    pieces.append(cur)
    return pieces if len(pieces) > 1 else None


class QtCanvas(Canvas):
    """Draws with a QPainter that the caller owns (begin/end are the caller's job)."""

    def __init__(self, painter, width, height):
        super().__init__(width, height)
        self.p = painter
        engine = painter.paintEngine()
        self.raster = engine is not None and engine.type() == QPaintEngine.Type.Raster
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

    def pixel_edge(self, x):
        if not self.raster:
            return None
        t = self.p.combinedTransform()
        if t.type() not in _AXIS_ALIGNED or t.m11() <= 0:
            return None
        return (math.ceil(x * t.m11() + t.dx() - 1e-9) - t.dx()) / t.m11()

    def _pen(self):
        pen = QPen(QColor(self.st.stroke_style))
        pen.setWidthF(self.st.line_width)
        pen.setCapStyle(_CAPS[self.st.line_cap])
        pen.setJoinStyle(_JOINS[self.st.line_join])
        pen.setMiterLimit(5)   # the canvas default limit of 10 line widths, in Qt's half-width units
        if self.st.line_dash:     # Qt measures dashes in line widths, the canvas in pixels
            w = max(self.st.line_width, 1e-6)
            pen.setDashPattern([d / w for d in self.st.line_dash])
        return pen

    def _draw_stroke(self, path):
        # setPen + drawPath, not strokePath: in a PDF, strokePath fills the outline of the stroke, and
        # where a long line overlaps itself (a maze's answer route) that outline shows holes.
        self.p.save()
        self.p.setPen(self._pen())
        self.p.setBrush(Qt.BrushStyle.NoBrush)
        self.p.drawPath(path)
        self.p.restore()

    def stroke(self):
        if not self.path:
            return
        lines = _as_lines(self.path)
        if lines is None or self.st.line_dash:
            pieces = None if self.st.line_dash else _stroke_pieces(self.path, self.p, QColor(self.st.stroke_style))
            if pieces is None:
                self._draw_stroke(to_qpath(self.path))
                return
            self.p.save()
            self.p.setPen(self._pen())
            self.p.setBrush(Qt.BrushStyle.NoBrush)
            for piece in pieces:
                self.p.drawPath(to_qpath(piece))
            self.p.restore()
            return
        # Qt's raster painter strokes separate lines about 10x faster than one big path with
        # antialiasing (a contour page is 40,000 segments: 0.3 s instead of 3 s).
        self.p.save()
        self.p.setPen(self._pen())
        self.p.drawLines(lines)
        self.p.restore()

    def fill(self):
        if not self.path:
            return
        colour = QColor(self.st.fill_style)
        groups = _dot_groups(self.path, self.p) if len(self.path) >= 2 * _MIN_DOTS else None
        if groups is None:
            self.p.fillPath(to_qpath(self.path), colour)
            return
        for g in groups:
            self.p.fillPath(to_qpath(g), colour)

    def fill_rect(self, x, y, w, h):
        self.p.fillRect(QRectF(x, y, w, h), QColor(self.st.fill_style))

    def stroke_rect(self, x, y, w, h):
        path = QPainterPath()
        path.addRect(QRectF(x, y, w, h))
        self._draw_stroke(path)

    def clip(self):
        self.p.setClipPath(to_qpath(self.path), Qt.ClipOperation.IntersectClip)

    def translate(self, x, y):
        self.p.translate(x, y)

    def transform(self, a, b, c, d, e, f):
        from PySide6.QtGui import QTransform
        self.p.setTransform(QTransform(a, b, c, d, e, f), True)

    def draw_image(self, image, x, y, w, h, smooth=False):
        self.p.save()
        self.p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, smooth)
        self.p.drawImage(QRectF(x, y, w, h), image)
        self.p.restore()

    def fill_text(self, text, x, y, max_width=None):
        text = self.shown(text)
        x, y, scale = self._origin(text, x, y, max_width)
        self.p.save()
        self.p.translate(x, y)
        self.p.scale(scale, 1)
        font = make_font(self.st.font_size, self.st.font_weight, self.st.font_family, self.easy_read)
        if _is_white(self.st.fill_style):
            # White text only ever covers an outline of the same text (name pages' bubble letters).
            # Fill the same glyph shapes the outline used: in a PDF, drawText writes real text whose
            # glyphs don't line up exactly with addText's, and the white would eat into the outline.
            self.p.fillPath(text_path(text, font), QColor(self.st.fill_style))
        else:
            self.p.setFont(font)
            self.p.setPen(QColor(self.st.fill_style))
            # Arabic and Hebrew lines run right to left (a full stop at their left end); others left to right
            self.p.setLayoutDirection(Qt.LayoutDirection.RightToLeft if is_rtl(text) else Qt.LayoutDirection.LeftToRight)
            self.p.drawText(QPointF(0, 0), text)
        self.p.restore()

    def stroke_text(self, text, x, y, max_width=None):
        text = self.shown(text)
        x, y, scale = self._origin(text, x, y, max_width)
        path = text_path(text, make_font(self.st.font_size, self.st.font_weight, self.st.font_family, self.easy_read))
        self.p.save()
        self.p.translate(x, y)
        self.p.scale(scale, 1)
        self._draw_stroke(path)
        self.p.restore()

    def _on_save(self):
        self.p.save()

    def _on_restore(self):
        self.p.restore()


# --- SVG ---------------------------------------------------------------------------------------------

def fx(n):
    """A number with at most two decimals and no trailing zeros, like JS +n.toFixed(2)."""
    s = f"{n:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def _is_white(c):
    return str(c).strip().lower() in ("#fff", "#ffffff", "white")


def _esc(t):
    return (str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;"))


class SvgCanvas(Canvas):
    """Builds an SVG document; str(canvas) gives the finished file."""

    def __init__(self, width, height, width_in, height_in):
        super().__init__(width, height)
        self.head = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{fx(width_in)}in" height="{fx(height_in)}in" '
                     f'viewBox="0 0 {width} {height}">')
        self.out, self.defs, self._groups, self._clip_n = [], [], [0], 0

    def _d(self):
        parts = []
        for c in self.path:
            k = c[0]
            if k in ("M", "L"):
                parts.append(f"{k}{fx(c[1])} {fx(c[2])}")
            elif k == "Q":
                parts.append(f"Q{fx(c[1])} {fx(c[2])} {fx(c[3])} {fx(c[4])}")
            elif k == "C":
                parts.append("C" + " ".join(fx(v) for v in c[1:]))
            elif k == "Z":
                parts.append("Z")
            elif k == "A":
                _, cx, cy, r, a0, sweep = c
                flag = 1 if sweep > 0 else 0
                pt = lambda a: (fx(cx + r * math.cos(a)), fx(cy + r * math.sin(a)))
                if abs(sweep) >= TAU - 1e-9:   # SVG can't draw a whole circle in one arc: two halves
                    mx, my = pt(a0 + math.copysign(math.pi, sweep))
                    sx, sy = pt(a0)
                    parts.append(f"A{fx(r)} {fx(r)} 0 1 {flag} {mx} {my}A{fx(r)} {fx(r)} 0 1 {flag} {sx} {sy}")
                elif sweep:
                    ex, ey = pt(a0 + sweep)
                    parts.append(f"A{fx(r)} {fx(r)} 0 {1 if abs(sweep) > math.pi else 0} {flag} {ex} {ey}")
        return "".join(parts)

    def _stroke_attrs(self):
        s = self.st
        dash = f' stroke-dasharray="{" ".join(fx(d) for d in s.line_dash)}"' if s.line_dash else ""
        return (f'fill="none" stroke="{s.stroke_style}" stroke-width="{fx(s.line_width)}" '
                f'stroke-linecap="{s.line_cap}" stroke-linejoin="{s.line_join}"{dash}')

    def stroke(self):
        if self.path:
            self.out.append(f'<path d="{self._d()}" {self._stroke_attrs()}/>')

    def fill(self):
        if self.path and not _is_white(self.st.fill_style):
            self.out.append(f'<path d="{self._d()}" fill="{self.st.fill_style}"/>')

    def fill_rect(self, x, y, w, h):
        if not _is_white(self.st.fill_style):   # the white page is the paper itself
            self.out.append(f'<rect x="{fx(x)}" y="{fx(y)}" width="{fx(w)}" height="{fx(h)}" fill="{self.st.fill_style}"/>')

    def stroke_rect(self, x, y, w, h):
        self.out.append(f'<rect x="{fx(x)}" y="{fx(y)}" width="{fx(w)}" height="{fx(h)}" {self._stroke_attrs()}/>')

    def clip(self):
        cid = f"clip{self._clip_n}"
        self._clip_n += 1
        self.defs.append(f'<clipPath id="{cid}"><path d="{self._d()}"/></clipPath>')
        self.out.append(f'<g clip-path="url(#{cid})">')
        self._groups[-1] += 1

    def translate(self, x, y):
        self.out.append(f'<g transform="translate({fx(x)} {fx(y)})">')
        self._groups[-1] += 1

    def transform(self, a, b, c, d, e, f):
        self.out.append(f'<g transform="matrix({" ".join(str(round(v, 5)) for v in (a, b, c, d, e, f))})">')
        self._groups[-1] += 1

    def draw_image(self, image, x, y, w, h, smooth=False):
        import base64
        from PySide6.QtCore import QBuffer, QByteArray, QIODevice
        data = QByteArray()
        buf = QBuffer(data)
        buf.open(QIODevice.OpenModeFlag.WriteOnly)
        from PySide6.QtGui import QImage
        if image.allGray():   # a photo's dither or a picture: the same pixels in a third of the size
            image = image.convertToFormat(QImage.Format.Format_Grayscale8)
        image.save(buf, "PNG")
        src = base64.b64encode(bytes(data)).decode("ascii")
        self.out.append(f'<image x="{fx(x)}" y="{fx(y)}" width="{fx(w)}" height="{fx(h)}" preserveAspectRatio="none" '
                        f'{"" if smooth else 'style="image-rendering:pixelated" '}href="data:image/png;base64,{src}"/>')

    def fill_text(self, text, x, y, max_width=None):
        text = self.shown(text)
        if self.st.font_family or has_east_asian(text) or has_rtl(text):
            self._outline(text, x, y, max_width, f'fill="{self.st.fill_style}"')
        else:
            self._text(text, x, y, max_width, f'fill="{self.st.fill_style}"')

    def stroke_text(self, text, x, y, max_width=None):
        # White outlines are kept: on name pages they hollow out the bubble letters.
        text = self.shown(text)
        if self.st.font_family or has_east_asian(text) or has_rtl(text):
            self._outline(text, x, y, max_width, self._stroke_attrs())
        else:
            self._text(text, x, y, max_width, self._stroke_attrs())

    def _outline(self, text, x, y, max_width, paint):
        """Text in a font Inkline ships (joined-up handwriting, Japanese, Chinese, Korean, Arabic, Hebrew) as the
        letters' outlines: an SVG names its fonts, and where that one isn't installed (most computers, cutting machines'
        software) it would come out in print, or as empty boxes; Arabic would also depend on the viewer's shaping and
        bidi."""
        x, y, scale = self._origin(text, x, y, max_width)
        path = text_path(text, make_font(self.st.font_size, self.st.font_weight, self.st.font_family, self.easy_read))
        parts, k, n = [], 0, path.elementCount()
        while k < n:
            e = path.elementAt(k)
            px, py = x + e.x * scale, y + e.y
            if e.type == QPainterPath.ElementType.MoveToElement:
                parts.append(f"M{fx(px)} {fx(py)}")
            elif e.type == QPainterPath.ElementType.LineToElement:
                parts.append(f"L{fx(px)} {fx(py)}")
            elif e.type == QPainterPath.ElementType.CurveToElement:   # then its two CurveToData points
                c2, end = path.elementAt(k + 1), path.elementAt(k + 2)
                parts.append(f"C{fx(px)} {fx(py)} {fx(x + c2.x * scale)} {fx(y + c2.y)} "
                             f"{fx(x + end.x * scale)} {fx(y + end.y)}")
                k += 2
            k += 1
        if parts:
            self.out.append(f'<path d="{"".join(parts)}" {paint}/>')

    def _text(self, text, x, y, max_width, paint):
        s = self.st
        anchor = {"center": "middle", "right": "end", "end": "end"}.get(s.text_align, "start")
        baseline = {"middle": ' dominant-baseline="middle"', "top": ' dominant-baseline="text-before-edge"'}.get(s.text_baseline, "")
        flip = ""
        if s.mirrored:   # through mirror(): from the far end of its place, turned back the right way round
            ox, oy, sx = self._origin(text, x, y, max_width)
            flip, anchor, baseline, x, y = f' transform="translate({fx(ox)} {fx(oy)}) scale(-1 1)"', "start", "", 0, 0
        squeeze = ""
        if max_width and self.measure_text(text) > max_width:
            squeeze = f' textLength="{fx(max_width)}" lengthAdjust="spacingAndGlyphs"'
        easy = self.easy_read and not s.font_family
        from .qt import EASY_LETTERS, EASY_WORDS, easy_covers, easy_family
        first = [s.font_family] if s.font_family else ([easy_family()] if easy and easy_covers() and easy_family() else [])
        family = ", ".join(f"'{f}'" if " " in f else f for f in first + font_families())
        spacing = (f' letter-spacing="{fx(s.font_size * (EASY_LETTERS - 100) / 100)}" '
                   f'word-spacing="{fx(s.font_size * EASY_WORDS)}"' if easy else "")
        self.out.append(f'<text{flip} x="{fx(x)}" y="{fx(y)}" font-family="{family}" font-size="{fx(s.font_size)}" '
                        f'font-weight="{s.font_weight}"{spacing} {paint} text-anchor="{anchor}"{baseline}{squeeze}>'
                        f"{_esc(text)}</text>")

    def _on_save(self):
        self._groups.append(0)

    def _on_restore(self):
        self.out.extend(["</g>"] * self._groups.pop())

    def __str__(self):
        close = "</g>" * sum(self._groups)
        defs = f"<defs>{''.join(self.defs)}</defs>\n" if self.defs else ""
        return f"{self.head}\n<title>Inkline</title>\n{defs}" + "\n".join(self.out) + f"{close}\n</svg>\n"


# --- recording (tests) -----------------------------------------------------------------------------

class RecordingCanvas(Canvas):
    """Writes down every path command and each stroke's style; used to compare with index.html.

    em_per_char, if set, replaces real text measuring with a stand-in (that many font sizes per
    character), so layouts that depend on text width can be compared whatever fonts are installed.
    """

    def __init__(self, width=0, height=0, em_per_char=None):
        super().__init__(width, height)
        self.ops = []
        self.em_per_char = em_per_char

    def measure_text(self, text):
        if self.em_per_char is None:
            return super().measure_text(text)
        return self.st.font_size * self.em_per_char * len(text)

    def save(self):
        super().save()
        self.ops.append(("save",))

    def restore(self):
        super().restore()
        self.ops.append(("restore",))

    def begin_path(self):
        super().begin_path()
        self.ops.append(("begin",))

    def move_to(self, x, y):
        super().move_to(x, y)
        self.ops.append(("M", x, y))

    def line_to(self, x, y):
        super().line_to(x, y)
        self.ops.append(("L", x, y))

    def lines_to(self, xs, ys):   # logged point by point, as line_to calls
        for x, y in zip(xs, ys):
            self.line_to(x, y)

    def quadratic_curve_to(self, cx, cy, x, y):
        super().quadratic_curve_to(cx, cy, x, y)
        self.ops.append(("Q", cx, cy, x, y))

    def bezier_curve_to(self, c1x, c1y, c2x, c2y, x, y):
        super().bezier_curve_to(c1x, c1y, c2x, c2y, x, y)
        self.ops.append(("C", c1x, c1y, c2x, c2y, x, y))

    def arc(self, cx, cy, r, a0, a1, ccw=False):
        super().arc(cx, cy, r, a0, a1, ccw)
        self.ops.append(("A", cx, cy, r, a0, a1, bool(ccw)))   # as called, before the canvas rules apply

    def rect(self, x, y, w, h):
        super().rect(x, y, w, h)
        self.ops.append(("rect", x, y, w, h))

    def close_path(self):
        super().close_path()
        self.ops.append(("Z",))

    def stroke(self):
        s = self.st
        dash = (list(s.line_dash),) if s.line_dash else ()
        self.ops.append(("stroke", s.line_width, s.stroke_style, s.line_cap, s.line_join) + dash)

    def fill(self):
        self.ops.append(("fill", self.st.fill_style))

    def fill_rect(self, x, y, w, h):
        self.ops.append(("fill_rect", x, y, w, h, self.st.fill_style))

    def stroke_rect(self, x, y, w, h):
        self.ops.append(("stroke_rect", x, y, w, h, self.st.line_width, self.st.stroke_style))

    def fill_text(self, text, x, y, max_width=None):
        s = self.st
        self.ops.append(("text", text, x, y, s.fill_style, s.font_weight, s.font_size))

    def stroke_text(self, text, x, y, max_width=None):
        s = self.st
        self.ops.append(("stroke_text", text, x, y, s.line_width, s.stroke_style, s.font_weight, s.font_size))

    def clip(self):
        self.ops.append(("clip",))

    def translate(self, x, y):
        self.ops.append(("translate", x, y))

    def transform(self, a, b, c, d, e, f):
        self.ops.append(("transform", a, b, c, d, e, f))

    def draw_image(self, image, x, y, w, h, smooth=False):
        self.ops.append(("image", x, y, w, h))

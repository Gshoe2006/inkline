import math
import xml.etree.ElementTree as ET

from PySide6.QtGui import QImage, QPainter

from inkengine.canvas import QtCanvas, SvgCanvas, fx
from inkengine.qt import ensure_app


def draw_quarter(ctx):
    """A quarter circle clockwise from 3 o'clock: on a canvas (y down) that's the lower-right quarter."""
    ctx.line_width = 6
    ctx.begin_path()
    ctx.arc(50, 50, 40, 0, math.pi / 2)
    ctx.stroke()


def test_qt_arc_turns_the_canvas_way():
    ensure_app()
    img = QImage(100, 100, QImage.Format.Format_RGB32)
    img.fill(0xFFFFFFFF)
    p = QPainter(img)
    draw_quarter(QtCanvas(p, 100, 100))
    p.end()
    d = 40 / math.sqrt(2)
    assert img.pixelColor(round(50 + d), round(50 + d)).lightness() < 100   # lower right: drawn
    assert img.pixelColor(round(50 + d), round(50 - d)).lightness() > 200   # upper right: blank


def test_svg_arc_and_full_circle():
    ctx = SvgCanvas(100, 100, 1, 1)
    draw_quarter(ctx)
    ctx.circle(50, 50, 10)
    svg = str(ctx)
    root = ET.fromstring(svg)
    paths = [e.get("d") for e in root.iter("{http://www.w3.org/2000/svg}path")]
    assert paths[0] == "M90 50A40 40 0 0 1 50 90"
    assert paths[1].count("A") == 2            # a whole circle is two half arcs
    assert root.get("width") == "1in"


def test_svg_save_restore_closes_clip_groups():
    ctx = SvgCanvas(10, 10, 1, 1)
    ctx.save()
    ctx.rect(0, 0, 5, 5)
    ctx.clip()
    ctx.save()
    ctx.rect(1, 1, 2, 2)
    ctx.clip()
    svg = str(ctx)                 # still open: closed at the end
    ET.fromstring(svg)
    ctx.restore()
    ctx.restore()
    assert str(ctx).count("<g ") == str(ctx).count("</g>") == 2


def test_white_fills_are_left_out_of_svg():
    ctx = SvgCanvas(10, 10, 1, 1)
    ctx.fill_style = "#fff"
    ctx.fill_rect(0, 0, 10, 10)
    assert "<rect" not in str(ctx)


def test_number_format_matches_js_tofixed():
    assert [fx(1.0), fx(2.345), fx(-0.001), fx(10.5)] == ["1", "2.35", "0", "10.5"]


def test_qt_draws_single_segments_as_lines_and_polylines_as_paths():
    """The fast line-by-line drawing is only used where it can't change the picture."""
    from inkengine.canvas import _as_lines
    segments = [("M", 0, 0), ("L", 10, 0), ("M", 0, 5), ("L", 10, 5)]
    assert len(_as_lines(segments)) == 2
    assert _as_lines([("M", 0, 0), ("L", 10, 0), ("L", 10, 10)]) is None        # a join
    assert _as_lines([("M", 0, 0), ("Q", 5, 5, 10, 0)]) is None                 # a curve
    assert _as_lines([("M", 0, 0), ("L", 10, 0), ("Z",)]) is None


def test_fast_lines_draw_the_same_as_a_path(monkeypatch):
    """Separate segments drawn line by line, and the same segments as one path, cover the same pixels."""
    import inkengine.canvas as canvas
    from PySide6.QtGui import QImage, QPainter
    ensure_app()

    def draw():
        img = QImage(80, 80, QImage.Format.Format_RGB32)
        img.fill(0xFFFFFFFF)
        p = QPainter(img)
        ctx = QtCanvas(p, 80, 80)
        ctx.line_width, ctx.line_cap = 4, "square"
        ctx.begin_path()
        for k in range(6):
            ctx.move_to(5 + k * 3, 5 + k * 12)
            ctx.line_to(75 - k * 5, 10 + k * 11)
        ctx.stroke()
        p.end()
        return [img.pixelColor(x, y).lightness() < 128 for y in range(80) for x in range(80)]

    fast = draw()
    monkeypatch.setattr(canvas, "_as_lines", lambda cmds: None)
    slow = draw()
    assert sum(fast) > 1000
    assert sum(a != b for a, b in zip(fast, slow)) <= 5


def test_state_is_read_and_set_through_the_canvas_and_kept_by_save_and_restore():
    from inkengine.canvas import RecordingCanvas
    ctx = RecordingCanvas()
    ctx.line_width, ctx.fill_style = 3, "#fff"
    assert (ctx.line_width, ctx.st.fill_style) == (3, "#fff")
    ctx.save()
    ctx.line_width = 7
    ctx.restore()
    assert ctx.line_width == 3
    ctx.anything_else = 1   # other attributes are the canvas's own
    assert "anything_else" not in vars(ctx.st)


def test_lines_to_makes_the_same_path_as_line_to_point_by_point():
    from inkengine.canvas import RecordingCanvas
    xs, ys = [1.0, 2.5, 4.0, 6.0], [0.0, 1.0, 0.5, 2.0]
    for start in (True, False):   # after a move, and as a path's first call (its first point is a move)
        one, many = RecordingCanvas(), RecordingCanvas()
        for ctx in (one, many):
            ctx.begin_path()
            if start:
                ctx.move_to(0, 0)
        for x, y in zip(xs, ys):
            one.line_to(x, y)
        many.lines_to(xs, ys)
        assert many.path == one.path and many.ops == one.ops and many._cur == one._cur
    ctx = RecordingCanvas()
    ctx.lines_to([], [])
    assert ctx.path == []


def test_a_stroke_of_separate_pieces_is_drawn_a_few_pieces_at_a_time_only_where_it_looks_the_same(tmp_path):
    """Qt strokes one big path many times slower than its pieces; on a raster painter with an opaque colour the
    pieces are drawn a few at a time and cover the same pixels (but for a shade on edges where pieces cross)."""
    import inkengine.canvas as canvas
    from PySide6.QtGui import QColor, QImage, QPainter, QPdfWriter
    ensure_app()
    cmds = []
    for k in range(40):   # 40 separate arcs
        cmds += [("M", 10 + k * 5, 50), ("A", k * 5, 50, 10, 0, 3)]
    img = QImage(300, 100, QImage.Format.Format_RGB32)
    p = QPainter(img)
    pieces = canvas._stroke_pieces(cmds, p, QColor("#000"))
    assert pieces and [c for piece in pieces for c in piece] == cmds and all(pc[0][0] == "M" for pc in pieces)
    assert canvas._stroke_pieces(cmds, p, QColor(0, 0, 0, 128)) is None        # see-through: overlaps would show
    assert canvas._stroke_pieces(cmds[:2], p, QColor("#000")) is None           # one piece: nothing to split
    p.end()
    pdf = QPdfWriter(str(tmp_path / "x.pdf"))
    q = QPainter(pdf)
    assert canvas._stroke_pieces(cmds, q, QColor("#000")) is None               # a PDF keeps the one path
    q.end()

    def draw():
        im = QImage(300, 100, QImage.Format.Format_RGB32)
        im.fill(0xFFFFFFFF)
        pt = QPainter(im)
        ctx = QtCanvas(pt, 300, 100)
        ctx.line_width, ctx.line_cap = 3, "round"
        ctx.begin_path()
        for k in range(40):
            ctx.move_to(10 + k * 5 + 10, 50)
            ctx.arc(10 + k * 5, 50, 10, 0, 3)
        ctx.stroke()
        pt.end()
        return [im.pixelColor(x, y).lightness() for y in range(100) for x in range(300)]

    split = draw()
    orig = canvas._stroke_pieces
    canvas._stroke_pieces = lambda *a: None
    try:
        whole = draw()
    finally:
        canvas._stroke_pieces = orig
    assert sum(v < 128 for v in whole) > 1000
    assert sum(abs(a - b) > 40 for a, b in zip(split, whole)) <= len(whole) // 200

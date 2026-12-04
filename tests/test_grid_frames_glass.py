"""7.3's new patterns: Copy the grid, Comic and story frames, and Stained glass."""

import math
from types import SimpleNamespace as NS

import pytest

from inkengine import i18n, pictures
from inkengine.box import Box
from inkengine.canvas import RecordingCanvas
from inkengine.patterns import GENERATORS, HAS_ANSWER, RTL_MIRRORED, frames, glass, gridcopy
from inkengine.rng import mulberry32

PAGE = Box(75, 75, 2400, 3150)   # Letter at 300 dpi, less the margins


def _draw(mod, c, box=PAGE, solve=False, **opts):
    ctx = RecordingCanvas(em_per_char=0.5)
    out = mod.draw(ctx, box, mulberry32(11), c, NS(title="", **opts), lw=2.0, dpi=300, solve=solve)
    return ctx, out


def _area(poly):
    return abs(sum(ax * by - bx * ay for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]))) / 2


# --- Copy the grid --------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("c", range(1, 11))
@pytest.mark.parametrize("box", [PAGE, Box(75, 75, 3150, 2400)], ids=["portrait", "landscape"])
def test_the_two_grids_fit_the_page_and_never_overlap(c, box):
    (sx, sy, ss), (dx, dy, ds), side = gridcopy.layout(box, c)
    for x, y, s in ((sx, sy, ss), (dx, dy, ds)):
        assert box.x - 1e-6 <= x and x + s <= box.x + box.w + 1e-6
        assert box.y - 1e-6 <= y and y + s <= box.y + box.h + 1e-6
    apart = sx + ss <= dx if side else sy + ss <= dy
    assert apart and side == (box.w > box.h)
    assert ds / ss == pytest.approx(gridcopy.ENLARGE if c >= 7 else 1.0)   # from 7 the copy is an enlargement


def test_young_children_get_the_simple_pictures_and_older_ones_any():
    young = {gridcopy.choose(mulberry32(s), 2) for s in range(200)}
    older = {gridcopy.choose(mulberry32(s), 6) for s in range(400)}
    assert young == set(pictures.SIMPLE) and older == set(pictures.PICTURES)


def test_numbers_from_4_and_the_answer_draws_the_picture_in_the_copy():
    plain, out = _draw(gridcopy, 2)
    numbered, out4 = _draw(gridcopy, 5)
    texts = [op for op in numbered.ops if op[0] == "text"]
    assert not out["labels"] and out4["labels"] and len(texts) >= 40   # 1-10 across and down, on both grids
    puzzle, _o = _draw(gridcopy, 5)
    answer, _o = _draw(gridcopy, 5, solve=True)
    strokes = len(pictures.PICTURES[out4["picture"]]["strokes"])
    assert sum(op[0] == "stroke" for op in answer.ops) == sum(op[0] == "stroke" for op in puzzle.ops) + strokes
    assert "gridcopy" in HAS_ANSWER


# --- Comic and story frames -----------------------------------------------------------------------------------------
@pytest.mark.parametrize("c, panels", [(1, 2), (2, 3), (3, 3), (4, 4), (5, 4), (6, 6), (7, 6), (8, 6), (9, 6), (10, 8)])
def test_a_comic_strip_has_more_panels_as_complexity_rises(c, panels):
    _ctx, out = _draw(frames, c, frame_kind="comic")
    assert out["panels"] == panels == sum(frames.panel_rows(c))
    assert (out["bubbles"] > 0) == (c >= 5)   # speech bubbles from 5


def test_a_story_map_has_three_parts_then_five():
    _ctx, short = _draw(frames, 4, frame_kind="story")
    _ctx, long = _draw(frames, 8, frame_kind="story")
    assert short["parts"] == ["Beginning", "Middle", "End"] and len(long["parts"]) == 5
    assert min(short["lines"]) >= 3 and min(long["lines"]) >= 3


def test_the_lines_get_closer_and_the_writing_frame_has_more_of_them():
    assert frames.gap_for(1, 300) > frames.gap_for(10, 300) > 0.3 * 300
    _c, young = _draw(frames, 2, frame_kind="writing")
    _c, older = _draw(frames, 9, frame_kind="writing")
    assert older["lines"] > young["lines"] and older["picture_share"] < young["picture_share"]


def test_a_page_title_replaces_the_title_line_and_the_words_are_translated():
    ctx = RecordingCanvas(em_per_char=0.5)
    out = frames.draw(ctx, PAGE, mulberry32(1), 4, NS(title="My story", frame_kind="story"), lw=2.0, dpi=300)
    assert not out["title_line"]
    _ctx, untitled = _draw(frames, 4, frame_kind="story")
    assert untitled["title_line"]
    i18n.set_language("fr")
    try:
        ctx, _o = _draw(frames, 4, frame_kind="story")
        words = {op[1] for op in ctx.ops if op[0] == "text"}
        assert {"Début", "Milieu", "Fin", "Titre"} <= words or {"Début", "Milieu", "Fin"} <= words
    finally:
        i18n.set_language("en")
    assert "frames" in RTL_MIRRORED   # Arabic and Hebrew: panels and boxes read from the right


# --- Stained glass --------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("shape", list(glass.SHAPES))
@pytest.mark.parametrize("c", [1, 5, 10])
def test_the_pieces_fill_the_window_exactly(shape, c):
    poly = glass.outline(PAGE, shape)
    pts = glass.sites(PAGE, shape, glass.PIECES[c - 1], mulberry32(c * 7))
    pieces = glass.cells(poly, pts)
    assert len(pieces) == len(pts)                                     # every seed point gets its piece
    assert sum(_area(p) for p in pieces) == pytest.approx(_area(poly), rel=1e-6)   # no gaps, no overlaps
    assert 0.6 * glass.PIECES[c - 1] <= len(pieces) <= 1.6 * glass.PIECES[c - 1]


def test_each_piece_is_the_part_nearest_its_point():
    poly = glass.outline(PAGE, "page")
    pts = glass.sites(PAGE, "page", 30, mulberry32(3))
    for piece, (sx, sy) in zip(glass.cells(poly, pts), pts):
        cx = sum(p[0] for p in piece) / len(piece)
        cy = sum(p[1] for p in piece) / len(piece)
        near = min(range(len(pts)), key=lambda j: (pts[j][0] - cx) ** 2 + (pts[j][1] - cy) ** 2)
        assert pts[near] == (sx, sy)


def test_a_round_window_is_set_in_rings_and_an_odd_shape_falls_back_to_the_arch():
    pts = glass.sites(PAGE, "round", 60, mulberry32(5))
    cx, cy = PAGE.x + PAGE.w / 2, PAGE.y + PAGE.h / 2
    assert pts[0] == (cx, cy) and len({round(math.hypot(x - cx, y - cy)) for x, y in pts[1:]}) <= 6
    assert glass.shape_of(NS(glass_shape="star")) == "arch"


def test_stained_glass_can_be_colour_by_number():
    from inkengine import cbn
    from inkengine.page import Settings, geometry, single_page
    from inkengine.qt import ensure_app
    ensure_app()
    s = Settings(gen="glass", cbn=True, dpi=100, complexity=3)
    assert cbn.is_cbn_design("glass", s)
    g = geometry(s)
    spec = single_page(s)
    r = cbn.pattern(g, Box(0, 0, g.W, g.H), spec, 2.0, s)
    assert len(r["spots"]) >= 10 and 2 <= len(r["names"]) <= s.cbn_colours


# --- all three through the page ----------------------------------------------------------------------------------------
@pytest.mark.parametrize("gen, opts", [("gridcopy", {}), ("frames", {"frame_kind": "comic"}), ("frames", {"frame_kind": "story"}),
                                       ("frames", {"frame_kind": "writing"}), ("glass", {"glass_shape": "round"})])
def test_they_save_as_pdf_and_svg(gen, opts, tmp_path):
    import xml.etree.ElementTree as ET
    from inkengine import output
    from inkengine.page import Settings
    assert gen in GENERATORS
    s = Settings(gen=gen, dpi=100, **opts)
    output.write_pdf(tmp_path / "p.pdf", s)
    assert (tmp_path / "p.pdf").stat().st_size > 1000
    ET.fromstring(output.svg_text(s))

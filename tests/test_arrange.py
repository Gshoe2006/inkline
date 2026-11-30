"""Pages arranged by hand (inkengine/arrange.py): the model, drawing into the boxes, answers, booklets, files."""

import json
from dataclasses import replace

import numpy as np
import pytest
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication

from inkengine import arrange, book, output
from inkengine.page import PageSpec, Settings, geometry, layout_answer_page, sheet_gens, single_page


@pytest.fixture(autouse=True)
def app():
    QApplication.instance() or QApplication([])


def _ink(img, box):
    """The share of ink inside a box given in page pixels."""
    img = img.convertToFormat(QImage.Format.Format_Grayscale8)
    a = np.frombuffer(img.constBits(), np.uint8, img.sizeInBytes()).reshape(img.height(), img.bytesPerLine())[:, :img.width()]
    x, y, w, h = (int(round(v)) for v in box)
    part = a[max(0, y):y + h, max(0, x):x + w]
    return float((part < 128).mean()) if part.size else 0.0


LAYOUT = [{"kind": "title", "box": [0, 0, 0.6, 0.06]},
          {"kind": "design", "box": [0, 0.1, 0.45, 0.4], "n": 0, "gen": "maze"},
          {"kind": "design", "box": [0.55, 0.1, 0.45, 0.4], "n": 1, "gen": "sudoku", "complexity": 2},
          {"kind": "text", "box": [0, 0.6, 1, 0.1], "text": "Hello there", "size": 20, "align": "center", "bold": True},
          {"kind": "line", "box": [0, 0.75, 1, 0.03]}]


def _free(**more):
    return replace(Settings(gen="mandala", seed=99, dpi=40, title="Mine"), sheet="free", layout=arrange.clean_layout(LAYOUT), **more)


# --- the model -------------------------------------------------------------------------------------------------
def test_items_are_cleaned_like_any_other_setting():
    bad = [{"kind": "design", "box": [0.9, -1, 0.5, 2], "gen": "nope", "complexity": "40", "n": 5000, "secret": 1},
           {"kind": "text", "box": [0, 0, 0.5, 0.1], "text": "x" * 900, "size": 500, "align": "sideways", "bold": "yes"},
           {"kind": "ufo", "box": [0, 0, 1, 1]}, {"kind": "line"}, {"kind": "line", "box": [0, 0, "a", 1]},
           {"kind": "line", "box": [0, 0, float("nan"), 1]}, "not an item"]
    items = arrange.clean_layout(bad)
    assert [it["kind"] for it in items] == ["design", "text"]
    d, t = items
    assert d["box"] == [0.5, 0.0, 0.5, 1.0]       # inside the page
    assert "gen" not in d and d["complexity"] == 10 and d["n"] == arrange.MAX_SLOT and "secret" not in d
    assert len(t["text"]) == arrange.MAX_TEXT and t["size"] == arrange.TEXT_SIZES[1] and t["align"] == "start"
    assert t["bold"] is False                      # only a clear yes
    assert arrange.clean_box([0.5, 0.5, 0, 0]) == [0.5, 0.5, arrange.MIN_SIZE, arrange.MIN_SIZE]
    assert len(arrange.clean_layout([{"kind": "line", "box": [0, 0, 1, 0.1]}] * 30)) == arrange.MAX_ITEMS
    assert arrange.clean_layout("nope") == [] and arrange.clean_layout(None) == []


def test_settings_round_trip_and_unknown_sheet_values():
    s = _free()
    back = Settings.from_dict(json.loads(json.dumps(s.to_dict())))
    assert back == s
    assert Settings.from_dict({"sheet": "free"}).sheet == "one"   # nothing arranged: one design
    assert Settings.from_dict({"layout": [{"kind": "line", "box": [0, 0, 2, 2]}]}).layout == [
        {"kind": "line", "box": [0.0, 0.0, 1.0, 1.0]}]
    # a booklet page arranged by hand keeps its layout; nonsense in it is dropped
    s = Settings.from_dict({"page_list": [{"gen": "maze", "layout": LAYOUT + [{"kind": "x"}]}, {"gen": "maze", "layout": 5}]})
    assert s.page_list[0]["layout"] == arrange.clean_layout(LAYOUT) and "layout" not in s.page_list[1]


def test_seeds_are_the_pages_plus_a_slot_and_deleting_keeps_the_others():
    s = _free()
    g = geometry(s)
    specs = arrange.design_specs(g, single_page(s), s)
    assert [d.seed for d in specs] == [99, 99 + 7919]
    assert [d.c for d in specs] == [5, 2] and specs[1].gen == "sudoku"
    fewer = replace(s, layout=[it for it in LAYOUT if it.get("gen") != "maze"])
    assert [d.seed for d in arrange.design_specs(g, single_page(fewer), fewer)] == [99 + 7919]
    assert arrange.free_slot(LAYOUT) == 2
    assert arrange.item_seed({"seed": 5, "n": 3}, 99) == 5


def test_a_starting_layout_draws_as_the_sheet_it_came_from():
    for sheet in ("one", "halves", "sides", "banner", "quarters"):
        s = Settings(gen="maze", seed=7, dpi=40, sheet=sheet, title="A title", name_line=True)
        free = replace(s, sheet="free", layout=arrange.starting_layout(s))
        assert [it["kind"] for it in free.layout[:2]] == ["title", "name"]
        assert sheet_gens(free) == sheet_gens(s)
        a, b = output.render_image(s), output.render_image(free)
        diff = np.abs(_arr(a).astype(int) - _arr(b).astype(int))
        assert (diff > 128).mean() < 0.01, sheet   # (the light lines between a sheet's designs aren't items)
    blank = arrange.starting_layout(Settings(title="Hi"), "blank")
    assert [it["kind"] for it in blank] == ["title"]


def _arr(img):
    img = img.convertToFormat(QImage.Format.Format_Grayscale8)
    return np.frombuffer(img.constBits(), np.uint8, img.sizeInBytes()).reshape(img.height(), img.bytesPerLine())[:, :img.width()].copy()


# --- drawing ---------------------------------------------------------------------------------------------------
def test_each_item_draws_inside_its_box_and_nothing_else_is_drawn():
    s = _free()
    g = geometry(s)
    img = output.render_image(s)
    area = arrange.layout_area(g, single_page(s))
    for it in LAYOUT:
        assert _ink(img, arrange.item_rect(area, it["box"])) > 0.002, it["kind"]
    gap = arrange.item_rect(area, [0, 0.8, 1, 0.19])           # below everything: blank
    assert _ink(img, gap) == 0
    assert output.render_image(s) == img                        # deterministic


def test_text_wraps_in_the_box_and_japanese_works():
    s = replace(_free(), layout=[{"kind": "text", "box": [0.1, 0.1, 0.3, 0.5], "text": "word " * 40, "size": 12}])
    g = geometry(s)
    img = output.render_image(s)
    area = arrange.layout_area(g, single_page(s))
    box = arrange.item_rect(area, [0.1, 0.1, 0.3, 0.5])
    assert _ink(img, box) > 0.01
    assert _ink(img, arrange.item_rect(area, [0.41, 0.1, 0.5, 0.5])) == 0   # wrapped, never past the box
    ja = replace(s, layout=[{"kind": "text", "box": [0.1, 0.1, 0.3, 0.5], "text": "にほんごのぶんしょう" * 6, "size": 12}])
    assert _ink(output.render_image(ja), arrange.item_rect(area, [0.41, 0.1, 0.5, 0.5])) == 0


def test_svg_and_pdf_draw_a_layout(tmp_path):
    s = _free()
    svg = output.svg_text(s)
    assert "Hello there" in svg or "<path" in svg
    output.write_pdf(str(tmp_path / "a.pdf"), s)
    assert (tmp_path / "a.pdf").stat().st_size > 1000


def test_the_title_and_name_are_items_not_a_band():
    s = replace(_free(), name_line=True, layout=[{"kind": "design", "box": [0, 0, 1, 1], "gen": "mandala"}])
    spec = single_page(s)
    assert spec.layout and not spec.header   # no band: the design fills the page
    assert single_page(replace(s, sheet="one")).header


# --- answers ---------------------------------------------------------------------------------------------------
def test_answers_are_drawn_in_the_same_boxes():
    s = _free()
    g = geometry(s)
    page = single_page(s)
    solved = arrange.solved_items(g, page, s)
    assert [d.gen for d in solved] == ["maze", "sudoku"]
    key = layout_answer_page(page)
    img = output.render_image(s, key)
    area = arrange.layout_area(g, page)
    for it in LAYOUT[1:3]:
        assert _ink(img, arrange.item_rect(area, it["box"])) > 0.01
    # a design with nothing to solve (a mandala) leaves its box empty on the answer page
    pic = replace(s, layout=[{"kind": "design", "box": [0.5, 0.55, 0.5, 0.4], "gen": "mandala"}, LAYOUT[1]])
    assert [d.gen for d in arrange.solved_items(g, single_page(pic), pic)] == ["maze"]
    img = output.render_image(pic, layout_answer_page(single_page(pic)))
    assert _ink(img, arrange.item_rect(area, [0.5, 0.55, 0.5, 0.4])) == 0
    # an item can leave its answer out
    off = replace(s, layout=[{**LAYOUT[1], "answer": False}, LAYOUT[2]])
    assert [d.gen for d in arrange.solved_items(g, single_page(off), off)] == ["sudoku"]


def test_copies_with_answers_get_a_page_of_answers_each():
    from inkapp import jobs
    from inkapp.state import State
    st = State(_free())
    j = jobs.job(st, copies=3, vary=True, answers=True)
    assert j.count == 6 and j.answers == 3


def test_a_booklet_page_can_be_arranged_by_hand():
    s = replace(Settings(gen="maze", seed=3, dpi=40), booklet=True,
                page_list=[{"gen": "sudoku", "seed": 1}, {"gen": "dots", "seed": 2},
                           {"gen": "maze", "seed": 5, "layout": arrange.clean_layout(LAYOUT)},
                           {"gen": "nonogram", "seed": 6}])
    pages = book.book_pages(s)
    kinds = [(p.kind, bool(p.layout)) for p in pages]
    assert kinds == [("cover", False), ("design", False), ("design", False), ("design", True), ("design", False),
                     ("answers", False), ("answers", True), ("answers", False)]
    assert pages[3].gen == "maze" and pages[3].page_no == 3
    assert [d.gen for d in pages[5].items] == ["sudoku", "dots"]
    for p in pages:
        output.render_image(s, p)   # every page draws
    g = geometry(s)
    assert arrange.layout_area(g, pages[3]).h < g.box.h   # above the page number


# --- files -----------------------------------------------------------------------------------------------------
def test_projects_keep_layouts_and_old_projects_open_unchanged(tmp_path):
    from inkapp import project
    from inkapp.state import State
    st = State(_free())
    path = str(tmp_path / "a.inkline")
    project.save(path, st, "7.0.0")
    data = json.load(open(path, encoding="utf-8"))
    assert data["format"] == 2
    assert project.load(path).settings.layout == st.settings.layout
    # an older file (format 1, no layout) opens as it always did
    old = {"app": "Inkline", "format": 1, "version": "6.6.0", "settings": {"gen": "maze", "sheet": "halves"}}
    p = project.from_json(old)
    assert p.settings.sheet == "halves" and p.settings.layout == []
    # without a page arranged by hand, files stay format 1, which every Inkline opens
    plain = State(Settings())
    project.save(path, plain, "7.0.0")
    assert json.load(open(path, encoding="utf-8"))["format"] == 1


def test_templates_keep_layouts_without_names_and_check_them(tmp_path):
    from inkapp import template
    s = replace(_free(), layout=LAYOUT + [{"kind": "design", "box": [0, 0, 0.3, 0.3], "gen": "name", "name_text": "Ana"}])
    data = template.to_json(s, "Mine")
    assert data["format"] == 2
    assert all("name_text" not in it for it in data["settings"]["layout"])
    t = template.from_json(json.loads(json.dumps(data)))
    assert template.apply(Settings(), t).layout == arrange.clean_layout(data["settings"]["layout"])
    for bad in ([{"kind": "ufo", "box": [0, 0, 1, 1]}], [{"kind": "line", "box": [0, 0, 2, 1]}],
                [{"kind": "text", "box": [0, 0, 1, 1], "text": 5}], [{"kind": "line", "box": [0, 0, 1, 1]}] * 13,
                [{"kind": "design", "box": [0, 0, 1, 1], "gen": "nope"}]):
        with pytest.raises(template.TemplateError):
            template.from_json({**data, "settings": {"layout": bad}})
    # a template without a layout applies over an arranged page: the template's page, not the old boxes
    plain = template.from_json(template.to_json(Settings(gen="maze"), "Plain"))
    assert template.apply(_free(), plain).layout == []


def test_mirrored_flips_boxes_left_to_right():
    m = arrange.mirrored([{"kind": "line", "box": [0.1, 0.2, 0.3, 0.4]}])
    assert m[0]["box"] == [0.6, 0.2, 0.3, 0.4]


@pytest.mark.parametrize("lang", ["ar", "he"])
def test_right_to_left_pages_are_drawn_mirrored_and_text_starts_at_the_right(lang):
    """In Arabic and Hebrew an arranged page is drawn mirrored, as page.py draws its own layouts (title on the right,
    the first design on the right), and a text box's start is its right; the layout itself is kept as it is."""
    from inkengine import i18n
    s = replace(_free(), layout=arrange.clean_layout([
        {"kind": "design", "box": [0, 0.1, 0.4, 0.4], "n": 0, "gen": "maze"},
        {"kind": "text", "box": [0, 0.6, 1, 0.1], "text": "ab", "size": 20, "align": "start"}]))
    g = geometry(s)
    area = arrange.layout_area(g, single_page(s))
    left, right = arrange.item_rect(area, [0, 0.1, 0.4, 0.4]), arrange.item_rect(area, [0.6, 0.1, 0.4, 0.4])
    text_left, text_right = arrange.item_rect(area, [0, 0.6, 0.2, 0.1]), arrange.item_rect(area, [0.8, 0.6, 0.2, 0.1])
    img = output.render_image(s)
    assert _ink(img, left) > 0.002 and _ink(img, right) == 0 and _ink(img, text_left) > 0 and _ink(img, text_right) == 0
    i18n.set_language(lang)
    try:
        assert arrange.rtl() and arrange.shown(s.layout) == arrange.mirrored(s.layout)
        img = output.render_image(s)
        assert _ink(img, right) > 0.002 and _ink(img, left) == 0
        assert _ink(img, text_right) > 0 and _ink(img, text_left) == 0
        d = arrange.design_specs(g, single_page(s), s)[0]
        assert d.panel_box.x > g.box.x + g.box.w / 2   # its answer goes where it's drawn
    finally:
        i18n.set_language("en")
    assert not arrange.rtl() and arrange.shown(s.layout) == s.layout


def test_answer_page_for_one_arranged_page():
    from inkengine.page import answer_page
    s = _free()
    key = answer_page([single_page(s)])
    assert key.kind == "answers" and key.layout and not key.header
    assert isinstance(key.items[0], PageSpec)

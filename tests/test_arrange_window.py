"""Arranging a page in the window: Arrange the page, choosing, moving, resizing and snapping boxes on the preview with
the mouse, a finger and the keys, Add, the text box's options, Undo, and a booklet page arranged by hand."""

import pytest
from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from conftest import settle
from helpers import settle_layouts, wait_until
from inkengine import arrange
from inkapp import theme


@pytest.fixture
def win(tmp_path, monkeypatch):
    monkeypatch.setenv("INKLINE_CONFIG_DIR", str(tmp_path))
    QApplication.instance() or QApplication([])
    from inkapp.window import Window
    w = Window("7.0.0", remember=False)
    w.resize(1280, 860)
    w.show()
    settle(w)
    yield w
    if theme.TOUCH["on"]:
        w.set_touch(False, save=False)
    w.close()
    w.deleteLater()
    settle_layouts()


TWO = [{"kind": "design", "box": [0, 0, 0.4, 0.4], "n": 0, "gen": "maze"},
       {"kind": "design", "box": [0.6, 0, 0.4, 0.4], "n": 1, "gen": "sudoku"},
       {"kind": "text", "box": [0, 0.6, 1, 0.1], "text": "Hi", "size": 16, "align": "start", "bold": False}]


def _arranged(w, items=TWO):
    st = w.state
    st.update(gen="maze", sheet="free")
    st.set_layout(arrange.with_page_keys(arrange.clean_layout(items), st.settings))
    st.design_sel = 0
    w._step_name = "Arrange the page"
    w._arranged()
    settle(w)
    w.history.clear()
    from inkapp.window import _Snapshot
    w._last = _Snapshot(st)
    return w.preview.page


def _drag(page, a, b, mods=Qt.KeyboardModifier.NoModifier, steps=4):
    a, b = QPoint(round(a.x()), round(a.y())), QPoint(round(b.x()), round(b.y()))
    QTest.mousePress(page, Qt.MouseButton.LeftButton, mods, a)
    for i in range(1, steps + 1):
        p = a + (b - a) * i / steps
        page.mouseMoveEvent(_move_event(p, mods))
    QTest.mouseRelease(page, Qt.MouseButton.LeftButton, mods, b)


def _move_event(p, mods):
    from PySide6.QtGui import QMouseEvent
    return QMouseEvent(QEvent.Type.MouseMove, QPointF(p), QPointF(p), Qt.MouseButton.NoButton, Qt.MouseButton.LeftButton, mods)


def _area_w(page):
    return page.arranger._area_rect().width()


def test_your_own_layout_starts_from_the_sheet_and_another_sheet_goes_back(win):
    sb = win.sidebar
    win.state.update(title="Hello")
    sb.load()
    win._changed("title")
    sb.sheet.set_value("halves")
    settle(win)
    assert not sb.shown(sb.arrange_opts) and not sb.shown(sb.arrange_btn)   # (Arrange the page: booklet pages)
    before = win.history.count()
    sb.sheet.set_value("free")
    settle(win)
    s = win.state.settings
    assert s.sheet == "free" and [it["kind"] for it in s.layout] == ["title", "design", "design"]
    assert [it["gen"] for it in s.layout[1:]] == ["mandala", "words"]   # the sheet's designs
    assert win.history.count() == before + 1 and win.history.undoText() == "Free layout"
    assert sb.shown(sb.arrange_opts) and sb.shown(sb.sheet_row) and not sb.shown(sb.panel_combos[0][0])
    assert not sb.shown(sb.arrange_stop_row)   # On the sheet goes back
    assert win.preview.page.arranger.items == s.layout   # the preview has the boxes
    sb.sheet.set_value("quarters")
    settle(win)
    assert win.state.settings.sheet == "quarters" and not win.state.arranging and win.state.settings.layout == []
    assert win.preview.page.arranger.items == []
    win.history.undo()
    settle(win)
    assert win.state.settings.sheet == "free" and win.preview.page.arranger.items
    assert sb.sheet.value() == "free"
    win.history.undo()
    settle(win)
    assert win.state.settings.sheet == "halves" and not win.preview.page.arranger.items


def test_click_chooses_a_box_and_design_edits_only_that_one(win):
    page = _arranged(win)
    ar = page.arranger
    QTest.mouseClick(page, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, ar.rect_of(1).center().toPoint())
    settle(win)
    assert ar.sel == 1 and win.state.layout_sel == 1 and win.state.design_sel == 1
    assert win.state.settings.gen == "sudoku" and win.sidebar.gen.value() == "sudoku"   # its options shown
    assert win.history.count() == 0   # choosing isn't an edit
    win.sidebar.gen.set_value("dots")
    settle(win)
    items = win.state.settings.layout
    assert items[1]["gen"] == "dots" and items[0]["gen"] == "maze"
    assert win.history.count() == 1
    QTest.mouseClick(page, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, ar.rect_of(0).center().toPoint())
    settle(win)
    assert win.sidebar.gen.value() == "maze"
    # a click on the empty page lets go
    QTest.mouseClick(page, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier,
                     (ar.rect_of(0).bottomLeft() + QPointF(5, 40)).toPoint())
    assert ar.sel == -1


def test_dragging_moves_a_box_in_one_undo_step(win):
    page = _arranged(win)
    ar = page.arranger
    aw = _area_w(page)
    start = ar.rect_of(0).center()
    _drag(page, start, start + QPointF(aw * 0.1, aw * 0.05), Qt.KeyboardModifier.ShiftModifier, steps=6)
    settle(win)
    x, y, w, h = win.state.settings.layout[0]["box"]
    assert abs(x - 0.1) < 0.01 and y > 0.02 and (w, h) == (0.4, 0.4)
    assert win.history.count() == 1 and win.history.undoText() == "Move box"
    win.history.undo()
    settle(win)
    assert win.state.settings.layout[0]["box"] == [0, 0, 0.4, 0.4]
    assert ar.items[0]["box"] == [0, 0, 0.4, 0.4]   # the preview's boxes too


def test_a_handle_resizes_and_edges_snap_unless_shift(win):
    page = _arranged(win)
    ar = page.arranger
    aw = _area_w(page)
    QTest.mouseClick(page, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, ar.rect_of(0).center().toPoint())
    corner = ar.handle_points(0)["se"]
    _drag(page, corner, corner + QPointF(aw * 0.1, 0), Qt.KeyboardModifier.ShiftModifier)
    settle(win)
    x, y, w, h = win.state.settings.layout[0]["box"]
    assert x == 0 and abs(w - 0.5) < 0.01 and win.history.undoText() == "Resize box"
    win.history.undo()
    settle(win)
    # moved to just short of the first box's right edge: it snaps there exactly
    start = ar.rect_of(1).center()
    _drag(page, start, start - QPointF(aw * 0.197, 0))
    settle(win)
    assert win.state.settings.layout[1]["box"][0] == pytest.approx(0.4, abs=1e-4)
    win.history.undo()
    settle(win)
    _drag(page, start, start - QPointF(aw * 0.197, 0), Qt.KeyboardModifier.ShiftModifier)   # placed freely
    settle(win)
    assert abs(win.state.settings.layout[1]["box"][0] - 0.403) < 0.004
    assert win.state.settings.layout[1]["box"][0] != pytest.approx(0.4, abs=1e-4)


def test_boxes_stay_inside_the_page(win):
    page = _arranged(win)
    ar = page.arranger
    start = ar.rect_of(0).center()
    _drag(page, start, start - QPointF(500, 500))
    settle(win)
    x, y, w, h = win.state.settings.layout[0]["box"]
    assert x == 0 and y == 0
    _drag(page, ar.rect_of(0).center(), start + QPointF(3000, 3000))
    settle(win)
    x, y, w, h = win.state.settings.layout[0]["box"]
    assert x + w <= 1 + 1e-9 and y + h <= 1 + 1e-9


def _key(page, key, mods=Qt.KeyboardModifier.NoModifier):
    QTest.keyClick(page, key, mods)


def test_the_keys_choose_nudge_duplicate_and_delete(win):
    page = _arranged(win)
    ar = page.arranger
    page.setFocus()
    wait_until(page.hasFocus)
    assert page.focusNextPrevChild(True) and ar.sel == 0   # Tab: the first box
    assert page.focusNextPrevChild(True) and ar.sel == 1
    assert page.focusNextPrevChild(False) and ar.sel == 0
    assert "box 1 of 3" in page.accessibleDescription()
    _key(page, Qt.Key.Key_Right)
    _key(page, Qt.Key.Key_Down)
    settle(win)
    x, y, _w, _h = win.state.settings.layout[0]["box"]
    assert x == pytest.approx(arrange.clean_box([1 / 96, 0, 0.4, 0.4])[0]) and y > 0
    assert win.history.count() == 1   # nudges close together are one step
    _key(page, Qt.Key.Key_D, Qt.KeyboardModifier.ControlModifier)
    settle(win)
    items = win.state.settings.layout
    assert len(items) == 4 and items[3]["gen"] == "maze" and items[3]["n"] != items[0]["n"]   # its own design
    assert win.history.undoText() == "Duplicate box"
    _key(page, Qt.Key.Key_Delete)
    settle(win)
    assert len(win.state.settings.layout) == 3 and win.history.undoText() == "Delete box"
    # past the last box, Tab goes on to the next control
    ar.select(2)
    assert not page.focusNextPrevChild(True) or ar.sel == -1


def test_the_arrows_nudge_rather_than_turn_pages_when_a_box_is_chosen(win):
    page = _arranged(win)
    page.setFocus()
    page.arranger.select(0)
    before = win.state.settings.layout[0]["box"]
    QApplication.sendEvent(page, QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Right, Qt.KeyboardModifier.NoModifier))
    assert win.state.settings.layout[0]["box"] != before


def test_add_a_text_box_and_change_it_from_the_options(win):
    page = _arranged(win)
    sb = win.sidebar
    win.add_box("text")
    settle(win)
    items = win.state.settings.layout
    assert len(items) == 4 and items[3]["kind"] == "text" and win.history.undoText() == "Add text box"
    assert page.arranger.sel == 3 and sb.shown(sb.text_box_opts)
    sb.text_box_text.setFocus()
    QTest.keyClicks(sb.text_box_text, " more")
    sb.text_box_size.set_value(24)
    sb.text_box_align.set_value("center")
    sb.text_box_bold.setChecked(True)
    settle(win)
    t = win.state.settings.layout[3]
    assert t["text"].endswith(" more") and t["size"] == 24 and t["align"] == "center" and t["bold"] is True
    win.add_box("design", "dots")
    settle(win)
    assert win.state.settings.layout[4]["gen"] == "dots" and win.state.design_sel == 4
    assert win.sidebar.gen.value() == "dots"
    win.add_box("name")
    settle(win)
    assert win.state.settings.name_line   # a Name line to see
    assert not sb.arrange_add_actions["name"].isEnabled()   # one is enough


def test_typing_a_title_gives_it_a_place(win):
    _arranged(win)
    win.state.update(title="Mine")
    win.sidebar.load()
    win._changed("title")
    settle(win)
    assert any(it["kind"] == "title" for it in win.state.settings.layout)


def test_touch_handles_are_finger_sized_and_a_finger_drags(win):
    page = _arranged(win)
    win.set_touch(True, save=False)
    settle(win)
    ar = page.arranger
    assert ar.hit_size() == theme.TOUCH_TARGET and ar.handle_size() * 2 == theme.TOUCH_TARGET
    c = ar.rect_of(1).center()
    _fingers(page, QEvent.Type.TouchBegin, c)
    for i in range(1, 5):
        _fingers(page, QEvent.Type.TouchUpdate, c + QPointF(0, 20 * i))
    _fingers(page, QEvent.Type.TouchEnd)
    settle(win)
    assert win.state.settings.layout[1]["box"][1] > 0.05 and win.history.count() == 1
    # a long press opens the box's menu
    c = ar.rect_of(1).center()
    _fingers(page, QEvent.Type.TouchBegin, c)
    wait_until(lambda: getattr(win, "_box_menu_shown", None) is not None and win._box_menu_shown.isVisible())
    _fingers(page, QEvent.Type.TouchEnd)
    win._box_menu_shown.close()
    assert win.history.count() == 1   # holding still moved nothing
    # two fingers still pinch the view's zoom (and leave the boxes where they are)
    a, b = QPointF(150, 300), QPointF(250, 300)
    _fingers(page, QEvent.Type.TouchBegin, a, b)
    _fingers(page, QEvent.Type.TouchUpdate, a - QPointF(50, 0), b + QPointF(50, 0))
    _fingers(page, QEvent.Type.TouchEnd)
    assert page.zoomed() and win.history.count() == 1


class _Point:
    def __init__(self, pos, state):
        self._pos, self._state = QPointF(pos), state

    def position(self):
        return self._pos

    def state(self):
        return self._state


class _Touch:
    """What Page.touch reads of a touch event. (QTest's touch events land at the wrong place on a widget nested in a
    window on the offscreen platform; test_zoom delivers real ones to a Page of its own.)"""

    def __init__(self, kind, points):
        self._kind, self._points = kind, points

    def type(self):
        return self._kind

    def points(self):
        return self._points


def _fingers(page, kind, *where):
    from PySide6.QtGui import QEventPoint
    state = {QEvent.Type.TouchBegin: QEventPoint.State.Pressed, QEvent.Type.TouchUpdate: QEventPoint.State.Updated,
             QEvent.Type.TouchEnd: QEventPoint.State.Released}[kind]
    page.touch(_Touch(kind, [_Point(p, state) for p in where]))


def test_a_booklet_page_can_be_arranged(win):
    sb = win.sidebar
    win.state.update(booklet=True)
    sb.load()
    win._changed("booklet")
    win._edit_pages(True)
    settle(win)
    win._select_book_page(1)
    sb.edit_page()
    settle(win)
    assert sb.shown(sb.arrange_btn)
    sb.arrange_btn.click()
    settle(win)
    page = win.state.settings.page_list[1]
    assert page.get("layout") and win.state.arranging
    assert win.preview.page.arranger.items == page["layout"]
    win.add_box("text")
    settle(win)
    assert len(win.state.settings.page_list[1]["layout"]) == len(page["layout"]) + 1
    sb.arrange_stop_btn.click()
    settle(win)
    assert "layout" not in win.state.settings.page_list[1]


def test_a_project_keeps_the_arranged_page(win, tmp_path):
    _arranged(win)
    path = str(tmp_path / "a.inkline")
    win._write_project(path)
    from inkapp import project
    assert project.load(path).settings.layout == win.state.settings.layout

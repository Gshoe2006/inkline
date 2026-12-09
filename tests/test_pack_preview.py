"""Booklet → Worksheet pack → Preview…: the sheets Make would put in the booklet, before anything changes
(inkapp/pack_dialog.py)."""

import time

import pytest
from PySide6.QtWidgets import QApplication, QDialog

from inkapp import pack_dialog
from inkengine import term
from inkengine.page import Settings
from conftest import settle, settle_layouts


def test_the_preview_shows_what_make_makes():
    s = Settings(age="7-9", pack_theme="space")
    seeds = list(range(1, 6))
    made, pages = pack_dialog.sheets(s, seeds, 1)
    assert [p.gen for p in pages] == [d["gen"] for d in term.plan(s, seeds, 1)["page_list"]]
    assert [p.seed for p in pages] == seeds and made.booklet
    s = Settings(pack_theme="spelling", pack_words="cat, hat; sun, fun; big, dig", pack_weeks=3)
    assert term.pages_needed(s, 3) == 15 and term.pages_needed(s, 1) == 5
    assert len(pack_dialog.sheets(s, list(range(15)), 3)[1]) == 15


@pytest.fixture
def win(tmp_path, monkeypatch):
    monkeypatch.setenv("INKLINE_CONFIG_DIR", str(tmp_path))
    from inkapp.window import Window
    w = Window("8.0.0", remember=False)
    w.show()
    settle(w)
    yield w
    w.history.setClean()
    w.close()
    w.deleteLater()


def _drawn(d, seconds=30):
    app, end = QApplication.instance(), time.time() + seconds
    while time.time() < end and any(c.picture.pixmap().isNull() for c in d.cards):
        app.processEvents()
        time.sleep(0.02)
    return all(not c.picture.pixmap().isNull() for c in d.cards)


def test_a_week_is_five_sheets_by_day_and_make_makes_exactly_those(win):
    win.state.update(age="7-9", pack_theme="animals", pack_weeks=1)
    win.sidebar.load()
    before = win.state.settings
    d = pack_dialog.PackPreview(win, 1)
    assert [c.day.text() for c in d.cards] == ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
    assert d.cards[3].sheet.text() == "Word search" and d.cards[3].accessibleName() == "Thursday: Word search"
    assert d.groups[0][0] is None   # one week: no week heading
    assert d.make_btn.text() == "Make a week of worksheets" and d.make_btn.isDefault()
    assert _drawn(d)
    assert win.state.settings == before   # looking changes nothing
    first = list(d.seeds)
    d.again_btn.click()
    assert d.seeds != first and len(d.cards) == 5
    d.make_btn.click()
    settle(win)
    assert d.result() == QDialog.DialogCode.Accepted
    assert [p["seed"] for p in win.state.settings.page_list] == d.seeds
    assert win.history.undoText() == "Make a week of worksheets"
    d.deleteLater()


def test_a_term_shows_each_week_under_its_words(win):
    sb = win.sidebar
    win.state.update(pack_theme="spelling", pack_words="", pack_weeks=3)
    sb.load()
    settle_layouts()
    assert not sb.pack_preview_btn.isEnabled()   # no words yet: nothing to show
    win.state.update(pack_words="cat, hat, mat; sun, fun, run")
    sb.load()
    settle_layouts()
    assert sb.pack_preview_btn.isEnabled()
    d = pack_dialog.PackPreview(win, 3)
    heads = [h.accessibleName() for h, _cards in d.groups]
    assert heads == ["Week 1: cat, hat, mat", "Week 2: sun, fun, run"]   # two weeks of words typed
    assert len(d.cards) == 10 and d.make_btn.text() == "Make 2 weeks of worksheets"
    d.close()
    d.deleteLater()


def test_the_sheets_wrap_in_a_narrow_window(win):
    d = pack_dialog.PackPreview(win, 1)
    d.show()
    d.resize(780, 400)
    settle_layouts()
    wide = d._columns
    d.resize(320, 600)
    settle_layouts()
    assert wide == 5 and 1 <= d._columns < 5
    d.close()
    d.deleteLater()


def test_the_button_opens_the_preview_beside_make(win, monkeypatch):
    sb = win.sidebar
    assert sb.pack_preview_btn.parentWidget() is sb.pack_btn.parentWidget()
    opened = []

    class D:
        def exec(self):
            opened.append(True)

        def result(self):
            return QDialog.DialogCode.Rejected

        def deleteLater(self):
            pass
    monkeypatch.setattr(win, "_pack_dialog", lambda: D())
    sb.pack_preview_btn.click()
    assert opened

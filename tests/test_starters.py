"""Starter templates (File → Starter templates…): the ready-made templates that ship with Inkline."""

import importlib.util
import json
import os
import re
import time

import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtWidgets import QApplication

from inkapp import starters, template
from inkengine import book, i18n
from inkengine.canvas import QtCanvas
from inkengine.page import Settings, draw_page, geometry, single_page
from conftest import settle

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANGUAGES = ["en", "es", "fr", "pt", "de", "it", "nl", "pl", "sv", "ja", "uk", "ru", "zh", "ko", "ar", "he"]


def _wait(cond, seconds=60):
    app = QApplication.instance()
    end = time.time() + seconds
    while time.time() < end:
        app.processEvents()
        if cond():
            return True
        time.sleep(0.01)
    return cond()


def _maker():
    spec = importlib.util.spec_from_file_location("make_starter_templates",
                                                  os.path.join(ROOT, "packaging", "make_starter_templates.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


@pytest.fixture
def english():
    yield
    i18n.set_language("en")


# --- the files -----------------------------------------------------------------------------------------------------
def test_every_starter_is_a_valid_template_with_its_english_name():
    files = sorted(f for f in os.listdir(starters.FOLDER) if f.endswith("." + template.EXT))
    assert files == sorted(f"{k}.{template.EXT}" for k in starters.ORDER)
    assert len(starters.ORDER) >= 10
    assert set(starters.ORDER) == set(starters.STARTER_NAMES) == set(starters.STARTER_DESCRIPTIONS)
    for key in starters.ORDER:
        t = template.load(starters.path(key))   # read as any imported template is: every setting checked
        assert (t.name, t.description) == (starters.STARTER_NAMES[key], starters.STARTER_DESCRIPTIONS[key])
        assert len(t.name) <= template.MAX_NAME and len(t.description) <= template.MAX_DESCRIPTION
        assert t.settings["gen"] and t.settings.get("mode", "make") == "make"
    assert [s.key for s in starters.load_all()] == starters.ORDER


def test_the_files_are_what_the_script_makes():
    assert _maker().stale() == []   # python3 packaging/make_starter_templates.py writes them again


def test_starters_use_the_languages_own_words_and_no_title():
    """No typed words (a word list, sentences, a saying, a title): those would stay English in any language."""
    typed = ("ws_words", "cross_words", "bingo_words", "trace_text", "crypto_text", "draw_text", "memory_words",
             "pack_words", "title", "reward_text")
    for st in starters.load_all():
        pages = [st.template.settings] + list(st.template.settings.get("page_list") or [])
        for p in pages:
            for k in typed:
                assert not p.get(k), (st.key, k)
            for k, own in (("ws_theme", "custom"), ("cross_theme", "custom"), ("bingo_theme", "custom"),
                           ("crypto_source", "custom"), ("draw_source", "custom"), ("memory_kind", "custom")):
                assert p.get(k) != own, (st.key, k)


@pytest.mark.parametrize("lang", LANGUAGES)
def test_every_page_of_every_starter_draws_in_every_language(lang, english):
    i18n.set_language(lang)
    for st in starters.load_all():
        assert re.search(r"\w", st.name) and st.description
        assert lang == "en" or st.name != starters.STARTER_NAMES[st.key], (lang, st.key)   # translated
        s = template.apply(Settings(dpi=24, paper="a4"), st.template)
        pages = book.book_pages(s) if s.booklet else [single_page(s)]
        g = geometry(s)
        for spec in pages:
            img = QImage(g.W, g.H, QImage.Format.Format_RGB32)
            p = QPainter(img)
            draw_page(QtCanvas(p, g.W, g.H), g, spec, s)
            p.end()
        assert len(pages) >= 1


# --- the dialog ----------------------------------------------------------------------------------------------------
@pytest.fixture
def win(tmp_path, monkeypatch):
    monkeypatch.setenv("INKLINE_CONFIG_DIR", str(tmp_path / "config"))
    from inkapp.window import Window
    w = Window("6.5.0", remember=False)
    w.resize(1280, 820)
    w.show()
    settle(w)
    w.msgs = []
    w.status.connect(w.msgs.append)
    yield w
    w.history.setClean()


def _dialog(win):
    from inkapp.template_dialog import StartersDialog
    chosen = []
    d = StartersDialog(win, win.state.settings, chosen.append)
    d.show()
    return d, chosen


def test_file_menu_has_starter_templates_beside_the_others(win):
    file_menu = win.menuBar().actions()[0].menu()
    texts = [a.text() for a in file_menu.actions()]
    assert texts.index("Starter temp&lates…") + 1 == texts.index("&Import template…")


def test_the_dialog_shows_every_starter_and_their_pictures_arrive(win):
    d, _ = _dialog(win)
    assert d.windowTitle() == "Starter templates"
    assert [c.starter.key for c in d.cards] == starters.ORDER
    assert all(c.isVisible() for c in d.cards)
    for c in d.cards:
        assert c.name.text() == c.starter.name and c.description.text() == c.starter.description
        assert c.accessibleName() == c.starter.name
        assert c.height() >= 48   # a finger's height
    assert _wait(lambda: d.thumbs.idle and all(c.picture.pixmap() is not None and not c.picture.pixmap().isNull()
                                               for c in d.cards))
    # a portrait page, as the paper in use
    pm = d.cards[0].picture.pixmap()
    assert pm.height() > pm.width()


def test_two_to_a_row_and_one_on_a_phone(win):
    d, _ = _dialog(win)
    d.resize(640, 640)
    QApplication.processEvents()
    assert d.columns() == 2
    a, b = d.cards[0], d.cards[1]
    assert a.y() == b.y() and b.x() > a.x()
    d.resize(380, 640)
    QApplication.processEvents()
    assert d.columns() == 1
    a, b = d.cards[0], d.cards[1]
    assert b.y() > a.y() and a.x() == b.x()


def test_search_finds_starters_in_this_language_or_english(win, english):
    d, _ = _dialog(win)
    assert d.filter("calendar") == 1
    assert [c.starter.key for c in d.cards if not c.isHidden()] == ["calendar-to-colour"]
    assert d.filter("answer") == 3 and not d.empty.isVisible()
    assert d.filter("zzzz") == 0 and d.empty.isVisible()
    d.filter("")
    assert all(not c.isHidden() for c in d.cards)
    i18n.set_language("fr")
    d2, _ = _dialog(win)
    assert d2.filter("calendrier") == 1 and d2.filter("calendar") == 1


def test_the_keyboard_reaches_and_chooses_a_starter(win):
    from PySide6.QtTest import QTest
    d, chosen = _dialog(win)
    QApplication.processEvents()
    d.search.setFocus()
    QTest.keyClick(d.search, Qt.Key.Key_Down)
    assert QApplication.focusWidget() is d.cards[0]
    QTest.keyClick(d.cards[0], Qt.Key.Key_Right)
    assert QApplication.focusWidget() is d.cards[1]
    QTest.keyClick(d.cards[1], Qt.Key.Key_Return)
    assert [s.key for s in chosen] == [starters.ORDER[1]] and not d.isVisible()


def test_choosing_one_applies_it_in_one_undo_step_keeping_photos_class_set_and_paper(win):
    from inkengine.photo import Photo
    win.state.settings = Settings(**{**win.state.settings.to_dict(), "paper": "a4", "orient": "portrait",
                                     "margin": 0.25, "gen": "maze"})
    photo = Photo(QImage(40, 30, QImage.Format.Format_RGB32))
    win.state.photos = [photo]
    win.schedule()   # an undo step of its own: undoing the starter comes back here
    before = win.state.settings.to_dict()
    d, _ = _dialog(win)
    puzzle = next(c for c in d.cards if c.starter.key == "puzzle-booklet")
    # the window's own handler, as File → Starter templates… connects it
    d.cards[0].clicked.disconnect()
    puzzle.clicked.disconnect()
    puzzle.clicked.connect(lambda: (win.use_starter(puzzle.starter), d.accept()))
    puzzle.click()
    s = win.state.settings
    assert s.booklet and len(s.page_list) == 8 and s.page_list[0]["gen"] == "maze"
    assert (s.paper, s.orient, s.margin) == ("a4", "portrait", 0.25)
    assert win.state.photos == [photo]
    assert win.history.undoText() == "Starter template"
    assert win.msgs[-1] == "Started from “Puzzle booklet”. Undo takes it back."
    win.history.undo()
    assert win.state.settings.to_dict() == before
    win.history.redo()
    assert len(win.state.settings.page_list) == 8


def test_the_class_set_stays(win):
    from inkapp.classset import ClassSet
    win.state.class_set = cs = ClassSet(count=3, names=["Ana", "Ben", "Cy"])
    win.use_starter(next(s for s in starters.load_all() if s.key == "sticker-charts"))
    assert win.state.class_set is cs and win.state.settings.gen == "reward"


def test_a_damaged_starter_is_left_out(monkeypatch, tmp_path):
    for key in starters.ORDER[:2]:
        (tmp_path / f"{key}.{template.EXT}").write_text(json.dumps(template.to_json(Settings(), "x")), encoding="utf-8")
    (tmp_path / f"{starters.ORDER[1]}.{template.EXT}").write_text("{not json", encoding="utf-8")
    monkeypatch.setattr(starters, "FOLDER", str(tmp_path))
    assert [s.key for s in starters.load_all()] == starters.ORDER[:1]


@pytest.mark.parametrize("name", ["light", "dark"])
def test_the_dialog_follows_the_theme(win, name):
    from inkapp import theme
    theme.CHOSEN["name"] = name
    try:
        theme.apply(QApplication.instance())
        sheet = QApplication.instance().styleSheet()
        assert "QToolButton#galleryItem" in sheet and "QLabel#starterName" in sheet
        d, _ = _dialog(win)
        assert d.cards[0].objectName() == "galleryItem" and d.cards[0].picture.objectName() == "pageThumb"
    finally:
        theme.CHOSEN["name"] = "light"
        theme.apply(QApplication.instance())


# --- the packages --------------------------------------------------------------------------------------------------
def _read(*parts):
    return open(os.path.join(ROOT, *parts), encoding="utf-8").read()


def test_the_starters_ship_in_every_package():
    assert "'inkapp', 'templates'" in _read("packaging", "windows", "build.py")
    assert "inkapp/templates" in _read("packaging", "windows", "build.py")
    assert "inkapp/templates" in _read("packaging", "macos", "build.py")
    for script in (("packaging", "arch", "PKGBUILD"), ("packaging", "stores", "make_manifests.py")):
        assert "-o -name '*.inklinetemplate'" in _read(*script), script   # installs inkapp's files by extension
    exts = re.search(r'DATA_EXTS = "([^"]+)"', _read("packaging", "android", "deploy.py")).group(1).split(",")
    assert "inklinetemplate" in exts   # Android packs the data files by extension
    # these copy the whole inkapp folder, the starters with it
    for script in (("packaging", "debian", "build-deb.sh"), ("packaging", "rpm", "build-rpm.sh"),
                   ("packaging", "appimage", "build-appimage.sh"), ("packaging", "flatpak", "io.github.gshoe2006.Inkline.yml"),
                   ("snap", "snapcraft.yaml")):
        assert "cp -r inkengine inkapp" in _read(*script), script
    assert 'PKGS="inkengine inkapp"' in _read("packaging", "build.sh")


def test_the_android_app_folder_has_the_starters():
    import shutil
    spec = importlib.util.spec_from_file_location("android_build", os.path.join(ROOT, "packaging", "android", "build.py"))
    b = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(b)
    app = b.stage("x86_64")
    try:
        for key in starters.ORDER:
            assert os.path.exists(os.path.join(app, "inkapp", "templates", f"{key}.{template.EXT}")), key
    finally:
        shutil.rmtree(os.path.join(ROOT, "build", "android"), ignore_errors=True)

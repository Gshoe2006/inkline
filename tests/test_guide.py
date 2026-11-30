"""Help → User guide: the pages in every language, their links, the on-screen names they mention, the window that
shows them, and the packages that carry them."""

import ast
import json
import os
import re

import pytest
from PySide6.QtWidgets import QApplication

from helpers import settle_layouts, wait_preview
from inkapp import guide, theme
from inkengine import i18n

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANGS = [c for c in i18n.LANGUAGES if c != "en"]
TRANSLATED = ["es", "fr", "pt", "de", "it", "nl", "pl", "sv", "ja", "uk", "ru", "zh", "ko", "ar", "he"]   # the languages the guide was written in (others fall back)


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


# --- the pages ---------------------------------------------------------------------------------------------------

def test_every_page_is_in_english_and_nothing_else_is_there():
    files = sorted(f[:-3] for f in os.listdir(os.path.join(guide.HELP, "en")) if f.endswith(".md"))
    assert files == sorted(guide.PAGES)
    for page in guide.PAGES:
        text = guide.page_text(page, "en")
        assert text.startswith("# "), page
        words = len(re.findall(r"\w+", text))
        assert 100 <= words <= 700, (page, words)   # short pages, one task each


@pytest.mark.parametrize("code", TRANSLATED)
def test_every_page_is_translated_with_the_same_shape(code):
    folder = os.path.join(guide.HELP, code)
    assert sorted(f[:-3] for f in os.listdir(folder) if f.endswith(".md")) == sorted(guide.PAGES)
    for page in guide.PAGES:
        en, text = guide.page_text(page, "en"), guide.page_text(page, code)
        assert text != en, (code, page)
        # the same links, in the same order, and the same number of headings
        assert guide.links(text) == guide.links(en), (code, page)
        heads = lambda t: [len(m) for m in re.findall(r"^(#+) ", t, re.M)]
        assert heads(text) == heads(en), (code, page)


def test_a_page_not_translated_falls_back_to_english(tmp_path, monkeypatch):
    (tmp_path / "en").mkdir()
    (tmp_path / "xx").mkdir()
    (tmp_path / "en" / "index.md").write_text("# Guide\n", encoding="utf-8")
    (tmp_path / "en" / "printing.md").write_text("# Printing\n", encoding="utf-8")
    (tmp_path / "xx" / "index.md").write_text("# Guía\n", encoding="utf-8")
    monkeypatch.setattr(guide, "HELP", str(tmp_path))
    assert guide.title(guide.page_text("index", "xx")) == "Guía"
    assert guide.title(guide.page_text("printing", "xx")) == "Printing"
    assert guide.page_text("nothing", "xx") == ""


@pytest.mark.parametrize("code", ["en"] + TRANSLATED)
def test_every_link_goes_to_a_page(code):
    for page in guide.PAGES:
        for href in guide.links(guide.page_text(page, code)):
            assert guide.resolve(href) is not None, (code, page, href)
            assert guide.page_path(guide.resolve(href)[0], code), (code, page, href)


def test_the_contents_page_links_every_other_page():
    linked = {guide.resolve(h)[0] for h in guide.links(guide.page_text("index", "en"))}
    assert linked == set(guide.PAGES) - {"index"}


def test_links_resolve():
    assert guide.resolve("printing.md") == ("printing", "")
    assert guide.resolve("printing.md#paper") == ("printing", "paper")
    assert guide.resolve("https://example.org/") is None
    assert guide.resolve("nowhere.md") is None


# --- the names on screen -----------------------------------------------------------------------------------------

def _variants(text):
    """The ways a page may name an on-screen string: as it is, without its keyboard letter, the shortcut after a tab,
    a closing …, or what follows a ( or a colon. A Japanese menu's keyboard letter, ファイル(&F), goes with its brackets."""
    text = re.sub(r"\(&\w\)", "", text)
    text = re.sub(r"&(?=\w)", "", text.split("\t")[0].replace("&&", "\0")).replace("\0", "&")
    text = text.replace("\xa0", " ")   # French puts a no-break space before : and ?
    out = {text, text.rstrip("…").rstrip()}
    for sep in (" (", ": ", " : "):
        if sep in text:
            out.add(text.split(sep)[0].strip())
    return out


def _source_strings():
    found = set()
    for folder in ("inkapp", "inkengine"):
        for base, _dirs, files in os.walk(os.path.join(ROOT, folder)):
            for f in files:
                if f.endswith(".py"):
                    for node in ast.walk(ast.parse(read(base, f))):
                        if isinstance(node, ast.Constant) and isinstance(node.value, str):
                            found |= _variants(node.value)
    return found


def bold_names(text):
    """The on-screen names a page writes in bold, a menu path (File → Save project) as each of its parts."""
    return [part.replace("\xa0", " ").strip() for b in re.findall(r"\*\*(.+?)\*\*", text) for part in b.split(" → ")]


def test_every_name_in_bold_is_on_screen():
    """A name the English guide puts in bold is a string in Inkline's code: a menu, a control, an option."""
    strings = _source_strings()
    missing = sorted({(page, n) for page in guide.PAGES for n in bold_names(guide.page_text(page, "en"))
                      if n not in strings})
    assert missing == []


@pytest.mark.parametrize("code", TRANSLATED)
def test_every_name_in_bold_is_on_screen_in_that_language(code):
    """A translated page names the controls as that language's window does."""
    names = set()
    for value in json.loads(read("inkengine", "locale", f"{code}.json")).values():
        names |= _variants(value)
    english = _source_strings()
    missing = sorted({(page, n) for page in guide.PAGES for n in bold_names(guide.page_text(page, code))
                      if n not in names and not (n in english and not re.search(r"[a-z]{3}", n.lower()) or
                                                 n in ("PDF", "PNG", "SVG", "Bingo", "Sudoku", "Kakuro", "Mandala"))})
    assert missing == []


@pytest.mark.parametrize("code", ["en"] + TRANSLATED)
def test_presets_and_patterns_are_named_exactly_as_their_lists_show_them(code):
    """"Presets → Start fresh (defaults)", whole (a name cut short at its bracket passes the check above), and each
    pattern by the short name the Pattern list shows, not its longer description (that is the entry's tooltip)."""
    from inkapp.sidebar import GEN_OPTIONS
    from inkapp.state import BUILTIN_PRESETS
    from inkengine.patterns import NAMES
    cat = {} if code == "en" else json.loads(read("inkengine", "locale", f"{code}.json"))
    t = lambda s: cat.get(s, s)
    presets = {t(n) for n in BUILTIN_PRESETS}
    wrong = []
    for page in guide.PAGES:
        for b in re.findall(r"\*\*(.+?)\*\*", guide.page_text(page, code)):
            parts = [p.replace("\xa0", " ").strip() for p in b.split(" → ")]
            if len(parts) == 2 and parts[0] == t("Presets") and parts[1] not in presets:
                wrong.append((page, b))
    for b in bold_names(guide.page_text("patterns", code)):
        for g, long in GEN_OPTIONS:
            if b in {t(long), t(long).split(" (")[0]} and b != t(NAMES[g]):
                wrong.append(("patterns", b, t(NAMES[g])))
    assert wrong == []


def test_a_name_that_isnt_there_is_caught():
    assert "Print or save only" in _source_strings() and "Print or save everything" not in _source_strings()
    assert bold_names("Use **File → Save project** and **Copies**.") == ["File", "Save project", "Copies"]


# --- search ------------------------------------------------------------------------------------------------------

def test_search_finds_pages_by_their_words():
    assert guide.search("") == guide.PAGES
    found = guide.search("margin", "en")
    assert "printing" in found and "troubleshooting" in found and "photos" not in found
    assert guide.search("teacher's book", "en")[:1] == ["booklets-and-worksheet-packs"] or \
        "class-sets-and-copies" in guide.search("teacher's book", "en")
    assert guide.search("zzzz nothing here", "en") == []


def test_search_ignores_accents_and_finds_english_words_in_another_language():
    assert "printing" in guide.search("marge", "fr") and "printing" in guide.search("MARGE", "fr")
    assert "printing" in guide.search("margin", "fr")          # the English page, behind the French one
    assert "printing" in guide.search("impresion", "es")       # impresión, without its accent


# --- the window --------------------------------------------------------------------------------------------------

@pytest.fixture
def win(tmp_path, monkeypatch):
    monkeypatch.setenv("INKLINE_CONFIG_DIR", str(tmp_path))
    from inkapp.window import Window
    w = Window("6.4.0", remember=False)
    w.resize(1280, 820)
    w.show()
    wait_preview(w)   # the first preview drawn: its result lays the window out again
    yield w
    w.set_touch(False, save=False)
    theme.TOUCH["on"] = False


def _actions(w):
    return {a.text().split("\t")[0].replace("&", ""): a for m in w.menuBar().actions() for a in m.menu().actions()}


def test_help_user_guide_opens_the_contents(win):
    _actions(win)["User guide"].trigger()
    g = win._guide
    assert g.isVisible() and g.page == "index" and g.windowTitle() == "Inkline user guide"
    assert g.contents.count() == len(guide.PAGES) and g.contents.currentItem().text() == "Inkline user guide"
    assert "Getting started" in g.view.toPlainText()
    assert g.view.objectName() == "helpPage" and g.contents.objectName() == "helpContents"


@pytest.mark.parametrize("rail, page", sorted(guide.CONTEXT.items()))
def test_f1_opens_the_page_for_whats_shown(win, rail, page):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    win.sidebar.show_page(rail)
    win.activateWindow()
    QTest.keyClick(win, Qt.Key.Key_F1)
    settle_layouts()
    assert win._guide.page == page
    assert win._guide.view.toPlainText().startswith(guide.title(guide.page_text(page)))


def test_f1_is_listed_with_the_shortcuts(win):
    from inkapp.shortcuts import all_rows
    rows = dict(r for _t, rows in all_rows(win) for r in rows)
    assert rows["User guide"] == "F1"


def test_links_back_and_forward(win):
    g = win.show_guide("index")
    assert not g.back_btn.isEnabled() and not g.forward_btn.isEnabled()
    g._link(__import__("PySide6.QtCore", fromlist=["QUrl"]).QUrl("printing.md"))
    assert g.page == "printing" and g.contents.currentItem().data(0x0100) == "printing"
    g.open_page("posters")
    assert g.back_btn.isEnabled()
    g.go_back()
    assert g.page == "printing" and g.forward_btn.isEnabled()
    g.go_back()
    assert g.page == "index"
    g.go_forward()
    g.go_forward()
    assert g.page == "posters" and not g.forward_btn.isEnabled()
    g.contents.setCurrentRow(guide.PAGES.index("troubleshooting"))
    assert g.page == "troubleshooting"


def test_web_links_open_in_the_browser(win, monkeypatch):
    from PySide6.QtCore import QUrl
    from inkapp import guide as module
    opened = []
    monkeypatch.setattr(module.QDesktopServices, "openUrl", lambda url: opened.append(url.toString()))
    g = win.show_guide("index")
    g._link(QUrl("https://github.com/Gshoe2006/inkline"))
    assert opened == ["https://github.com/Gshoe2006/inkline"] and g.page == "index"


def test_search_filters_the_contents(win):
    g = win.show_guide("index")
    g.search.setText("teacher's book")
    shown = [g.contents.item(i).data(0x0100) for i in range(g.contents.count()) if not g.contents.item(i).isHidden()]
    assert "class-sets-and-copies" in shown and "photos" not in shown and g.empty.isHidden()
    g.search.returnPressed.emit()
    assert g.page == shown[0] and g.view.textCursor().hasSelection()   # the word found on the page
    g.search.setText("zzzz")
    assert all(g.contents.item(i).isHidden() for i in range(g.contents.count())) and not g.empty.isHidden()
    g.search.clear()
    assert not any(g.contents.item(i).isHidden() for i in range(g.contents.count()))


def test_one_guide_window_beside_inklines(win):
    g = win.show_guide("index")
    assert not g.isModal() and win.show_guide("printing") is g and g.page == "printing"


def test_the_guide_is_in_the_language_chosen(win):
    i18n.set_language("fr")
    try:
        g = guide.GuideDialog(win)
        g.open_page("printing")
        assert g.contents.item(0).text() == guide.title(guide.page_text("index", "fr")) != "Inkline user guide"
        assert g.view.toPlainText().startswith("Impression")
    finally:
        i18n.set_language("en")


def test_on_a_phone_the_guide_fills_the_window_in_one_column(win):
    from PySide6.QtCore import Qt
    win.set_touch(True, save=False)
    win.resize(420, 820)
    settle_layouts()
    g = win.show_guide("index")
    assert g.split.orientation() == Qt.Orientation.Vertical and g.geometry() == win.geometry()
    win.resize(1280, 820)
    settle_layouts()
    win.set_touch(False, save=False)
    win.show_guide("index")
    assert g.split.orientation() == Qt.Orientation.Horizontal


def test_the_guide_follows_touch_and_the_windows_width_while_open(win):
    """Open in the wide layout, the guide goes to one column when touch is switched on at phone width, and back beside
    the page when the window widens or touch is switched off, without being opened again."""
    from PySide6.QtCore import Qt
    g = win.show_guide("printing")
    assert g.split.orientation() == Qt.Orientation.Horizontal
    win.resize(420, 820)
    settle_layouts()
    assert g.split.orientation() == Qt.Orientation.Horizontal     # the desktop: a narrow window keeps two columns
    win.set_touch(True, save=False)
    settle_layouts()
    assert g.split.orientation() == Qt.Orientation.Vertical and g.geometry() == win.geometry()
    win.resize(400, 700)                                         # one column, another size: still filling it
    settle_layouts()
    assert g.geometry() == win.geometry()
    win.resize(1280, 820)                                        # a tablet's width: beside the page again
    settle_layouts()
    assert g.split.orientation() == Qt.Orientation.Horizontal and g.width() < win.width()
    win.resize(420, 820)
    settle_layouts()
    assert g.split.orientation() == Qt.Orientation.Vertical
    win.set_touch(False, save=False)                             # touch off: two columns
    settle_layouts()
    assert g.split.orientation() == Qt.Orientation.Horizontal and g.page == "printing"


@pytest.mark.parametrize("touch", [False, True])
def test_the_contents_rows_are_a_fingers_height_with_touch(win, touch):
    win.set_touch(touch, save=False)
    settle_layouts()
    g = win.show_guide("index")
    settle_layouts()
    margin = 4   # under each row (the stylesheet's margin-bottom), not part of the row's box
    rows = [g.contents.visualItemRect(g.contents.item(i)).height() - margin for i in range(g.contents.count())]
    if touch:
        assert min(rows) >= theme.TOUCH_TARGET, rows
    else:
        assert 28 <= min(rows) < theme.TOUCH_TARGET, rows   # roomier than a dense list, smaller than a finger's


@pytest.mark.parametrize("name", ["light", "dark", "contrast"])
def test_no_page_found_says_so_where_the_list_was(win, name):
    """As All patterns: the empty list goes, and the hint takes its place at the top under the search box, in the
    hint's colour (High contrast's too)."""
    from PySide6.QtCore import Qt
    win.set_theme(name)
    g = win.show_guide("index")
    g.search.setText("zzzz")
    settle_layouts()
    assert g.contents.isHidden() and g.empty.isVisible()
    top = g.empty.mapTo(g, g.empty.rect().topLeft()).y()
    assert top - (g.search.mapTo(g, g.search.rect().bottomLeft()).y()) < 40   # right under the search box
    assert g.empty.alignment() & Qt.AlignmentFlag.AlignTop   # its text at the top of the room the list had
    assert g.empty.palette().color(g.empty.foregroundRole()).name() == theme.THEMES[name].muted.lower()
    g.search.clear()
    settle_layouts()
    assert g.contents.isVisible() and g.empty.isHidden()


def test_back_and_forward_tooltips_name_this_computers_keys(win):
    from PySide6.QtGui import QKeySequence
    g = win.show_guide("index")
    for b, std, word in ((g.back_btn, QKeySequence.StandardKey.Back, "Back"),
                         (g.forward_btn, QKeySequence.StandardKey.Forward, "Forward")):
        key = QKeySequence.keyBindings(std)[0].toString(QKeySequence.SequenceFormat.NativeText).replace("Left", "←").replace("Right", "→")
        assert b.toolTip() == f"{word} ({key})"
        assert "Left" not in b.toolTip() and "Right" not in b.toolTip()   # arrows, as the guide writes them
    i18n.set_language("de")
    try:
        g = guide.GuideDialog(win)
        key = QKeySequence.keyBindings(QKeySequence.StandardKey.Back)[0].toString(QKeySequence.SequenceFormat.NativeText).replace("Left", "←").replace("Right", "→")
        assert g.back_btn.toolTip() == f"Zurück ({key})"
    finally:
        i18n.set_language("en")


@pytest.mark.parametrize("name", ["light", "dark", "contrast"])
def test_the_guide_follows_the_theme(win, name):
    win.set_theme(name)
    g = win.show_guide("printing")
    t = theme.THEMES[name]
    assert f"QTextBrowser#whatsNew, QTextBrowser#helpPage {{ background: {t.panel}" in QApplication.instance().styleSheet()
    assert g.view.palette().color(g.view.palette().ColorRole.Text).name() == t.ink.lower()


def test_every_control_has_a_name_for_a_screen_reader(win):
    g = win.show_guide("index")
    for w in (g.back_btn, g.forward_btn, g.search, g.contents, g.view):
        assert w.accessibleName(), w


# --- headings, pictures and each section's "?" -------------------------------------------------------------------

PICTURE_BUDGET = 60 * 1024        # bytes, each (packaging/screenshots.py's GUIDE_BUDGET)
PICTURES_BUDGET = 16 * 200 * 1024  # bytes, every language's together: about 200 KB for each of the 16


def test_headings_are_named_by_their_english_slug():
    assert guide.slug("Your printer's edges") == "your-printers-edges"
    assert guide.anchors("printing")[:3] == ["printing", "paper", "your-printers-edges"]
    for page in guide.PAGES:
        names = guide.anchors(page)
        assert len(names) == len(set(names)), page   # each heading can be told apart


@pytest.mark.parametrize("code", ["en"] + TRANSLATED)
def test_every_picture_is_there_in_that_language_and_small(code):
    """The same pictures at the same places in every language, each in that language's own folder (its window's
    words), each under the budget, drawn at twice the pixels (even sizes)."""
    from PySide6.QtGui import QImage
    for page in guide.PAGES:
        names = guide.images(guide.page_text(page, code))
        assert names == guide.images(guide.page_text(page, "en")), (code, page)
        for name in names:
            path = os.path.join(guide.HELP, code, *name.split("/"))
            assert name.startswith("img/") and name.endswith(".png") and os.path.isfile(path), (code, page, name)
            assert guide.image_path(name, code) == path
            assert os.path.getsize(path) <= PICTURE_BUDGET, (code, name, os.path.getsize(path))
            img = QImage(path)
            assert not img.isNull() and img.width() % 2 == 0 and img.height() % 2 == 0, (code, name)
            assert img.width() // guide.PICTURE_SCALE <= 420, (code, name)   # a narrow part of the window


def test_every_picture_is_used_and_all_of_them_are_modest():
    total = 0
    for code in ["en"] + TRANSLATED:
        folder = os.path.join(guide.HELP, code, "img")
        used = {n for page in guide.PAGES for n in guide.images(guide.page_text(page, code))}
        files = {f"img/{f}" for f in os.listdir(folder)}
        assert files == used, code   # no picture left behind when a page stops using it
        total += sum(os.path.getsize(os.path.join(folder, f)) for f in os.listdir(folder))
    assert total <= PICTURES_BUDGET, total


def test_a_picture_not_made_for_a_language_is_the_english_one(tmp_path, monkeypatch):
    for code in ("en", "xx"):
        (tmp_path / code / "img").mkdir(parents=True)
    (tmp_path / "en" / "img" / "rail.png").write_bytes(b"png")
    monkeypatch.setattr(guide, "HELP", str(tmp_path))
    assert guide.image_path("img/rail.png", "xx") == str(tmp_path / "en" / "img" / "rail.png")
    assert guide.image_path("../en/img/rail.png", "xx") is None and guide.image_path("img/none.png", "xx") is None


def _picture_formats(view):
    doc, out = view.document(), []
    block = doc.begin()
    while block.isValid():
        it = block.begin()
        while not it.atEnd():
            fmt = it.fragment().charFormat()
            if fmt.isImageFormat():
                out.append(fmt.toImageFormat())
            it += 1
        block = block.next()
    return out


def test_pictures_are_shown_at_half_their_pixels_and_never_wider_than_the_page(win):
    g = win.show_guide("getting-started")
    QApplication.processEvents()
    pics = _picture_formats(g.view)
    assert [p.name() for p in pics] == guide.images(guide.page_text("getting-started"))
    rail = g.view.picture("img/rail.png")
    assert not rail.isNull() and rail.devicePixelRatio() == guide.PICTURE_SCALE
    assert pics[0].width() == rail.width() / guide.PICTURE_SCALE   # narrow: its own size
    g.resize(360, 600)   # narrower than the gallery's picture
    g.split.setSizes([80, 280])
    QApplication.processEvents()
    room = g.view.viewport().width()
    for p in _picture_formats(g.view):
        img = g.view.picture(p.name())
        assert p.width() <= room and abs(p.height() / p.width() - img.height() / img.width()) < 0.02, p.name()
    g.set_one_column(False)


def test_a_link_to_a_heading_scrolls_there_in_any_language(win):
    g = win.show_guide("index")
    g.resize(820, 400)
    from PySide6.QtCore import QUrl
    g._link(QUrl("printing.md#the-printer-test-page"))
    QApplication.processEvents()
    assert g.page == "printing" and g.anchor == "the-printer-test-page"
    assert g.view.verticalScrollBar().value() > 0
    i18n.set_language("fr")
    try:
        f = guide.GuideDialog(win)
        f.resize(820, 400)
        f.open_page("printing", "the-printer-test-page")
        QApplication.processEvents()
        assert f.view.verticalScrollBar().value() > 0
        top = f.view.cursorForPosition(f.view.viewport().rect().topLeft() + __import__("PySide6.QtCore", fromlist=["QPoint"]).QPoint(10, 10))
        assert "test" in top.block().text().lower()   # « La page de test de l'imprimante »
        f.close()
    finally:
        i18n.set_language("en")


# each section's "?" and where it opens the guide (a heading's slug, or "" for the page's top)
HELP_FOR = {"Design": ("patterns", ""), "Worksheet pack": ("booklets-and-worksheet-packs", "a-week-of-worksheets"),
            "Booklet": ("booklets-and-worksheet-packs", ""), "Photo": ("photos", ""),
            "Page text": ("getting-started", "your-first-page"), "Poster": ("posters", ""),
            "Paper": ("printing", "paper"), "Copies and names": ("class-sets-and-copies", ""),
            "Presets": ("projects-and-presets", "presets")}


def test_every_section_has_a_help_button_to_its_page_and_heading(win):
    from inkapp.layout import Fold
    folds = {f.title: f for f in win.sidebar.findChildren(Fold)}
    assert set(folds) | {"Presets"} == set(HELP_FOR)
    buttons = {b.accessibleName(): b for b in win.sidebar.help_buttons}
    assert set(buttons) == {f"Help: {s}" for s in HELP_FOR}
    for section, (page, anchor) in HELP_FOR.items():
        b = buttons[f"Help: {section}"]
        assert (b.page, b.anchor) == (page, anchor) and (not anchor or anchor in guide.anchors(page)), section
        assert b.text() == "?" and b.toolTip() == "Read about this in the user guide"
        b.click()
        QApplication.processEvents()
        assert win._guide.page == page and win._guide.anchor == anchor, section
    win._guide.close()


def test_a_help_button_opens_the_heading_in_view(win):
    folds = {f.title: f for f in win.sidebar.findChildren(__import__("inkapp.layout", fromlist=["Fold"]).Fold)}
    win.sidebar.show_page("print")
    folds["Paper"].help.click()
    g = win._guide
    g.resize(820, 300)
    g.open_page("printing", "paper")
    QApplication.processEvents()
    top = g.view.cursorForPosition(g.view.viewport().rect().topLeft() + __import__("PySide6.QtCore", fromlist=["QPoint"]).QPoint(10, 10))
    assert top.block().text() == "Paper"


def test_help_buttons_sit_at_their_headings_right_and_follow_tab_after_them(win):
    from PySide6.QtCore import Qt
    for f in [f for f in win.sidebar.findChildren(__import__("inkapp.layout", fromlist=["Fold"]).Fold)]:
        assert f.help.focusPolicy() == Qt.FocusPolicy.TabFocus   # as the heading: the keyboard's, not a click's
        assert f.head.nextInFocusChain() is f.help, f.title
    win.sidebar.show_page("print")
    QApplication.processEvents()
    paper = win.sidebar.folds["paper"]
    head, helper = paper.head, paper.help
    assert helper.geometry().left() >= head.geometry().right()
    assert abs(helper.geometry().center().y() - head.geometry().center().y()) <= 2


@pytest.mark.parametrize("name", ["light", "dark", "contrast"])
def test_help_buttons_are_small_and_a_fingers_size_with_touch(win, name):
    win.set_theme(name)
    win.sidebar.show_page("print")
    QApplication.processEvents()
    b = win.sidebar.folds["paper"].help
    assert 16 <= b.width() <= 24 and b.height() == b.width()
    assert f"QToolButton#sectionHelp {{ background: transparent; border: 1px solid {theme.THEMES[name].line}" in \
        QApplication.instance().styleSheet()
    win.set_touch(True, save=False)
    QApplication.processEvents()
    assert b.width() >= theme.TOUCH_TARGET and b.height() >= theme.TOUCH_TARGET
    win.set_touch(False, save=False)


def test_help_buttons_with_the_desktops_style(win):
    theme.remember_desktop(QApplication.instance())
    win.sidebar.show_page("print")
    try:
        theme.use_desktop(QApplication.instance(), True)
        QApplication.processEvents()
        b = win.sidebar.folds["paper"].help
        assert b.autoRaise() and b.isVisible() and b.width() >= 16
        b.click()
        assert win._guide.page == "printing"
    finally:
        theme.use_desktop(QApplication.instance(), False)


def test_help_buttons_are_named_in_the_language(win):
    from inkapp.layout import Fold, HelpButton
    i18n.set_language("de")
    try:
        f = Fold("Paper", guide=("printing", "paper"))
        assert f.help.accessibleName() == "Hilfe: Papier" and f.help.toolTip() == "Mehr dazu im Benutzerhandbuch"
        assert HelpButton("Vorlagen", "projects-and-presets").accessibleName() == "Hilfe: Vorlagen"
    finally:
        i18n.set_language("en")


def test_the_pictures_come_out_the_same_each_time(tmp_path):
    """packaging/screenshots.py guide makes the same picture twice, byte for byte; with Inkline's font (Inter), the
    one in the guide."""
    import subprocess
    import sys
    from PySide6.QtGui import QFontDatabase, QImage
    outs = []
    for run in ("a", "b"):
        out = tmp_path / run
        subprocess.run([sys.executable, os.path.join(ROOT, "packaging", "screenshots.py"), "guide", "en", "rail",
                        "presets", "--out", str(out)], check=True, capture_output=True, timeout=300)
        outs.append({n: (out / "en" / "img" / n).read_bytes() for n in ("rail.png", "presets.png")})
    assert outs[0] == outs[1]
    if "Inter" in QFontDatabase.families():
        for n in ("rail.png", "presets.png"):
            made, kept = QImage(str(tmp_path / "a" / "en" / "img" / n)), QImage(os.path.join(guide.HELP, "en", "img", n))
            assert made.size() == kept.size(), n


# --- the review site and the packages ----------------------------------------------------------------------------

def test_each_translated_page_is_on_the_review_sheet_and_needs_review():
    import sys
    sys.path.insert(0, os.path.join(ROOT, "packaging"))
    sys.path.insert(0, os.path.join(ROOT, "packaging", "translations"))
    import review
    import translation_sheet
    rows = {where: (en, text) for where, en, text in translation_sheet.rows("de")}
    for page in guide.PAGES:
        en, text = rows[f"help: {page}"]
        assert en == guide.page_text(page, "en") and text == guide.page_text(page, "de")
    marks = review.load()
    for code in TRANSLATED:
        for page in guide.PAGES:
            assert f"@help: {page}" in marks["needs_review"][code] or f"@help: {page}" in marks["reviewed"][code]
    assert "inkapp/help/**" in read(".github", "workflows", "translations-site.yml")


def test_the_guide_ships_in_every_package():
    assert "'inkapp', 'help'" in read("packaging", "windows", "build.py")
    assert "inkapp/help" in read("packaging", "windows", "build.py")
    assert "inkapp/help" in read("packaging", "macos", "build.py")
    for script in (("packaging", "arch", "PKGBUILD"), ("packaging", "stores", "make_manifests.py")):
        assert "-o -name '*.md'" in read(*script), script   # installs inkapp's files by extension
        assert "-o -name '*.png'" in read(*script), script  # the guide's pictures
    # these copy the whole inkapp folder, the guide with it
    assert "cp -r inkengine inkapp" in read("packaging", "debian", "build-deb.sh")
    assert "cp -r inkengine inkapp" in read("packaging", "rpm", "build-rpm.sh")
    assert "cp -r inkengine inkapp" in read("packaging", "appimage", "build-appimage.sh")
    assert "cp -r inkengine inkapp" in read("packaging", "flatpak", "io.github.gshoe2006.Inkline.yml")
    assert 'cp -r inkengine inkapp' in read("snap", "snapcraft.yaml")
    assert 'PKGS="inkengine inkapp"' in read("packaging", "build.sh")   # the .run
    assert '"$TMP/inkapp"' in read("packaging", "installer-stub.sh")
    exts = re.search(r'DATA_EXTS = "([^"]+)"', read("packaging", "android", "deploy.py")).group(1).split(",")
    assert "md" in exts and "png" in exts   # Android packs the data files by extension: the pages and pictures


def test_the_android_app_folder_has_the_guide():
    import importlib.util
    import shutil
    spec = importlib.util.spec_from_file_location("android_build", os.path.join(ROOT, "packaging", "android", "build.py"))
    build = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build)
    app = build.stage("x86_64")
    try:
        for code in ["en"] + TRANSLATED:
            assert os.path.exists(os.path.join(app, "inkapp", "help", code, "index.md")), code
            assert os.path.exists(os.path.join(app, "inkapp", "help", code, "img", "rail.png")), code
    finally:
        shutil.rmtree(os.path.join(ROOT, "build", "android"), ignore_errors=True)

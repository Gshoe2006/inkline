"""View → Use my desktop's style: the desktop's own look instead of Inkline's, where this copy can load it."""

import pytest
from PySide6.QtWidgets import QApplication, QLabel

from helpers import settle_layouts
from inkapp import config, theme


@pytest.fixture
def desktop(monkeypatch):
    """As if Qt had found a desktop style (Qt's own "Windows" style stands in for Breeze here)."""
    monkeypatch.setattr(theme, "PLAIN", set())
    monkeypatch.setitem(theme.DESKTOP, "style", "Windows")
    monkeypatch.setitem(theme.DESKTOP, "palette", None)
    monkeypatch.setitem(theme.DESKTOP, "on", False)
    yield
    theme.DESKTOP["on"] = False
    theme.apply(QApplication.instance(), dark=False)


@pytest.fixture
def win(tmp_path, monkeypatch):
    monkeypatch.setenv("INKLINE_CONFIG_DIR", str(tmp_path))
    QApplication.instance() or QApplication([])

    def make(remember=True):
        from inkapp.window import Window
        w = Window("4.7.0", remember=remember)
        w.show()
        made.append(w)
        return w
    made = []
    yield make
    for w in made:
        w.close()
        w.deleteLater()


def test_switching_to_the_desktops_style_and_back(desktop, win):
    app = QApplication.instance()
    theme.apply(app, dark=False)
    w = win()
    assert app.styleSheet() and w.act_desktop.isEnabled() and not w.act_desktop.isChecked()
    w.act_desktop.trigger()
    assert w.act_desktop.isChecked() and app.styleSheet() == "" and app.style().name().lower() == "windows"
    assert w.sidebar.status.text() == "Using your desktop's style (Windows)."
    assert config.read("preferences.json") == {"desktop_style": True}       # remembered for the next start
    w.act_desktop.trigger()
    assert app.styleSheet()                                                  # Inkline's own look again
    assert config.read("preferences.json") == {"desktop_style": False}


def test_switching_light_and_dark_keeps_the_desktops_style(desktop):
    app = QApplication.instance()
    theme.use_desktop(app, True)
    theme.apply(app, dark=True)                                              # as follow_system does
    assert app.styleSheet() == "" and app.style().name().lower() == "windows"


def test_unavailable_where_this_copy_cant_load_the_desktops_style(win, monkeypatch):
    monkeypatch.setitem(theme.DESKTOP, "style", "fusion")                   # a bundled Qt finds only Fusion
    assert theme.desktop_style_name() == ""
    w = win()
    assert not w.act_desktop.isEnabled() and "brings its own Qt" in w.act_desktop.toolTip()


def test_a_window_that_remembers_nothing_saves_no_preference(desktop, win, tmp_path):
    w = win(remember=False)
    w.act_desktop.trigger()
    assert not (tmp_path / "preferences.json").exists()


def test_a_style_with_wider_controls_widens_the_sidebar_instead_of_cutting_them_off(desktop, win):
    from PySide6.QtCore import QSize
    from PySide6.QtWidgets import QProxyStyle, QStyle, QStyleFactory

    class Wide(QProxyStyle):   # like Breeze: roomier buttons and drop-downs than Inkline's
        def sizeFromContents(self, ct, opt, size, w=None):
            s = super().sizeFromContents(ct, opt, size, w)
            if ct in (QStyle.ContentsType.CT_PushButton, QStyle.ContentsType.CT_ComboBox):
                return QSize(s.width() + 90, s.height())
            return s
    app = QApplication.instance()
    theme.apply(app, dark=False)
    w = win()
    sb = w.sidebar
    sb.reveal(sb.class_list_row)   # a page with buttons side by side (a saved list and Delete)
    settle_layouts()
    assert sb.width() == theme.SIDEBAR_WIDTH
    w.act_desktop.trigger()
    app.setStyle(Wide(QStyleFactory.create("Fusion")))
    settle_layouts()
    sc = sb._scroll
    assert theme.SIDEBAR_WIDTH < sb.width() <= theme.MAX_SIDEBAR_WIDTH
    assert sc.widget().width() <= sc.viewport().width()                     # nothing runs past the right edge
    w.act_desktop.trigger()                                                  # Inkline's look: its own width again
    settle_layouts()
    assert sb.width() == theme.SIDEBAR_WIDTH


def test_every_menu_button_writes_its_arrow_once_in_either_look(desktop, win):
    """A button that opens a menu (Add, Start again, Word lists, a phone's Menu) ends its text in "  ▾", as Presets
    does, and no style draws its own arrow beside it: the desktop's style showed two."""
    from PySide6.QtWidgets import QAbstractButton
    from inkapp.layout import MenuButton
    from inkapp.widgets import menu_indicator_shown
    app = QApplication.instance()
    w = win(remember=False)
    w.sidebar.build_all()
    phone_menu = MenuButton([])
    for on in (False, True):
        theme.use_desktop(app, on)
        settle_layouts()
        buttons = [b for b in w.findChildren(QAbstractButton) if getattr(b, "menu", lambda: None)() is not None
                   and not b.objectName().startswith("qt_")]   # not the menu bar's own » for menus out of room
        buttons.append(phone_menu)
        assert len(buttons) >= 4, buttons   # Add, Start again, the word lists' and the phone's Menu
        for b in buttons:
            assert b.text().endswith("  ▾") and b.accessibleName() and "▾" not in b.accessibleName(), b.text()
            assert not menu_indicator_shown(b), b.text()
            assert b.sizeHint().width() >= b.fontMetrics().horizontalAdvance(b.text()), b.text()
    names = {b.accessibleName() for b in buttons}
    assert {"Add", "Start again", "Word lists"} <= names


def test_the_menu_arrow_is_drawn_not_typed(desktop, win):
    """The ▾ ending a menu button's text is painted as a triangle: Android's fonts have no ▾, so a phone showed a box
    after "Menu" (7.1.0). The text keeps it (for its size and the tests); what's drawn as text is a space."""
    from PySide6.QtGui import QImage, QPainter
    from PySide6.QtWidgets import QStyleOptionButton
    from inkapp.layout import MenuButton, Popup
    from inkapp.widgets import MenuPushButton, paint_with_arrow
    QApplication.instance()
    seen = []
    b = MenuPushButton("Add")
    b.resize(140, 36)
    img = QImage(140, 36, QImage.Format.Format_ARGB32)
    img.fill(0)
    p = QPainter(img)
    paint_with_arrow(b, p, b._option(), lambda opt: seen.append(opt.text))
    p.end()
    assert seen and "▾" not in seen[0] and seen[0].startswith("Add")   # the style never draws the character
    assert any(img.pixelColor(x, y).alpha() for x in range(140) for y in range(36))   # but the triangle is there
    for button in (MenuButton([]), Popup("Presets", QLabel("x")), MenuPushButton("Word lists")):
        button.resize(button.sizeHint())
        assert not button.grab().isNull() and button.text().endswith("  ▾")

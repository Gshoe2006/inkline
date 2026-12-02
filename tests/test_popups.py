"""On a phone, popups stay inside Inkline's window: File → Quit opened under Android's navigation buttons (7.1.0),
because Qt places a popup within the whole screen."""

from PySide6.QtCore import QPoint, QRect
from PySide6.QtWidgets import QApplication, QMenu, QWidget

from helpers import wait_until
from inkapp import popups


def test_only_phones_and_tablets_need_it():
    assert popups.needed("android") and popups.needed("ios")
    assert not popups.needed("linux") and not popups.needed("win32") and not popups.needed("darwin")
    assert popups.install(QApplication.instance() or QApplication([]), platform="linux") is None


def test_fit_moves_a_popup_up_and_left_and_shrinks_one_too_big():
    win = QRect(0, 100, 400, 600)   # the window, below a status bar
    assert popups.fit(QRect(50, 500, 200, 300), win) == QRect(50, 400, 200, 300)    # past the bottom: up
    assert popups.fit(QRect(300, 200, 200, 100), win) == QRect(200, 200, 200, 100)  # past the right: left
    assert popups.fit(QRect(10, 50, 100, 100), win) == QRect(10, 100, 100, 100)     # over the status bar: down
    assert popups.fit(QRect(0, 0, 500, 900), win) == win                            # bigger: the window
    assert popups.fit(QRect(20, 150, 100, 100), win) == QRect(20, 150, 100, 100)    # inside: as it was


def test_a_menu_opened_near_the_bottom_stays_in_the_window():
    app = QApplication.instance() or QApplication([])
    keeper = popups.install(app, platform="android")
    try:
        win = QWidget()
        win.setGeometry(100, 100, 400, 500)
        win.show()
        wait_until(win.isVisible)
        menu = QMenu(win)
        for i in range(8):
            menu.addAction(f"Item {i}")
        sub = menu.addMenu("More")
        for i in range(8):
            sub.addAction(f"Sub item {i}")
        bounds = QRect(win.mapToGlobal(QPoint(0, 0)), win.size())
        menu.popup(QPoint(bounds.left() + 50, bounds.bottom() - 20))   # Qt would run it past the window's bottom
        wait_until(menu.isVisible)
        assert bounds.contains(menu.geometry()), (menu.geometry(), bounds)
        menu.close()
        win.close()
    finally:
        app.removeEventFilter(keeper)

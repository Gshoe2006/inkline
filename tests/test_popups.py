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


def test_the_safe_area_is_left_clear():
    """Android 15 and later draw the window under the status bar and navigation buttons: popups keep to what the window's
    safe area margins leave (a menu fitted to the whole window still ran under the buttons)."""
    from PySide6.QtCore import QMargins
    app = QApplication.instance() or QApplication([])
    win = QWidget()
    win.setGeometry(0, 0, 400, 800)
    win.show()
    wait_until(win.isVisible)

    class Handle:   # (the offscreen platform reports no safe area)
        def safeAreaMargins(self):
            return QMargins(0, 60, 0, 90)
    win.windowHandle = lambda: Handle()
    top_left = win.mapToGlobal(QPoint(0, 0))
    assert popups.safe_bounds(win) == QRect(top_left.x(), top_left.y() + 60, 400, 800 - 60 - 90)
    win.close()


def test_back_closes_the_open_menu_and_stays_in_inkline():
    """Back with a menu (and its submenu) open closes them and is taken, so it doesn't leave Inkline (one press with a
    menu open closed Inkline on a phone, 7.1.0); with nothing open, it's left for Android, as before."""
    from PySide6.QtCore import QEvent, Qt
    from PySide6.QtGui import QKeyEvent
    app = QApplication.instance() or QApplication([])
    keeper = popups.install(app, platform="android")
    try:
        win = QWidget()
        win.setGeometry(100, 100, 400, 500)
        win.show()
        wait_until(win.isVisible)
        menu = QMenu(win)
        menu.addAction("Item")
        menu.popup(win.mapToGlobal(QPoint(20, 20)))
        wait_until(menu.isVisible)
        press = QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Back, Qt.KeyboardModifier.NoModifier)
        release = QKeyEvent(QEvent.Type.KeyRelease, Qt.Key.Key_Back, Qt.KeyboardModifier.NoModifier)
        assert keeper.eventFilter(menu, press) is True
        assert menu.isVisible()   # not closed while Back is handled: Android waits for that (Inkline stopped responding)
        wait_until(lambda: not menu.isVisible())
        assert keeper.eventFilter(menu, release) is True                  # its release taken too
        assert keeper.eventFilter(win, press) is False                    # nothing open: Android's, as before
        assert keeper.eventFilter(win, release) is False
        win.close()
    finally:
        app.removeEventFilter(keeper)


def test_back_cancels_an_open_dialog():
    from PySide6.QtWidgets import QDialog
    app = QApplication.instance() or QApplication([])
    d = QDialog()
    d.setModal(True)
    d.show()
    wait_until(d.isVisible)
    assert popups.back(app) is True
    wait_until(lambda: not d.isVisible())
    assert d.result() == QDialog.DialogCode.Rejected


def test_a_dialog_sized_for_a_desktop_fits_the_phone():
    """About was 560 wide on a 384-wide phone, cut off on the right (7.1.0): dialogs fit the window as they open."""
    from PySide6.QtWidgets import QDialog, QMainWindow
    app = QApplication.instance() or QApplication([])
    keeper = popups.install(app, platform="android")
    try:
        win = QMainWindow()
        win.setGeometry(0, 0, 384, 832)
        win.show()
        wait_until(win.isVisible)
        d = QDialog(win)
        d.setMinimumWidth(500)
        d.resize(560, 560)
        d.show()
        wait_until(d.isVisible)
        bounds = QRect(win.mapToGlobal(QPoint(0, 0)), win.size())
        assert d.width() <= 384 and bounds.contains(d.frameGeometry().intersected(d.geometry())), d.geometry()
        d.close()
        win.close()
    finally:
        app.removeEventFilter(keeper)


def test_a_finger_scrolls_text_and_dialogs_but_not_the_options_or_rows_dragged_to_reorder():
    """About and the guide couldn't be scrolled with a finger (7.1.0): their views take a touch scroller; the main
    window's options (sliders dragged sideways) and lists whose rows are dragged (booklet pages) don't."""
    from PySide6.QtWidgets import QDialog, QListWidget, QMainWindow, QScrollArea, QScroller, QTextBrowser, QVBoxLayout
    QApplication.instance() or QApplication([])
    d = QDialog()
    lay = QVBoxLayout(d)
    text, area, rows = QTextBrowser(), QScrollArea(), QListWidget()
    rows.setDragEnabled(True)
    for w in (text, area, rows):
        lay.addWidget(w)
    assert popups.touch_scrolling(text) and popups.touch_scrolling(area)
    assert QScroller.hasScroller(text.viewport()) and QScroller.hasScroller(area.viewport())
    assert not popups.touch_scrolling(rows)                              # its rows are dragged to reorder
    assert not popups.touch_scrolling(text)                              # once is enough
    main = QMainWindow()
    options = QScrollArea()
    main.setCentralWidget(options)
    assert not popups.touch_scrolling(options)                           # the main window's options: as before

"""Popups (menus and their submenus, drop-down lists, the toolbar's panels) on a phone or tablet: kept inside
Inkline's window, and closed by Android's Back button (back()).

Qt places a popup within the whole screen, but on Android the screen's bottom edge is under the system's navigation
buttons and its top under the status bar: File → Quit opened under Android's navigation buttons, where it couldn't be
tapped (7.1.0). Android 15 and later draw the window under them too (edge to edge); what they leave clear is the
window's safe area. So each popup is moved, when it's shown, to lie inside that: up when it would run past its bottom,
left when past its right edge, and no taller or wider than it.
"""

import sys

from PySide6.QtCore import QEvent, QObject, QRect, Qt
from PySide6.QtWidgets import QWidget


def needed(platform=None):
    """Whether popups need keeping in the window: on Android and iOS, whose system bars sit over the screen's edges."""
    return (platform or sys.platform) in ("android", "ios")


def window_of(popup):
    """The ordinary window a popup belongs to (a submenu's parent is a menu, itself a popup), or None."""
    w = popup.parentWidget()
    while w is not None:
        top = w.window()
        if top.windowType() != Qt.WindowType.Popup:
            return top
        w = top.parentWidget()
    return None


def fit(geometry, bounds):
    """geometry (a QRect, in screen coordinates) moved, and shrunk if it must be, to lie inside bounds."""
    g = QRect(geometry)
    g.setWidth(min(g.width(), bounds.width()))
    g.setHeight(min(g.height(), bounds.height()))
    if g.bottom() > bounds.bottom():
        g.moveBottom(bounds.bottom())
    if g.right() > bounds.right():
        g.moveRight(bounds.right())
    if g.top() < bounds.top():
        g.moveTop(bounds.top())
    if g.left() < bounds.left():
        g.moveLeft(bounds.left())
    return g


def back(app=None):
    """Android's Back button (or gesture): closes the open popup (a menu, with its submenus), cancels the open dialog or
    skips the first-start tour. Returns whether there was one; if not, Back does what Android does with it (leaves
    Inkline), as before. A menu didn't take Back itself, so one press with a menu open closed Inkline (7.1.0).

    The closing happens just after, not while Back is being handled: Android waits for Qt to say whether it took the
    key, and anything that waits in between (skipping the tour opens the question about updates) left Inkline not
    responding."""
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication, QDialog
    app = app or QApplication.instance()
    if app.activePopupWidget() is not None:
        def close_popups():
            popup = app.activePopupWidget()
            while popup is not None:   # (each submenu is a popup of its own)
                popup.close()
                popup = app.activePopupWidget()
        QTimer.singleShot(0, close_popups)
        return True
    dialog = app.activeModalWidget()
    if isinstance(dialog, QDialog):
        QTimer.singleShot(0, dialog.reject)
        return True
    for top in app.topLevelWidgets():   # the first-start tour (it floats over the window): skipped, as Escape does
        tour = getattr(top, "_tour", None)
        if tour is not None and tour.isVisible():
            QTimer.singleShot(0, tour.finish)
            return True
    return False


class KeepPopupsInWindow(QObject):
    """An application-wide event filter: as each popup is shown, fit() it into its window; and Back closes it."""

    ate_back = False   # (Back's release goes to Android, which leaves Inkline, unless it's taken too)

    def eventFilter(self, obj, event):
        kind = event.type()
        if kind in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease) and event.key() == Qt.Key.Key_Back:
            if kind == QEvent.Type.KeyPress and not event.isAutoRepeat():
                self.ate_back = back()
                return self.ate_back
            if kind == QEvent.Type.KeyRelease and self.ate_back:
                self.ate_back = False
                return True
            return self.ate_back
        if event.type() == QEvent.Type.Show and isinstance(obj, QWidget):
            if obj.isWindow() and obj.windowType() in (Qt.WindowType.Popup, Qt.WindowType.Dialog):
                self._keep_in_window(obj)
            touch_scrolling(obj)
        return False

    def _keep_in_window(self, obj):
        """A popup or dialog fitted into its window's safe area (About, sized for a desktop, ran off a phone)."""
        top = window_of(obj) or main_window()
        if top is None or not top.isVisible() or top is obj:
            return
        bounds = safe_bounds(top)
        if obj.windowType() == Qt.WindowType.Dialog:   # its desktop minimum size mustn't keep it wider than the phone
            obj.setMinimumSize(min(obj.minimumWidth(), bounds.width()), min(obj.minimumHeight(), bounds.height()))
        g = fit(obj.geometry(), bounds)
        if not self.said:   # once, in Android's log: what the window and its safe area are
            print(f"inkline: popups kept in {bounds.getRect()} (window {top.geometry().getRect()})")
            self.said = True
        if g != obj.geometry():
            obj.setGeometry(g)

    said = False


def main_window():
    """Inkline's main window (a dialog opened without a parent belongs to it), or None."""
    from PySide6.QtWidgets import QApplication, QMainWindow
    return next((w for w in QApplication.topLevelWidgets() if isinstance(w, QMainWindow) and w.isVisible()), None)


def touch_scrolling(widget):
    """A finger scrolls a scrolling area (a text view, a list, a scroll area) as on any phone: on Android a drag comes
    to Qt as a mouse drag, which moves no scroll bar, so About and the guide couldn't be scrolled (7.1.0). Not in a
    list whose rows are dragged to reorder them (booklet pages, photos): there a drag moves the row, as before."""
    from PySide6.QtWidgets import QAbstractItemView, QAbstractScrollArea, QDialog, QScroller, QTextEdit
    if not isinstance(widget, QAbstractScrollArea) or widget.property("inklineTouchScroll"):
        return False
    if isinstance(widget, QAbstractItemView) and widget.dragEnabled():
        return False
    # text to read anywhere, and anything that scrolls in a dialog; not the main window's options, whose sliders a
    # finger drags sideways (and which scroll as they did)
    if not (isinstance(widget, QTextEdit) and widget.isReadOnly()) and not isinstance(widget.window(), QDialog):
        return False
    widget.setProperty("inklineTouchScroll", True)
    QScroller.grabGesture(widget.viewport(), QScroller.ScrollerGestureType.LeftMouseButtonGesture)
    return True


def safe_bounds(top):
    """Where a popup may go, in screen coordinates: the window less its safe area margins. Android 15 and later draw
    the window under the status bar and the navigation buttons (edge to edge), and the safe area is what they leave."""
    bounds = QRect(top.mapToGlobal(top.rect().topLeft()), top.size())
    handle = top.windowHandle()
    margins = handle.safeAreaMargins() if handle is not None and hasattr(handle, "safeAreaMargins") else None
    return bounds.marginsRemoved(margins) if margins is not None else bounds


def install(app, platform=None):
    """Keep popups in the window, where needed() (kept on the app, so it lives as long as the app). Returns it, or
    None."""
    if not needed(platform):
        return None
    app._keep_popups = KeepPopupsInWindow(app)
    app.installEventFilter(app._keep_popups)
    return app._keep_popups

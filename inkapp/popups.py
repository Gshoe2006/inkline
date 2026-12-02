"""Popups (menus and their submenus, drop-down lists, the toolbar's panels) kept inside Inkline's window on a phone or
tablet.

Qt places a popup within the whole screen, but on Android the screen's bottom edge is under the system's navigation
buttons and its top under the status bar: File → Quit opened under Android's navigation buttons, where it couldn't be
tapped (7.1.0). Inkline's own window already stays clear of them, so each popup is moved, when it's shown, to lie
inside that window: up when it would run past its bottom, left when past its right edge, and no taller or wider than
the window.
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


class KeepPopupsInWindow(QObject):
    """An application-wide event filter: as each popup is shown, fit() it into its window."""

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.Show and isinstance(obj, QWidget) and obj.isWindow() and \
                obj.windowType() == Qt.WindowType.Popup:
            top = window_of(obj)
            if top is not None and top.isVisible():
                bounds = QRect(top.mapToGlobal(top.rect().topLeft()), top.size())
                g = fit(obj.geometry(), bounds)
                if g != obj.geometry():
                    obj.setGeometry(g)
        return False


def install(app, platform=None):
    """Keep popups in the window, where needed() (kept on the app, so it lives as long as the app). Returns it, or
    None."""
    if not needed(platform):
        return None
    app._keep_popups = KeepPopupsInWindow(app)
    app.installEventFilter(app._keep_popups)
    return app._keep_popups

import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# One QApplication for the whole run: the engine only needs a QGuiApplication, but the window tests
# need widgets, and Qt allows one application object per process.
from PySide6.QtWidgets import QApplication  # noqa: E402

_APP = QApplication.instance() or QApplication([])

from inkapp import gcguard  # noqa: E402

gcguard.install(_APP)   # as the app does: garbage collected on this thread, never in a worker thread

import pytest  # noqa: E402
from PySide6.QtWidgets import QMessageBox  # noqa: E402


@pytest.fixture(autouse=True)
def _no_modal_questions(monkeypatch):
    """A question box ("Save changes?") would wait forever offscreen: tests that close a window with unsaved work
    get "Don't save". Tests about the question patch it themselves."""
    monkeypatch.setattr(QMessageBox, "exec", lambda _box: QMessageBox.StandardButton.Discard)


@pytest.fixture(autouse=True)
def _no_windows_left():
    """After each test, close and delete every window it opened. Left alive, they pile up through the run, and
    every restyle or palette change repolishes them all: the late tests in a run got minutes slower."""
    yield
    from PySide6.QtCore import QEvent
    for w in _APP.topLevelWidgets():
        w.close()
        w.deleteLater()
    _APP.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
    _APP.processEvents()
    gcguard.collect()   # what the closed windows left in cycles, freed here, on the UI thread


# the shared waits (tests/helpers.py); settle is imported from here by older tests: ``from conftest import settle``
from helpers import settle, settle_layouts, spin, wait_until  # noqa: E402,F401


@pytest.fixture(params=[None, "DejaVu Sans"])
def ui_font(request):
    """The window in Inkline's own font, then in DejaVu Sans (what CI's Ubuntu has: wider), for layouts that must
    fit either way."""
    from PySide6.QtGui import QFontDatabase
    from inkapp import theme
    family = request.param
    if family and family not in QFontDatabase.families():
        pytest.skip(f"{family} isn't installed")
    before = list(theme.FONT_UI)
    if family:
        theme.FONT_UI[:] = [family]
    theme.apply(_APP)
    yield family
    theme.FONT_UI[:] = before
    theme.apply(_APP)

"""Waiting in window tests: for what is awaited, not for a length of time.

A timed wait passes on a quiet machine and fails on a busy CI runner: each nested box lays itself out in its own event
pass, a preview or a thumbnail is drawn on a worker thread and reaches the window as a queued signal, and a 0.15 s spin
can end before either has happened. So a test waits for the thing itself:

    settle_layouts()             every pending layout done (sizeHint and geometry are final) - no clock involved
    wait_until(cond, timeout)    events processed until cond() holds; a clear failure, naming cond, if it never does
    poll(cond, timeout)          the same, returning whether it held (for "this must not happen within N s")
    wait_preview(win)            the preview drawn and shown
    settle(win)                  the preview drawn and shown, and the recovery copy written
    wait_idle(win)               all of that, and the booklet's thumbnails and any save or print finished
    wait_thumbs(thumbnails)      a thumbs.Thumbnails with nothing drawing or waiting, its pictures delivered
    wait_icons(buttons)          at least one (or all) of the buttons showing its picture
    wait_job(win)                a save or print finished
    wait_status(win, text)       the status line saying text ("" for a message that went)
    spin(seconds)                a deliberate timed wait (a timer the test is about), ending settled

Timeouts are generous: they only bound a failure, and a passing test returns as soon as its condition holds.
Import with ``from helpers import ...`` (pytest puts tests/ on the path, as for ``from conftest import settle``).
"""

import inspect
import time

from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QApplication

TIMEOUT = 30   # s: long enough for a loaded two-core runner; only reached when something is really wrong


def settle_layouts(rounds=32):
    """Every pending layout done. Each nested box lays itself out in its own event pass (and a 0 ms single-shot, as
    the sidebar's fit_width, waits for the next pass), so one processEvents() leaves the outer boxes measuring the
    old contents: the sidebar's column read 810 px, not 714, now and then on CI. Not timed: the same work on any
    machine."""
    for _ in range(rounds):
        QApplication.sendPostedEvents(None, QEvent.Type.LayoutRequest.value)
        QApplication.processEvents()


def _describe(condition):
    """The condition's source line, for the failure message ("waited 30 s for: win.preview_settled")."""
    try:
        src = inspect.getsource(condition).strip()
    except (OSError, TypeError):
        return getattr(condition, "__name__", repr(condition))
    if "lambda" in src:
        src = src[src.index("lambda"):]
        src = src.split(":", 1)[1].strip() if ":" in src else src
    return src[:200]


def poll(condition, timeout=TIMEOUT, interval=0.005):
    """Process events until condition() is true or the time is up; return its last value. For a wait whose failure the
    test asserts itself, or for "this must not happen within N s" (assert not poll(..., timeout=1))."""
    end = time.monotonic() + timeout
    while True:
        QApplication.processEvents()
        value = condition()
        if value or time.monotonic() >= end:
            return value
        time.sleep(interval)


def wait_until(condition, timeout=TIMEOUT, message=None, settled=True):
    """Process events until condition() is true, then let the layouts settle (settled=False: not); return its value.
    Raise AssertionError naming the condition if it isn't true within timeout seconds."""
    value = poll(condition, timeout)
    if not value:
        raise AssertionError(f"waited {timeout:g} s for: {message or _describe(condition)}")
    if settled:
        settle_layouts()
    return value


def spin(seconds=0.3):
    """A deliberate timed wait (for a timer the test is about, or to show nothing more happens), then every layout
    done. Not for waiting on a render, a thumbnail or a layout: wait for that itself."""
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        QApplication.processEvents()
        time.sleep(0.01)
    settle_layouts()


def wait_preview(win, timeout=TIMEOUT):
    """Every preview asked for drawn and shown (the result reaches the window after the worker is idle)."""
    wait_until(lambda: win.preview_settled, timeout, "the preview to be drawn and shown")


def settle(win, timeout=TIMEOUT):
    """The preview drawn and shown, and the recovery copy written."""
    def done():
        keeper = getattr(win, "keeper", None)
        return win.preview_settled and (keeper is None or keeper.idle)
    wait_until(done, timeout, "the window to settle (preview drawn, recovery copy written)")


def wait_keeper(win, timeout=TIMEOUT):
    """The recovery copy written (or nothing to write)."""
    wait_until(lambda: win.keeper.idle, timeout, "the recovery copy to be written")


def wait_thumbs(thumbnails, timeout=TIMEOUT):
    """A thumbs.Thumbnails with nothing drawing or waiting, and its last pictures delivered (each comes as a queued
    signal from the worker: settling afterwards hands it over)."""
    wait_until(lambda: thumbnails.idle, timeout, "the thumbnails to be drawn")


def wait_icons(buttons, timeout=TIMEOUT, every=False):
    """At least one of the buttons (every=True: each of them) showing its picture."""
    buttons = list(buttons)
    test = all if every else any
    wait_until(lambda: test(not b.icon().isNull() for b in buttons), timeout,
               f"{'every' if every else 'a'} button's picture to arrive")


def wait_job(win, timeout=TIMEOUT):
    """A save or print finished (or cancelled)."""
    wait_until(lambda: not win._busy_saving, timeout, "the save or print to finish")


def wait_idle(win, timeout=TIMEOUT):
    """Nothing left going on in the window: the preview drawn, the recovery copy written, the booklet's thumbnails
    drawn and any save or print finished."""
    def done():
        keeper = getattr(win, "keeper", None)
        thumbs = getattr(getattr(win, "sidebar", None), "thumbs", None)
        return (win.preview_settled and (keeper is None or keeper.idle) and (thumbs is None or thumbs.idle)
                and not getattr(win, "_busy_saving", False))
    wait_until(done, timeout, "the window to be idle")


def wait_status(win, text, timeout=TIMEOUT):
    """The status line saying text: "" for a message that has gone (its timer runs for STATUS_SECONDS or more)."""
    wait_until(lambda: win.sidebar.status.text() == text, timeout, f"the status line to say {text!r}")

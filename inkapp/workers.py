"""The threads that draw off the UI thread (the preview, saving and printing, thumbnails, the gallery), kept track of
so that quitting can wait for them.

Python stops a thread that is still running when the program exits, and stopping one in the middle of Qt's drawing
aborts the process ("terminate called without an active exception", or a crash) on Python 3.12, which the Windows
build and the AppImage use: closing Inkline while a photo was being converted did that about one time in six. So when
the window has closed, finish() tells the workers to take no new work and waits a few seconds for what they are
drawing. If a drawing is still going after that, the process ends straight away (os._exit) rather than being torn
down around it; by then the settings and the recovery copy have been dealt with by the window's closeEvent.
"""
import atexit
import os
import sys
import threading
import time
import weakref

WAIT = 5.0   # seconds to let a drawing finish when Inkline quits

closing = threading.Event()   # set when Inkline quits: the workers take no new work
_threads = weakref.WeakSet()
_lock = threading.Lock()


def start(target):
    """Run target on a new daemon thread that quitting waits for."""
    t = threading.Thread(target=target, daemon=True)
    with _lock:
        _threads.add(t)
    t.start()
    return t


def running():
    with _lock:
        return [t for t in _threads if t.is_alive()]


def wait(timeout=WAIT):
    """Stop taking new work and wait up to timeout seconds for the drawing threads: True when none is left."""
    closing.set()
    end = time.monotonic() + timeout
    for t in running():
        t.join(max(0.0, end - time.monotonic()))
    return not running()


def finish(code, timeout=WAIT):
    """After the event loop has ended: exit with code once the drawing threads have finished, or at once (skipping
    Python's teardown, after its exit handlers) if one is still drawing after timeout seconds."""
    if wait(timeout):
        sys.exit(code)
    atexit._run_exitfuncs()   # (the toolbar's arrow pictures, removed as at a normal exit)
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.flush()
        except Exception:   # noqa: BLE001 — a closed or missing stream (a windowed app has none)
            pass
    os._exit(code)

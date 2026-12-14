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


_finished = []   # the targets of threads that have ended, to be let go on the UI thread (release)


def start(target):
    """Run target on a new daemon thread that quitting waits for (a drawing: see finish)."""
    t = thread(target, start=False)
    with _lock:
        _threads.add(t)
    t.start()
    return t


def thread(target, start=True):
    """A daemon thread for target that quitting doesn't wait for (a download, an update check). When it ends, the
    thread keeps no reference to target: release() drops it on the UI thread, since it may be the last one to a Qt
    object (a closed widget's Thumbnails through its bound _loop, a closed dialog's client through a closure), which
    must not be freed on a worker."""
    box = [target]
    del target

    def run():
        fn = box.pop()   # (the thread's only reference: none is left in a closure)
        try:
            fn()
        finally:
            with _lock:   # handed over and dropped under the lock, so release() can't run between the two
                _finished.append(fn)
                del fn
    t = threading.Thread(target=run, daemon=True)
    if start:
        t.start()
    return t


def release():
    """On the UI thread: let go of the targets of threads that have ended (gcguard.collect calls this)."""
    with _lock:
        done = _finished[:]
        _finished.clear()
    del done   # (here, outside the lock: freeing a Qt object can run Python code)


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

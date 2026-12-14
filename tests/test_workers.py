"""Quitting waits for the threads that draw (inkapp/workers.py): Python stopping one in the middle of Qt's drawing at
exit aborts the process on Python 3.12 (closing Inkline while a photo was being converted did, about one time in six).
"""
import os
import subprocess
import sys
import textwrap
import threading
import time

import pytest

from inkapp import workers
from inkapp.render import Renderer
from inkapp.thumbs import Thumbnails

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture
def quitting():
    """workers.closing is set for the test and cleared after it (the other tests run in this process)."""
    yield
    workers.closing.clear()


def test_wait_lets_a_drawing_finish_and_gives_up_after_its_time(quitting):
    go = threading.Event()
    t = workers.start(lambda: go.wait(10))
    assert t in workers.running()
    start = time.monotonic()
    assert workers.wait(0.2) is False and workers.closing.is_set()   # still drawing after 0.2 s
    assert 0.15 < time.monotonic() - start < 2
    go.set()
    assert workers.wait(5) is True and not workers.running()


def test_the_preview_and_thumbnails_draw_on_threads_quitting_waits_for(quitting):
    go = threading.Event()
    r = Renderer()
    r.submit(lambda: go.wait(10))
    assert any(t.is_alive() for t in workers.running())
    go.set()
    assert workers.wait(5)


def test_once_inkline_is_quitting_nothing_new_is_drawn(quitting):
    """A preview asked for while one is drawing, and thumbnails still queued, aren't started once quitting."""
    go, drawn = threading.Event(), []
    r = Renderer()
    r.submit(lambda: go.wait(10))
    r.submit(lambda: drawn.append("second"))   # waiting for the first
    workers.closing.set()
    go.set()
    assert workers.wait(5) and drawn == [] and r.idle
    th = Thumbnails()
    with th._lock:
        th._queue = [("k", None, None)]
        th._running = True
    th._loop()   # (as its thread would: nothing is drawn)
    assert th.idle


@pytest.mark.parametrize("busy", [False, True])
def test_finish_exits_with_the_apps_code_and_runs_the_exit_handlers(busy):
    """With nothing drawing, the normal exit; with a drawing still going after the wait, an immediate one: either way
    the event loop's code and the exit handlers (the toolbar's arrow pictures are removed by one)."""
    script = textwrap.dedent(f"""
        import atexit, sys, threading
        sys.path.insert(0, {ROOT!r})
        from inkapp import workers
        atexit.register(lambda: print("HANDLER", flush=True))
        if {busy}:
            workers.start(lambda: threading.Event().wait(60))
        workers.finish(3, timeout=0.3)
        print("NOT REACHED")
    """)
    start = time.monotonic()
    r = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, timeout=60)
    assert r.returncode == 3, r.stderr
    assert r.stdout.split() == ["HANDLER"]
    assert time.monotonic() - start < 30   # the drawing that never finishes isn't waited for


def test_inkline_quits_through_finish():
    src = open(os.path.join(ROOT, "inkline.py"), encoding="utf-8").read()
    assert "workers.finish(app.exec())" in src and "sys.exit(app.exec())" not in src


def test_a_drawing_threads_owner_is_freed_on_the_ui_thread():
    """A widget closed while its thumbnails draw leaves the Thumbnails object held only by its worker thread's target.
    Freed there, on the worker, a queued signal for it could reach the half-freed object on the UI thread (the test
    run crashed so, delivering a thumbnail to its _put). The thread hands its target back, and the UI thread's
    collection frees it."""
    import functools
    import weakref
    from inkapp import gcguard
    go, freed_on = threading.Event(), []
    th = Thumbnails()
    weakref.finalize(th, lambda: freed_on.append(threading.current_thread() is threading.main_thread()))

    def draw(thumbs):
        go.wait(10)
        thumbs._loop()   # (its own loop: the queue is empty, so it returns)
    t = workers.start(functools.partial(draw, th))
    del th   # the owner is gone: only the thread holds it now
    go.set()
    t.join(5)
    time.sleep(0.05)   # (the thread's last references go as it ends)
    assert not t.is_alive() and freed_on == []   # not freed on the worker
    gcguard.collect()
    assert freed_on == [True]   # freed here, on the UI thread


def test_a_gallery_client_closed_while_fetching_is_freed_on_the_ui_thread(monkeypatch):
    """The gallery dialog closed while its list loads: the fetch's closure holds the client (a QObject) last. It goes
    on the UI thread too, and quitting doesn't wait for a download."""
    import weakref
    from inkapp import gallery, gcguard
    go, freed_on = threading.Event(), []
    monkeypatch.setattr(gallery, "load_index", lambda cache, base: (go.wait(10), ([], False))[1])
    client = gallery.GalleryClient()
    weakref.finalize(client, lambda: freed_on.append(threading.current_thread() is threading.main_thread()))
    before = set(threading.enumerate())
    client.list()
    (t,) = set(threading.enumerate()) - before
    assert t not in workers.running()   # not one quitting waits for
    del client   # the dialog closed
    go.set()
    t.join(5)
    time.sleep(0.05)
    assert not t.is_alive() and freed_on == []   # not freed on the worker
    gcguard.collect()
    assert freed_on == [True]


def test_a_closed_window_is_freed_its_preview_renderer_on_the_ui_thread(tmp_path, monkeypatch):
    """A window closed while its preview draws: freed, not kept alive by its renderers' connections (lambdas that
    held the window did, for the whole run), and the renderer it leaves to its thread is freed on the UI thread."""
    import weakref
    from PySide6.QtCore import QEvent
    from PySide6.QtWidgets import QApplication
    from helpers import settle
    from inkapp import gcguard
    from inkapp.window import Window
    monkeypatch.setenv("INKLINE_CONFIG_DIR", str(tmp_path))
    app, go, freed_on = QApplication.instance(), threading.Event(), []
    w = Window("6.0.0", remember=False)
    w.show()
    settle(w)
    window = weakref.ref(w)
    weakref.finalize(w.renderer, lambda: freed_on.append(threading.current_thread() is threading.main_thread()))
    before = set(threading.enumerate())
    w.renderer.submit(lambda: go.wait(10))   # still drawing when the window closes
    (t,) = set(threading.enumerate()) - before
    w.close()
    w.deleteLater()
    del w
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
    app.processEvents()
    gcguard.collect()
    assert window() is None   # freed
    go.set()
    t.join(5)
    time.sleep(0.05)
    assert freed_on == []   # not on the worker, as its thread ended
    app.processEvents()
    gcguard.collect()
    assert freed_on == [True]
